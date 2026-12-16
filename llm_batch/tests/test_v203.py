"""0.20.3: 한눈에 보는 실행 요약(summary.md)과 보고서 재구성(문서 131).
사용: python test_v203.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. out/summary.md: 한눈에(진행·수정·컴파일·확인할 수정·보류·설정·요청 기각) -> 지금 할 일 -> 보류·수동 검토 갈래 -> 단계별 진행 -> 볼 곳
  B. report.md 맨 앞에 같은 '한눈에 보기', 적용한 환경값은 맨 끝 부록 A
  C. 넓은 글자 함수는 갈래·원인 표에 따로(직접 바꿀 때 _countof), 보내지 않은 지원 밖 함수를 '도구 기각' 으로 설명하지 않음
  D. 원래 코드의 넘침 의심, 남은 컴파일 오류, 요청 기각이 할 일·갈래에 드러남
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
NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 3)


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


VCP = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
       '<Configuration Name="Release|Win32" CharacterSet="1"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
       '<Files><File RelativePath="..\\Src\\a.cpp"/></Files></VisualStudioProject>')
STATE = {"intent": None, "ans": []}


class Srv(BaseHTTPRequestHandler):
    """모의 sLLM: 요청문 분석에는 STATE['intent'], 수정 물음에는 대상 줄의 글로 고른 답"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        elif "[요청 원문]" in user:
            out = json.dumps({"intents": [STATE["intent"]]}, ensure_ascii=False)
        else:
            tg = user.split("[수정 대상 줄]", 1)[-1].split("\n\n", 1)[0]
            outs = [a for key, a in STATE["ans"] if key in tg]
            out = "\n".join(outs) if outs else "NO_CHANGE"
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


srv = ThreadingHTTPServer(("127.0.0.1", 0), Srv)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
DIAG = {"word": ""}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: DIAG['word'] 가 있는 줄에 C2065(고쳐도 남게)"""
    diags = []
    if DIAG["word"]:
        for no, line in enumerate(open(src_abs, encoding="cp949").read().split("\n"), 1):
            if DIAG["word"] in line:
                diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'%s': 선언되지 않은 식별자입니다." % DIAG["word"]})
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


def run(tag, pkg, ans=(), it=None, **kw):
    """끝까지 돌린다. 돌려주는 값: {"summary", "report"}"""
    STATE["ans"], STATE["intent"] = list(ans), it
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, to_cpp="c++17", server_config=sp, **kw))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        rd = lambda n: open(ctx.p("out", n), encoding="utf-8").read() if os.path.exists(ctx.p("out", n)) else ""
        res = {"summary": rd("summary.md"), "report": rd("report.md")}
    finally:
        ctx.store.close()
        V._SINK.close()
    return res


ITOA = "<<<<<<< SEARCH\n    itoa(n, szNum, 10);\n=======\n    _itoa_s(n, szNum, sizeof(szNum), 10);\n>>>>>>> REPLACE"
try:
    p1 = os.path.join(work, "p1")
    put(p1, "Src/a.cpp", '#include <stdio.h>\n#include <string.h>\n#include <wchar.h>\nvoid F1(int n)\n{\n    char szNum[16];\n    itoa(n, szNum, 10);\n    printf("%s", szNum);\n}\n'
        'void F2(int n)\n{\n    wchar_t wsz[32];\n    swprintf(wsz, L"%d", n);\n    wprintf(L"%s", wsz);\n}\n'
        'void F3(const char* p)\n{\n    char szA[8];\n    sprintf(szA, "%s", p);\n    char szT[4];\n    strcpy(szT, "hello");\n    char szB[8];\n    strncpy(szB, p, 7);\n}\n')
    V.write_bytes(os.path.join(p1, "Proj", "P.vcproj"), VCP.encode("cp949"))
    r1 = run("a", p1, ans=[("itoa(", ITOA)], scope="warn")
    sm, rp = r1["summary"], r1["report"]
    heads = [x for x in sm.split("\n") if x.startswith("## ")]
    check("A1. summary.md 가 생기고 절 차례가 한눈에 -> 지금 할 일 -> 갈래 -> 진행 -> 볼 곳",
          heads == ["## 한눈에", "## 지금 할 일(위에서부터)", "## 보류·수동 검토 갈래(의도한 것 포함)", "## 진행(단계별)", "## 자세히 볼 곳"])
    check("A2. 한눈에 표에 진행·수정 반영·컴파일 검사·확인할 수정·보류·설정 칸",
          all(("| %s |" % k) in sm for k in ("진행", "수정 반영", "컴파일 검사(변경 파일)", "적용했지만 확인할 수정", "보류·수동 검토", "설정으로 해결(코드 그대로)"))
          and "전 단계 수행(S0~S9)" in sm)
    check("A3. 요약은 짧다(80줄 이하, 상세 보고서보다 훨씬 짧음)", 0 < len(sm.split("\n")) <= 80 and len(sm) * 3 < len(rp))
    check("C1. 갈래 표에 넓은 글자 함수가 따로, 다음 단계에 '_countof(버퍼). sizeof 아님'",
          "| 넓은 글자 함수(크기 단위가 글자 수) |" in sm and "직접 바꿀 때 크기 인자는 _countof(버퍼). sizeof 아님" in sm)
    check("C2. 지원 밖 함수(strncpy)와 도구 판정 보류(입력 길이 모르는 sprintf)도 갈래로",
          "| 지원 밖 보안 CRT 함수 |" in sm and "| 도구 판정 보류(안전성 미입증) |" in sm)
    cause = rp.split("### 보안 CRT 줄을 바꾸지 않은 원인", 1)[-1].split("\n## ", 1)[0]
    check("C3. 보고서 원인 표: 넓은 글자 함수 줄이 따로, 보내지 않은 지원 밖 함수는 '보내지 않음'(도구 기각으로 설명하지 않음)",
          "| 넓은 글자 함수(크기 단위가 글자 수) |" in cause and "| 지원 밖 함수(sLLM 에 보내지 않음) |" in cause and "지원 밖 함수(도구 기각)" not in cause)
    check("D1. 원래 코드의 넘침 의심이 할 일의 맨 앞쪽과 갈래 맨 위에",
          "원래 코드의 넘침 의심 1곳(실제 버그일 수 있음)" in sm.split("## 보류")[0]
          and sm.split("## 보류·수동 검토 갈래(의도한 것 포함)")[1].split("\n| ")[2].startswith("원래 코드의 넘침 의심"))
    rh = [x for x in rp.split("\n") if x.startswith("## ")]
    check("B1. report.md 맨 앞이 '## 1. 한눈에 보기'(summary.md 와 같은 표), 적용한 환경값은 맨 끝 부록 A",
          rh and rh[0] == "## 1. 한눈에 보기" and rh[-1] == "## 부록 A. 적용한 환경값" and "## 1. 적용한 환경값" not in rp
          and sm.split("## 한눈에", 1)[1].split("## 지금")[0].strip().split("\n") == rp.split("## 1. 한눈에 보기", 1)[1].split("지금 할 일:")[0].strip().split("\n")[2:])

    # D2. 고쳐도 남는 원본 컴파일 오류
    p2 = os.path.join(work, "p2")
    put(p2, "Src/a.cpp", "int F(int a)\n{\n    return a + undefined_v;\n}\n")
    V.write_bytes(os.path.join(p2, "Proj", "P.vcproj"), VCP.encode("cp949"))
    DIAG["word"] = "undefined_v"
    r2 = run("b", p2, ans=[("undefined_v", "HOLD: [근거부족] undefined_v 의 정의가 없다")], scope="all")
    DIAG["word"] = ""
    check("D2. 원본 컴파일 오류가 남으면 한눈에 칸과 할 일에 나옴",
          "| 원본 컴파일 오류(R-T3-BUILD-ERR) | 탐지 1 / 고침 0 / 남음 1 |" in r2["summary"] and "원본 컴파일 오류 1곳이 남음 → `build_errors.md`" in r2["summary"])

    # D3. 요청 기각(기본 설정과 충돌)
    p3 = os.path.join(work, "p3")
    put(p3, "Inc/m.h", "int Calc(int a);\n")
    put(p3, "Src/a.cpp", '#include "../Inc/m.h"\nint Calc(int a)\n{\n    return a + 1;\n}\nint Use()\n{\n    return Calc(1);\n}\n')
    it = {"type": "modify", "instruction": "Calc 에 인자 b 를 추가한다", "names": ["Calc"], "words": [], "construct": "any", "files": [], "iface": "change"}
    r3 = run("c", p3, it=it, ask=["Calc 함수에 인자 b 를 추가해 줘"], fix_level="1", from_vs="2008", no_compile=True)
    check("D3. 요청 기각이 한눈에 칸과 갈래 표에 나옴", "| 사용자 요청 기각 |" in r3["summary"] and "| 요청 기각: 기본 설정과 충돌 |" in r3["summary"])
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

check("판 0.20.3 이상", NEW)
ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
