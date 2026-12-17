"""0.20.6: 시그니처 전체 비교, 이어 묻기의 분할·재처리 지원과 대상별 HOLD, 시그니처 오류에만 조기 보류, C2084 회귀(문서 134).
사용: python test_v206.py <vupdate.py 가 있는 폴더> <작업 폴더>

  S 선언·구현 비교: 반환형·인자·const·참조 한정자. 오버로드는 인자 형식이 정확히 맞는 선언만, 불분명하면 '견주지 못함'(조기 보류 안 함)
  E 조기 보류는 시그니처 컴파일 오류(C2555 등) 대상의 구현 머리 줄에만. 그 밖의 오류·규칙 이슈는 단정하지 않음
  H HOLD 문장을 대상 이슈에 이어 남은 대상의 사유만 이어 묻기에 넘김
  G 분할 묶음(group)도 이어 묻기(같은 조각 번호로 묶음에 들어감). 재처리(view_edits)는 위치를 되돌릴 수 있을 때만. 이어 묻기 횟수 상한
  D C2084: 생성자 오버로드·소멸자·const·헤더 후보 여럿·영문 메시지·선언만 있는 헤더·전역 함수에서 오탐 없이 분류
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
NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 6)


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


STATE = {"answer": None, "seen": []}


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


# ---------------------------------------------------------------- S·E. 시그니처 전체 비교와 시그니처 오류 연결
ps = os.path.join(work, "ps")
put(ps, "Inc/w.h", "#pragma once\nclass CW\n{\npublic:\n    int Ret(int n);\n    void Ov(int n);\n    void Ov(long n);\n    int Cv(int n) const;\n"
    "    int Cv(int n);\n    void Am(int n);\n    void Am(double n);\n    int Same(int n);\n    typedef int T;\n    T Nt(int n);\n};\n")
put(ps, "Src/w.cpp", '#include "../Inc/w.h"\nvoid CW::Ret(int n)\n{\n    n++;\n}\nvoid CW::Ov(long n)\n{\n    n++;\n}\nint CW::Cv(int n) const\n{\n    return n;\n}\n'
    'void CW::Am(short n)\n{\n    n++;\n}\nint CW::Same(int n)\n{\n    return n;\n}\nCW::T CW::Nt(int n)\n{\n    return n;\n}\n')
V.write_bytes(os.path.join(ps, "Proj", "P.vcproj"), vcp("Src/w.cpp").encode("cp949"))
STATE["answer"] = None
ctx = run("s", ps, upto=2, no_llm=True)
try:
    d = V.get_doc(ctx, "Src/w.cpp")
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]
    fr = {r["name"]: dict(r) for r in ctx.store.q("SELECT * FROM functions WHERE path='Src/w.cpp'")}
    info = {n.split("::")[-1]: V._decl_impl_info(ctx, d, fr[n]) for n in fr}
    txt = {n.split("::")[-1]: V._decl_impl_pair(ctx, d, fr[n]) for n in fr}
    print("  비교:", {k: (v["cmp"], v.get("decl_line"), v.get("diffs")) for k, v in info.items()})
    check("S1. 인자는 같고 반환형이 다르면(int / void) '다름' 이고 글에 반환형 차이를 적음",
          info["Ret"]["cmp"] == "diff" and info["Ret"].get("diffs") == ["ret"] and "반환형 다름: 선언 int / 구현 void" in txt["Ret"])
    check("S2. 오버로드는 인자 형식이 정확히 맞는 선언(Ov(long), 7줄)을 고름(인자 수만으로 고르지 않음)",
          info["Ov"]["cmp"] == "same" and info["Ov"]["decl_line"] == 7)
    check("S3. 인자가 같은 오버로드는 const 로 하나를 고름(Cv(int) const, 8줄)", info["Cv"]["cmp"] == "same" and info["Cv"]["decl_line"] == 8)
    check("S4. 오버로드 가운데 정확히 맞는 선언이 없으면(Am(short)) '견주지 못함(대응 선언 불분명)'", info["Am"]["cmp"] == "ambig" and "대응 선언 불분명" in txt["Am"])
    check("S5. 반환형의 클래스 한정(CW::T / T)은 같은 것으로 봄", info["Nt"]["cmp"] == "same")

    def mk(line, iid, fn, row=None):
        """대상 줄 하나와 그 함수의 대조를 참고에 넣은 작업"""
        refs = "- 선언·구현 대조(%s): %s" % (fn, " / ".join(x.replace("// ", "", 1) for x in V._decl_impl_pair(ctx, d, fr[fn]).split("\n")[1:]))
        return {"id": 1, "path": "Src/w.cpp", "view": d.text, "refs_text": refs, "extra": "", "prompt": "", "text1": d.text, "ls1": ls1,
                "issue_ids": [iid], "plan": {"members": [(line, dict(row or {}, id=iid))], "fn": [], "d": d}, "attempts": 1, "feedback": ""}
    SIG = {"rule_id": "R-T3-BUILD-ERR", "detail": "C2555: 'CW::Same': 재정의하는 가상 함수 반환 형식이 다릅니다"}
    HOLD = ["[범위밖] 헤더 w.h 의 선언을 고쳐야 한다"]
    t_ret = mk(2, 1, "CW::Ret", SIG)
    t_amb = mk(14, 2, "CW::Am", SIG)
    t_same = mk(18, 3, "CW::Same", SIG)
    t_rule = mk(18, 4, "CW::Same", {"rule_id": "R-T3-WINDOWLONG", "detail": "x"})
    t_c2065 = mk(18, 5, "CW::Same", {"rule_id": "R-T3-BUILD-ERR", "detail": "C2065: 'x': 선언되지 않은 식별자"})
    res = {}
    for k, tt in (("ret", t_ret), ("amb", t_amb), ("same", t_same), ("rule", t_rule), ("c2065", t_c2065)):
        V._hold_evidence_round(ctx, tt, HOLD)
        res[k] = (bool(tt.get("ev_hdr")), " ".join((tt.get("ev_path") or {}).values()))
    print("  판정:", {k: (v[0], v[1][:80]) for k, v in res.items()})
    check("E1. 반환형만 다르면 현재 파일에서 고칠 길이 있다고 봄(조기 보류 안 함)", not res["ret"][0])
    check("E2. 오버로드 대응이 불분명하면 '고칠 길 없음' 으로 단정하지 않음", not res["amb"][0] and "하나로 정하지 못함" in res["amb"][1])
    check("E3. 시그니처 컴파일 오류(C2555) 대상의 구현 머리 줄 + 시그니처 같음이면 조기 보류(오류 코드를 사실에 적음)",
          res["same"][0] and "C2555" in res["same"][1])
    check("E4. 같은 줄이라도 규칙 이슈·시그니처가 아닌 오류(C2065)면 조기 보류 안 함",
          not res["rule"][0] and not res["c2065"][0] and "시그니처 컴파일 오류가 아님" in res["c2065"][1])
finally:
    close(ctx)

# ---------------------------------------------------------------- H. HOLD 문장을 대상에 잇기(혼합 응답)
ph = os.path.join(work, "ph")
put(ph, "Inc/cfg.h", "#pragma once\n#define BUF_N 5\n#define BUF_LIMIT 12\n")
put(ph, "Src/a.cpp", '#include <stdlib.h>\n#include "../Inc/cfg.h"\nvoid F(int n)\n{\n    char szA[16];\n    itoa(n, szA, 10);\n'
    '    char szB[16];\n    itoa(n + BUF_N, szB, 10);\n}\n')
V.write_bytes(os.path.join(ph, "Proj", "P.vcproj"), vcp("Src/a.cpp").encode("cp949"))
BLK_A = "<<<<<<< SEARCH\n    _itoa(n, szA, 10);\n=======\n    _itoa_s(n, szA, sizeof(szA), 10);\n>>>>>>> REPLACE"
BLK_B = "<<<<<<< SEARCH\n    _itoa(n + BUF_N, szB, 10);\n=======\n    _itoa_s(n + BUF_N, szB, sizeof(szB), 10);\n>>>>>>> REPLACE"
HOLD_A = "HOLD: [범위밖] szA 는 헤더 선언을 고쳐야 한다(모델이 고친 대상의 사유)"
HOLD_B = "HOLD: [근거부족] BUF_LIMIT 의 값이 없어 szB 에 들어가는지 판단할 수 없다"


def ans_h(user):
    """첫 물음: A 는 고치고 A·B 두 보류 문장. 이어 묻는 물음: B 의 블록"""
    if "앞 답에서 받은 수정" in user:
        return BLK_B
    return BLK_A + "\n" + HOLD_A + "\n" + HOLD_B


STATE["answer"], STATE["seen"] = ans_h, []
ctx = run("h", ph, scope="warn")
try:
    tasks = [dict(r) for r in ctx.store.q("SELECT id, status, note FROM tasks ORDER BY id")]
    eds = [dict(r) for r in ctx.store.q("SELECT after, status FROM edits WHERE path='Src/a.cpp' AND origin='llm'")]
finally:
    close(ctx)
fu = [p for p in STATE["seen"] if "앞 답에서 받은 수정" in p]
fb = fu[0].split("[추가 정의]")[0] if fu else ""
print("  이어 묻기 안내:", re.findall(r"앞 답은[^\n]{0,160}", fu[0])[:1] if fu else "-")
check("H1. 이어 묻는 물음에는 남은 대상(szB)의 사유만 넘기고 이미 고친 대상(szA)의 사유는 넘기지 않음",
      fu and "BUF_LIMIT 의 값이 없어" in fu[0] and "szA 는 헤더 선언을 고쳐야" not in fu[0])
check("H2. 남은 대상의 사유 갈래로 다시 물음(근거 부족. A 의 '범위 밖' 에 끌려가지 않음)", fu and "근거 부족(HOLD)이었다" in fu[0])
check("H3. 두 대상 모두 고침", sum(1 for e in eds if e["status"] in V._LIVE) == 2)


def ans_h2(user):
    """보류 문장이 고친 대상(szA)만 가리킴: 남은 대상에는 사유가 없다"""
    return BLK_A + "\n" + HOLD_A


STATE["answer"], STATE["seen"] = ans_h2, []
ctx = run("h2", ph, scope="warn")
try:
    iss = {r["line"]: r["note"] or "" for r in ctx.store.q("SELECT line, note FROM issues WHERE path='Src/a.cpp' AND rule_id='R-T3-CRT-SECURE-REST'")}
finally:
    close(ctx)
NEW210 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 21, 0)
if NEW210:                                                      # (0.21.0) 사유도 수정도 없이 빠진 대상은 그 대상만 한 번 더 묻는다(고친 대상의 사유는 넘기지 않는다)
    check("H4. 보류 사유가 모두 고친 대상의 것이면 그 사유로 보류하지 않고, 빠진 대상만 한 번 더 물음(고친 대상의 사유는 넘기지 않음)",
          len(STATE["seen"]) == 2 and "szA 는 헤더" not in STATE["seen"][1].split("[코드 조각]")[0].split("[이전 응답이 기각된 이유]")[-1]
          and "szA 는 헤더" not in iss.get(8, "") and not iss.get(8, "").startswith("보류("))
else:
    check("H4. 보류 사유가 모두 고친 대상의 것이면 남은 대상은 이어 묻지 않고 그 사유로 보류하지도 않음(고치지 않은 줄로 처리)",
          len(STATE["seen"]) == 1 and "szA 는 헤더" not in iss.get(8, "") and not iss.get(8, "").startswith("보류("))

# ---------------------------------------------------------------- G. 분할 묶음·재처리·횟수
pg = os.path.join(work, "pg")
put(pg, "Inc/cfg.h", "#pragma once\n#define LIM_C 3\n#define LIM_D 4\n")
put(pg, "Src/g.cpp", '#include <stdlib.h>\n#include "../Inc/cfg.h"\nvoid G(int n)\n{\n    char szA[16];\n    itoa(n, szA, 10);\n    char szB[16];\n    itoa(n, szB, 10);\n'
    '    char szC[16];\n    itoa(n + LIM_C, szC, 10);\n    char szD[16];\n    itoa(n + LIM_D, szD, 10);\n}\n')
V.write_bytes(os.path.join(pg, "Proj", "P.vcproj"), vcp("Src/g.cpp").encode("cp949"))
STATE["answer"] = None
ctx = run("g", pg, upto=6, scope="warn")
try:
    ctx.system_prompt = V._load_prompt("system.txt", V.SYSTEM_PROMPT)
    ctx.user_template = V._load_prompt("user.txt", V.USER_TEMPLATE)
    tasks = V.plan_tasks(ctx)
    t = next((x for x in tasks if len(x["issue_ids"]) >= 4), None)
    check("G0. 네 대상이 한 작업(시험 전제)", t is not None)
    groups = {}
    kids = (V._replan(ctx, t, groups, "시험: 분할", split=True) or [[]])[0] if t else []
    k1 = next((k for k in kids if "szA" in k["view"] and len(k["issue_ids"]) == 2 and "szC" not in V._task_prompt(ctx, k).split("[수정 대상 줄]")[-1].split("\n\n")[0]), None)
    if k1 is not None and NEW:
        k1["prompt"], k1["attempts"], k1["cached"] = V._task_prompt(ctx, k1), 1, None
        blk = "<<<<<<< SEARCH\n    _itoa(n, szA, 10);\n=======\n    _itoa_s(n, szA, sizeof(szA), 10);\n>>>>>>> REPLACE"
        verdict, note = V._handle_response(ctx, k1, True, blk + "\nHOLD: [근거부족] szB 에 LIM_D 를 더해도 되는지 판단할 수 없다")
        sp_ = k1.get("spawn") or []
        row = ctx.store.q("SELECT grp, part, parts FROM tasks WHERE id=?", (sp_[0]["id"],)) if sp_ else []
        print("  분할 판정:", verdict, note[:120])
        check("G1. 분할 조각(group)에서도 받은 블록은 두고 남은 대상(szB)만 이어 묻는 작업을 만듦",
              verdict == "수용" and len(sp_) == 1 and sp_[0]["issue_ids"] == [k1["issue_ids"][1]])
        check("G2. 이어 묻는 작업은 같은 묶음·같은 조각 번호(다음 조각보다 먼저, 묶음 취소에 함께)",
              sp_ and sp_[0]["group"] == k1["group"] and sp_[0]["part"] == k1["part"] and row and row[0]["grp"] == k1["group"] and row[0]["part"] == k1["part"])
        acc = [{"start": k1["ls1"][5], "end": k1["ls1"][6] - 1, "before": "x", "after": "y"}]
        k2 = dict(k1, view_edits=[{"id": 9, "start": k1["ls1"][5] - 2, "end": k1["ls1"][5] - 1, "after": "abcdef"}])   # 받아 둔 수정의 시작이 반영 수정 안
        ok_in, why_in = V._followup_ok(ctx, k2, [k1["issue_ids"][1]], acc)
        k3 = dict(k1, view_edits=[{"id": 9, "start": 0, "end": 1, "after": "ab"}])
        ok_out, _w = V._followup_ok(ctx, k3, [k1["issue_ids"][1]], acc)
        check("G3. 재처리 작업은 받아 둔 수정·남은 대상의 위치를 반영 전 본문으로 되돌릴 수 있을 때만 허용",
              ok_in is False and "되돌릴 수 없음" in why_in and ok_out is True)
        k4 = dict(k1, fu_depth=1)
        ok_d, why_d = V._followup_ok(ctx, k4, [k1["issue_ids"][1]], acc)
        check("G4. 이어 묻기 깊이는 근거 보강 횟수(기본 1)를 넘지 않음", ok_d is False and "횟수" in why_d)
    else:
        for n_ in ("G1", "G2", "G3", "G4"):
            check(n_ + ". (분할 조각을 만들지 못했거나 옛 판)", False)
finally:
    close(ctx)

# ---------------------------------------------------------------- D. C2084 회귀
pd = os.path.join(work, "pd")
put(pd, "Inc/foo.h", "#pragma once\nclass CFoo\n{\npublic:\n    CFoo() {}\n    explicit CFoo(int n) : m_n(n) {}\n    ~CFoo() { }\n    int Get() const { return 1; }\n"
    "    int Val() { return 2; }\n    void Decl(int n);\n    int m_n;\n};\n")
put(pd, "Inc/bar_a.h", "#pragma once\nclass CBar\n{\npublic:\n    CBar() {}\n};\n")
put(pd, "Inc/bar_b.h", "#pragma once\nclass CBar\n{\npublic:\n    CBar() {}\n};\n")
put(pd, "Src/foo.cpp", '#include "../Inc/foo.h"\n#include "../Inc/bar_a.h"\nCFoo::CFoo(int n)\n{\n    m_n = n;\n}\nCFoo::~CFoo()\n{\n}\nint CFoo::Get()\n{\n    return 2;\n}\n'
    'int CFoo::Val()\n{\n    return 3;\n}\nvoid CFoo::Decl(int n)\n{\n    m_n = n;\n}\nCBar::CBar()\n{\n}\nint Glob(int n)\n{\n    return n;\n}\n')
V.write_bytes(os.path.join(pd, "Proj", "P.vcproj"), vcp("Src/foo.cpp").encode("cp949"))
C2084 = {3: "'CFoo::CFoo(int)': 함수에 이미 본문이 있습니다.", 7: "function 'CFoo::~CFoo(void)' already has a body",
         10: "'int CFoo::Get(void)': 함수에 이미 본문이 있습니다.", 14: "error: 'int __thiscall CFoo::Val(void)' already has a body",
         18: "'void CFoo::Decl(int)': 함수에 이미 본문이 있습니다.", 22: "'CBar::CBar(void)': 함수에 이미 본문이 있습니다.",
         25: "'int Glob(int)': 함수에 이미 본문이 있습니다."}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 원본 foo.cpp 의 정해진 줄에 C2084"""
    diags = []
    if src_abs.replace("\\", "/").endswith("Src/foo.cpp") and "return 3;" in open(src_abs, encoding="cp949").read():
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
    ctx = run("d", pd, scope="all")
    try:
        rows = {r["line"]: dict(r) for r in ctx.store.q("SELECT line, status, note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")}
        be = open(ctx.p("out", "build_errors.md"), encoding="utf-8").read()
    finally:
        close(ctx)
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
why = {int(m.group(1)): m.group(2) for m in re.finditer(r"^\| Src/foo\.cpp \| (\d+) \| C2084 \| [^|]*\| (.*) \|$", be, re.M)}
print("  C2084:", {k: v[:90] for k, v in sorted(why.items())})
check("D1. 생성자 오버로드: 인자 형식이 같은 인라인 정의(explicit CFoo(int), 6줄)와만 같은 함수로 확인", "헤더 Inc/foo.h:6" in (rows.get(3, {}).get("note") or ""))
check("D2. 소멸자(영문 메시지 'function … already has a body')도 확인(생성자와 섞지 않음)", "헤더 Inc/foo.h:7" in (rows.get(7, {}).get("note") or ""))
check("D3. const 가 다르면 같은 함수로 보지 않음", 10 not in rows and "const" in why.get(10, ""))
check("D4. 호출 규약이 붙은 메시지('int __thiscall CFoo::Val(void)')와 반환형까지 같으면 같은 함수", "헤더 Inc/foo.h:9" in (rows.get(14, {}).get("note") or ""))
check("D5. 헤더에 선언만 있으면(인라인 정의 없음) 같은 함수로 보지 않음", 18 not in rows and "인라인 정의가 0곳" in why.get(18, ""))
check("D6. 클래스가 헤더 두 곳에 있으면(후보 여럿) 정하지 않음", 22 not in rows and "헤더 정의가 2곳" in why.get(22, ""))
check("D7. 전역 함수(클래스 없음)의 C2084 는 분류하지 않음", 25 not in rows and "한정 함수 이름" in why.get(25, ""))
check("D8. 자동으로 고치지 않음(sLLM 호출 없음)", not STATE["seen"])

# ---------------------------------------------------------------- 결과
srv.shutdown()
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("  [통과] " if ok else "  [실패] ") + n)
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
