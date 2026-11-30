"""0.11.0 의 시험: 수정의 영향도(--impact)와 수정 뒤 검사(컴파일 사전 검사, --post-check 재검토, 고정 재시도)

사용: python test_v110_impact.py <vupdate.py 가 있는 폴더> <작업 폴더>

확인하는 것
  1. 판정: 수정 전후의 선언을 견주어 인터페이스 변경을 찾는다(함수 머리, 전역, 매크로, typedef, 구조체 멤버). 본문 안과 공백만 다른 것은 아님
  2. report(기본): 받고 out/impact.md 에 영향받는 곳과 함께 적는다
  3. limit: 다른 곳이 쓰는 선언을 바꾼 sLLM 수정은 사유를 붙여 다시 묻는다(선언을 바꾸지 않은 답은 받는다)
  4. propagate: 영향받는 곳(헤더의 선언, 다른 파일의 호출)을 함께 고친다. 결과를 g++ 로 컴파일하고 실행해 확인한다.
     영향받는 곳 하나라도 못 고치면 처음 수정까지 모두 되돌린다. extern "C", 처리 범위 밖은 막는다
  5. 수정 뒤 컴파일 검사(고정): 병합 결과에 새 오류가 생긴 sLLM 수정은 오류를 붙여 한 번 더 고치게 하고, 또 걸리면 빼고 수동 검토로
  6. --post-check true(컴파일할 수 없을 때): sLLM 재검토. 걸린 sLLM 수정은 다시 고치게 하고, 규칙 수정은 넣은 채 수동 검토로. false 면 재검토하지 않음
모델은 이 파일 안의 모의 서버이고, 컴파일러는 cl 대신 g++ 의 문법 검사(-fsyntax-only)를 끼운 것이다.
실제 sLLM 의 응답 품질, 실제 cl 의 진단은 이 시험으로 확인되지 않는다.
"""
import json, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
import vtest_shim  # noqa: F401  (0.15.0) 옛 시험은 옛 기본값으로

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []
HAVE_GXX = bool(shutil.which("g++"))


def check(name, cond):
    checks.append((name, bool(cond)))


def make_pkg(name, files):
    pkg = os.path.join(work, name)
    for rel, text in files:
        V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))
    return pkg


def block(search, replace):
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (search, replace)


def code_of(user):
    m = re.search(r"-----BEGIN CODE-----\n(.*)\n-----END CODE-----", user, re.S)
    return m.group(1) if m else ""


def line_with(user, needle):
    """코드 조각에서 needle 이 든 줄(들여쓰기 포함)"""
    for ln in code_of(user).split("\n"):
        if needle in ln:
            return ln
    return None


class Mock:
    def __init__(self, ans):
        self.prompts, self.ans, outer = [], ans, self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, obj):
                b = json.dumps(obj).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                self._send({"data": [{"id": "mock"}]})

            def do_POST(self):
                user = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["messages"][-1]["content"]
                outer.prompts.append(user)
                try:
                    out = outer.ans(user)
                except Exception as e:
                    out = "NO_CHANGE"
                    print("모의 응답 오류:", e)
                if isinstance(out, tuple):                 # (0.15.0) ("busy",) 면 503(서버 과부하)
                    b = json.dumps({"error": {"message": "server busy"}}).encode()
                    self.send_response(503)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(b)))
                    self.end_headers()
                    self.wfile.write(b)
                    return
                self._send({"choices": [{"message": {"content": out}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()


def ask_json(names, text):
    return json.dumps({"intents": [{"type": "modify", "instruction": text, "names": names, "words": [], "construct": "any", "files": []}]},
                      ensure_ascii=False)


# ---------------------------------------------------------------- 모의 컴파일러: cl 대신 g++ 의 문법 검사
CL = {"n": 0}


def gxx_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    CL["n"] += 1
    args = ["g++", "-fsyntax-only", "-x", "c++", "-w"]
    for f in flags:
        if f.startswith("/I"):
            args.append("-I" + f[2:].strip('"'))
        elif f.startswith("/D"):
            args.append("-D" + f[2:])
    p = subprocess.run(args + [src_abs], capture_output=True, cwd=cwd, timeout=60)
    text = p.stderr.decode("utf-8", "replace")
    diags = []
    for m in re.finditer(r"(?m)^(.*?):(\d+):(?:\d+:)?\s*(fatal error|error):\s*(.*)$", text):
        diags.append({"file": m.group(1), "line": int(m.group(2)), "kind": m.group(3), "code": "G%04d" % (len(m.group(4)) % 9999), "msg": m.group(4)})
    return True, diags, text


def fake_tools(on):
    if on:
        V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                          "sdk_math_h": "fake", "mfc_afxwin_h": "", "vs_root": "fake", "vsdevcmd": "fake",
                                                          "cl_in_path": "", "vs_path_given": vs_path}
        V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
        V.get_vs_env = lambda tools, arch="x86": {"PATH": os.environ.get("PATH", "")}
        V.run_cl_syntax = gxx_cl
        V.cl_flags_for_orig = getattr(V, "cl_flags_for_orig", V.cl_flags_for)
    else:
        V.find_tools = ORIG["find_tools"]
        V.smoke_test_compiler = ORIG["smoke"]
        V.get_vs_env = ORIG["env"]
        V.run_cl_syntax = ORIG["cl"]


ORIG = {"find_tools": V.find_tools, "smoke": V.smoke_test_compiler, "env": V.get_vs_env, "cl": V.run_cl_syntax}


def run(tag, pkg, mock, **over):
    base = dict(from_vs="2008", no_compile=True, max_parallel=2)
    base.update(over)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, mock.url if mock else "", **base))
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"code": code, "run": ctx.run_dir, "grade": ctx.grade,
               "manual": [dict(r) for r in st.q("SELECT path, line, rule_id, note FROM issues WHERE status='manual' ORDER BY path, line")],
               "edits": [dict(r) for r in st.q("SELECT path, origin, ref, before, after, status, note FROM edits ORDER BY path, start")],
               "summary": st.get_meta("impact_summary", None)}
    finally:
        ctx.store.close()
        V._SINK.close()
    for name, rel in (("log", ("logs", "run.log")), ("report", ("out", "report.md")), ("impact", ("out", "impact.md"))):
        p = os.path.join(res["run"], *rel)
        res[name] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return res


def changed(res, rel):
    p = os.path.join(res["run"], "out", "changed", *rel.split("/"))
    return open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else None


def build_run(tag, files, sources):
    d = os.path.join(work, "gxx_" + tag)
    for name, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
        open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(text)
    p = subprocess.run(["g++", "-w", "-o", os.path.join(d, "t")] + [os.path.join(d, x) for x in sources], capture_output=True)
    if p.returncode:
        return "컴파일 실패: " + p.stderr.decode("utf-8", "replace")[:400]
    return subprocess.run([os.path.join(d, "t")], capture_output=True).stdout.decode()


# ---------------------------------------------------------------- 1. 판정(단위)
def ich(text, old, new):
    s = text.index(old)
    st = V.mask_preprocessor(V.mask_code(text)[0])
    blocks = V.block_tree(V._apply_brace_macros(st))[0]
    return V._iface_change(text, st, blocks, s, s + len(old), new)


SRC_U = """#define N_MAX 10
#define FMT "d"
typedef int (*PFN)(int);
int g_nCount = 0;
struct REC { char szId[4]; int nLen; };
int Calc(int a);
int Calc(int a)
{
    return a + g_nCount;
}
"""
r = [ich(SRC_U, "int Calc(int a)\n{", "int Calc(int a, int b)\n{"), ich(SRC_U, "int Calc(int a);", "int Calc(long a);"),
     ich(SRC_U, "return a + g_nCount;", "return a + g_nCount + 1;"), ich(SRC_U, "#define N_MAX 10", "#define N_MAX 20"),
     ich(SRC_U, "int g_nCount = 0;", "long g_nCount = 0;"), ich(SRC_U, "char szId[4];", "char szId[8];"),
     ich(SRC_U, "typedef int (*PFN)(int);", "typedef int (*PFN)(long);"), ich(SRC_U, "int g_nCount = 0;", "int  g_nCount  =  0 ;")]
check("판정: 정의의 머리, 선언, 매크로, 전역, 구조체 멤버, typedef 의 변경을 이름과 함께 찾고, 본문 안과 공백만 다른 것은 아님",
      [(x or {}).get("kind") for x in r] == ["func", "func", None, "macro", "var", "member", "typedef", None]
      and [(x or {}).get("name") for x in r][:7] == ["Calc", "Calc", None, "N_MAX", "g_nCount", "REC::szId", "PFN"])

# ---------------------------------------------------------------- 2~4. 영향도 모드
CALC_H = """#pragma once
int Calc(int nVal);
extern "C" int CApi(int nVal);
"""
A_CPP = """#include "Calc.h"

int g_nBase = 3;

int Calc(int nVal)
{
    return g_nBase + nVal;
}

extern "C" int CApi(int nCx)
{
    return nCx + 1;
}
"""
B_CPP = """#include <stdio.h>
#include "Calc.h"

int UseB()
{
    int r = Calc(5);
    return r;
}

int main()
{
    printf("%d %d\\n", UseB(), CApi(1));
    return 0;
}
"""
pk1 = make_pkg("IMP", (("Src/Calc.h", CALC_H), ("Src/A.cpp", A_CPP), ("Src/B.cpp", B_CPP)))
ASK = "nVal 을 받는 함수에 nMode 인자를 추가한다"


def imp_answer(mode_body=False, fail_site=None):
    """수정 물음의 답. 처음 수정은 Calc 의 머리에 인자를 더한다. 전파 물음에는 선언과 호출을 맞춘다."""
    def ans(user):
        if "[요청 원문]" in user:
            return ask_json(["nVal"], ASK)
        if "[검토할 변경]" in user:
            return "R1: OK"
        if "IMPACT-" in user:                               # 영향 전파 물음
            ln = line_with(user, "Calc(int nVal);")
            if ln is not None:
                return block(ln, ln.replace("Calc(int nVal);", "Calc(int nVal, int nMode);"))
            ln = line_with(user, "Calc(5)")
            if ln is not None:
                if fail_site == "call":
                    return "NO_CHANGE"
                extra = ""
                if fail_site == "extra" and "영향받는 줄(" not in user:
                    ln2 = line_with(user, "return r;")
                    extra = "\n" + block(ln2, ln2.replace("return r;", "return r + 1;"))
                return block(ln, ln.replace("Calc(5)", "Calc(5, 0)")) + extra
            return "NO_CHANGE"
        if "선언을 바꿀 수 없다" in user or mode_body:        # 다시 물음: 선언을 바꾸지 않는 답
            ln = line_with(user, "return g_nBase + nVal;")
            if ln is not None:
                return block(ln, ln.replace("return g_nBase + nVal;", "return g_nBase + nVal + 0;"))
            return "NO_CHANGE"
        out = []
        ln = line_with(user, "int Calc(int nVal)")
        if ln is not None and "int Calc(int nVal);" not in ln:
            out.append(block(ln, ln.replace("int Calc(int nVal)", "int Calc(int nVal, int nMode)")))
        ln = line_with(user, "int CApi(int nCx)")
        if ln is not None:
            out.append(block(ln, ln.replace("int CApi(int nCx)", "int CApi(int nCx, int nMode)")))
        return "\n".join(out) or "NO_CHANGE"
    return ans


def a_cpp_task_only(user):
    return "[코드 조각] 파일 Src/A.cpp" in user


m = Mock(imp_answer())
rr = run("rep", pk1, m, ask=[ASK], only=["Src/A.cpp"])
m.close()
check("report(기본): 머리를 바꾼 수정을 받고, impact.md 에 영향받는 곳(헤더의 선언, B.cpp 의 호출)과 함께 적음",
      rr["summary"] and rr["summary"]["mode"] == "report" and "int Calc(int nVal, int nMode)" in (changed(rr, "Src/A.cpp") or "")
      and "| Src/A.cpp:5 |" in rr["impact"] and "함수 머리 | Calc |" in rr["impact"] and "2곳(파일 2개: Src/B.cpp, Src/Calc.h)" in rr["impact"]
      and "받음(보고만)" in rr["impact"])
check("report: 보고서에 영향도 요약 줄", "### 수정의 영향도와 수정 뒤 검사" in rr["report"] and "영향도(report)" in rr["report"])

m = Mock(imp_answer())
rl = run("lim", pk1, m, ask=[ASK], only=["Src/A.cpp"], impact="limit")
m.close()
retry_p = [p for p in m.prompts if "선언을 바꿀 수 없다" in p]
check("limit: 다른 곳이 쓰는 선언을 바꾼 수정은 받지 않고 사유를 붙여 다시 물음. 선언을 바꾸지 않은 답을 받음",
      retry_p and "함수 머리 Calc(5줄)의 선언을 바꿀 수 없다" in retry_p[0] and "다른 곳 2곳(파일 2개)이 이 선언을 쓴다" in retry_p[0]
      and "int Calc(int nVal)\n" in (changed(rl, "Src/A.cpp") or "") and "return g_nBase + nVal + 0;" in (changed(rl, "Src/A.cpp") or "")
      and "기각(limit)" in rl["impact"])
check("limit: extern \"C\" 함수의 머리 변경도 막음(패키지 밖에서 쓰는 인터페이스)",
      "int CApi(int nCx)\n" in (changed(rl, "Src/A.cpp") or "") and "패키지 밖에서 쓰는 인터페이스" in rl["impact"])

m = Mock(imp_answer())
rp = run("prop", pk1, m, ask=[ASK], only=["Src/*"], impact="propagate")
m.close()
a2, b2, h2 = changed(rp, "Src/A.cpp"), changed(rp, "Src/B.cpp"), changed(rp, "Src/Calc.h")
check("propagate: 처음 수정(정의의 머리)과 영향받는 곳(헤더의 선언, 다른 파일의 호출)을 함께 고침",
      a2 and "int Calc(int nVal, int nMode)" in a2 and h2 and "int Calc(int nVal, int nMode);" in h2 and b2 and "Calc(5, 0)" in b2
      and "받음, 전파(변경 묶음 #" in rp["impact"] and "| 받음 |" in rp["impact"])
check("propagate: 전파 물음에 바뀐 선언의 전후가 지침으로 붙음",
      any("IMPACT-" in p and "함수 머리 Calc(Src/A.cpp:5)의 선언이 바뀌었다. 전: int Calc(int nVal) / 후: int Calc(int nVal, int nMode)" in p for p in m.prompts))
check("propagate: extern \"C\" 는 전파하지 않고 막음", a2 and "int CApi(int nCx)\n" in a2)
if HAVE_GXX:
    o0 = build_run("p0", {"Calc.h": CALC_H, "A.cpp": A_CPP, "B.cpp": B_CPP}, ["A.cpp", "B.cpp"])
    o1 = build_run("p1", {"Calc.h": h2 or "", "A.cpp": a2 or "", "B.cpp": b2 or ""}, ["A.cpp", "B.cpp"])
    check("propagate: 전파한 결과가 g++ 로 컴파일되고 실행 출력이 원본과 같음", o0 == "8 2\n" and o1 == o0)
    if o1 != o0:
        print(o0, "\n----\n", o1)

m = Mock(imp_answer(fail_site="call"))
rf = run("propfail", pk1, m, ask=[ASK], only=["Src/*"], impact="propagate")
m.close()
check("propagate: 영향받는 곳 하나(B.cpp 의 호출)를 못 고치면 처음 수정과 다른 전파(헤더)까지 모두 되돌리고 처음 수정을 수동 검토로",
      "int Calc(int nVal, int nMode)" not in (changed(rf, "Src/A.cpp") or "") and changed(rf, "Src/Calc.h") is None and changed(rf, "Src/B.cpp") is None
      and any("영향 전파 실패로 수정을 넣지 않음(변경 묶음 #" in x["note"] for x in rf["manual"]) and "실패: 전파 작업 1건을 고치지 못함" in rf["impact"])

m = Mock(imp_answer())
ro = run("propout", pk1, m, ask=[ASK], only=["Src/A.cpp"], impact="propagate")
m.close()
check("propagate: 수정 대상을 --only Src/A.cpp 로 고정해도, 사이드이펙트가 난 범위 밖 파일(헤더, B.cpp)의 영향받는 줄은 고침",
      "int Calc(int nVal, int nMode)" in (changed(ro, "Src/A.cpp") or "") and "int Calc(int nVal, int nMode);" in (changed(ro, "Src/Calc.h") or "")
      and "Calc(5, 0)" in (changed(ro, "Src/B.cpp") or ""))
check("propagate: 범위 밖인데 영향 전파로 바꾼 파일을 impact.md 와 보고서에 따로 적고, 그 파일의 다른 탐지 결과는 처리하지 않음",
      "## 처리 범위(--only) 밖인데 영향 전파로 바꾼 파일" in ro["impact"] and "- `Src/B.cpp`" in ro["impact"] and "- `Src/Calc.h`" in ro["impact"]
      and "처리 범위 밖인데 영향 전파로 바꾼 파일 2개" in ro["report"]
      and not any(e["origin"] == "rule" and e["path"] in ("Src/B.cpp", "Src/Calc.h") for e in ro["edits"]))

m = Mock(imp_answer(fail_site="extra"))
rx = run("propextra", pk1, m, ask=[ASK], only=["Src/*"], impact="propagate")
m.close()
check("propagate: 전파 작업이 영향받는 줄 밖(같은 조각의 return r;)까지 고치면 그 블록만 받지 않음(원래 코드의 뜻을 지킨다)",
      "Calc(5, 0)" in (changed(rx, "Src/B.cpp") or "") and "return r + 1;" not in (changed(rx, "Src/B.cpp") or ""))

G_CPP = """int g_nBase = 3;
int UseG()
{
    return g_nBase;
}
int Other()
{
    int g_nBase = 7;
    return g_nBase;
}
int Other2(int g_nBase)
{
    return g_nBase;
}
"""
pkg_g = make_pkg("SHADOW", (("Src/G.cpp", G_CPP),))
ctxg = V._make_ctx(V._selftest_ns(os.path.join(work, "shadow"), pkg_g, "", from_vs="2008", no_compile=True, no_llm=True, until="S1"))
try:
    V.run_pipeline(ctxg, [s for s, _n in V.STAGES])
    dg = V.get_doc(ctxg, "Src/G.cpp")
    chg = V._iface_change(dg.text, dg.struct, dg.get_blocks(), 0, len("int g_nBase = 3;"), "long g_nBase = 3;")
    evg = V._impact_eval(ctxg, chg, "Src/G.cpp", dg.text, dg.get_blocks(), [], [(0, 16)])
finally:
    ctxg.store.close()
    V._SINK.close()
check("사이드이펙트 판정: 같은 이름의 지역 변수·인자(Other, Other2)는 영향받는 곳으로 세지 않고, 전역을 쓰는 곳(UseG)만 셈",
      chg and chg["kind"] == "var" and [s["fn"] for s in evg["sites"]] == ["UseG"])

# ---------------------------------------------------------------- 5. 수정 뒤 컴파일 검사와 재시도(고정)
PAD = "".join("// 사이 줄 %d\n" % i for i in range(40))
P_CPP = """#include <string.h>

static int Helper(int a)
{
    return a * 2;
}

int RunA(char* szOut)
{
    strcpy(szOut, "A");
    return Helper(1);
}
""" + PAD + """
int RunB(char* szOut)
{
    strcpy(szOut, "B");
    return Helper(2);
}
"""
pk2 = make_pkg("POST", (("Src/P.cpp", P_CPP),))
ASK2 = "strcpy 를 고친다"


def post_answer(always_bad):
    state = {"n": 0}

    def ans(user):
        if "[요청 원문]" in user:
            return ask_json(["strcpy"], ASK2)
        if "[검토할 변경]" in user:
            out = []
            for k, chunk in re.findall(r"(?ms)^R(\d+) \(.*?\n변경 후:\n(.*?)(?=^R\d+ \(|\n\n\[코드\])", user):
                out.append("R%s: %s" % (k, "ERROR 선언되지 않은 이름 BadCopy" if "BadCopy" in chunk else
                                        ("ERROR 규칙 수정 지적" if "RULEFLAG" in chunk else "OK")))
            return "\n".join(out) or "R1: OK"
        out = []
        ln = line_with(user, 'strcpy(szOut, "A");')
        if ln is not None:
            if always_bad or "검사에서 문제가 나왔다" not in user:
                out.append(block(ln, ln.replace('strcpy(szOut, "A");', 'BadCopy(szOut, "A");')))
            else:
                out.append(block(ln, ln.replace('strcpy(szOut, "A");', 'strncpy(szOut, "A", 2);')))
        ln = line_with(user, 'strcpy(szOut, "B");')
        if ln is not None:
            out.append(block(ln, ln.replace('strcpy(szOut, "B");', 'strncpy(szOut, "B", 2);')))
        return "\n".join(out) or "NO_CHANGE"
    return ans


if HAVE_GXX:
    fake_tools(True)
    try:
        m = Mock(post_answer(False))
        rc = run("clretry", pk2, m, ask=[ASK2], no_compile=False)
        m.close()
        p2 = changed(rc, "Src/P.cpp") or ""
        fb = [p for p in m.prompts if "검사에서 문제가 나왔다" in p]
        check("컴파일 사전 검사(고정): 병합 결과의 새 오류(BadCopy 미선언)를 그 수정에 붙여 다시 물음. 물음에 받지 않은 이전 수정과 오류, 뜻을 지키라는 조건이 붙음",
              rc["grade"] == "나" and fb and "컴파일 " in fb[0] and "BadCopy" in fb[0]
              and '이전 수정: strcpy(szOut, "A");  ->  BadCopy(szOut, "A");' in fb[0] and "원래 코드의 동작과 지침에 없는 줄은 바꾸지 않는다" in fb[0])
        check("재시도로 고친 수정이 들어가고 '재시도로 고침' 표시. 같은 파일의 다른 수정(RunB)은 다시 묻지 않음",
              'strncpy(szOut, "A", 2);' in p2 and 'strncpy(szOut, "B", 2);' in p2 and "BadCopy" not in p2
              and any("재시도로 고침" in (e["note"] or "") for e in rc["edits"] if e["status"] == "verified")
              and sum(1 for p in m.prompts if 'strcpy(szOut, "B");' in p and "[검토할 변경]" not in p) == 1
              and rc["summary"]["post"]["retried"] == 1 and rc["summary"]["post"]["retry_ok"] == 1)
        m = Mock(post_answer(True))
        rc2 = run("clfail", pk2, m, ask=[ASK2], no_compile=False)
        m.close()
        p3 = changed(rc2, "Src/P.cpp") or ""
        check("재시도 뒤에도 걸리면 그 수정을 빼고 수동 검토로(재시도는 1회까지). 다른 수정은 남음",
              "BadCopy" not in p3 and 'strcpy(szOut, "A");' in p3 and 'strncpy(szOut, "B", 2);' in p3
              and any("수정 뒤 검사 실패(재시도 뒤에도 검사에서 걸림" in x["note"] for x in rc2["manual"])
              and sum(1 for p in m.prompts if "검사에서 문제가 나왔다" in p) == 1 and rc2["summary"]["post"]["failed"] == 1)
    finally:
        fake_tools(False)
else:
    print("[건너뜀] g++ 가 없어 컴파일 사전 검사의 시험은 하지 않음")

# ---------------------------------------------------------------- 6. --post-check true(컴파일할 수 없는 환경)의 sLLM 재검토
Q_CPP = P_CPP.replace('#include <string.h>\n', '#include <string.h>\n#include <stdio.h>\n#define RULEFLAG "d"\n') + """
int Fmt(char* s, int n)
{
    return sprintf(s, "%"RULEFLAG, n);
}
"""
Q_CPP = Q_CPP.replace(PAD, "")                             # 재검토 시험은 한 작업에 모아 본다
pk3 = make_pkg("REV", (("Src/Q.cpp", Q_CPP),))
m = Mock(post_answer(False))
rv0 = run("rev0", pk3, m, ask=[ASK2])
n_rev0 = sum(1 for p in m.prompts if "[검토할 변경]" in p)
m.close()
check("--post-check false(기본): 컴파일할 수 없어도 재검토하지 않음(지금과 같음). 걸릴 수정이 그대로 들어감",
      n_rev0 == 0 and "BadCopy" in (changed(rv0, "Src/Q.cpp") or ""))
m = Mock(post_answer(False))
rv = run("rev1", pk3, m, ask=[ASK2], post_check="true")
m.close()
q2 = changed(rv, "Src/Q.cpp") or ""
revs = [p for p in m.prompts if "[검토할 변경]" in p]
check("--post-check true: 수정 범위 모두(sLLM 수정과 규칙 수정)를 재검토에 보냄", revs and any("sLLM 수정" in p for p in revs) and any("규칙 수정" in p for p in revs))
check("재검토가 지적한 sLLM 수정은 다시 고치게 하고 고친 답을 받음", "BadCopy" not in q2 and 'strncpy(szOut, "A", 2);' in q2
      and any("sLLM 재검토: 선언되지 않은 이름 BadCopy" in p for p in m.prompts if "검사에서 문제가 나왔다" in p))
check("재검토가 지적한 규칙 수정은 넣은 채 수동 검토로(규칙은 다시 시킬 수 없다)",
      '"%" RULEFLAG' in q2 and any("규칙(요청사항) 수정은 넣었고, 수정 뒤 검사에서 문제가 지적됨" in x["note"] for x in rv["manual"])
      and rv["summary"]["post"]["rule_flag"] == 1)
check("재검토 결과가 impact.md 와 보고서에 남음", "sLLM 재검토(--post-check true): 1파일" in rv["impact"] and "--post-check true" in rv["report"])

# ---------------------------------------------------------------- 7. 서버가 바빠 멈춘 전파와 재처리
# (0.15.0) 호출 예산(--max-calls)을 없앴다. 세 번째 호출부터 서버가 바쁘다고 답하게 해 전파를 대기로 남긴다
_ans, _busy = imp_answer(), {"on": True, "n": 0}


def _busy_after3(user):
    _busy["n"] += 1
    return ("busy",) if _busy["on"] and _busy["n"] > 3 else _ans(user)


m = Mock(_busy_after3)
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "res"), pk1, m.url, from_vs="2008", no_compile=True, max_parallel=1,
                                 ask=[ASK], only=["Src/*"], impact="propagate"))
ctx.cfg["llm"]["busy_retries"] = 0
try:
    code1 = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    run_dir = ctx.run_dir
    held = ctx.store.one("SELECT COUNT(*) FROM edits WHERE status='held'")
finally:
    ctx.store.close()
    V._SINK.close()
a_mid = changed({"run": run_dir}, "Src/A.cpp")
n_mid = len(m.prompts)
lst = os.path.join(run_dir, "out", "retry_list.md")              # (0.14.0) 이어서 실행 대신 재처리: 모든 주제에 '예'
txt = open(lst, encoding="utf-8").read().replace("- 다시: \n", "- 다시: 예\n")
open(lst, "w", encoding="utf-8").write(txt)
_busy["on"] = False
ns = V._selftest_ns(os.path.join(work, "res"), None, m.url, max_parallel=1, retry=run_dir)
ctx = V._make_ctx(ns)
try:
    code2 = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    run_dir2 = ctx.run_dir
finally:
    ctx.store.close()
    V._SINK.close()
m.close()
a_end, b_end, h_end = changed({"run": run_dir2}, "Src/A.cpp"), changed({"run": run_dir2}, "Src/B.cpp"), changed({"run": run_dir2}, "Src/Calc.h")
check("재처리(0.14.0): 서버가 바빠 전파가 멈추면(종료 코드 4) 처음 수정도 이번 결과에 넣지 않고(held), 그 주제(F1)를 고른 --retry 에서 전파를 마치고 함께 넣음",
      code1 == 4 and (held >= 1 or a_mid is None) and (a_mid is None or "nMode" not in a_mid) and code2 in (0, 1)
      and a_end and "int Calc(int nVal, int nMode)" in a_end and b_end and "Calc(5, 0)" in b_end and h_end and "int Calc(int nVal, int nMode);" in h_end
      and len(m.prompts) > n_mid)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
