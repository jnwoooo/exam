"""0.20.5: 근거 부족·범위 밖 보류의 대상별 판정과 C2084 같은 함수 중복 정의(문서 133).
사용: python test_v205.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A 블록과 HOLD 가 함께 온 답: 받은 블록은 두고 고치지 않은 대상만 근거를 붙여 이어서 묻는다(앞 답에서 받은 줄은 다시 못 바꿈)
  B 범위 밖 보류는 대상별로: 대상 줄 -> 함수 -> 선언 파일·줄 -> 물음에 들어갔는가, 현재 파일에서 고칠 길이가 없을 때만 멈춤.
    '헤더를 고쳐야 한다' 고 단정하지 않고 도구가 확인한 사실만 메모에. 선언·구현 대조는 대상별 정보로
  C C2084: 헤더 인라인 정의와 .cpp 정의가 같은 함수로 확인되면 근거를 붙여 수동 검토(자동으로 고치지 않음)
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
checks = []                                                     # (이름, 통과)
NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 5)
NEW206 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 6)   # (0.20.6) 조기 보류는 시그니처 컴파일 오류 대상에만


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


def vcp(*srcs):
    """소스 목록을 싣는 .vcproj 글"""
    return ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
            '<Configuration Name="Release|Win32" CharacterSet="2"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
            '<Files>%s</Files></VisualStudioProject>' % "".join('<File RelativePath="..\\%s"/>' % x.replace("/", "\\") for x in srcs))


STATE = {"answer": None, "seen": []}                            # 물음 글 -> 답을 정하는 함수, 받은 물음


class Srv(BaseHTTPRequestHandler):
    """모의 sLLM: STATE['answer'](물음 글) 의 답"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        else:
            STATE["seen"].append(user)
            out = STATE["answer"](user) if STATE["answer"] else "NO_CHANGE"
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
sp = os.path.join(work, "server.json")
with open(sp, "w", encoding="utf-8") as fh:
    # (0.21.2) 이 시험은 '같은 함수임을 확인'하는 일을 본다. 본문이 같은 중복 정의를 지우는 정책은 꺼 둔다(지우는 일은 test_v212 가 본다.
    # 이 시험의 모의 cl 은 줄 번호가 고정이라 정의를 지운 뒤의 결과본에 맞지 않는다)
    json.dump({"limits": dict({"llm_gate": False}, **({"dup_inline_def": "manual"} if tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 21, 2) else {}))}, fh)


def run(tag, pkg, upto=None, **kw):
    """upto 단계까지(없으면 끝까지) 돌린 문맥(부르는 쪽이 닫는다)"""
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, to_cpp="c++17", server_config=sp, **kw))
    V.run_pipeline(ctx, [s for s, _n in V.STAGES][:upto] if upto else [s for s, _n in V.STAGES])
    return ctx


def close(ctx):
    """문맥을 닫는다"""
    ctx.store.close()
    V._SINK.close()


# ---------------------------------------------------------------- A. 블록 + HOLD: 받은 블록은 두고 남은 대상만 이어서 묻는다
pa = os.path.join(work, "pa")
put(pa, "Inc/cfg.h", "#pragma once\n#define BUF_N 5\n#define BUF_LIMIT 12\n")
put(pa, "Src/a.cpp", '#include <stdlib.h>\n#include "../Inc/cfg.h"\nvoid F(int n)\n{\n    char szA[16];\n    itoa(n, szA, 10);\n'
    '    char szB[16];\n    itoa(n + BUF_N, szB, 10);\n}\n')
V.write_bytes(os.path.join(pa, "Proj", "P.vcproj"), vcp("Src/a.cpp").encode("cp949"))
BLK_A = "<<<<<<< SEARCH\n    _itoa(n, szA, 10);\n=======\n    _itoa_s(n, szA, sizeof(szA), 10);\n>>>>>>> REPLACE"
BLK_A2 = "<<<<<<< SEARCH\n    _itoa(n, szA, 10);\n=======\n    _itoa_s(n, szA, 16, 10);\n>>>>>>> REPLACE"
BLK_B = "<<<<<<< SEARCH\n    _itoa(n + BUF_N, szB, 10);\n=======\n    _itoa_s(n + BUF_N, szB, sizeof(szB), 10);\n>>>>>>> REPLACE"


def ans_a(user):
    """첫 물음: A 는 고치고 B 는 보류. 이어 묻는 물음: 앞 답의 줄(A)을 다시 바꾸는 블록과 B 의 블록"""
    if "앞 답에서 받은 수정" in user:
        return BLK_A2 + "\n" + BLK_B
    return BLK_A + "\nHOLD: [근거부족] BUF_LIMIT 의 값이 없어 szB 에 들어가는지 판단할 수 없다"


STATE["answer"], STATE["seen"] = ans_a, []
ctx = run("a", pa, scope="warn")
try:
    st = ctx.store
    eds = [dict(r) for r in st.q("SELECT after, status, ref FROM edits WHERE path='Src/a.cpp' AND origin='llm'")]
    tasks = [dict(r) for r in st.q("SELECT id, status, issue_ids, note FROM tasks ORDER BY id")]
    iss = {r["line"]: dict(r) for r in st.q("SELECT line, status, note FROM issues WHERE path='Src/a.cpp' AND rule_id='R-T3-CRT-SECURE-REST'")}
finally:
    close(ctx)
print("  작업:", [(t["id"], t["status"], t["issue_ids"], (t["note"] or "")[:120]) for t in tasks])
print("  수정:", [(e["after"][:50], e["status"], e["ref"]) for e in eds])
fu = [p for p in STATE["seen"] if "앞 답에서 받은 수정" in p]
check("A1. 첫 답의 A 블록은 받아 둠(_itoa_s(n, szA, sizeof(szA), 10))", any("sizeof(szA)" in e["after"] and e["status"] in V._LIVE for e in eds))
check("A2. 보류한 B 만 근거(BUF_LIMIT)를 붙여 이어서 물음(대상 줄은 B 하나, 앞 답의 수정 안내)",
      len(fu) == 1 and "#define BUF_LIMIT 12" in fu[0] and "_itoa(n, szA, 10);" not in fu[0].split("[수정 대상 줄]", 1)[-1].split("\n\n", 1)[0])
check("A3. 이어 물은 답의 B 블록을 받아 B 도 고침", any("sizeof(szB)" in e["after"] and e["status"] in V._LIVE for e in eds))
check("A4. 이어 물은 답이 앞 답에서 받은 줄(A)을 다시 바꾸면 그 블록은 기각(A 는 첫 답 그대로)",
      not any("szA, 16" in e["after"] and e["status"] in V._LIVE for e in eds)
      and any("앞 답에서 받은 줄을 다시 바꾼 블록 1개는 버림" in (t["note"] or "") for t in tasks[1:]))
check("A5. 첫 작업의 메모가 '보류한 대상은 근거를 붙여 이어서 물음(작업 N)', B 는 수동 검토로 남지 않음",
      tasks and "이어서 물음(작업" in (tasks[0]["note"] or "") and iss.get(8, {}).get("status") == "fixed")

# ---------------------------------------------------------------- B. 범위 밖 보류의 대상별 판정
pb = os.path.join(work, "pb")
put(pb, "Inc/ipc.h", "#ifndef IPC_H\n#define IPC_H\nstruct MSG_T { int nType; };\nclass CIpc\n{\npublic:\n    int handler(MSG_T* pMsg, int nLen, int nFlag);\n"
    "    int send(int nLen);\n    int peek(int nLen);\n};\n#endif\n")
put(pb, "Src/ipc.cpp", '#include "../Inc/ipc.h"\nint CIpc::handler(MSG_T* pMsg, int nLen)\n{\n    return pMsg->nType + nLen;\n}\n'
    'int CIpc::send(int nLen)\n{\n    return nLen + 1;\n}\nint CIpc::peek(int nLen)\n{\n    return nLen + 2;\n}\n')
V.write_bytes(os.path.join(pb, "Proj", "P.vcproj"), vcp("Src/ipc.cpp").encode("cp949"))
STATE["answer"] = None
ctx = run("b", pb, upto=2, no_llm=True)
try:
    d = V.get_doc(ctx, "Src/ipc.cpp")
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]
    fr = {r["name"]: dict(r) for r in ctx.store.q("SELECT * FROM functions WHERE path='Src/ipc.cpp'")}
    pairs_txt = {n: V._decl_impl_pair(ctx, d, fr[n]) for n in ("CIpc::handler", "CIpc::send", "CIpc::peek")}

    def mk(members, refs_of):
        """대상 줄 members(줄, 이슈 번호)와 참고에 넣은 함수(refs_of)의 대조로 만든 작업"""
        refs = "\n".join("- 선언·구현 대조(%s): %s" % (n, " / ".join(x.replace("// ", "", 1) for x in pairs_txt[n].split("\n")[1:])) for n in refs_of)
        return {"id": 1, "path": "Src/ipc.cpp", "view": d.text, "refs_text": refs, "extra": "", "prompt": "", "text1": d.text, "ls1": ls1,
                "issue_ids": [i for _l, i in members], "plan": {"members": [(l, {"id": i}) for l, i in members], "fn": [], "d": d},
                "attempts": 1, "feedback": ""}
    HOLD = ["[범위밖] 헤더 ipc.h 의 선언을 고쳐야 한다"]
    info = {}
    if NEW:
        info = V._target_pairs(ctx, mk([(2, 101), (8, 102)], ["CIpc::handler", "CIpc::send"]))
    check("B1. 대조를 대상별 정보로: 대상 101 -> handler(선언 Inc/ipc.h:7, 인자 형식 다름), 102 -> send(같음)",
          info.get(101, {}).get("fn") == "CIpc::handler" and info[101]["decl_rel"] == "Inc/ipc.h" and info[101]["decl_line"] == 7
          and info[101]["cmp"] == "diff" and info.get(102, {}).get("cmp") == "same")
    t_wrong = mk([(8, 102)], ["CIpc::handler"])                 # send 를 보류했는데 참고에는 handler 의 대조만
    t_right = mk([(8, 102)], ["CIpc::send"])
    check("B2. 다른 파일 대조가 있다는 것만으로는 '이 대상의 선언을 줬다' 가 아님(대상의 함수·선언 파일·줄로 이음)",
          NEW and V._ev_other_given(t_wrong, ctx, 102) is False and V._ev_other_given(t_right, ctx, 102) is True
          and V._ev_other_given(t_wrong) is True)
    tb_head = mk([(6, 102)], ["CIpc::send"])                    # send 의 구현 머리 줄(시그니처 같음)
    if NEW206:                                                   # (0.20.6) 시그니처 컴파일 오류(C2555) 대상이어야 조기 보류의 근거가 된다
        tb_head["plan"]["members"] = [(6, {"id": 102, "rule_id": "R-T3-BUILD-ERR", "detail": "C2555: 반환 형식이 기반 클래스와 다름"})]
    r1 = V._hold_evidence_round(ctx, tb_head, HOLD)
    n1 = V._hold_ev_note(tb_head)
    check("B3. 대상 줄이 구현 머리이고 선언(물음에 있음)과 시그니처가 같으면 현재 파일에서 고칠 길이 없다고 판정해 멈춤",
          r1 is False and tb_head.get("ev_hdr") and "도구 확인" in n1 and "Inc/ipc.h:8(물음에 있음)" in n1)
    check("B4. 그 메모는 '헤더를 고쳐야 한다' 고 단정하지 않고 확인한 사실만", "헤더(선언)를 고쳐야" not in n1 and "헤더를 고칠 수 없어" not in n1)
    tb_mix = mk([(6, 102), (8, 103)], ["CIpc::send"])           # 같은 작업에 구현 머리(길 없음)와 본문 줄(길 있음)
    r2 = V._hold_evidence_round(ctx, tb_mix, HOLD)
    check("B5. 대상 가운데 하나라도 현재 파일에서 고칠 길이 있으면(본문 줄) 작업 전체를 멈추지 않음",
          not tb_mix.get("ev_hdr") and "함수 본문" in " ".join((tb_mix.get("ev_path") or {}).values()))
    tb_diff = mk([(2, 101)], ["CIpc::handler"])                 # handler: 선언 3개, 구현 2개 인자
    r3 = V._hold_evidence_round(ctx, tb_diff, HOLD)
    check("B6. 선언과 구현의 인자 형식이 다르면(구현을 선언에 맞출 길) 새 근거가 없어도 대상별 확인 사실을 주고 한 번 더 물음",
          r3 is True and not tb_diff.get("ev_hdr") and "인자 형식이 다름" in tb_diff.get("feedback", ""))
    tb_none = mk([(6, 102)], [])                                # 선언을 물음에 주지 않음
    r4 = V._hold_evidence_round(ctx, tb_none, HOLD)
    check("B7. 이 대상의 선언이 물음에 없으면 '고칠 길 없음' 으로 멈추지 않음", not tb_none.get("ev_hdr"))
    tb_peek = mk([(10, 104)], ["CIpc::send"])                   # peek 의 머리인데 참고에는 send 만
    V._hold_evidence_round(ctx, tb_peek, HOLD)
    check("B8. 다른 함수(send)의 대조만 준 대상(peek)은 멈추지 않음", not tb_peek.get("ev_hdr"))
finally:
    close(ctx)

# ---------------------------------------------------------------- C. C2084 같은 함수 중복 정의
pc = os.path.join(work, "pc")
put(pc, "Inc/foo.h", "#pragma once\nclass CFoo\n{\npublic:\n    // 만든다\n    CFoo() : m_n(0) {}\n    ~CFoo() { }\n    int Get() const { return 1; }\n"
    "    void Run(int n);\n    int m_n;\n};\n")
put(pc, "Src/foo.cpp", '#include "../Inc/foo.h"\nCFoo::CFoo()\n{\n    m_n = 1;\n}\nCFoo::~CFoo()\n{\n}\nint CFoo::Get()\n{\n    return 2;\n}\n'
    'void CFoo::Run(int n)\n{\n    m_n = n;\n}\nvoid CFoo::Run(int n)\n{\n    m_n = n + 1;\n}\n')
V.write_bytes(os.path.join(pc, "Proj", "P.vcproj"), vcp("Src/foo.cpp").encode("cp949"))
C2084 = {2: "'CFoo::CFoo(void)': 함수에 이미 본문이 있습니다.", 6: "'CFoo::~CFoo(void)': 함수에 이미 본문이 있습니다.",
         9: "'int CFoo::Get(void)': 함수에 이미 본문이 있습니다.", 17: "'void CFoo::Run(int)': 함수에 이미 본문이 있습니다."}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 원본 foo.cpp 의 정해진 줄에 C2084"""
    diags = []
    if src_abs.replace("\\", "/").endswith("Src/foo.cpp") and "m_n = n + 1;" in open(src_abs, encoding="cp949").read():
        for no, msg in C2084.items():
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2084", "msg": msg})
    return True, diags, ""


keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"
STATE["answer"], STATE["seen"] = None, []
try:
    ctx = run("c", pc, scope="all")
    try:
        rows = {r["line"]: dict(r) for r in ctx.store.q("SELECT line, status, note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")}
        be = open(ctx.p("out", "build_errors.md"), encoding="utf-8").read()
    finally:
        close(ctx)
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
print("  C2084:", {k: (v["status"], (v["note"] or "")[:100]) for k, v in rows.items()})
check("C1. 생성자 C2084: 헤더 인라인 정의(초기화 목록 포함)와 같은 함수로 확인해 근거를 붙여 수동 검토(sLLM 에 보내지 않음)",
      rows.get(2, {}).get("status") == "manual" and "같은 함수 중복 정의: 헤더 Inc/foo.h:6" in (rows[2]["note"] or "")
      and "Src/foo.cpp:2" in rows[2]["note"])
check("C2. 소멸자 C2084 도 같은 함수로 확인(생성자와 섞지 않음, 헤더 7줄)", "같은 함수 중복 정의: 헤더 Inc/foo.h:7" in (rows.get(6, {}).get("note") or ""))
check("C3. 끝의 const 가 다르면(헤더 Get() const / .cpp Get()) 같은 함수로 보지 않음", 9 not in rows and re.search(r"const\S* 가 같음을 확인하지 못함", be))
check("C4. 헤더에 인라인 정의가 없는 중복(.cpp 안에서 두 번)은 같은 함수 근거가 없어 예전처럼 분류하지 않음(사유를 적음)",
      17 not in rows and "인라인 정의가 0곳" in be)
check("C5. 자동으로 고치지 않음(sLLM 호출 없음)", not STATE["seen"])

# ---------------------------------------------------------------- 결과
srv.shutdown()
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("  [통과] " if ok else "  [실패] ") + n)
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
