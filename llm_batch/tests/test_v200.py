"""0.20.0: sLLM 물음의 근거 전달 개선(2026-12-16 요청, 문서 128).
사용: python test_v200.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 선언 중복과 선언 의존 정보를 나눈다: 조각 안의 선언은 다시 붙이지 않되 배열 차원·초기값의 매크로 값은
     계산해 붙이고, 어느 파일의 정의를 골랐는지(파일:줄) 함께 적는다
  B. 심볼 뒤 1200자가 아니라 정의의 정확한 범위(#define 과 이어진 줄, 구조체의 짝 중괄호, 함수의 선언문)를 준다
  C. 참고·근거의 상한을 고정 글자 수가 아니라 작업마다 남는 송신 토큰으로 정한다
  D. 재질문: 기각 사유에 나온 이름의 근거를 붙이고, SEARCH 불일치에는 원문 줄을, 근거 찾기에는 찾지 못한 이름을 적는다
sLLM·cl 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계 일부만 돌린 뒤에도 스냅샷을 읽는다
import json, os, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []
NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 0)


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


def s1_ctx(tag, pkg, **kw):
    """S0·S1 만 돌린 실행(분석 표를 쓰는 함수 시험용)"""
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, "", from_vs="2010", no_compile=True, no_llm=True, **kw))
    V.run_pipeline(ctx, ["S0", "S1"])
    return ctx


def refs_at(ctx, rel, line, word, whole=True, limit=1500):
    """rel 의 line 줄(word 자리)을 대상으로 한 [참고: 선언] 줄 목록. whole 이면 파일 전체를 조각으로 본다"""
    d = V.get_doc(ctx, rel)
    t1 = d.text
    ls1 = [0] + [k + 1 for k, ch in enumerate(t1) if ch == "\n"]
    s1 = V.mask_preprocessor(V.mask_code(t1)[0])
    pos = ls1[line - 1] + t1[ls1[line - 1]:].find(word)
    iss = {"id": 1, "rule_id": "R-X", "title": "", "start": pos, "detail": ""}
    a, b = (0, len(t1)) if whole else (ls1[line - 1], ls1[line] - 1)
    return V._decl_refs(ctx, rel, s1, t1, ls1, [], [(line, iss)], a, b, limit)


# ---------------------------------------------------------------- 패키지 1: 매크로 식, 조건부, 열거형, 파일 선택
p1 = os.path.join(work, "pkg1")
put(p1, "Inc/conf.h", "#define HDR_LEN 16\n#define BODY_LEN 240\n#define BUFF_SIZE (HDR_LEN + BODY_LEN)\n#ifdef BIG\n#define CNT 10\n#else\n#define CNT 20\n#endif\n"
    "enum { E_A, E_B = 5, E_C };\n#define LONG_M(a) \\\n    ((a) + \\\n     1)\n#define AFTER_M 3\n"
    "#pragma pack(1)\ntypedef struct { char cType; char szData[8]; } PK1_T;\n#pragma pack()\nstruct PK8_T { int n; char sz[BUFF_SIZE]; };\n"
    "class CBigUnrelated\n{\npublic:\n    int a1;\n    void Foo();\n};\n")
put(p1, "Inc/a.h", "#define NSZ 10\n")
put(p1, "Other/b.h", "#define NSZ 20\n")
long_body = "\n".join("    n += %d;" % k for k in range(70))
put(p1, "Src/a.cpp", '#include "../Inc/conf.h"\n#include "../Inc/a.h"\nchar g_buf[BUFF_SIZE * 2];\nint Copy(const char* pIn)\n{\n    char szBuf[BUFF_SIZE];\n'
    "    char szA[E_C + 1];\n    char szB[CNT];\n    char szN[NSZ];\n    int n = sizeof(szBuf) + sizeof(szA) + sizeof(szB) + sizeof(szN) + sizeof(g_buf);\n    return n;\n}\n"
    "int Short(int a)\n{\n    return a + 1;\n}\nint Long(int a)\n{\n    int n = a;\n" + long_body + "\n    return n;\n}\n")
ctx = s1_ctx("a", p1)
try:
    r_buf = refs_at(ctx, "Src/a.cpp", 10, "sizeof")
    sn = {k: V.find_symbol_snippet(ctx, k, "Src/a.cpp") for k in ("BUFF_SIZE", "LONG_M", "PK1_T", "PK8_T", "Short", "Long")}
    capped = V._cap_lines("\n".join("line%03d" % k for k in range(100)), 200, "정의") if NEW else ""
finally:
    ctx.store.close()
    V._SINK.close()
rb = "\n".join(r_buf)
check("A1. 조각 안의 선언(char szBuf[BUFF_SIZE])은 선언 줄을 다시 붙이지 않음", "- szBuf: char szBuf" not in rb)
check("A2. 그래도 의존 정보(배열 크기 BUFF_SIZE 의 값)는 따로 붙음: 256 과 계산에 쓴 정의의 파일:줄",
      "szBuf 의 배열 크기 [BUFF_SIZE] = 256" in rb and "BUFF_SIZE = (HDR_LEN + BODY_LEN) Inc/conf.h:3" in rb
      and "HDR_LEN = 16 Inc/conf.h:1" in rb and "BODY_LEN = 240 Inc/conf.h:2" in rb)
check("A3. 열거형의 값을 안 쓴 항목은 앞 항목 + 1(E_C = 6, 크기 7)", "szA 의 배열 크기 [E_C + 1] = 7" in rb)
check("A4. 조건부 컴파일로 값이 갈리는 매크로는 추측하지 않고 두 자리를 적음",
      "szB 의 배열 크기 [CNT]: 값을 정하지 못함" in rb and "Inc/conf.h:5" in rb and "Inc/conf.h:7" in rb)
check("A5. 같은 이름의 정의가 두 헤더에 있으면 이 파일이 include 하는 것을 골라 그 파일을 적음(Inc/a.h 의 10)",
      "szN 의 배열 크기 [NSZ] = 10 (계산에 쓴 정의: NSZ = 10 Inc/a.h:1)" in rb and "Other/b.h" not in rb)
check("A6. 조각 밖(파일 범위)의 배열도 선언과 함께 크기 값을 붙임", "- g_buf: char g_buf[BUFF_SIZE * 2]" in rb and "g_buf 의 배열 크기 [BUFF_SIZE * 2] = 512" in rb)
check("B1. 객체형 매크로: 그 #define 한 줄과 값만(뒤의 다른 정의·클래스가 따라오지 않음)",
      sn["BUFF_SIZE"].split("\n")[1] == "#define BUFF_SIZE (HDR_LEN + BODY_LEN)" and "// 값: BUFF_SIZE = 256" in sn["BUFF_SIZE"]
      and "CBigUnrelated" not in sn["BUFF_SIZE"] and "#ifdef" not in sn["BUFF_SIZE"])
check("B2. 줄 이음(\\)이 있는 매크로는 이어진 줄까지, 다음 #define 은 넣지 않음",
      "     1)" in sn["LONG_M"] and "AFTER_M" not in sn["LONG_M"])
check("B3. 구조체: 짝 중괄호와 꼬리 이름의 ';' 까지 + 묶음(pack)과 배치(오프셋)",
      sn["PK1_T"].rstrip().endswith("// 배치: #pragma pack(1) 안, 크기 9바이트. 필드(이름@오프셋+크기): cType@0+1, szData@1+8") and "PK8_T" not in sn["PK1_T"])
check("B4. 배치를 확정하지 못한 구조체는 그 까닭과 멤버 배열 크기의 값을 적고 오프셋을 추측하지 않음",
      "도구가 크기·오프셋을 확정하지 못함" in sn["PK8_T"] and "멤버 sz 의 배열 크기 [BUFF_SIZE] = 256" in sn["PK8_T"])
check("B5. 함수: 짧으면 정의 전체, 길면(60줄 초과) 정확한 선언문만이고 본문 줄 수를 밝힘",
      "(함수 Short 의 정의 전체, 4줄)" in sn["Short"] and "return a + 1;" in sn["Short"]
      and "본문 75줄은 길어 넣지 않음" in sn["Long"] and sn["Long"].rstrip().endswith("int Long(int a);") and "n += 3;" not in sn["Long"])
check("B6. 안전 상한을 넘는 글은 줄 경계에서 자르고 몇 줄 가운데 몇 줄인지 적음",
      capped.split("\n")[-1].startswith("// (정의가 100줄로 길어 앞 ") and all(len(x) == 7 for x in capped.split("\n")[:-1]))

# ---------------------------------------------------------------- C. 송신 토큰 여유로 정하는 상한
p3 = os.path.join(work, "pkg3")
fields = "\n".join("    char szField%02d[16];" % k for k in range(80))
put(p3, "Inc/big.h", "typedef struct BIG_T\n{\n%s\n} BIG_T;\n" % fields)
put(p3, "Src/u.cpp", '#include <string.h>\n#include "../Inc/big.h"\nint Use(BIG_T* pBig)\n{\n    BIG_T t;\n    memcpy(&t, pBig, sizeof(t));\n    return t.szField00[0];\n}\n')
ctx = s1_ctx("c", p3)
try:
    r_big = "\n".join(refs_at(ctx, "Src/u.cpp", 7, "t.", whole=False, limit=8000))
    l_full = len(r_big[r_big.find("- BIG_T 의 정의"):]) if "- BIG_T 의 정의" in r_big else 0
    r_small = "\n".join(refs_at(ctx, "Src/u.cpp", 7, "t.", whole=False, limit=l_full + 100))   # 정의 전문은 들지 않고 필드 목록은 드는 상한
    r_tiny = "\n".join(refs_at(ctx, "Src/u.cpp", 7, "t.", whole=False, limit=300))
    llm = ctx.cfg["llm"]
    used = 3000
    room = V._room_tokens(ctx, used, 0) if NEW else 0
    fit_ok = NEW and V.fits_limit(llm, used + room) and not V.fits_limit(llm, used + room + 50)
finally:
    ctx.store.close()
    V._SINK.close()
check("C1. 상한 안에 정의 전문이 들지 않으면 앞부분을 잘라 주지 않고 필드 목록으로 줄였다고 밝힘",
      "BIG_T 의 필드 목록" in r_small and "정의 전문은 참고 상한으로 뺌" in r_small and "szField79[16]" in r_small and "뒤 생략" not in r_small)
check("C2. 자리가 있으면 정의 전문(80개 필드 모두)", "typedef struct BIG_T" in r_big and "char szField79[16];" in r_big and "필드 목록" not in r_big)
check("C2b. 필드 목록도 들지 않으면 넣지 못한 이름을 마지막 줄에 밝힘(잘린 정의를 주지 않음)",
      "(참고 상한 300자로 넣지 못한 것: BIG_T." in r_tiny and "szField" not in r_tiny)
check("C3. 남는 송신 토큰 계산은 보내기 전 확인(fits_limit)과 같은 기준", fit_ok)


# ---------------------------------------------------------------- D. 재질문(모의 sLLM, 모의 cl)
class Seq(BaseHTTPRequestHandler):
    """ANS 의 답을 차례로 돌려주는 모의 sLLM(연결 확인 채팅에는 OK). 받은 물음을 모은다"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        else:
            PROMPTS.append(user)
            out = ANS[min(len(PROMPTS) - 1, len(ANS) - 1)]
        data = json.dumps({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        data = json.dumps({"data": [{"id": "mock"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


PROMPTS, ANS = [], []
srv = ThreadingHTTPServer(("127.0.0.1", 0), Seq)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
VCP = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
       '<Configuration Name="Release|Win32" CharacterSet="1"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
       '<Files><File RelativePath="..\\Src\\a.cpp"/></Files></VisualStudioProject>')


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: undefined_v 가 있는 줄에 C2065"""
    diags = []
    for no, line in enumerate(open(src_abs, encoding="cp949").read().split("\n"), 1):
        if "undefined_v" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'undefined_v': 선언되지 않은 식별자입니다."})
    return True, diags, ""


keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"
sp = os.path.join(work, "server.json")
with open(sp, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": False}}, fh)


def run_d(tag, pkg, answers):
    """흉내 낸 Windows 에서 끝까지 돌린다. 돌려주는 값: (받은 물음들, 이슈 메모, 보고서)"""
    del PROMPTS[:]
    ANS[:] = answers
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, scope="all", to_cpp="c++17", server_config=sp))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        note = [str(r["note"] or "") for r in ctx.store.q("SELECT note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")]
        rep = open(ctx.p("out", "report.md"), encoding="utf-8").read()
    finally:
        ctx.store.close()
        V._SINK.close()
    return list(PROMPTS), note, rep


p5 = os.path.join(work, "pkg5")
put(p5, "Inc/conf.h", "#define HDR_LEN 16\n#define BODY_LEN 240\n#define BUFF_SIZE (HDR_LEN + BODY_LEN)\n")
put(p5, "Src/a.cpp", '#include <string.h>\n#include "../Inc/conf.h"\nvoid Fill(char* pDst, const char* pIn)\n{\n    memset(pDst, 0, undefined_v);\n}\n'
    "int Copy(const char* pIn)\n{\n    char szBuf[BUFF_SIZE];\n    Fill(szBuf, pIn);\n    return (int)strlen(szBuf);\n}\n")
V.write_bytes(os.path.join(p5, "Proj", "P.vcproj"), VCP.encode("cp949"))
p6 = os.path.join(work, "pkg6")
put(p6, "Inc/conf.h", "#define HDR_LEN 16\n#define BODY_LEN 240\n#define BUFF_SIZE (HDR_LEN + BODY_LEN)\nstruct PKT_T { int nType; };\nstruct REC_T\n{\n    int nId;\n};\n"
    "class CBigUnrelated\n{\npublic:\n    int a1;\n};\n")
put(p6, "Src/a.cpp", '#include <string.h>\n#include "../Inc/conf.h"\nint Copy(const char* pIn, PKT_T* pPkt)\n{\n    char szBuf[BUFF_SIZE];\n'
    "    strncpy(szBuf, pIn, 10);\n    return (int)strlen(szBuf) + pPkt->nType + undefined_v + g_missing;\n}\n")
V.write_bytes(os.path.join(p6, "Proj", "P.vcproj"), VCP.encode("cp949"))
try:
    q5, n5, rep5 = run_d("d5", p5, ["<<<<<<< SEARCH\n    memset(pDst, 0, undefined_v);\n=======\n    memset(pDst, 0, sizeof(pDst));\n>>>>>>> REPLACE",
                                    "HOLD: [근거부족] pDst 의 크기를 모른다"])
    q6, n6, _r6 = run_d("d6", p6, ["<<<<<<< SEARCH\n    return (int)strlen(szBuf) + pPkt->nType + undefined_v + g_missing ;\n=======\n    return 0;\n>>>>>>> REPLACE",
                                   "HOLD: [근거부족] undefined_v, g_missing 와 REC_T 의 정의를 알 수 없다", "HOLD: [근거부족] 여전히 모른다"])
    q7, n7, _r7 = run_d("d7", p6, ["HOLD: [근거부족] undefined_v 와 g_missing 의 정의를 알 수 없다"])
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()
check("D1. 처음 물음: 조각 안 선언 szBuf 의 크기 값을 [참고: 선언]에 붙임(예전에는 참고가 비었다)",
      len(q6) >= 1 and "szBuf 의 배열 크기 [BUFF_SIZE] = 256" in q6[0])
NEW210 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 21, 0)
if NEW210:                                                      # (0.21.0) 대상 줄이 포인터 인자(pDst)를 쓰면 부르는 곳과 넘긴 배열의 크기 값을 처음 물음에 준다
    check("D2. 처음 물음: 대상 줄의 포인터 인자(pDst)를 부르는 곳과 넘긴 배열의 크기 값을 참고에 붙임(기각 뒤에 같은 근거를 다시 붙이지 않음)",
          len(q5) >= 2 and "인자 pDst <- szBuf" in q5[0] and "[BUFF_SIZE] = 256" in q5[0]
          and q5[1].count("인자 pDst <- szBuf") == 1)
else:
    check("D2. 기각 재질문: 사유 글만 바꾸지 않고 사유에 나온 인자(pDst)를 부르는 곳과 넘긴 배열의 크기 값을 붙임",
          len(q5) >= 2 and "[근거 찾기: 기각 사유에 나온 이름의 정의·값]" in q5[1] and "인자 pDst <- szBuf" in q5[1] and "[BUFF_SIZE] = 256" in q5[1]
          and "[근거 찾기: 기각 사유에 나온 이름의 정의·값]" not in q5[0])
check("D3. 보류(HOLD) 근거 찾기는 기각 재질문에 이미 준 부르는 곳을 다시 붙이지 않음(새 근거가 없으면 다시 묻지 않음)",
      len(q5) == 2 and n5 and "코드에서 더 찾은 근거 없음" in n5[0])
if NEW210:                                                      # (0.21.0) 근거가 처음 물음에 있어 기각 뒤에 새로 붙인 근거가 없다
    check("D4. 보고서: 기각 뒤에 새로 붙인 근거가 없으면 근거 보강 수를 세지 않음", "기각 사유의 근거(정의·값)를 붙인 작업" not in rep5)
else:
    check("D4. 보고서에 기각 재질문의 근거 보강 수", "기각 사유의 근거(정의·값)를 붙인 작업 1개" in rep5)
check("D5. SEARCH 불일치 재질문: 대상 줄의 원문을 그대로 보여 줌",
      len(q6) >= 2 and "[수정 대상 줄]의 원문:" in q6[1] and "|     return (int)strlen(szBuf) + pPkt->nType + undefined_v + g_missing;" in q6[1])
ev6 = q6[2].split("[근거 찾기: 도구가 코드에서 찾은 근거]", 1)[-1].split("[이전 응답이 기각된 이유]")[0] if len(q6) >= 3 else ""
check("D6. 근거 찾기: 조각에 나온 이름인데 패키지에 정의가 없는 것을 '찾지 못함' 으로 적음",
      "[찾지 못함] undefined_v, g_missing" in ev6)
check("D7. 근거 찾기: 사유에 나온 REC_T 정의만 정확한 범위로 붙고, '{', '};' 같은 줄 때문에 '앞서 준 것은 요약' 이라고 잘못 적지 않음",
      "struct REC_T\n{\n    int nId;\n};" in ev6 and "CBigUnrelated" not in ev6 and "앞서 준 것은 선언 요약" not in ev6)
check("D7b. 처음 물음의 참고에 이미 PKT_T(인자 pPkt 의 타입)를 줬으므로 근거 찾기에 다시 붙이지 않음", "PKT_T" in q6[0] and "struct PKT_T" not in ev6)
check("D7c. 새로 찾은 근거가 '찾지 못함' 뿐이면 다시 묻지 않고 보류(찾아본 이름을 적음)",
      len(q7) == 1 and n7 and "코드에서 더 찾은 근거 없음" in n7[0] and "undefined_v" in n7[0])
check("D8. 처음 물음에서 준 BUFF_SIZE 값은 근거 찾기에서 다시 붙이지 않음", "#define BUFF_SIZE" not in ev6)

check("판 0.20.0 이상", NEW)

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
