"""0.14.1: 재처리의 물음을 처음 실행에서 고친 뒤의 코드 위에서 만든다(기준 결과를 빼지 않음), 주제마다 diff 함께, 곳마다 그 곳의 실패 사유,
컴파일 결과 기록(include 를 더한 파일).

사용: python test_v141.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 모의 서버, 컴파일러는 g++ 의 문법 검사로 흉내 낸다(실제 cl, 실제 sLLM 으로는 확인되지 않음).
"""
import glob, json, os, re, shutil, subprocess, sys, threading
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
            args.append("-I" + f[2:].strip('"').replace("\\", "/"))     # 프로젝트 파일의 .\\Inc 같은 경로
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








def targets(user):
    return [x.strip() for x in re.findall(r"(?m)^- \d+번째 줄 \[[^\]]+\]: (.*)$", user)]


def ans_factory(intent, decl_map, call_map, refuse=()):
    """요청 작업은 선언·정의 줄만(decl_map), 전파 작업은 호출 줄만(call_map) 고친다. refuse 에 든 파일 이름이 조각에 있으면 전파를 고치지 않는다"""
    def ans(user):
        if "[요청 원문]" in user:
            return json.dumps({"intents": [intent]}, ensure_ascii=False)
        prop = "바뀐 선언에 맞춘다" in user
        if prop and any(r in user for r in refuse):
            return "NO_CHANGE"
        tg, out = targets(user), []
        for ln in code_of(user).split("\n"):
            if ln.strip() not in tg:
                continue
            new = ln
            for a, b in (call_map if prop else decl_map):
                new = re.sub(a, b, new)
            if new != ln:
                out.append(block(ln, new))
        return "\n".join(out) or "NO_CHANGE"
    return ans





def cases(res):
    p = os.path.join(res["run"], "logs", "review_cases.log")
    return open(p, encoding="utf-8").read() if os.path.isfile(p) else None


def manual_notes(res):
    return " ".join("%s:%s %s" % (x["path"], x["line"], x["note"] or "") for x in res["manual"])


def layout_rows(res):
    import sqlite3
    cn = sqlite3.connect(os.path.join(res["run"], "state.db"))
    rows = cn.execute("SELECT path, result, detail FROM verifications WHERE level='배치'").fetchall()
    cn.close()
    return rows




def mark(base, marks, path=None):
    """기준 실행의 retry_list.md 를 고친다. marks: {주제 번호: (다시 값, 코멘트)}. 고친 파일의 경로를 돌려준다"""
    src = os.path.join(base, "out", "retry_list.md")
    out, cur = [], None
    for ln in open(src, encoding="utf-8").read().split("\n"):
        m = re.match(r"^### (T-\d+)", ln)
        if m:
            cur = m.group(1)
        if cur in marks and ln.startswith("- 다시:"):
            ln = "- 다시: %s" % marks[cur][0]
        if cur in marks and ln.startswith("- 코멘트:") and marks[cur][1] is not None:
            ln = "- 코멘트: %s" % marks[cur][1]
        out.append(ln)
    dst = path or src
    open(dst, "w", encoding="utf-8").write("\n".join(out))
    return dst


def topics(res):
    p = os.path.join(res["run"], "out", "retry_list.md")
    t = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return {m.group(1): m.group(2) for m in re.finditer(r"(?m)^### (T-\d+)  \[([^\]]+)\]", t)}, t


def topic_of(res, word):
    """제목에 word 가 든 주제 번호"""
    tp, t = topics(res)
    for m in re.finditer(r"(?m)^### (T-\d+)  \[[^\]]+\]  (.*)$", t):
        if word in m.group(2):
            return m.group(1)
    return None


def retry(tag, base, mock, keep=True, **over):
    """--retry 를 같은 프로세스에서 돌린다(새 실행 폴더). 돌려주는 값은 run() 과 같다.
    (0.14.2) 재처리가 끝나면 기준 폴더의 스냅샷을 지운다(밀어내기). 같은 기준으로 여러 번 시험하려고 keep 이면 스냅샷을 되돌려 둔다"""
    snap, bak = os.path.join(base, "snapshot"), os.path.join(work, "_snap_" + tag)
    if keep and os.path.isdir(snap):
        shutil.rmtree(bak, ignore_errors=True)
        shutil.copytree(snap, bak)
    try:
        return _retry(tag, base, mock, **over)
    finally:
        if keep and os.path.isdir(bak) and not os.path.isdir(snap):
            shutil.move(bak, snap)
        mv = os.path.join(base, V.RETRY_MOVED)
        if keep and os.path.isfile(mv):                         # (0.14.2) 끝난 실행은 스냅샷을 지우므로, 밀어내기 표시만 지워 같은 기준으로 다시 시험한다
            os.remove(mv)


def _retry(tag, base, mock, **over):
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), None, mock.url if mock else "", retry=base, **over))
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"code": code, "run": ctx.run_dir,
               "manual": [dict(r) for r in st.q("SELECT path, line, rule_id, note FROM issues WHERE status='manual' ORDER BY path, line")]}
    finally:
        ctx.store.close()
        V._SINK.close()
    for name, rel in (("log", ("logs", "run.log")), ("report", ("out", "report.md"))):
        p = os.path.join(res["run"], *rel)
        res[name] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return res


def retry_err(base, **over):
    """--retry 가 입력 오류로 멈추는지. 돌려주는 값: 오류 글(멈추지 않으면 None)"""
    try:
        ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "err"), None, "", retry=base, **over))
    except V.UserInputError as e:
        V._SINK.close()
        return str(e)
    ctx.store.close()
    V._SINK.close()
    return None


def runs_of(base):
    parent = os.path.dirname(base)
    return sorted(d for d in os.listdir(parent) if d.startswith(os.path.basename(base)))


# =========================================================== 0.14.1 시험 재료
SRC_A = """#include <stdio.h>
void WriteLog(const char* pMsg) { puts(pMsg); }
void WriteLog(int nLevel, const char* pMsg) { printf("%d %s\\n", nLevel, pMsg); }
static int Calc(int v)
{
    return v * 2;
}
int UseA(int a)
{
    WriteLog("a");
    return Calc(a);
}
"""
SRC_B = """#include <stdio.h>
void WriteLog(const char* pMsg);
int UseB(void)
{
    WriteLog("b");
    return 0;
}
"""
ASK_CALC = "Calc 함수에 int nMode 인자를 추가하고, 호출하는 곳은 0을 넘기도록 맞춰 주세요."
ASK_LOG = "WriteLog 호출에 __LINE__ 인자를 추가해 주세요."
INT_CALC = {"type": "modify", "instruction": "Calc 함수에 int nMode 인자를 추가하고, 호출하는 곳은 0을 넘기도록 맞춘다", "names": ["Calc"],
            "words": [], "construct": "any", "files": []}
INT_LOG = {"type": "modify", "instruction": "WriteLog 호출에 __LINE__ 인자를 추가한다", "names": ["WriteLog"], "words": [], "construct": "call", "files": []}


def intents(user):
    return json.dumps({"intents": [INT_CALC if "Calc 함수에" in user.split("[요청 원문]", 1)[1] else INT_LOG]}, ensure_ascii=False)


def calc_fix(user, out, nmode="int nMode"):
    """Calc 의 선언·호출 대상 줄을 고친 블록을 out 에 더한다"""
    for ln in code_of(user).split("\n"):
        if ln.strip() not in targets(user):
            continue
        if "static int Calc(int v)" in ln:
            out.append(block(ln, ln.replace("Calc(int v)", "Calc(int v, %s)" % nmode)))
        elif "Calc(a)" in ln:
            out.append(block(ln, ln.replace("Calc(a)", "Calc(a, 0)")))


def base_ans(nmode="int nMode", log_a=True):
    def ans(user):
        if "[요청 원문]" in user:
            return intents(user)
        if "UseB" in code_of(user):
            return "이 줄은 고치지 않는 것이 좋겠습니다"             # 형식 오류 -> 수동 검토(F2)
        out = []
        calc_fix(user, out, nmode)
        ln = line_with(user, 'WriteLog("a");')                 # 인자 수가 바뀌어 다른 겹지정에 묶인다 -> 이 블록만 받지 않음(F2)
        if log_a and ln and ln.strip() in targets(user):
            out.append(block(ln, ln.replace('WriteLog("a")', 'WriteLog(__LINE__, "a")')))
        return "\n".join(out) or "NO_CHANGE"
    return ans


def log_fix(user):
    out = []
    for ln in code_of(user).split("\n"):
        if ln.strip() in targets(user) and "WriteLog(" in ln:
            out.append(block(ln, ln + " // 재처리"))
    return "\n".join(out) or "NO_CHANGE"


def mark2(base, tid, again, comment=None, diff=None, raw_diff_line=None, path=None):
    """mark 에 diff 함께 줄을 더한다"""
    p = mark(base, {tid: (again, comment)}, path=path)
    t, cur, out = open(p, encoding="utf-8").read().split("\n"), None, []
    for ln in t:
        m = re.match(r"^### (T-\d+)", ln)
        if m:
            cur = m.group(1)
        if cur == tid and ln.startswith("- diff 함께:"):
            if raw_diff_line is not None:
                ln = raw_diff_line
            elif diff is not None:
                ln = "- diff 함께: %s" % ("예" if diff else "아니오")
        out.append(ln)
    open(p, "w", encoding="utf-8").write("\n".join(out))
    return p


def prompt_of(m, needle):
    return [u for u in m.prompts if "[요청 원문]" not in u and needle in code_of(u)]


pkg = make_pkg("V141", [("Src/A.cpp", SRC_A), ("Src/B.cpp", SRC_B)])
m0 = Mock(base_ans())
b0 = run("base", pkg, m0, ask=[ASK_CALC, ASK_LOG])
m0.close()
A0, B0 = changed(b0, "Src/A.cpp"), changed(b0, "Src/B.cpp")
tlog = topic_of(b0, "WriteLog")
tp0, lst0 = topics(b0)
check("기준: Calc 는 고치고 WriteLog 는 실패(F2 주제), 목록에 '- diff 함께: 아니오'",
      A0 and "Calc(int v, int nMode)" in A0 and "Calc(a, 0)" in A0 and tlog and "F2" in tp0.get(tlog, "") and "- diff 함께: 아니오" in lst0)
BASE = b0["run"]

# ---------------------------------------------------------------- 1. 고친 코드 위에서 다시 묻기: 답이 NO_CHANGE 여도 기준 결과가 남는다
m1 = Mock(lambda u: "NO_CHANGE")
r1 = retry("r1", BASE, m1, retry_list=mark2(BASE, tlog, "예", "WriteLog 는 그대로 두지 말고 고친다", path=os.path.join(work, "l1.md")))
m1.close()
pa, pb = prompt_of(m1, "UseA"), prompt_of(m1, "UseB")
check("1 NO_CHANGE: 고른 두 곳만 1회씩 물음(%d회)" % len(m1.prompts), len(m1.prompts) == 2 and len(pa) == 1 and len(pb) == 1)
check("1 NO_CHANGE: 기준 실행의 Calc 수정이 그대로 남음(A.cpp 결과가 기준과 같음)", changed(r1, "Src/A.cpp") == A0)
check("1 조각: A 는 고친 뒤의 코드(Calc(int v, int nMode))와 '[재처리: 코드 조각]' 안내, Calc 줄은 대상이 아님",
      pa and "static int Calc(int v, int nMode)" in code_of(pa[0]) and "[재처리: 코드 조각]" in pa[0]
      and not any("Calc" in x for x in targets(pa[0])))
check("1 diff 아니오: 바꾼 줄 목록을 붙이지 않음", pa and "[재처리: 처음 실행에서 이 조각에 이미 바꾼 줄]" not in pa[0])
check("1 사유는 곳마다: A 에는 A 의 사유(겹지정)만, B 에는 B 의 사유(형식 오류)만",
      pa and pb and "겹지정" in pa[0] and "형식 오류" not in pa[0]
      and "형식 오류" in pb[0] and "겹지정" not in pb[0])
check("1 사유에 대상 줄 번호(10번째 줄)", pa and re.search(r"이 곳이 실패한 까닭\].*\n- 10번째 줄: ", pa[0]))
check("1 B 는 기준 수정이 없어 '[재처리: 코드 조각]' 안내가 없음", pb and "[재처리: 코드 조각]" not in pb[0])
check("1 보고서: 보낸 조각 '고친 코드'", "| 고친 코드 |" in r1["report"])

# ---------------------------------------------------------------- 2. diff 함께: 예
m2 = Mock(lambda u: "NO_CHANGE")
r2 = retry("r2", BASE, m2, retry_list=mark2(BASE, tlog, "예", "", diff=True, path=os.path.join(work, "l2.md")))
m2.close()
pa = prompt_of(m2, "UseA")
check("2 diff 예: 바꾼 줄(전→후)을 붙임", pa and "[재처리: 처음 실행에서 이 조각에 이미 바꾼 줄]" in pa[0]
      and "전: static int Calc(int v)" in pa[0] and "후: static int Calc(int v, int nMode)" in pa[0]
      and "전:     return Calc(a);" in pa[0] and "후:     return Calc(a, 0);" in pa[0])
check("2 diff 예: 결과는 기준과 같음", changed(r2, "Src/A.cpp") == A0)
tp2, lst2 = topics(r2)
check("2 다음 목록에 diff 함께 '예'가 옮겨짐", "- diff 함께: 예" in lst2)
check("2 보고서: 보낸 조각 '고친 코드 + 바꾼 줄'", "고친 코드 + 바꾼 줄" in r2["report"])

# ---------------------------------------------------------------- 3. 고치는 답: 기준 수정과 새 수정이 함께 들어간다
m3 = Mock(log_fix)
r3 = retry("r3", BASE, m3, retry_list=mark2(BASE, tlog, "예", "", path=os.path.join(work, "l3.md")))
m3.close()
A3, B3 = changed(r3, "Src/A.cpp"), changed(r3, "Src/B.cpp")
check("3 고침: A 에 Calc 수정과 WriteLog 수정이 함께", A3 and "Calc(int v, int nMode)" in A3 and "Calc(a, 0)" in A3 and 'WriteLog("a"); // 재처리' in A3)
check("3 고침: A 의 나머지 줄은 기준과 같음", A3 and A3.replace(" // 재처리", "") == A0)
check("3 고침: B 도 고침", B3 and 'WriteLog("b"); // 재처리' in B3)
tp3, _l = topics(r3)
check("3 고침: 다음 목록에서 그 주제가 빠짐", tlog not in tp3 and "고침(2곳 모두)" in r3["report"])

# ---------------------------------------------------------------- 4. 이미 고친 줄을 건드린 답은 받지 않고 다시 묻는다
st4 = {"n": 0}


def ans4(user):
    if "UseB" in code_of(user):
        return log_fix(user)
    st4["n"] += 1
    if st4["n"] == 1:                                         # 이미 고친 Calc 줄을 다시 고친 답
        ln = line_with(user, "static int Calc(int v, int nMode)")
        return block(ln, ln + " /* 다시 */")
    return log_fix(user)


m4 = Mock(ans4)
r4 = retry("r4", BASE, m4, retry_list=mark2(BASE, tlog, "예", "", path=os.path.join(work, "l4.md")))
m4.close()
pa = prompt_of(m4, "UseA")
A4 = changed(r4, "Src/A.cpp")
check("4 이미 고친 줄을 건드린 답: 받지 않고 사유를 붙여 다시 물음(A 2회)",
      len(pa) == 2 and "이미 고친 줄" in pa[1])
check("4 결과: Calc 는 기준 그대로(/* 다시 */ 없음), WriteLog 는 고침", A4 and "/* 다시 */" not in A4 and 'WriteLog("a"); // 재처리' in A4
      and "Calc(int v, int nMode)" in A4)

# ---------------------------------------------------------------- 5. 목록 입력
e5 = retry_err(BASE, retry_list=mark2(BASE, tlog, "예", "", raw_diff_line="- diff 함께: 모름", path=os.path.join(work, "l5.md")))
check("5 diff 함께 값이 틀리면 줄 번호와 함께 멈춤", e5 and "diff 함께" in e5 and "줄" in e5)
e6 = retry_err(BASE, retry_list=mark2(BASE, tlog, "예", "", raw_diff_line="- diff_trans_yn: true", path=os.path.join(work, "l6.md")))
check("5 diff_trans_yn: true 도 받음", e6 is None)

# ---------------------------------------------------------------- 6. 컴파일 결과 기록: 수정이 include 를 더한 파일도 다시 씀
if HAVE_GXX:
    fake_tools(True)
    SRC_A6 = SRC_A.replace('#include <stdio.h>\nvoid WriteLog(const char* pMsg) { puts(pMsg); }\n'
                           'void WriteLog(int nLevel, const char* pMsg) { printf("%d %s\\n", nLevel, pMsg); }\n', '#include "Log.h"\n')
    pkg6 = make_pkg("V141C", [("Src/A.cpp", SRC_A6), ("Src/B.cpp", SRC_B), ("Src/Log.h", "void WriteLog(const char* pMsg);\n")])
    m6 = Mock(base_ans("size_t nMode", log_a=False))
    b6 = run("base6", pkg6, m6, ask=[ASK_CALC, ASK_LOG], no_compile=False)
    m6.close()
    A6 = changed(b6, "Src/A.cpp") or ""
    t6 = topic_of(b6, "WriteLog")
    CL["n"] = 0
    m7 = Mock(lambda u: "NO_CHANGE")
    r6 = retry("r6", b6["run"], m7, retry_list=mark2(b6["run"], t6, "확인함", None, path=os.path.join(work, "l7.md")))
    m7.close()
    check("6 기준: 수정이 include 를 더함(%s)" % ("stddef.h" if "stddef.h" in A6 else "없음"), "#include <stddef.h>" in A6)
    check("6 확인함만 재처리: 새 컴파일 0회(%d회)" % CL["n"], CL["n"] == 0)
    check("6 결과는 기준과 같음", changed(r6, "Src/A.cpp") == A6)

    # ------------------------------------------------------------ 7. 수정 뒤 검사에서 빠진 곳(F3): 같은 작업의 성공한 수정이 그 곳을 함께 적고 있어도 빼지 않는다
    pkg7 = make_pkg("V141D", [("Src/A.cpp", SRC_A6), ("Src/B.cpp", SRC_B), ("Src/Log.h", "void WriteLog(const char* pMsg);\n")])
    m8 = Mock(base_ans())
    b7 = run("base7", pkg7, m8, ask=[ASK_CALC, ASK_LOG], no_compile=False)
    m8.close()
    A7 = changed(b7, "Src/A.cpp") or ""
    t7 = topic_of(b7, "WriteLog")
    tp7, _l = topics(b7)
    m9 = Mock(lambda u: "NO_CHANGE")
    r7 = retry("r7", b7["run"], m9, retry_list=mark2(b7["run"], t7, "예", "", path=os.path.join(work, "l8.md")))
    m9.close()
    check("7 기준: Calc 는 고치고 WriteLog 는 수정 뒤 검사에서 빠짐(F3)", "Calc(int v, int nMode)" in A7 and t7 and "F3" in tp7.get(t7, ""))
    check("7 F3 재처리(NO_CHANGE): Calc 수정이 그대로 남음(A.cpp 결과가 기준과 같음)", changed(r7, "Src/A.cpp") == A7)
    fake_tools(False)
else:
    check("6 g++ 없음: 건너뜀", True)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
