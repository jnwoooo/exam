"""수정 뒤 검사(고정)의 빈 곳 점검: 헤더 수정, 재시도 중 형식 오류, 재시도의 NO_CHANGE, 다른 함수에 난 오류

사용: python test_v110_post.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 모의 서버, 컴파일러는 cl 대신 g++ -fsyntax-only 를 끼운 것이다(실제 cl, 실제 sLLM 으로는 확인되지 않음).
"""
import json, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW210 = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 21, 0)   # (0.21.0) 대상 줄과 관계없는 줄을 바꾼 블록은 받지 않는다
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




# ================================================================ 수정 뒤 검사의 빈 곳 점검
PAD = "".join("// 사이 줄 %d\n" % i for i in range(40))
ASK = "strcpy 를 고친다"

# A. 헤더만 고친 sLLM 수정: 헤더는 직접 컴파일하지 않으므로, 헤더를 include 하는 소스로 검사해야 한다
H_H = """#ifndef H_H
#define H_H
#include <string.h>
inline int PutH(char* s)
{
    strcpy(s, "H");
    return 1;
}
#endif
"""
H_CPP = """#include "H.h"

int UseH(char* s)
{
    return PutH(s) + 1;
}
"""
# D. 함수 머리를 바꾼 수정: 오류는 같은 파일의 다른 함수(호출하는 줄)에 난다(수정 가까이도, 같은 함수 안도 아니다)
D_CPP = """#include <string.h>

int RunD(char* szOut)
{
    strcpy(szOut, "D");
    return 1;
}
""" + PAD + """
int CallD()
{
    char b[8];
    return RunD(b);
}
"""


def ans_factory(mode):
    st = {"retry_seen": 0}

    def ans(user):
        if "[요청 원문]" in user:
            return ask_json(["strcpy"], ASK)
        if "[검토할 변경]" in user:
            return "R1: OK"
        retry = "검사에서 문제가 나왔다" in user
        if retry:
            st["retry_seen"] += 1
        for tgt in ('strcpy(s, "H");', 'strcpy(szOut, "D");'):
            ln = line_with(user, tgt)
            if ln is None:
                continue
            arg = "s" if "(s," in tgt else "szOut"
            lit = tgt.split('"')[1]
            if mode == "head":                                   # D: 머리를 바꾸고(호출이 깨짐), 재시도에서는 머리를 두고 고친다
                head = line_with(user, "int RunD(char* szOut)")
                if not retry:
                    return block(head, head.replace("char* szOut)", "char* szOut, size_t n)")) + "\n" + block(ln, ln.replace(tgt, 'strncpy(szOut, "D", n);'))
                return block(ln, ln.replace(tgt, 'strncpy(szOut, "D", 2);'))
            if not retry:
                return block(ln, ln.replace(tgt, 'BadCopy(%s, "%s");' % (arg, lit)))
            if mode == "nochange":
                return "NO_CHANGE"
            if mode == "badblock" and st["retry_seen"] == 1:      # 재시도 첫 답은 형식이 틀린 블록(SEARCH 가 코드에 없다)
                return block("    this line is not in code;", "    x;")
            return block(ln, ln.replace(tgt, 'strncpy(%s, "%s", 2);' % (arg, lit)))
        return "NO_CHANGE"
    return ans


if not HAVE_GXX:
    print("[건너뜀] g++ 가 없음")
    sys.exit(0)
fake_tools(True)
try:
    pkA = make_pkg("HDR", (("Src/H.h", H_H), ("Src/H.cpp", H_CPP)))
    m = Mock(ans_factory("ok"))
    ra = run("hdr", pkA, m, ask=[ASK], no_compile=False)
    m.close()
    h2 = changed(ra, "Src/H.h") or ""
    fb = [p for p in m.prompts if "검사에서 문제가 나왔다" in p]
    print("A prompts", len(m.prompts), "retry", len(fb), "grade", ra["grade"])
    check("A. 헤더만 고친 sLLM 수정도 그 헤더를 include 하는 소스로 컴파일해 오류를 잡고 다시 고치게 함",
          fb and "BadCopy" in fb[0] and "BadCopy" not in h2 and 'strncpy(s, "H", 2);' in h2)

    pkB = make_pkg("BB", (("Src/H.h", H_H), ("Src/H.cpp", H_CPP)))
    m = Mock(ans_factory("badblock"))
    rb = run("badblock", pkB, m, ask=[ASK], no_compile=False)
    m.close()
    fb = [p for p in m.prompts if "[이전 응답이 기각된 이유]" in p and "PutH" in p]
    print("B", len(fb), [("검사에서 문제가 나왔다" in p, "SEARCH" in p.split("[이전 응답이 기각된 이유]")[1][:400]) for p in fb])
    check("B. 재시도의 답이 형식 오류로 한 번 더 물을 때도 수정 뒤 검사의 오류와 뜻을 지키라는 조건이 물음에 남음",
          len(fb) >= 2 and all("검사에서 문제가 나왔다" in p and "BadCopy" in p for p in fb[1:]))

    pkC = make_pkg("NC", (("Src/H.h", H_H), ("Src/H.cpp", H_CPP)))
    m = Mock(ans_factory("nochange"))
    rcc = run("nochange", pkC, m, ask=[ASK], no_compile=False)
    m.close()
    print("C manual", rcc["manual"])
    check("C. 재시도에 '고치지 않음'(NO_CHANGE)으로 답하면 건너뜀이 아니라 수동 검토로(첫 수정이 검사에서 걸렸다는 사유와 함께)",
          any("수정 뒤 검사" in (x["note"] or "") for x in rcc["manual"]))

    pkD = make_pkg("HEAD", (("Src/D.cpp", D_CPP),))
    m = Mock(ans_factory("head"))
    rd = run("head", pkD, m, ask=[ASK], no_compile=False)
    m.close()
    d2 = changed(rd, "Src/D.cpp") or ""
    fb = [p for p in m.prompts if "검사에서 문제가 나왔다" in p]
    print("D retry", len(fb), "log loose:", re.findall(r".*붙이지 못한.*", rd["impact"]))
    check("D. 머리를 바꿔 다른 함수의 호출 줄에 난 오류도 그 수정에 붙여 다시 고치게 함",
          fb and "size_t n" not in d2 and 'strncpy(szOut, "D", 2);' in d2)
    # E. 재시도도 걸리면: 헤더의 수정을 빼고 수동 검토로. 검증 단계도 헤더를 include 하는 소스로 컴파일한다(헤더는 L2 로 끝나지 않는다)
    def ans_bad(user):
        if "[요청 원문]" in user:
            return ask_json(["strcpy"], ASK)
        ln = line_with(user, 'strcpy(s, "H");')
        return block(ln, ln.replace('strcpy(s, "H");', 'BadCopy(s, "H");')) if ln else "NO_CHANGE"
    pkE = make_pkg("HE", (("Src/H.h", H_H), ("Src/H.cpp", H_CPP)))
    m = Mock(ans_bad)
    re_ = run("hdrfail", pkE, m, ask=[ASK], no_compile=False)
    m.close()
    h3 = changed(re_, "Src/H.h")
    print("E", h3 is None, [x["note"][:60] for x in re_["manual"]])
    check("E. 헤더 수정이 재시도 뒤에도 걸리면 빼고 수동 검토로(고장 난 헤더가 결과에 나가지 않음)",
          (h3 is None or "BadCopy" not in h3) and any("재시도 뒤에도 검사에서 걸림" in (x["note"] or "") for x in re_["manual"]))
    # F. 헤더의 함수 머리를 바꿔, 고치지 않은 소스의 호출이 깨짐: 사이드이펙트라 재시도하지 않고(report) 적어 둔다. propagate 면 호출을 고쳐 통과
    def ans_head(user):
        if "[요청 원문]" in user:
            return ask_json(["strcpy"], ASK)
        if "IMPACT" in user or "선언에 맞춘다" in user or "맞출 것이 없으면" in user:
            ln = line_with(user, "PutH(s)")
            return block(ln, ln.replace("PutH(s)", "PutH(s, 2)")) if ln else "NO_CHANGE"
        ln = line_with(user, 'strcpy(s, "H");')
        hd = line_with(user, "inline int PutH(char* s)")
        if ln and hd:
            return block(hd, hd.replace("char* s)", "char* s, size_t n)")) + "\n" + block(ln, ln.replace('strcpy(s, "H");', 'strncpy(s, "H", n);'))
        return "NO_CHANGE"
    pkF = make_pkg("HF", (("Src/H.h", H_H), ("Src/H.cpp", H_CPP)))
    m = Mock(ans_head)
    rf = run("side", pkF, m, ask=[ASK], no_compile=False)
    m.close()
    print("F", [l for l in rf["impact"].splitlines() if "H.cpp" in l][:3], len([p for p in m.prompts if "검사에서 문제가 나왔다" in p]))
    check("F. report: 고치지 않은 소스에 난 오류는 재시도하지 않고 impact.md 의 '고치지 않은 파일에 난 새 컴파일 오류'에 적음. "
          "0.12.1 부터 빌드 환경에서는 검증 단계가 그 헤더 변경을 빼서 결과가 그대로 빌드되게 함(H-35)",
          not [p for p in m.prompts if "검사에서 문제가 나왔다" in p] and "고치지 않은 파일에 난 새 컴파일 오류" in rf["impact"]
          and "size_t n" not in (changed(rf, "Src/H.h") or ""))
    vl = [l for l in rf["log"].splitlines() if "Src/H.h: 변경됨" in l]
    vd = [l for l in rf["report"].splitlines() if "다른 파일에 난 새 오류" in l]
    print("E2", vl, len(vd))
    vf = [l for l in rf["log"].splitlines() if "Src/H.h: 검증 불합격(L3" in l]
    check("E2. 검증 단계: 헤더의 수정도 include 하는 소스로 컴파일해 L3 로 확인(전에는 L2 까지). 0.12.1: 고치지 않은 소스 H.cpp 의 새 오류로 불합격",
          bool(vf))
    m = Mock(ans_head)
    rf2 = run("side2", pkF, m, ask=[ASK], no_compile=False, impact="propagate")
    m.close()
    print("F2", (changed(rf2, "Src/H.cpp") or "")[:200], rf2["summary"]["post"])
    check("F2. propagate: 호출을 함께 고쳐 컴파일 사전 검사를 통과(사이드이펙트 오류 없음)",
          "PutH(s, 2)" in (changed(rf2, "Src/H.cpp") or "") and "고치지 않은 파일에 난 새 컴파일 오류" not in rf2["impact"])
    # G. 같은 함수 안에 규칙 수정과 sLLM 수정. 오류는 sLLM 수정이 냈고 둘 어느 쪽의 앞뒤 1줄도 아니다:
    #    전에는 둘 다에 붙어 규칙 수정이 수동 검토로 갔다. 이제는 하나씩 빼고 다시 컴파일해 sLLM 수정에만 붙인다
    G_CPP = """#include <string.h>
int strcpy_s(char* d, unsigned long n, const char* s);

int RunG(char* szOut)
{
    char b[8];
    strcpy(b, "x");
    int len = 8;
    strcpy(szOut, "A");
    int a1 = 1;
    int a2 = 2;
    return a1 + a2 + len + b[0];
}
"""

    def ans_g(user):
        if "[요청 원문]" in user:
            return ask_json(["strcpy"], ASK)
        ln = line_with(user, 'strcpy(szOut, "A");')
        l0 = line_with(user, "int len = 8;")
        if not ln or not l0:
            return "NO_CHANGE"
        if "검사에서 문제가 나왔다" in user:
            return block(ln, ln.replace('strcpy(szOut, "A");', 'strncpy(szOut, "A", 2);'))
        if NEW210:                                            # (0.21.0) 대상 줄과 관계없는 줄(int len = 8;)을 바꾼 블록은 검사 전에 받지 않는다:
            # 대상 줄만 바꾸되 뒤의 선언(int a2 = 2;)과 부딪히는 선언을 끼워 넣는다(오류는 두 수정 어느 쪽의 앞뒤 1줄도 아닌 11줄에 난다)
            return block(ln, ln.replace('strcpy(szOut, "A");', 'strncpy(szOut, "A", 2); const char* a2 = "2";'))
        return block(l0 + "\n" + ln, l0.replace("int len = 8;", 'const char* len = "8";') + "\n" + ln.replace('strcpy(szOut, "A");', 'strncpy(szOut, "A", 2);'))   # len 의 타입을 바꾼다(뒤의 return 에서 오류)
    pkG = make_pkg("GG", (("Src/G.cpp", G_CPP),))
    keep = V.ISOLATE_MAX_COMPILES
    V.ISOLATE_MAX_COMPILES = 0                                # 대조: 원인 가리기를 끄면 예전처럼 둘 다에 붙는다
    m = Mock(ans_g)
    rg0 = run("isolate0", pkG, m, ask=[ASK], no_compile=False)
    m.close()
    V.ISOLATE_MAX_COMPILES = keep
    check("G0. 대조(원인 가리기 끔): 오류가 규칙 수정에도 붙어 멀쩡한 규칙 수정이 수동 검토로 감",
          rg0["summary"]["post"]["rule_flag"] == 1 and any("수정 뒤 검사에서 문제가 지적됨" in (x["note"] or "") for x in rg0["manual"]))
    m = Mock(ans_g)
    rg = run("isolate", pkG, m, ask=[ASK], no_compile=False)
    m.close()
    g2 = changed(rg, "Src/G.cpp") or ""
    fb = [p for p in m.prompts if "검사에서 문제가 나왔다" in p]
    rule_e = [e for e in rg["edits"] if e["origin"] == "rule"]
    print("G", rule_e and (rule_e[0]["after"], rule_e[0]["status"], rule_e[0]["note"]), len(fb), rg["summary"]["post"].get("isolate_fixed"),
          rg["summary"]["post"].get("isolate_runs"), [x["note"][:50] for x in rg["manual"]])
    check("G. 원인 후보가 둘(규칙 수정, sLLM 수정)인 오류: 하나씩 빼고 다시 컴파일해 sLLM 수정에만 붙임. 규칙 수정은 수동 검토로 가지 않음",
          rule_e and fb and "int len = 8;" in g2 and 'strncpy(szOut, "A", 2);' in g2
          and not any("수정 뒤 검사에서 문제가 지적됨" in (x["note"] or "") for x in rg["manual"])
          and rg["summary"]["post"]["rule_flag"] == 0 and rg["summary"]["post"]["isolate_fixed"] >= 1)
    # H. 후보가 하나인데 틀린 경우: sLLM 수정이 RunH 의 머리를 바꿔 CallH 의 호출이 깨짐. CallH 에는 규칙 수정만 있다(같은 함수 단계가 규칙 수정만 고른다)
    H_CPP = """#include <string.h>
int strcpy_s(char* d, unsigned long n, const char* s);

int RunH(char* szOut)
{
    strcpy(szOut, "H");
    return 1;
}
""" + PAD + """
int CallH()
{
    char b[8];
    strcpy(b, "x");
    int a1 = 1;
    int a2 = 2;
    return RunH(b) + a1 + a2;
}
"""

    def ans_h(user):
        if "[요청 원문]" in user:
            return ask_json(["strcpy"], ASK)
        ln = line_with(user, 'strcpy(szOut, "H");')
        hd = line_with(user, "int RunH(char* szOut)")
        if not ln or not hd:
            return "NO_CHANGE"
        if "검사에서 문제가 나왔다" in user:
            return block(ln, ln.replace('strcpy(szOut, "H");', 'strncpy(szOut, "H", 2);'))
        return block(hd, hd.replace("char* szOut)", "char* szOut, size_t n)")) + "\n" + block(ln, ln.replace('strcpy(szOut, "H");', 'strncpy(szOut, "H", n);'))
    pkH = make_pkg("HH", (("Src/H.cpp", H_CPP),))
    m = Mock(ans_h)
    rh = run("single", pkH, m, ask=[ASK], no_compile=False)
    m.close()
    hh = changed(rh, "Src/H.cpp") or ""
    print("H", rh["summary"]["post"], [x["note"][:60] for x in rh["manual"]])
    check("H. 후보가 하나뿐인데 원인이 아니면(빼도 오류가 남음) 버리고, 오류가 가리키는 이름으로 진짜 원인(sLLM 수정)을 찾아 다시 고치게 함",
          [p for p in m.prompts if "검사에서 문제가 나왔다" in p] and "size_t n" not in hh and 'strncpy(szOut, "H", 2);' in hh
          and rh["summary"]["post"]["rule_flag"] == 0 and "strcpy_s(b" in hh)
finally:
    fake_tools(False)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
