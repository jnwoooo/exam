"""0.14.0: 재처리(--retry)와 43~45(한 줄 함수의 본문 수정, 실행 폴더 겹침, 두 프로젝트가 함께 싣는 소스)

사용: python test_v140.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


# =========================================================== 1. 기준 실행: 여러 가지 실패
SRC = """#include <stdio.h>
#include <string.h>
static int Calc(int v) { return v * 2; }
void ReadOk(void)
{
    char a1[16];
    gets(a1);
    puts(a1);
}
// 채움 0
// 채움 1
// 채움 2
// 채움 3
// 채움 4
// 채움 5
// 채움 6
// 채움 7
// 채움 8
// 채움 9
// 채움 10
// 채움 11
// 채움 12
// 채움 13
// 채움 14
// 채움 15
// 채움 16
// 채움 17
// 채움 18
// 채움 19
// 채움 20
// 채움 21
// 채움 22
// 채움 23
// 채움 24
// 채움 25
// 채움 26
// 채움 27
// 채움 28
// 채움 29
// 채움 30
// 채움 31
// 채움 32
// 채움 33
// 채움 34
// 채움 35
// 채움 36
// 채움 37
// 채움 38
// 채움 39
// 채움 40
// 채움 41
// 채움 42
// 채움 43
// 채움 44
// 채움 45
// 채움 46
// 채움 47
// 채움 48
// 채움 49
// 채움 50
// 채움 51
// 채움 52
// 채움 53
// 채움 54
// 채움 55
// 채움 56
// 채움 57
// 채움 58
// 채움 59
void ReadBad(void)
{
    char b1[16];
    gets(b1);
    puts(b1);
}
int UseCalc(int a)
{
    return Calc(a) + 1;
}
"""
INTENT_OK = {"type": "modify", "instruction": "Calc 함수에 int nMode 인자를 추가하고 호출은 0 을 넘긴다", "names": ["Calc"], "words": [], "construct": "any", "files": []}
INTENT_BAD = {"type": "modify", "instruction": "Calcc 함수에 int nMode 인자를 추가한다", "names": ["Calcc"], "words": [], "construct": "any", "files": []}


def ans_mixed(user):
    if "[요청 원문]" in user:
        return json.dumps({"intents": [INTENT_OK if "Calc 함수" in user.split("[요청 원문]")[1][:200] else INTENT_BAD]}, ensure_ascii=False)
    out = []
    code = code_of(user)
    for ln in code.split("\n"):
        if ln.strip() not in targets(user):
            continue
        if "gets(a1)" in ln:
            out.append(block(ln, ln.replace("gets(a1)", "fgets(a1, sizeof(a1), stdin)")))
        elif "gets(b1)" in ln:
            if "[재처리: 사람의 코멘트]" in user:              # 코멘트가 있을 때만 고친다
                out.append(block(ln, ln.replace("gets(b1)", "fgets(b1, sizeof(b1), stdin)")))
            else:
                return "이 줄은 고칠 수 없습니다"                 # 형식에 맞지 않는 답 -> sLLM 수정 실패(F2)
        elif "static int Calc(int v)" in ln:
            out.append(block(ln, ln.replace("static int Calc(int v)", "static int Calc(int v, int nMode)")))
        elif "Calc(a)" in ln:
            out.append(block(ln, ln.replace("Calc(a)", "Calc(a, 0)")))
    return "\n".join(out) or "NO_CHANGE"


pkg = make_pkg("RT", (("Src/A.cpp", SRC),))
m = Mock(ans_mixed)
base = run("base", pkg, m, ask=["Calcc 함수에 int nMode 인자를 추가해 주세요"], compat_llm=3)
n_base = len(m.prompts)
tp, lst = topics(base)
a0 = changed(base, "Src/A.cpp") or ""
print("기준", base["code"], n_base, tp)
t_f2, t_f5 = topic_of(base, "R-T3-GETS-REMOVED"), topic_of(base, "ASK-1")
check("목록: 끝난 실행의 out/retry_list.md 에 실패 주제가 오름(F2 규칙, F5 요청). 고친 곳(ReadOk)은 오르지 않음",
      t_f2 and t_f5 and "F2" in tp[t_f2] and "F5" in tp[t_f5] and "Src/A.cpp:7," not in lst and "Src/A.cpp:7\n" not in lst and re.search(r"Src/A\.cpp:7[0-9]", lst))
check("목록: 쓰는 법, 원래 요청, 사유, 다시·코멘트 칸이 있음",
      "- 다시: " in lst and "- 코멘트: " in lst and "- 원래 요청: Calcc 함수에" in lst and "- 사유: " in lst and "vupdate run --retry" in lst)
check("기준 결과: ReadOk 는 고치고 ReadBad 는 그대로", "fgets(a1, sizeof(a1), stdin)" in a0 and "gets(b1);" in a0)
check("보고서와 끝 로그에 재처리 목록 안내", "retry_list.md" in base["report"] and "재처리 목록:" in base["log"])

# =========================================================== 2. 확인함만: 호출 없음, 결과 같음, 다음 목록에서 빠짐
n0 = len(m.prompts)
r1 = retry("r1", base["run"], m) if mark(base["run"], {t_f5: ("확인함", "")}) else None
tp1, lst1 = topics(r1)
check("확인함만 적은 재처리: sLLM 호출 0, 결과 파일이 기준과 같음, 새 폴더(_r1)", len(m.prompts) == n0 and changed(r1, "Src/A.cpp") == a0
      and r1["run"].endswith("_r1") and os.path.isdir(base["run"]))
check("확인함 주제는 다음 목록에서 빠지고, 고르지 않은 F2 주제는 남음", "ASK-1" not in lst1 and any("F2" in v for v in tp1.values()))
check("기준 폴더는 바뀌지 않음(재처리 폴더가 따로)", not os.path.isdir(os.path.join(base["run"], "out", "retry_result")) and runs_of(base["run"]) == [os.path.basename(base["run"]), os.path.basename(base["run"]) + "_r1"])

# =========================================================== 3. F2 를 코멘트와 함께: 그 곳만 다시 묻고 고침
n0 = len(m.prompts)
mark(base["run"], {t_f5: ("", ""), t_f2: ("예", "fgets 로 바꾸고 크기는 sizeof(b1) 을 쓴다")})
r2 = retry("r2", base["run"], m)
asked = m.prompts[n0:]
a2 = changed(r2, "Src/A.cpp") or ""
check("F2 재처리: 고른 곳의 물음에만 코멘트와 지난번 실패 사유가 붙음(1회)",
      len(asked) == 1 and "[재처리: 사람의 코멘트] fgets 로 바꾸고" in asked[0] and "[재처리: 지난번에 이 곳이 실패한 까닭]" in asked[0] and "gets(b1)" in asked[0])
check("F2 재처리: ReadBad 를 고치고 ReadOk 의 수정은 그대로", "fgets(b1, sizeof(b1), stdin)" in a2 and "fgets(a1, sizeof(a1), stdin)" in a2)
check("F2 재처리: 보고서의 재처리 결과에 '고침', 다음 목록에서 그 주제가 빠짐",
      "## 재처리" in r2["report"] and "고침" in r2["report"].split("## 재처리")[1].split("## 8")[0] and "R-T3-GETS-REMOVED" not in topics(r2)[1])
check("F2 재처리: 이어 쓰기 폴더 이름(_r2)", r2["run"].endswith("_r2"))

# =========================================================== 4. F5 를 바꾼 요청문으로
n0 = len(m.prompts)
mark(base["run"], {t_f2: ("", ""), t_f5: ("예", "Calc 함수에 int nMode 인자를 추가하고 호출하는 곳은 0 을 넘기도록 맞춰 주세요")})
r3 = retry("r3", base["run"], m)
a3 = changed(r3, "Src/A.cpp") or ""
asked = m.prompts[n0:]
check("F5 재처리: 바꾼 요청문으로 의미 분석을 다시 묻고 대상을 찾아 고침",
      any("[요청 원문]" in p and "Calc 함수에 int nMode" in p for p in asked) and "static int Calc(int v, int nMode)" in a3 and "Calc(a, 0)" in a3)
check("F5 재처리: 다른 결과(ReadOk 수정)는 그대로, 고르지 않은 F2 는 그대로 실패", "fgets(a1, sizeof(a1), stdin)" in a3 and "gets(b1);" in a3)
plan3 = open(os.path.join(r3["run"], "out", "ask_plan.json"), encoding="utf-8").read()
check("F5 재처리: ask_plan.json 의 그 요청이 바뀐 요청문의 분석으로 바뀜", "Calc 함수에 int nMode" in plan3)

# =========================================================== 5. 재처리의 재처리, 코멘트 옮기기
mark(r1["run"], {topic_of(r1, "R-T3-GETS-REMOVED"): ("", "다음에 해 볼 메모")})
x = topic_of(r1, "R-T3-GETS-REMOVED")
mark(r1["run"], {x: ("확인함", "다음에 해 볼 메모")})
r4 = retry("r4", r1["run"], m)
check("재처리의 재처리: 기준 폴더 이름 줄기를 이어 새 번호(_r4)", r4["run"].endswith("_r4"))
check("확인함이 쌓임: 두 번 확인한 주제가 모두 빠지고 목록이 비면 '다시 처리할 실패가 없다'", "다시 처리할 실패가 없다" in topics(r4)[1])
mark(base["run"], {t_f2: ("", "메모만 적음"), t_f5: ("확인함", "")})
r5 = retry("r5", base["run"], m)
check("코멘트 옮기기: '예'로 고르지 않은 주제의 코멘트가 다음 목록에 남음", "- 코멘트: 메모만 적음" in topics(r5)[1])

# =========================================================== 6. 입력 오류(새 폴더를 만들지 않는다)
before = runs_of(base["run"])
lp = os.path.join(work, "bad_list.md")
mark(base["run"], {t_f2: ("글쎄", "")}, lp)
e1 = retry_err(base["run"], retry_list=lp)
t = open(os.path.join(base["run"], "out", "retry_list.md"), encoding="utf-8").read()
open(lp, "w", encoding="utf-8").write(t.replace("### %s" % t_f2, "### T-099"))
e2 = retry_err(base["run"], retry_list=lp)
mark(base["run"], {t_f2: ("예", "가" * 501)}, lp)
e3 = retry_err(base["run"], retry_list=lp)
mark(base["run"], {t_f2: ("", ""), t_f5: ("", "")}, lp)
e4 = retry_err(base["run"], retry_list=lp)
mark(base["run"], {t_f5: ("예", "")}, lp)
e5 = retry_err(base["run"], retry_list=lp)
print("오류", e1, e2, e3, e4, e5, sep="\n  ")
check("입력 오류: '- 다시:' 값이 틀리면 줄 번호와 함께 멈춤", e1 and "줄" in e1 and "글쎄" in e1)
check("입력 오류: 기준 실행에 없는 주제 번호", e2 and "T-099" in e2)
check("입력 오류: 코멘트가 500자를 넘음", e3 and "501자" in e3)
check("입력 오류: 고른 주제가 없음, F5 를 코멘트 없이 고름(같은 결과라 하지 않음)", e4 and "고른 주제가 없습니다" in e4 and e5 and "고른 주제가 없습니다" in e5)
dry = run("dry", pkg, None, dry_run=True)
e6 = retry_err(dry["run"])
un = os.path.join(work, "unfinished")
shutil.copytree(base["run"], un)
con = __import__("sqlite3").connect(os.path.join(un, "state.db"))
con.execute("UPDATE meta SET value=? WHERE key='failed_stage'", (json.dumps("S7"),))
con.commit()
con.close()
e7 = retry_err(un)
old = os.path.join(work, "oldver")
shutil.copytree(base["run"], old)
info = json.load(open(os.path.join(old, "run.json"), encoding="utf-8"))
info["version"] = "0.13.1"
json.dump(info, open(os.path.join(old, "run.json"), "w", encoding="utf-8"))
e8 = retry_err(old)
print("  ", e6, e7, e8, sep="\n  ")
check("입력 오류: 탐지만 한 실행, 끝나지 않은 실행, 다른 판의 실행은 재처리하지 않음",
      e6 and "--dry-run" in e6 and e7 and "끝나지 않은 실행" in e7 and e8 and "0.13.1" in e8)
check("입력 오류: 어느 경우에도 새 폴더를 만들지 않음", runs_of(base["run"]) == before)

# =========================================================== 7. 옵션: 바꿀 수 있는 것만 바뀜, 원본이 바뀌면 알림
mark(base["run"], {t_f2: ("", ""), t_f5: ("확인함", "")})
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), (SRC + "// 사람이 고침\n").replace("\n", "\r\n").encode("cp949"))
before6 = runs_of(base["run"])
e6 = retry_err(base["run"], compat_llm=1, ask=["다른 요청"], fix_level="1")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), SRC.replace("\n", "\r\n").encode("cp949"))
check("원본 변경: 스냅샷을 지운 끝난 실행은 원본에서 다시 만드는데, 원본이 바뀌었으면 재처리하지 않고 바뀐 파일을 알림(새 폴더 없음)",
      e6 and "원본 패키지가 기준 실행 뒤에 바뀌어 재처리할 수 없습니다" in e6 and "Src/A.cpp" in e6 and runs_of(base["run"]) == before6)
r6 = retry("r6", base["run"], m, compat_llm=1, ask=["다른 요청"], fix_level="1")
o6 = json.load(open(os.path.join(r6["run"], "run.json"), encoding="utf-8"))["opts"]
check("옵션: --compat-llm 은 기준 값으로 되돌리고 알림, --ask 는 쓰지 않는다고 알림, --fix-level 은 바뀜(0.15.0)",
      o6["compat_llm"] == 3 and o6["fix_level"] == 1 and o6["impact"] == "limit" and "compat_llm 를 바꿀 수 없습니다" in r6["log"] and "--ask 를 쓰지 않습니다" in r6["log"])
check("원본에서 다시 만든 스냅샷으로 재처리함(실행이 끝나 새 폴더의 snapshot, work 도 지움)",
      r6["code"] in (V.EXIT_OK, V.EXIT_REVIEW) and not os.path.isdir(os.path.join(r6["run"], "snapshot")) and not os.path.isdir(os.path.join(r6["run"], "work")))
m.close()

# =========================================================== 8. F1(보내지 못함): 예산으로 남은 것만 보냄
SRC2 = "#include <stdio.h>\n" + "".join("void R%d(void)\n{\n    char b%d[8];\n    gets(b%d);\n}\n%s" % (k, k, k, "".join("// 채움 %d\n" % i for i in range(60)))
                                        for k in range(4))       # 함수 사이를 띄워 작업이 함수마다 따로 생기게


def fix_all(user):
    out = []
    for ln in code_of(user).split("\n"):
        if ln.strip() in targets(user) and "gets(" in ln:
            v = re.search(r"gets\((\w+)\)", ln).group(1)
            out.append(block(ln, ln.replace("gets(%s)" % v, "fgets(%s, sizeof(%s), stdin)" % (v, v))))
    return "\n".join(out) or "NO_CHANGE"


m = Mock(fix_all)
full = run("full", make_pkg("F1A", (("Src/B.cpp", SRC2),)), m, compat_llm=3)
n_full = len(m.prompts)
m.close()
m = Mock(fix_all)
pk = make_pkg("F1B", (("Src/B.cpp", SRC2),))
b1 = run("b1", pk, m, compat_llm=3, max_calls=1)
t1 = topic_of(b1, "R-T3-GETS-REMOVED")
check("F1: 예산으로 남은 작업이 '보내지 못함' 주제로 오름(종료 코드 4)", b1["code"] == 4 and t1 and "F1" in topics(b1)[0][t1])
mark(b1["run"], {t1: ("예", "")})
rb = retry("rb", b1["run"], m)
print("F1", n_full, len(m.prompts), rb["code"])
check("F1 재처리: 남은 것만 보내 끊지 않은 실행과 같은 결과, 호출 합계도 같음(코멘트가 없으면 물음을 바꾸지 않음)",
      changed(rb, "Src/B.cpp") == changed(full, "Src/B.cpp") and len(m.prompts) == n_full and rb["code"] in (0, 1))
m.close()

# =========================================================== 9. 컴파일 결과 다시 쓰기, 45 프로젝트마다 컴파일
def vcx(srcs, incs):
    it = "\n".join('    <ClCompile Include="%s" />' % s.replace("/", "\\") for s in srcs)
    return ("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<Project DefaultTargets=\"Build\" ToolsVersion=\"12.0\" xmlns=\"http://schemas.microsoft.com/developer/msbuild/2003\">\n"
            "  <ItemGroup Label=\"ProjectConfigurations\">\n    <ProjectConfiguration Include=\"Release|Win32\"><Configuration>Release</Configuration><Platform>Win32</Platform></ProjectConfiguration>\n  </ItemGroup>\n"
            "  <PropertyGroup Condition=\"'$(Configuration)|$(Platform)'=='Release|Win32'\" Label=\"Configuration\"><PlatformToolset>v120</PlatformToolset></PropertyGroup>\n"
            "  <ItemDefinitionGroup Condition=\"'$(Configuration)|$(Platform)'=='Release|Win32'\"><ClCompile><AdditionalIncludeDirectories>%s;%%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories></ClCompile></ItemDefinitionGroup>\n"
            "  <ItemGroup>\n%s\n  </ItemGroup>\n</Project>\n" % (incs, it))


USE = """#include <stdio.h>
#include "Cfg.h"
void ReadCfg(void)
{
    char c1[16];
    gets(c1);
    puts(c1);
}
"""
FILES45 = (("Shared/Use.cpp", USE), ("MesApp/Inc/Cfg.h", "#pragma once\n#define CFG_N 16\n"), ("PlcApp/Inc/Cfg.h", "#pragma once\n#define CFG_X 1\n"),
           ("MesApp/Src/M.cpp", "int M(void) { return 1; }\n"), ("PlcApp/Src/P.cpp", "int P(void) { return 2; }\n"),
           ("MesApp/MesApp.vcxproj", vcx(["Src/M.cpp", "../Shared/Use.cpp"], ".\\Inc")), ("PlcApp/PlcApp.vcxproj", vcx(["Src/P.cpp", "../Shared/Use.cpp"], ".\\Inc")))


def fix_cfg(user):
    out = []
    for ln in code_of(user).split("\n"):
        if ln.strip() in targets(user) and "gets(c1)" in ln:
            n = "sizeof(c1)" if "[재처리: 사람의 코멘트]" in user else "CFG_N"   # CFG_N 은 MesApp 의 Cfg.h 에만 있다
            out.append(block(ln, ln.replace("gets(c1)", "fgets(c1, %s, stdin)" % n)))
    return "\n".join(out) or "NO_CHANGE"


if HAVE_GXX:
    fake_tools(True)
    try:
        m = Mock(fix_cfg)
        p45 = make_pkg("P45", FILES45)
        CL["n"] = 0
        c45 = run("c45", p45, m, compat_llm=3, no_compile=False)
        n_cl_base = CL["n"]
        u45 = changed(c45, "Shared/Use.cpp") or ""
        logs = glob.glob(os.path.join(c45["run"], "logs", "compile", "*", "*@PlcApp.log"))
        print("45", u45[-120:], manual_notes(c45)[:300], n_cl_base, logs[:2])
        check("45: 두 프로젝트가 함께 싣는 소스의 수정을 다른 프로젝트(PlcApp)의 설정으로도 컴파일해, 거기서만 나는 오류(CFG_N 없음)로 받지 않음",
              "CFG_N" not in u45 and "gets(c1);" in (u45 or USE) and logs and "PlcApp" in manual_notes(c45))
        tc = topic_of(c45, "R-T3-GETS-REMOVED")
        mark(c45["run"], {tc: ("예", "크기는 sizeof(c1) 로 준다")})
        CL["n"] = 0
        r45 = retry("r45", c45["run"], m)
        u45r = changed(r45, "Shared/Use.cpp") or ""
        reuse = sum(open(p, encoding="utf-8", errors="replace").read().startswith("(같은 입력의 컴파일 결과를 다시 씀)")
                    for p in glob.glob(os.path.join(r45["run"], "logs", "compile", "*", "*.log")))
        print("45 재처리", u45r[-120:], CL["n"], reuse)
        check("45 재처리: 코멘트로 고친 수정은 두 프로젝트의 설정 모두에서 컴파일되어 받음", "fgets(c1, sizeof(c1), stdin)" in u45r)
        check("재처리: 같은 입력의 컴파일 결과(원본 컴파일 등)를 다시 써서 컴파일 횟수가 줄어듦", reuse >= 1 and CL["n"] < n_cl_base + 4)
        m.close()
    finally:
        fake_tools(False)
d1 = V._selftest_ns(work, None, "")
st45 = V.Store(os.path.join(c45["run"], "state.db")) if HAVE_GXX else None
if st45:
    ctx45 = V.Ctx()
    ctx45.store, ctx45.package = st45, p45
    check("45: 공용 소스가 두 프로젝트에 모두 속함", V._file_projects(ctx45, "Shared/Use.cpp") == frozenset(["MesApp/MesApp.vcxproj", "PlcApp/PlcApp.vcxproj"]))
    st45.close()

# =========================================================== 10. 43 한 줄 함수, 44 실행 폴더
T = "int ToolMain() { char b[8]; LogLine(\"t\"); return 0; }"
text = "#include \"Log.h\"\n" + T + "\n"
s0 = text.index("LogLine(")
blocks = V.find_blocks(V.mask_preprocessor(V.mask_code(text)[0])) if hasattr(V, "find_blocks") else None
line_s = text.index("int ToolMain")
after = T.replace('LogLine("t")', 'LogLine("t", __LINE__)')
ds, de = V._diff_span(text, line_s, line_s + len(T), after)
check("43: 수정 전후의 실제로 다른 글 범위(_diff_span)는 본문 안의 호출 자리", text[ds:de] == ")" or (s0 < ds < text.index("return")))
par = os.path.join(work, "dirs")
got = []
ths = [threading.Thread(target=lambda: got.append(V._new_run_dir(par, "20261129_120000"))) for _k in range(8)]
for x in ths:
    x.start()
for x in ths:
    x.join()
check("44: 같은 이름·같은 초에 동시에 만든 실행 폴더 8개가 모두 다름", len(set(got)) == 8 and all(os.path.isdir(g) for g in got))

LOGH = "#pragma once\nvoid LogLine(const char* pMsg);\n"
LOGC = '#include <stdio.h>\n#include "Log.h"\nvoid LogLine(const char* pMsg)\n{\n    puts(pMsg);\n}\n'
TOOLC = '#include "Log.h"\n' + T + "\n"
K = {"type": "modify", "instruction": "LogLine 에 int nLine 인자를 추가한다", "names": ["LogLine"], "words": [], "construct": "any", "files": ["Src/Log.h", "Src/Log.cpp"]}
m = Mock(ans_factory(K, [(r"LogLine\(const char\* pMsg\)", "LogLine(const char* pMsg, int nLine)")], [(r'LogLine\("t"\)', 'LogLine("t", __LINE__)')]))
r43 = run("r43", make_pkg("P43", (("Src/Log.h", LOGH), ("Src/Log.cpp", LOGC), ("Src/Tool.cpp", TOOLC))), m, ask=["LogLine 에 int nLine 인자를 추가해 주세요"], impact="propagate")
m.close()
t43 = changed(r43, "Src/Tool.cpp") or ""
print("43", t43, manual_notes(r43)[:300])
check("43: 한 줄 함수 안의 호출만 고친 전파 수정을 함수 머리 변경으로 보지 않아 요청 전체가 들어감",
      'LogLine("t", __LINE__)' in t43 and "LogLine(const char* pMsg, int nLine)" in (changed(r43, "Src/Log.h") or "") and "함수 머리 ToolMain" not in r43["log"])

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
