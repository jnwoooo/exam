"""0.20.1: 보안 CRT 의 이름·정책을 한 곳에서, 용량·입력 길이 표시, 도구 기각과 모델 보류의 구분, 작업이 끝난 까닭(문서 129).
사용: python test_v201.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. itoa 처럼 탐지는 하는데 근거 목록에 없던 이름: [근거]의 판정이 붙고 _itoa_s 변환을 받는다
  B. swprintf 처럼 도구가 판정·수용하지 않는 함수: 근거·API 명세·받는 검사가 같은 까닭을 적고, 그 줄만 있으면 보내지 않는다
  C. 정책 전수 확인: 탐지 이름마다 정책이 있고, 지원하는 것은 받는 목록과 명세에 있다
  D. 확보한 목적지 용량과 미확인 입력 최대 길이를 따로 적는다
  E. 모델이 블록을 냈고 도구가 받지 않은 줄을 보고서가 '모델의 보류(근거 부족)' 로 세지 않는다
  F. 보고서에 작업이 끝난 까닭(다시 묻지 않은 까닭)과 근거 중복 때문인지를 적는다
sLLM·cl 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계 일부만 돌린 뒤에도 스냅샷을 읽는다
import json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []
NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 1)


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


class Srv(BaseHTTPRequestHandler):
    """대상 줄의 글로 답을 고르는 모의 sLLM(ANS: [(대상 줄에 든 글, 답)]). 순서 답(SEQ)이 있으면 그것을 차례로"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        else:
            PROMPTS.append(user)
            if SEQ:
                out = SEQ[min(len(PROMPTS) - 1, len(SEQ) - 1)]
            else:
                tg = user.split("[수정 대상 줄]", 1)[-1].split("\n\n", 1)[0]
                outs = [a for key, a in ANS if key in tg]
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


PROMPTS, ANS, SEQ = [], [], []
srv = ThreadingHTTPServer(("127.0.0.1", 0), Srv)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
DIAG = {"word": ""}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: DIAG["word"] 가 있는 줄에 C2065"""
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


def run(tag, pkg, ans=(), seq=(), **kw):
    """흉내 낸 Windows 에서 끝까지 돌린다. 돌려주는 값: {"prompts", "issues", "report"}"""
    del PROMPTS[:]
    ANS[:] = list(ans)
    SEQ[:] = list(seq)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, to_cpp="c++17", server_config=sp, **dict({"scope": "warn"}, **kw)))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        iss = [dict(r) for r in ctx.store.q("SELECT rule_id, line, status, note FROM issues")]
        rep = open(ctx.p("out", "report.md"), encoding="utf-8").read()
        code = open(os.path.join(ctx.p("out", "changed"), "Src", "a.cpp"), encoding="cp949").read() if os.path.exists(
            os.path.join(ctx.p("out", "changed"), "Src", "a.cpp")) else ""
    finally:
        ctx.store.close()
        V._SINK.close()
    return {"prompts": list(PROMPTS), "issues": iss, "report": rep, "code": code}


def rest(r, line):
    """3단계 보안 CRT 이슈(줄)"""
    return next((i for i in r["issues"] if i["rule_id"] == "R-T3-CRT-SECURE-REST" and i["line"] == line), {})


ITOA = "<<<<<<< SEARCH\n    itoa(n, szNum, 10);\n=======\n    _itoa_s(n, szNum, sizeof(szNum), 10);\n>>>>>>> REPLACE"
SWP = '<<<<<<< SEARCH\n    swprintf(wsz, L"%d", n);\n=======\n    swprintf_s(wsz, _countof(wsz), L"%d", n);\n>>>>>>> REPLACE'
try:
    # ------------------------------------------------ A·B·D: itoa(밑줄 이름으로 못 바뀜), swprintf, 입력 길이 모르는 sprintf
    p1 = os.path.join(work, "p1")
    put(p1, "Src/a.cpp", '#include <stdio.h>\n#include <wchar.h>\nvoid F1(int n)\n{\n    char szNum[16];\n    itoa(n, szNum, 10);\n    printf("%s", szNum);\n}\n'
        'void F2(int n)\n{\n    wchar_t wsz[32];\n    swprintf(wsz, L"%d", n);\n    wprintf(L"%s", wsz);\n}\n'
        'void F4(const char* p)\n{\n    char szA[8];\n    sprintf(szA, "%s", p);\n}\n')
    V.write_bytes(os.path.join(p1, "Proj", "P.vcproj"), VCP.encode("cp949"))
    r1 = run("a", p1, ans=[("itoa(", ITOA), ("swprintf(", SWP)])
    q_itoa = [q for q in r1["prompts"] if "itoa(n, szNum, 10);" in q.split("[수정 대상 줄]", 1)[-1].split("\n\n", 1)[0]]
    check("A1. itoa 줄(밑줄 이름으로 못 바뀐 POSIX 이름)의 물음에 도구 판정 [근거]가 붙음(0.20.0 은 판정 없이 명세만)",
          q_itoa and "[근거: 보안 함수로 바꿀 수 있는지]" in q_itoa[0]
          and "itoa(n, szNum, 10): 바꿀 수 있다(크기 인자는 sizeof(szNum)). 바꿀 함수는 _itoa_s(itoa 는 _itoa 로 보고 판정)" in q_itoa[0])
    check("A2. 그 판정대로 쓴 _itoa_s 블록을 받음", rest(r1, 6).get("status") == "fixed" and "_itoa_s(n, szNum, sizeof(szNum), 10);" in r1["code"])
    check("B1. swprintf 만 있는 줄은 도구가 판정해 sLLM 에 보내지 않고, 지원 밖 함수인 까닭을 적음",
          not any("swprintf(wsz" in q.split("[수정 대상 줄]", 1)[-1].split("\n\n", 1)[0] for q in r1["prompts"])
          and rest(r1, 12).get("status") == "skipped" and "도구가 판정·수용하지 않는 함수(넓은 글자" in (rest(r1, 12).get("note") or ""))
    n4 = rest(r1, 18).get("note") or ""
    check("D1. 입력 길이를 모르는 sprintf 의 보류 메모: 확보한 용량과 미확인 입력 길이를 따로 적음",
          rest(r1, 18).get("status") == "manual" and "[목적지 용량 8바이트 확인, 입력 최대 길이 미확인]" in n4)

    # ------------------------------------------------ B·C: 같은 줄에 itoa 와 swprintf(보내는 줄): 근거·명세·받는 검사가 같은 정책
    p2 = os.path.join(work, "p2")
    put(p2, "Src/a.cpp", '#include <stdio.h>\n#include <wchar.h>\nvoid F1(int n)\n{\n    char szNum[16];\n    wchar_t wsz[32];\n'
        '    itoa(n, szNum, 10); swprintf(wsz, L"%d", n);\n    printf("%s", szNum);\n    wprintf(L"%s", wsz);\n}\n')
    V.write_bytes(os.path.join(p2, "Proj", "P.vcproj"), VCP.encode("cp949"))
    both = ('<<<<<<< SEARCH\n    itoa(n, szNum, 10); swprintf(wsz, L"%d", n);\n=======\n'
            '    _itoa_s(n, szNum, sizeof(szNum), 10); swprintf_s(wsz, _countof(wsz), L"%d", n);\n>>>>>>> REPLACE')
    r2 = run("b", p2, seq=[both, both, both])
    q2 = r2["prompts"][0] if r2["prompts"] else ""
    ev2 = q2.split("[근거: 보안 함수로 바꿀 수 있는지]", 1)[-1].split("[API 명세]")[0]
    api2 = q2.split("[API 명세]", 1)[-1].split("[코드 조각]")[0]
    check("B2. [근거]가 swprintf 호출에도 판정 줄을 붙임(지원 밖: NO_CHANGE)",
          'swprintf(wsz, L"%d", n): 고칠 대상이 아니다(NO_CHANGE). swprintf 은(는) 도구가 판정·수용하지 않는 함수다(넓은 글자' in ev2)
    check("B3. [API 명세]는 swprintf_s 의 꼴 대신 '이 작업에서는 쓰지 않는다' 와 같은 까닭을 적음(_itoa_s 는 꼴 그대로)",
          "- swprintf_s: 이 작업(보안 CRT 경고 줄)에서는 쓰지 않는다." in api2 and "int swprintf_s(wchar_t* buffer" not in api2 and "errno_t _itoa_s(" in api2)
    fb2 = r2["prompts"][1] if len(r2["prompts"]) > 1 else ""
    check("B4. 그래도 swprintf_s 로 바꾸면 받는 쪽 검사가 같은 까닭으로 기각", "swprintf_s: 도구가 판정·수용하지 않는 함수다(넓은 글자" in fb2
          or any("swprintf_s: 도구가 판정·수용하지 않는 함수다(넓은 글자" in (i.get("note") or "") for i in r2["issues"]))

    # ------------------------------------------------ C. 정책 전수
    names = [n for n in (V._SCRT_OLD + "|" + V._SCRT_NEW + "|" + V._SCRT_TCHAR + "|itoa|ltoa|ultoa|strlwr|strupr").split("|") if n and n != "gets"]
    pols = [V._scrt_policy(n) for n in names] if NEW else []
    sup = [p for p in pols if p["k"] is not None]
    check("C1. 탐지 이름 %d개 모두 정책이 있음(지원이면 목적지 자리, 아니면 까닭)" % len(names), pols and all(p["k"] is not None or p["why"] for p in pols))
    check("C2. 지원하는 것(%d개)은 모두 받는 목록(_SCRT_LLM_OK)과 API 명세에 있음" % len(sup),
          sup and all(p["safe"] in V._SCRT_LLM_OK and p["safe"] in V.API_SPECS for p in sup))
    check("C3. 지원 밖인데 명세가 있는 보안 함수(wcscpy_s, swprintf_s, strncpy_s 등)는 보안 CRT 작업에서 모두 '쓰지 않는다'",
          NEW and all("이 작업(보안 CRT 경고 줄)에서는 쓰지 않는다" in V._api_spec_block("%s(a, b);" % p["name"], "", None, scrt=True)
                      for p in pols if p["k"] is None and p["safe"] in V.API_SPECS and p["safe"] in sum(V.API_NEXT.values(), [])))
    check("C4. itoa·ltoa·ultoa·strlwr·strupr 는 밑줄 이름으로 보고 같은 보안 함수", NEW and [V._scrt_policy(n)["safe"] for n in ("itoa", "ltoa", "ultoa", "strlwr", "strupr")]
          == ["_itoa_s", "_ltoa_s", "_ultoa_s", "_strlwr_s", "_strupr_s"])

    # ------------------------------------------------ E·F: 사전 판정을 끄고 swprintf 를 보냄 -> 모델 블록 -> 도구 기각(수용 0)
    os.environ["VUPDATE_PREJUDGE"] = "0"
    p3 = os.path.join(work, "p3")
    put(p3, "Src/a.cpp", '#include <stdio.h>\n#include <wchar.h>\nvoid F2(int n)\n{\n    wchar_t wsz[32];\n    swprintf(wsz, L"%d", n);\n    wprintf(L"%s", wsz);\n}\n')
    V.write_bytes(os.path.join(p3, "Proj", "P.vcproj"), VCP.encode("cp949"))
    r3 = run("c", p3, ans=[("swprintf(", SWP)])
    os.environ.pop("VUPDATE_PREJUDGE", None)
    i3 = rest(r3, 6)
    cause = r3["report"].split("### 보안 CRT 줄을 바꾸지 않은 원인", 1)[-1].split("\n\n#", 1)[0]
    check("E1. 모델이 블록을 냈고 도구가 받지 않은 줄을 '근거 부족(sLLM 의 보류)' 로 세지 않고 '지원 밖 함수(도구 기각)' 로",
          len(r3["prompts"]) == 1 and "| 지원 밖 함수(도구 기각) | 1 |" in cause and "근거 부족(sLLM 의 보류)" not in cause)
    check("E2. 그 메모에 모델에게 준 안내('HOLD: 사유 를 쓴다(근거 부족)')가 남지 않음",
          i3.get("status") == "skipped" and "HOLD: 사유 를 쓴다" not in (i3.get("note") or "") and "swprintf_s" in (i3.get("note") or ""))
    check("F1. 보고서: 다시 묻지 않은 까닭이 '경고만 남는 규칙(설정으로 해결)' 이고 1차에서 끝났다고 적음",
          "- 경고만 남는 규칙: 받지 않은 수정을 다시 묻지 않고 설정으로 해결: 1개(1차 1개)" in r3["report"].replace("  - ", "- "))

    # ------------------------------------------------ F. 근거 찾기에서 찾은 것이 이미 물음에 있어 다시 묻지 않은 경우(중복 제외)
    p4 = os.path.join(work, "p4")
    put(p4, "Inc/conf.h", "#define HDR_LEN 16\n#define BODY_LEN 240\n#define BUFF_SIZE (HDR_LEN + BODY_LEN)\n")
    put(p4, "Src/a.cpp", '#include <string.h>\n#include "../Inc/conf.h"\nvoid Fill(char* pDst, const char* pIn)\n{\n    memset(pDst, 0, undefined_v);\n}\n'
        "int Copy(const char* pIn)\n{\n    char szBuf[BUFF_SIZE];\n    Fill(szBuf, pIn);\n    return (int)strlen(szBuf);\n}\n")
    V.write_bytes(os.path.join(p4, "Proj", "P.vcproj"), VCP.encode("cp949"))
    DIAG["word"] = "undefined_v"
    r4 = run("d", p4, seq=["<<<<<<< SEARCH\n    memset(pDst, 0, undefined_v);\n=======\n    memset(pDst, 0, sizeof(pDst));\n>>>>>>> REPLACE",
                           "HOLD: [근거부족] pDst 의 크기를 모른다"], scope="all")
    DIAG["word"] = ""
    n4b = next((i["note"] for i in r4["issues"] if i["rule_id"] == "R-T3-BUILD-ERR"), "") or ""
    check("F2. 찾은 근거가 이미 물음에 있어 다시 묻지 않으면 메모에 그렇게(이미 준 것) 적음",
          "찾은 근거가 이미 물음에 있어 다시 묻지 않음(이미 준 것: " in n4b and "Fill 를 부르는 곳" in n4b.split("이미 준 것:")[-1])
    check("F3. 보고서: 그 작업은 '근거 중복 제외' 갈래로 셈(원래 재질문 대상이 아닌 것과 구분)",
          "- 모델 보류: 찾은 근거가 이미 물음에 있어 다시 묻지 않음(중복 제외): 1개(1차 0개)" in r4["report"].replace("  - ", "- "))
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

check("판 0.20.1 이상", NEW)
ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
