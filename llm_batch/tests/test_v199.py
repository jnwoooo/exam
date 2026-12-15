"""0.19.9: 추가 개선(2026-12-15 요청, 문서 127).
사용: python test_v199.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 정상 사유를 절 단위로 빼 '헤더를 수정해야 하는 오류가 없습니다' 같은 문구가 범위 밖으로 뒤집히지 않는다
  B. 호출자 검색은 파일+줄 번호가 아니라 정의의 바이트 위치로 같은 정의인지 본다(한 줄의 같은 이름 오버로드)
  C. 근거 글: 누락 알림 자리를 먼저 떼어 머리 바로 아래 [누락] 줄로 두고, 기록·요약·찾은 근거가 실제로 넣은 것과 같다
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


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


prompts = []                                                    # 모의 sLLM 이 받은 물음


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 받은 물음을 모으고 늘 '이미 구조체' 같은 까닭으로 NO_CHANGE 를 답한다(그 말을 믿고 끝내지 않는지 본다)"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        prompts.append(body["messages"][-1]["content"])
        data = json.dumps({"choices": [{"message": {"content": "NO_CHANGE: 이미 구조체 접근이거나 인자로 이미 선언되어 있으므로 문제없음"}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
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


srv = ThreadingHTTPServer(("127.0.0.1", 0), LLM)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]





NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 9)
P1 = "헤더 선언과 구현을 맞춰야 할 문제가 없습니다."
P2 = "헤더를 수정해야 하는 오류가 없습니다."

# ---------------------------------------------------------------- A. 정상 사유가 뒤집히지 않음
check("A1. '맞춰야 할 문제가 없습니다', '수정해야 하는 오류가 없습니다' 는 범위 밖·근거 부족이 아님", V._ev_hold_kind([P1]) == "" and V._ev_hold_kind([P2]) == "")
check("A2. 대조 접속으로 이어진 문장은 나눠 봄: '문제는 없지만 헤더 선언을 수정해야 한다' 는 범위 밖, '정의가 없습니다' 는 근거 부족",
      V._ev_hold_kind(["문제는 없지만 헤더 선언을 수정해야 한다"]) == "modify" and V._ev_hold_kind(["MSG_T 의 정의가 없습니다"]) == "need")
cpkg = os.path.join(work, "pkg_c")
put(cpkg, "Inc/ipc.h", "#ifndef IPC_H\n#define IPC_H\nstruct MSG_T { int nType; };\nclass CIpc\n{\npublic:\n    int handler(MSG_T* pMsg, int nLen, int nFlag);\n};\n#endif\n")
put(cpkg, "Src/ipc.cpp", '#include "../Inc/ipc.h"\nint CIpc::handler(MSG_T* pMsg, int nLen)\n{\n    return pMsg->nType + nLen + undefined_v;\n}\n')
VCP = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
       '<Configuration Name="Release|Win32" CharacterSet="1"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
       '<Files><File RelativePath="..\\Src\\ipc.cpp"/></Files></VisualStudioProject>')
V.write_bytes(os.path.join(cpkg, "Proj", "P.vcproj"), VCP.encode("cp949"))


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 본문의 undefined_v 에 C2065 하나"""
    diags = []
    for no, line in enumerate(open(src_abs, encoding="cp949").read().split("\n"), 1):
        if "undefined_v" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'undefined_v': 선언되지 않은 식별자입니다."})
    return True, diags, ""


ANSWER = {"text": ""}


class AnsLLM(BaseHTTPRequestHandler):
    """ANSWER 의 글로 답하는 모의 sLLM(연결 확인 채팅에는 OK)"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        out = "OK" if user == getattr(V, "LLM_PING_USER", None) else ANSWER["text"]
        if out != "OK":
            prompts.append(user)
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


asrv = ThreadingHTTPServer(("127.0.0.1", 0), AnsLLM)
threading.Thread(target=asrv.serve_forever, daemon=True).start()
aurl = "http://127.0.0.1:%d/v1" % asrv.server_address[1]
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"
sp = os.path.join(work, "c_server.json")
with open(sp, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": False}}, fh)


def run_c(tag, answer):
    """흉내 낸 Windows 에서 끝까지 돌리고 빌드 오류 이슈와 작업 메모"""
    ANSWER["text"] = answer
    del prompts[:]
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), cpkg, aurl, scope="all", to_cpp="c++17", server_config=sp))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        row = [dict(r) for r in ctx.store.q("SELECT line, status, note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")]
        tnotes = [str(r["note"] or "") for r in ctx.store.q("SELECT note FROM tasks")]
    finally:
        ctx.store.close()
        V._SINK.close()
    return (row[0] if row else {}), tnotes, list(prompts)




try:
    rs = {k: run_c(k, "NO_CHANGE: " + a)[0] for k, a in (("p1", P1), ("p2", P2))}
    rm = run_c("pm", "NO_CHANGE: 헤더 선언을 수정해야 한다")[0]
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    asrv.shutdown()
check("A3. 그 두 NO_CHANGE 는 응답 처리를 거쳐도 보류가 아니라 'sLLM 이 고치지 않음(NO_CHANGE)'",
      all((v.get("note") or "").startswith("sLLM 이 고치지 않음(NO_CHANGE)") for v in rs.values()))
check("A4. 'NO_CHANGE: 헤더 선언을 수정해야 한다' 는 지금처럼 범위 밖 보류", (rm.get("note") or "").startswith("보류(작업 범위 밖 수정 필요, 모델 판단)"))

# ---------------------------------------------------------------- B. 한 줄의 같은 이름 정의
bpkg = os.path.join(work, "pkg_b")
put(bpkg, "Src/one.cpp", "int f(int a) { return a; } int f(int a, int b) { return a + b; }\nint g()\n{\n    return f(1) + f(1, 2);\n}\n")
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "b"), bpkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    d = V.get_doc(ctx, "Src/one.cpp")
    fs = sorted([dict(r) for r in ctx.store.q("SELECT name, path, sig_start, body_start, end FROM functions WHERE name='f'")], key=lambda r: r["sig_start"])
    s1 = [d.text[x[5]:x[5] + 8] for x in V._caller_sites(ctx, "f", limit=10, target=fs[0])] if len(fs) == 2 else None
    s2 = [d.text[x[5]:x[5] + 8] for x in V._caller_sites(ctx, "f", limit=10, target=fs[1])] if len(fs) == 2 else None
finally:
    ctx.store.close()
    V._SINK.close()
check("B1. 함수 표에 같은 줄의 두 정의가 서로 다른 위치로 있음", len(fs) == 2 and d.line_of(fs[0]["sig_start"]) == d.line_of(fs[1]["sig_start"]) == 1)
check("B2. 첫 정의 f(int) 의 부르는 곳은 f(1) 만", s1 == ["f(1) + f"])
check("B3. 둘째 정의 f(int, int) 의 부르는 곳은 f(1, 2) 만", s2 == ["f(1, 2);"])

# ---------------------------------------------------------------- C. 누락 알림의 자리와 기록 일치
dpkg = os.path.join(work, "pkg_d")
fdefs, calls = [], []
for k in range(5):
    fdefs.append("int F%d(char* p%d, int n)\n{\n    return p%d[n];\n}" % (k, k, k))
    calls.append("    char sz%d[%d];\n    r += F%d(sz%d, %d);" % (k, 10 + k, k, k, k))
put(dpkg, "Src/f.cpp", "\n".join(fdefs) + "\n")
put(dpkg, "Src/use.cpp", "int F0(char*, int); int F1(char*, int); int F2(char*, int); int F3(char*, int); int F4(char*, int);\nint Run()\n{\n    int r = 0;\n%s\n    return r;\n}\n" % "\n".join(calls))
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "d"), dpkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    d = V.get_doc(ctx, "Src/f.cpp")
    fr = {r["name"]: dict(r) for r in ctx.store.q("SELECT * FROM functions WHERE path='Src/f.cpp'")}
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]
    members = [(3 + 4 * k, 0) for k in range(5)]

    def mk():
        """다섯 함수의 본문 줄을 대상으로 한 작업"""
        return {"id": 1, "path": "Src/f.cpp", "view": "", "refs_text": "", "extra": "", "prompt": "", "text1": d.text, "ls1": ls1,
                "plan": {"members": list(members), "fn": [fr["F0"]], "d": d}, "attempts": 1, "feedback": ""}
    keep_max = V._EV_TEXT_MAX
    V._EV_TEXT_MAX = 1100
    t2 = mk()
    txt2, found2, brief2 = V._hold_evidence(ctx, t2, ["버퍼 크기를 알 수 없다"])
    V._EV_TEXT_MAX = keep_max
finally:
    ctx.store.close()
    V._SINK.close()
lines2 = txt2.split("\n")
over2 = t2.get("ev_caller_over") or []
given = [k for k in range(5) if "char sz%d[%d]" % (k, 10 + k) in txt2]
check("C1. 누락 알림은 머리 바로 아래(둘째 줄)의 [누락] 줄", len(lines2) > 1 and lines2[1].startswith("// [누락] 호출자 근거 컨텍스트 초과"))
check("C2. 근거 글 전체가 상한 안이고 [누락] 줄은 잘리지 않음", len(txt2) <= 1100 and all(n in lines2[1] for n in over2))
check("C3. 기록(ev_caller_over)과 모델에게 준 글이 일치: 넣은 함수와 빠졌다고 적은 함수가 겹치지 않고 다섯을 모두 덮음",
      bool(over2) and set(over2).isdisjoint({"F%d" % k for k in given}) and set(over2) | {"F%d" % k for k in given} == {"F%d" % k for k in range(5)})
check("C4. 찾은 근거·사람용 요약도 실제로 넣은 것만(빠진 함수의 부르는 곳은 없음) + 요약 첫 줄에 누락",
      len([f for f in found2 if f.startswith("Src/use.cpp:")]) == len(given) and brief2 and "호출자 근거 컨텍스트 초과" in brief2[0])
srv.shutdown()

check("판 0.19.9 이상", NEW)

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
