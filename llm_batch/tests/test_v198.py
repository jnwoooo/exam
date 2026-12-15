"""0.19.8: 개선점 재확인(2026-12-15 요청, 문서 126).
사용: python test_v198.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 고칠 필요가 없다는 정상 사유의 NO_CHANGE 는 보류로 읽지 않는다(범위 밖·근거 부족 까닭만 보류)
  B. 전역 한정 호출 ::ping(1) 은 전역 ping(감싼 이름공간의 A::ping 이 아님)
  C. 호출자 검색(_caller_sites)이 처음 참고 선택(_call_ref)과 같은 판별을 쓴다(B::C::ping 을 찾을 때 A::C::ping(1) 은 아님)
  D. 함수별 호출자 근거를 4개로 자르지 않고, 근거 글 상한을 넘으면 '호출자 근거 컨텍스트 초과' 로 밝힌다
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





NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 8)

# ---------------------------------------------------------------- A. 정상 사유의 NO_CHANGE
oks = ["이미 int 형이라 수정할 필요가 없다", "선언과 구현이 이미 같아 변경 필요 없음", "문제가 보이지 않음", "헤더 선언은 이미 올바르므로 수정 불필요", "선언 형식이 이미 맞아 수정 필요 없음"]
check("A1. 정상 사유('수정할 필요 없음', '문제가 보이지 않음', '수정 불필요')는 범위 밖·근거 부족 어느 쪽으로도 나누지 않음",
      all(V._ev_hold_kind([x]) == "" for x in oks))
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
    rs = {}
    for k, ans in (("ok1", "NO_CHANGE: 이미 int 형이라 수정할 필요가 없다"), ("ok2", "NO_CHANGE: 문제가 보이지 않음"),
                   ("ok3", "NO_CHANGE: 헤더 선언은 이미 올바르므로 수정 불필요"), ("mod", "NO_CHANGE: 헤더 선언을 수정해야 한다"),
                   ("need", "NO_CHANGE: MSG_T 의 정의가 제공되지 않아 크기를 알 수 없다")):
        rs[k] = run_c(k, ans)[0]
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    asrv.shutdown()
nt = {k: (v.get("note") or "") for k, v in rs.items()}
check("A2. 정상 사유의 NO_CHANGE 3가지는 보류가 아니라 지금처럼 'sLLM 이 고치지 않음(NO_CHANGE)'",
      all(nt[k].startswith("sLLM 이 고치지 않음(NO_CHANGE)") and "보류(" not in nt[k] for k in ("ok1", "ok2", "ok3")))
check("A3. 범위 밖·근거 부족 까닭의 NO_CHANGE 는 지금처럼 보류(갈래대로)",
      nt["mod"].startswith("보류(작업 범위 밖 수정 필요, 모델 판단)") and nt["need"].startswith("보류(근거 부족, 모델 판단)"))

# ---------------------------------------------------------------- B·C. 전역 한정, 호출자 검색의 판별
bpkg = os.path.join(work, "pkg_b")
put(bpkg, "Src/ns.cpp", """int ping(int x)
{
    return x;
}
namespace A {
int ping(int x)
{
    return x + 10;
}
int UseA()
{
    return ::ping(1) + ping(2);
}
class C
{
public:
    static int ping(int x);
};
int C::ping(int x)
{
    return x;
}
}
namespace B {
class C
{
public:
    static int ping(int x);
};
int C::ping(int x)
{
    return x + 1;
}
}
int Use()
{
    return A::C::ping(1) + B::C::ping(2);
}
""")
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "b"), bpkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    d = V.get_doc(ctx, "Src/ns.cpp")
    ln_of = lambda txt: next(i for i, x in enumerate(d.text.split("\n"), 1) if x.strip() == txt)
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]
    p_use = ls1[ln_of("return ::ping(1) + ping(2);") - 1]
    g1 = V._call_ref(ctx, "Src/ns.cpp", d.struct, d.text.index("ping(1)", p_use), "ping")
    g2 = V._call_ref(ctx, "Src/ns.cpp", d.struct, d.text.index("ping(2)", p_use), "ping")
    rows = [dict(r) for r in ctx.store.q("SELECT name, path, sig_start, body_start, end FROM functions WHERE name='C::ping'")]
    rB = next(r for r in rows if d.line_of(r["sig_start"]) == ln_of("int C::ping(int x)") or True) if False else None
    cl_lines = [i for i, x in enumerate(d.text.split("\n"), 1) if x.strip() == "int C::ping(int x)"]
    rB = next(r for r in rows if d.line_of(r["sig_start"]) == cl_lines[1])
    rA = next(r for r in rows if d.line_of(r["sig_start"]) == cl_lines[0])
    try:
        sB = [d.text[x[5] - 6:x[5] + 7] for x in V._caller_sites(ctx, "C::ping", limit=10, target=rB)]   # 호출 위치 앞뒤 글(한정자 포함)
        sA = [d.text[x[5] - 6:x[5] + 7] for x in V._caller_sites(ctx, "C::ping", limit=10, target=rA)]
    except TypeError:                                          # 옛 판에는 target 이 없다
        sB = sA = [d.text[x[5] - 6:x[5] + 7] for x in V._caller_sites(ctx, "C::ping", limit=10)]
    s_amb = V._caller_sites(ctx, "C::ping", limit=10)
finally:
    ctx.store.close()
    V._SINK.close()
check("B1. ::ping(1) 은 전역 ping(1줄), 감싼 이름공간의 A::ping 이 아님", g1.get("kind") == "ok" and g1.get("name") == "ping" and g1.get("line") == 1)
check("B2. 한정 없는 ping(2) 는 감싼 이름공간의 A::ping", g2.get("kind") == "ok" and g2.get("name") == "A::ping")
check("C1. B::C::ping 의 부르는 곳은 B::C::ping(2) 만(같은 줄의 A::C::ping(1) 은 아님)", sB == ["B::C::ping(2)"])
check("C2. A::C::ping 의 부르는 곳은 A::C::ping(1) 만", sA == ["A::C::ping(1)"])
check("C3. 대상 정의를 주지 않았고 같은 이름(C::ping)이 둘이면 부르는 곳을 섞어 주지 않음(빈 목록)", s_amb == [])

# ---------------------------------------------------------------- D. 함수별 호출자 근거의 수와 초과 표시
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
    t1 = mk()
    txt1, found1, brief1 = V._hold_evidence(ctx, t1, ["버퍼 크기를 알 수 없다"])
    keep_max = getattr(V, "_EV_TEXT_MAX", None)
    if keep_max:
        V._EV_TEXT_MAX = 700
    t2 = mk()
    txt2, found2, brief2 = V._hold_evidence(ctx, t2, ["버퍼 크기를 알 수 없다"])
    if keep_max:
        V._EV_TEXT_MAX = keep_max
finally:
    ctx.store.close()
    V._SINK.close()
check("D1. 다섯 함수(4개 넘음) 모두의 부르는 곳 근거를 모음(sz4 까지)", all("char sz%d[%d]" % (k, 10 + k) in txt1 for k in range(5)))
check("D2. 근거 글 상한을 넘으면 넣지 못한 함수를 '호출자 근거 컨텍스트 초과' 로 밝힘",
      "호출자 근거 컨텍스트 초과" in txt2 and bool(t2.get("ev_caller_over")) and any("호출자 근거 컨텍스트 초과" in b for b in brief2))
srv.shutdown()

check("판 0.19.8 이상", NEW)

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
