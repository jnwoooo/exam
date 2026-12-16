"""0.19.6: 잔여 개선(2026-12-15 요청, 문서 124).
사용: python test_v196.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 처음 물음의 [참고: 선언]: 함수 호출의 참고를 이름만으로 고르지 않고 소속(한정자·객체 선언 타입·감싼 메서드)·파일 가시성·인자 수로 하나를 정한다.
     모호하면 붙이지 않는다. 대상 함수별 선언·구현 대조를 처음 물음에도 넣고, 근거 보강 때 틀린 참고는 빼고 무효라고 적는다
  B. 보류 분류: 모델이 붙인 갈래([근거부족]·[범위밖])를 먼저 쓰고, '수정할 수 없어 해결이 불가능하다' 같은 실제 문구도 범위 밖으로 읽는다.
     범위 밖 보류는 메모 머리를 '작업 범위 밖 수정 필요' 로 적는다
sLLM·cl 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계 일부만 돌린 뒤에도 스냅샷을 읽는다
import json, os, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW205 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 5)   # (0.20.5) 범위 밖 보류는 대상별로 '현재 파일에서 고칠 길이 없음' 일 때만 멈춘다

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



# ---------------------------------------------------------------- A. 함수 호출 참고의 선택
apkg = os.path.join(work, "pkg_a")
put(apkg, "Inc/dao.h", """#ifndef DAO_H
#define DAO_H
struct DTO { int nAge; };
class DAO
{
public:
    int get(DTO* p);
    int put(int a);
    int put(int a, int b);
    int load();
};
class Cache
{
public:
    int get(int a, int b);
};
#endif
""")
put(apkg, "Src/a_cache.cpp", '#include "../Inc/dao.h"\nint Cache::get(int a, int b)\n{\n    return a + b;\n}\n')
put(apkg, "Src/dao.cpp", """#include "../Inc/dao.h"
int DAO::get(DTO* p)
{
    return p->nAge;
}
int DAO::put(int a)
{
    return a;
}
int DAO::put(int a, int b)
{
    return a + b;
}
int DAO::load()
{
    DTO dto;
    return get(&dto);
}
int Use(DAO* pDao, Cache& c, void* pv)
{
    DTO s;
    int r = pDao->get(&s);
    r += c.get(1, 2);
    r += pDao->put(1);
    r += UNKNOWN_OBJ->get(3);
    return r;
}
""")
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "a"), apkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    d = V.get_doc(ctx, "Src/dao.cpp")
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]
    pos_of = lambda line, pat: ls1[line - 1] + d.text[ls1[line - 1]:].index(pat)
    has = hasattr(V, "_call_ref")
    cr1 = V._call_ref(ctx, "Src/dao.cpp", d.struct, pos_of(22, "get("), "get") if has else {}
    cr2 = V._call_ref(ctx, "Src/dao.cpp", d.struct, pos_of(23, "get("), "get") if has else {}
    cr3 = V._call_ref(ctx, "Src/dao.cpp", d.struct, pos_of(24, "put("), "put") if has else {}
    cr4 = V._call_ref(ctx, "Src/dao.cpp", d.struct, pos_of(25, "get("), "get") if has else {}
    cr5 = V._call_ref(ctx, "Src/dao.cpp", d.struct, pos_of(17, "get("), "get") if has else {}
    refs22 = V._decl_refs(ctx, "Src/dao.cpp", d.struct, d.text, ls1, (), [(22, {})], 0, 0, 3000)
    refs17 = V._decl_refs(ctx, "Src/dao.cpp", d.struct, d.text, ls1, (), [(17, {})], 0, 0, 3000)
    refs25 = V._decl_refs(ctx, "Src/dao.cpp", d.struct, d.text, ls1, (), [(25, {})], 0, 0, 3000)
    fr = {r["name"]: dict(r) for r in ctx.store.q("SELECT * FROM functions WHERE path='Src/dao.cpp'")}
    wrong = "- get (함수): int Cache::get(int a, int b)"
    tt = {"id": 1, "path": "Src/dao.cpp", "view": "", "refs_text": "\n[참고: 선언] ...\n%s\n" % wrong, "extra": "", "prompt": "", "text1": d.text, "ls1": ls1,
          "plan": {"members": [(22, 0)], "fn": [fr["Use"]], "d": d}, "attempts": 1, "feedback": "",
          "fmt": {"context": "앞 문맥\n%s\n" % wrong}}
    txt, found, brief = V._hold_evidence(ctx, tt, ["pDao->get 의 정의가 필요하다"])
finally:
    ctx.store.close()
    V._SINK.close()
check("A1. pDao->get(&s): 객체 선언 타입(DAO*)으로 DAO::get 을 고름(먼저 나오는 Cache::get 이 아님)", cr1.get("kind") == "ok" and cr1.get("name") == "DAO::get")
check("A2. c.get(1, 2): Cache& 이므로 Cache::get", cr2.get("kind") == "ok" and cr2.get("name") == "Cache::get")
check("A3. pDao->put(1): 오버로드 둘 가운데 인자 수 1 인 것", cr3.get("kind") == "ok" and cr3.get("sig") == "int DAO::put(int a)")
check("A4. 선언을 찾지 못한 객체(UNKNOWN_OBJ->get(3))는 첫 후보를 붙이지 않음(모호)", cr4.get("kind") == "amb" and "붙이지 않는다" in cr4.get("why", ""))
check("A5. 한정 없는 get(&dto) 은 감싼 메서드(DAO::load)의 클래스로 DAO::get", cr5.get("kind") == "ok" and cr5.get("name") == "DAO::get")
check("A6. 처음 물음의 [참고: 선언]에 DAO::get 만 들어가고 Cache::get 은 들어가지 않음",
      any("(함수 DAO::get" in x for x in refs22) and not any("Cache::get(int a, int b)" in x for x in refs22))
check("A7. 모호한 호출은 참고에 후보를 붙이지 않고 그렇다고만 적음", any("붙이지 않는다" in x for x in refs25) and not any("Cache::get(int a, int b)" in x for x in refs25))
check("A8. 대상 줄이 속한 함수의 선언·구현 대조를 처음 물음의 참고에도 넣음", any("선언·구현 대조(DAO::load)" in x and "인자 형식 같음" in x for x in refs17))
check("A9. 근거 보강 때 처음 준 틀린 참고(Cache::get)를 빼고 무효라고 적음",
      "참고 정정" in txt and "DAO::get" in txt and wrong not in tt["refs_text"] and wrong not in tt["fmt"]["context"])

# ---------------------------------------------------------------- B. 보류 분류와 메모 머리
samples = [("헤더의 타입 정의가 더 필요하다", "need"), ("헤더 선언을 수정해야한다", "modify"),
           ("handler 의 선언(헤더 ipc.h)은 인자가 3개인데 구현은 2개다. 이 조각에서는 헤더를 수정할 수 없어 해결이 불가능하다", "modify"),
           ("선언과 구현의 시그니처가 맞지 않아 헤더 쪽 변경 없이는 고칠 수 없다", "modify"),
           ("선언부를 수정할 수 없으므로 해결이 불가능합니다", "modify"),
           ("MSG_T 의 정의가 제공되지 않아 pMsg->nType 의 크기를 확인할 수 없다", "need"),
           ("CIpc 클래스 선언이 일부만 보여 m_nState 의 형식을 알 수 없으므로 판단 불가", "need"),
           ("[범위밖] Inc/ipc.h 의 handler 선언", "modify"), ("[근거부족] OTHER_T", "need"), ("헤더를 보았다", "")]
got = [(V._ev_hold_kind([x]), want) for x, want in samples]
check("B1. 실제 응답 꼴의 문구(수정할 수 없어 해결이 불가능 등)와 갈래 표시를 바르게 나눔", all(g == w for g, w in got))
norm = V._hold_norm("HOLD[범위밖]: a\nHOLD (근거부족): b") if hasattr(V, "_hold_norm") else ""
check("B2. HOLD[범위밖]: · HOLD(근거부족): 꼴도 보류로 읽음", V._HOLD_RE.findall(norm) == ["[범위밖] a", "[근거부족] b"])
check("B3. 시스템 지시문이 보류 사유 앞에 갈래([근거부족]·[범위밖])를 붙이게 함", "HOLD: [근거부족]" in V.SYSTEM_PROMPT and "HOLD: [범위밖]" in V.SYSTEM_PROMPT)

cpkg = os.path.join(work, "pkg_c")
put(cpkg, "Inc/ipc.h", "#ifndef IPC_H\n#define IPC_H\nstruct MSG_T { int nType; };\nclass CIpc\n{\npublic:\n    int handler(MSG_T* pMsg, int nLen, int nFlag);\n};\n#endif\n")
put(cpkg, "Src/ipc.cpp", '#include "../Inc/ipc.h"\nint CIpc::handler(MSG_T* pMsg, int nLen)\n{\n    return pMsg->nType + nLen + undefined_v;\n}\n')
VCP = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
       '<Configuration Name="Release|Win32" CharacterSet="1"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
       '<Files><File RelativePath="..\\Src\\ipc.cpp"/></Files></VisualStudioProject>')
V.write_bytes(os.path.join(cpkg, "Proj", "P.vcproj"), VCP.encode("cp949"))
REAL = "handler 의 선언(헤더 ipc.h)은 인자가 3개인데 구현은 2개다. 이 조각에서는 헤더를 수정할 수 없어 해결이 불가능하다"


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 본문의 undefined_v 에 C2065 하나"""
    diags = []
    for no, line in enumerate(open(src_abs, encoding="cp949").read().split("\n"), 1):
        if "undefined_v" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'undefined_v': 선언되지 않은 식별자입니다."})
    return True, diags, ""


class HoldLLM(BaseHTTPRequestHandler):
    """늘 실제 응답 꼴의 보류(태그 없음)로 답하는 모의 sLLM"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        out = "OK" if user == getattr(V, "LLM_PING_USER", None) else "HOLD: " + REAL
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


hsrv = ThreadingHTTPServer(("127.0.0.1", 0), HoldLLM)
threading.Thread(target=hsrv.serve_forever, daemon=True).start()
hurl = "http://127.0.0.1:%d/v1" % hsrv.server_address[1]
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"
try:
    sp = os.path.join(work, "c_server.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump({"limits": {"llm_gate": False}}, fh)
    del prompts[:]
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "c"), cpkg, hurl, scope="all", to_cpp="c++17", server_config=sp))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        row = [dict(r) for r in ctx.store.q("SELECT line, status, note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")]
    finally:
        ctx.store.close()
        V._SINK.close()
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    hsrv.shutdown()
note = (row[0]["note"] if row else "") or ""
check("B4. 실제 꼴의 '수정할 수 없어 해결 불가' 보류는 근거 부족이 아니라 '작업 범위 밖 수정 필요' 로 기록",
      bool(row) and row[0]["status"] == "manual" and note.startswith("보류(작업 범위 밖 수정 필요, 모델 판단)"))
check("B5. 처음 물음에 헤더의 선언(선언·구현 대조)을 이미 줬고 범위 밖이면 다시 묻지 않고 그 사유를 적음(호출 1회)",
      ("헤더를 고칠 수 없어 보류" in note and len(prompts) == 1) if not NEW205 else
      ("인자 형식이 다름" in note and "도구 확인" in note and "헤더를 고칠 수 없어" not in note and len(prompts) == 2))   # (0.20.5) 구현을 선언에 맞출 길이 있어 대상별 확인 사실로 한 번 더 묻는다
check("B6. 처음 물음에 handler 의 선언·구현 대조(인자 형식 다름)가 들어감",
      bool(prompts) and "선언·구현 대조(CIpc::handler)" in prompts[0] and "인자 형식 다름" in prompts[0])
srv.shutdown()

check("판 0.19.6 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 6))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
