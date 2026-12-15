"""0.19.7: 추가 개선(2026-12-15 요청, 문서 125).
사용: python test_v197.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 보류 갈래: 응답 처리기가 덧붙이는 설명 없이 원래 사유로 나누고 갈래를 따로 둔다. 범위 밖 까닭의 NO_CHANGE 도 범위 밖 보류로.
     규칙 지침·오류별 안내·반환 설명·메모가 같은 구분(HOLD: [범위밖])을 쓴다
  B. 참고 선택: 전체 한정명(A::C::ping)과 객체 사슬(root.node.hit)의 형식을 끝까지 확인한 때만 고른다
  C. 접속 점검: 빈 채팅 응답은 '생성 가능' 이 아니라 '빈 응답·생성 미확인'
  D. 근거 찾기: 여러 함수를 담은 작업에서 함수마다 부르는 곳의 인자 근거를 모은다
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




REAL = "handler 의 선언(헤더 ipc.h)은 인자가 3개인데 구현은 2개다. 이 조각에서는 헤더를 수정할 수 없어 해결이 불가능하다"
NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 7)

# ---------------------------------------------------------------- A. 보류 갈래(원래 사유로, 따로 보관)
check("A1. 도구가 붙인 'NO_CHANGE 로 답했으나 까닭이 근거 부족:' 을 빼고 원래 사유로 나눔(범위 밖)",
      V._ev_hold_kind(["NO_CHANGE 로 답했으나 까닭이 근거 부족: " + REAL]) == "modify")
g = V._BUILD_LLM_ERR
check("A2. 오류별 안내(C3861·C2039·C2440·C2664·C2511)와 빌드 오류 규칙 지침이 범위 밖을 NO_CHANGE 가 아니라 HOLD: [범위밖] 으로 지시",
      all("HOLD: [범위밖]" in g[c] and "NO_CHANGE" not in g[c] for c in ("C3861", "C2039", "C2440", "C2664", "C2511"))
      and "HOLD: [범위밖]" in next(r for r in V.RULES if r["id"] == "R-T3-BUILD-ERR")["guidance"])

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
    r1, tn1, p1 = run_c("c1", "NO_CHANGE: " + REAL)
    r2, tn2, p2 = run_c("c2", "NO_CHANGE: 헤더 선언을 수정해야 한다")
    r3, tn3, p3 = run_c("c3", "HOLD: " + REAL)
    r4, tn4, p4 = run_c("c4", "NO_CHANGE: MSG_T 의 정의가 제공되지 않아 크기를 알 수 없다")
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    asrv.shutdown()
n1, n2, n3, n4 = ((x.get("note") or "") for x in (r1, r2, r3, r4))
check("A3. 실제 꼴의 범위 밖 까닭을 NO_CHANGE 로 답하면: 응답 처리기를 거쳐도 '작업 범위 밖 수정 필요' 로 기록(근거 부족 아님)",
      r1.get("status") == "manual" and n1.startswith("보류(작업 범위 밖 수정 필요, 모델 판단): NO_CHANGE 로 답했으나 까닭이 작업 범위 밖 수정 필요: handler"))
check("A4. '근거 부족' 낱말 없이 'NO_CHANGE: 헤더 선언을 수정해야 한다' 도 변경없음이 아니라 범위 밖 보류",
      r2.get("status") == "manual" and n2.startswith("보류(작업 범위 밖 수정 필요, 모델 판단)") and "고치지 않음(NO_CHANGE)" not in n2)
check("A5. HOLD 로 답한 범위 밖도 같은 머리, 작업의 반환 설명도 '근거 부족으로 보류함' 이 아님",
      n3.startswith("보류(작업 범위 밖 수정 필요, 모델 판단)") and any("모델이 보류함(작업 범위 밖 수정 필요)" in x for x in tn3)
      and not any("근거 부족으로 보류함" in x for x in tn3 + tn1))
check("A6. 근거 부족 까닭의 NO_CHANGE 는 지금처럼 근거 부족 보류", n4.startswith("보류(근거 부족, 모델 판단): NO_CHANGE 로 답했으나 까닭이 근거 부족"))

# ---------------------------------------------------------------- B. 전체 한정명과 객체 사슬
bpkg = os.path.join(work, "pkg_b")
put(bpkg, "Src/ns.cpp", """namespace A {
class C
{
public:
    static int ping(int x);
};
int C::ping(int x)
{
    return x;
}
int InA()
{
    return C::ping(3);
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
class Right
{
public:
    int hit(int x);
};
class Wrong
{
public:
    int hit(int x);
};
struct Holder
{
    Right node;
    Right arr[2];
};
int Right::hit(int x)
{
    return x;
}
int Wrong::hit(int x)
{
    return -x;
}
Holder* GetRoot();
int Use()
{
    Holder root;
    Wrong node;
    int r = A::C::ping(1) + B::C::ping(2);
    r += root.node.hit(1);
    r += node.hit(2);
    r += GetRoot()->node.hit(3);
    r += root.arr[0].hit(4);
    return r;
}
""")
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "b"), bpkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    d = V.get_doc(ctx, "Src/ns.cpp")
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]
    L = {ln: i for i, ln in enumerate(d.text.split("\n"), 1)}

    def at(line_txt, pat, nth=0):
        """그 줄에서 pat 의 nth 번째 위치"""
        ln = next(i for i, x in enumerate(d.text.split("\n"), 1) if x.strip() == line_txt)
        start, idx = ls1[ln - 1], -1
        for _k in range(nth + 1):
            idx = d.text.index(pat, start)
            start = idx + 1
        return idx
    cr = lambda line_txt, pat, nm, nth=0: V._call_ref(ctx, "Src/ns.cpp", d.struct, at(line_txt, pat, nth), nm)
    b1 = cr("int r = A::C::ping(1) + B::C::ping(2);", "ping(", "ping", 0)
    b2 = cr("int r = A::C::ping(1) + B::C::ping(2);", "ping(", "ping", 1)
    b3 = cr("return C::ping(3);", "ping(", "ping")
    b4 = cr("r += root.node.hit(1);", "hit(", "hit")
    b5 = cr("r += node.hit(2);", "hit(", "hit")
    b6 = cr("r += GetRoot()->node.hit(3);", "hit(", "hit")
    b7 = cr("r += root.arr[0].hit(4);", "hit(", "hit")
finally:
    ctx.store.close()
    V._SINK.close()
sig = lambda c: (c.get("kind"), c.get("name"), c.get("line"))
check("B1. A::C::ping(1) 은 전체 한정명으로 A::C::ping(다른 이름공간의 B::C::ping 이 아님)", b1.get("kind") == "ok" and b1.get("name") == "A::C::ping" and b1.get("line") == 7)
check("B2. B::C::ping(2) 은 B::C::ping", b2.get("kind") == "ok" and b2.get("name") == "B::C::ping" and b2.get("line") == 22)
check("B3. 이름공간 A 안의 C::ping(3) 은 안쪽 이름공간부터 찾아 A::C::ping", b3.get("kind") == "ok" and b3.get("name") == "A::C::ping")
check("B4. root.node.hit(1) 은 멤버 root.node 의 형식(Right)으로 Right::hit(같은 이름의 지역 변수 node 의 Wrong::hit 이 아님)",
      b4.get("kind") == "ok" and b4.get("name") == "Right::hit")
check("B5. 지역 변수 node.hit(2) 는 Wrong::hit", b5.get("kind") == "ok" and b5.get("name") == "Wrong::hit")
check("B6. 형식을 끝까지 확인할 수 없는 복합 식(GetRoot()->node.hit, root.arr[0].hit)은 후보를 붙이지 않음",
      b6.get("kind") == "amb" and b7.get("kind") == "amb" and "붙이지 않는다" in b6.get("why", "") + b7.get("why", ""))

# ---------------------------------------------------------------- C. 빈 채팅 응답
class Empty(BaseHTTPRequestHandler):
    """목록 정상, 채팅은 HTTP 200 이지만 글이 비었다(finish 는 MODE)"""
    MODE = "stop"

    def do_GET(self):
        data = json.dumps({"data": [{"id": "gemma4-31b"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        prompts.append("ping")
        data = json.dumps({"choices": [{"message": {"content": "<think>...</think>" if Empty.MODE == "length" else ""}, "finish_reason": Empty.MODE}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


esrv = ThreadingHTTPServer(("127.0.0.1", 0), Empty)
threading.Thread(target=esrv.serve_forever, daemon=True).start()
ecfg = dict(V.DEFAULT_SERVER["llm"], endpoint="http://127.0.0.1:%d/v1" % esrv.server_address[1], model="gemma4-31b", timeout_sec=10, retries=0)
e1 = V.llm_connect_state(ecfg)
del prompts[:]
Empty.MODE = "length"
e2 = V.llm_connect_state(ecfg)
n_len = len(prompts)
esrv.shutdown()
check("C1. 빈 채팅 응답은 '생성 가능' 이 아니라 '빈 응답·생성 미확인'(실패)", e1.get("ok") is False and e1.get("state") == "빈 응답·생성 미확인" and "빈 응답" in e1.get("gen", ""))
check("C2. 출력 상한(length)에서 추론 블록만 나와 비면 64토큰으로 한 번 더 보고, 그래도 비면 생성 미확인", e2.get("ok") is False and n_len == 2 and "추론 블록만" in e2.get("gen", ""))
check("C3. 글이 있는 응답은 생성 가능(출력 글자 수를 적음)",
      V.llm_connect_state(dict(V.DEFAULT_SERVER["llm"], endpoint=url, model="gemma4-31b", timeout_sec=10)).get("state") == "생성 가능")

# ---------------------------------------------------------------- D. 함수마다 부르는 곳 근거
dpkg = os.path.join(work, "pkg_d")
put(dpkg, "Inc/ipc.h", "#ifndef IPC_H\n#define IPC_H\nclass CIpc\n{\npublic:\n    int receive(char* pBuf, int n);\n    int handler(char* pMsg, int nLen);\n};\n#endif\n")
put(dpkg, "Src/ipc.cpp", """#include "../Inc/ipc.h"
int CIpc::receive(char* pBuf, int n)
{
    return pBuf[0] + n;
}
int CIpc::handler(char* pMsg, int nLen)
{
    return pMsg[nLen - 1];
}
""")
put(dpkg, "Src/use.cpp", """#include "../Inc/ipc.h"
int Run(CIpc* p)
{
    char szBuf[32];
    char szMsg[64];
    return p->receive(szBuf, 32) + p->handler(szMsg, 64);
}
""")
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "d"), dpkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    d = V.get_doc(ctx, "Src/ipc.cpp")
    fr = {r["name"]: dict(r) for r in ctx.store.q("SELECT * FROM functions WHERE path='Src/ipc.cpp'")}
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]
    td = {"id": 1, "path": "Src/ipc.cpp", "view": "", "refs_text": "", "extra": "", "prompt": "", "text1": d.text, "ls1": ls1,
          "plan": {"members": [(4, 0), (8, 0)], "fn": [fr["CIpc::receive"]], "d": d}, "attempts": 1, "feedback": ""}
    txt, found, brief = V._hold_evidence(ctx, td, ["버퍼 크기를 알 수 없다"])
finally:
    ctx.store.close()
    V._SINK.close()
check("D1. 첫 함수(receive)의 부르는 곳 근거(szBuf 의 선언)", "이 함수(CIpc::receive)를 부르는 곳" in txt and "char szBuf[32]" in txt)
check("D2. 두 번째 함수(handler)의 부르는 곳 근거(szMsg 의 선언)도 모음", "이 함수(CIpc::handler)를 부르는 곳" in txt and "char szMsg[64]" in txt)
srv.shutdown()

check("판 0.19.7 이상", NEW)

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
