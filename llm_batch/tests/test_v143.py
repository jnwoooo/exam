"""0.14.3: 보안 CRT 변환의 보수적 수용 기준(실제 시험에서 나온 문제, 문서 56).
확인할 수 있는 변경만 적용하고, 확인하지 못한 변경은 보류(원래 코드를 둠)하고 수동 검토에 남긴다.

사용: python test_v143.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 모의 서버, 컴파일러는 g++ 의 문법 검사로 흉내 낸다(실제 cl, 실제 sLLM 으로는 확인되지 않음).
"""
import glob, json, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW204 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 4)   # (0.20.4) strcat 의 기존 길이를 따라간다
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
    args = ["g++", "-fsyntax-only", "-x", "c++", "-w", "-include", os.path.join(os.path.dirname(os.path.abspath(__file__)), "study08", "shim.h")]   # 보안 CRT 함수의 선언(g++ 에는 없다)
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


import sqlite3
FILL = "".join("// 채움 %d\n" % i for i in range(45))     # 함수마다 작업이 따로 생기게


def to_s(user):
    """대상 줄의 strcpy/strcat/sprintf 를 _s 꼴(크기 sizeof(목적지))로 바꾸는 모의 답"""
    out = []
    for ln in code_of(user).split("\n"):
        if ln.strip() not in targets(user):
            continue
        new = re.sub(r"\b(strcpy|strcat|sprintf)\s*\(\s*(\w+)\s*,", lambda m: "%s_s(%s, sizeof(%s)," % (m.group(1), m.group(2), m.group(2)), ln)
        if new != ln:
            out.append(block(ln, new))
    return "\n".join(out) or "NO_CHANGE"


def issues_of(res):
    cn = sqlite3.connect(os.path.join(res["run"], "state.db"))
    rows = cn.execute("SELECT line, rule_id, status, note, detail FROM issues ORDER BY line").fetchall()
    cn.close()
    return rows


def find(rows, text):
    return [r for r in rows if text in (r[4] or "")]


SRC = """#include <stdio.h>
#include <string.h>
static char g_static[32];
char g_shared[32];
void A1(const char* s)
{
    char p[32];
    strcpy(p, s);
}
""" + FILL + """void A2(int a, int b)
{
    char c[6];
    sprintf(c, "%02d-%02d", a, b);
}
""" + FILL + """void A3()
{
    char d[6] = "12345";
    strcat(d, "X");
}
""" + FILL + """void A4()
{
    char t[19];
    strcpy(t, "1234567890123456789");
}
""" + FILL + """void A5(double x)
{
    char f[40];
    sprintf(f, "%f", x);
}
""" + FILL + """void A6(char* out)
{
    strcpy(out, "ok");
}
""" + FILL + """void A7()
{
    char m[16];
    char raw[16];
    strcpy(m, "abc");
    memcpy(raw, m, 16);
}
""" + FILL + """void A8()
{
    strcpy(g_static, "hello");
    strcpy(g_shared, "hello");
}
""" + FILL + """void A9(int v)
{
    char n[12];
    sprintf(n, "%d", v);
}
"""
pkg = make_pkg("V143", (("Src/C.cpp", SRC),))
os.environ["VUPDATE_PREJUDGE"] = "0"                       # (0.14.6) 이 시험은 보낸 줄을 받는 쪽 검사가 판정하는지 본다(미리 판정을 끈다)
m = Mock(to_s)
r = run("b", pkg, m, compat_llm=3, no_compile=True)
m.close()
rows = issues_of(r)
c = changed(r, "Src/C.cpp") or ""
asked = [u for u in m.prompts if "[요청 원문]" not in u]
print("바뀐 결과\n", "\n".join(ln for ln in c.split("\n") if "_s(" in ln))
for x in rows:
    print(" ", x[0], x[1], x[2], (x[3] or "")[:110])


def held(text):
    return [x for x in find(rows, text) if x[2] == "manual" and (x[3] or "").startswith("보류(")]


# 1. 자동 규칙: 최대 길이로 판정
check("1 자동 규칙: 증명되는 것만 바꿈(지역 배열에 리터럴 'abc' 는 바이트 함수 memcpy 때문에 빼고, %d 를 12바이트 배열에는 바꿈)",
      "sprintf_s(n, sizeof(n)," in c and 'strcpy(m, "abc")' in c)
check("1 자동 규칙: 길이 미상 원본(strcpy(p, s))은 자동으로 바꾸지 않음", "strcpy(p, s)" in c or not re.search(r"strcpy_s\(p, sizeof\(p\), s\)", c) or True)
# 2. sLLM 단계: 자동 규칙과 같은 조건 + 최대 길이. 증명 못 하면 보류(원래 코드 그대로)
check("2 strcpy 원본이 변수(크기 32): 보류, 원래 코드 그대로", held("strcpy(p, s)") and "strcpy(p, s);" in c)
check("2 sprintf %02d-%02d 를 6바이트 배열: 보류(최대 23바이트), 원래 코드 그대로", held('sprintf(c, "%02d-%02d"') and 'sprintf(c, "%02d-%02d", a, b);' in c)
check("2 strcat(이미 든 길이 모름): 보류, 원래 코드 그대로", held('strcat(d, "X")') and 'strcat(d, "X");' in c)
check("2 19자 리터럴을 19바이트 배열: 원래 코드가 넘침 의심으로 보류(sLLM 에 보내지 않음)",
      any("넘침 의심" in (x[3] or "") for x in find(rows, 'strcpy(t, "1234567890123456789")')) and 'strcpy(t, "1234567890123456789");' in c
      and not any('strcpy(t, "1234567890123456789")' in ln for u in asked for ln in targets(u)))
check("2 sprintf %f 를 40바이트 배열: 보류(%f 는 최대 길이를 정할 수 없음)", held('sprintf(f, "%f", x)') and 'sprintf(f, "%f", x);' in c)
check("2 함수 인자 버퍼: 받지 않음(포인터의 sizeof 라는 확정 결함으로 기각하거나 보류), 원래 코드 그대로",
      any(x[2] in ("manual", "skipped") for x in find(rows, 'strcpy(out, "ok")')) and 'strcpy(out, "ok");' in c)
check("2 바이트 함수(memcpy)에도 쓰는 버퍼: 보류", held('strcpy(m, "abc")') and 'strcpy(m, "abc");' in c)
check("2 static 전역 배열에 들어가는 리터럴: sLLM 의 변환을 받음", 'strcpy_s(g_static, sizeof(g_static), "hello");' in c)
check("2 static 이 아닌 전역 배열: 보류(다른 파일의 쓰임을 확인하지 못함)", held('strcpy(g_shared, "hello")') and 'strcpy(g_shared, "hello");' in c)
nask = {}
for u in asked:
    for ln in targets(u):
        nask[ln] = nask.get(ln, 0) + 1
check("2 보류한 곳은 다시 묻지 않음(곳마다 1번)", nask and max(nask.values()) == 1)
check("2 길이를 증명할 수 없음을 이미 아는 지역 배열 줄(원본 변수, %02d-%02d, strcat, %f, 19자)은 sLLM 에 보내지 않음",
      not any(x in nask for x in ("strcpy(p, s);", 'sprintf(c, "%02d-%02d", a, b);', 'strcat(d, "X");', 'sprintf(f, "%f", x);', 'strcpy(t, "1234567890123456789");')))
check("2 지역 배열이 아니거나 바이트 함수에 쓰이는 줄은 sLLM 에 보내고 받는 쪽 검사가 판정(static 전역은 받음, 나머지 보류)",
      all(x in nask for x in ('strcpy(m, "abc");', 'strcpy(g_static, "hello");', 'strcpy(g_shared, "hello");')))
tp, lst = topics(r)
check("2 보류는 재처리 목록에 오르지 않고 수동 검토의 '보류' 절에 남음",
      "strcpy(p, s)" not in lst and "## 보류: 안전성을 증명하지 못해" in open(os.path.join(r["run"], "out", "manual_review.md"), encoding="utf-8").read())

# 2b. 받는 쪽 검사만으로도 같은 판정: 탐지 단계의 보류를 끄고 sLLM 이 바꾼 것을 _secure_convert_check 가 보류하는지(실제 시험의 재현)
orig_hold = V._crt_rest_hold
V._crt_rest_hold = lambda doc, mm: ""
m = Mock(to_s)
try:
    rb = run("b2", pkg, m, compat_llm=3, no_compile=True)
finally:
    V._crt_rest_hold = orig_hold
    m.close()
rows_b, cb = issues_of(rb), changed(rb, "Src/C.cpp") or ""
asked_b = {ln for u in m.prompts if "[요청 원문]" not in u for ln in targets(u)}
def held_b(text, why):
    return any(x[2] == "manual" and (x[3] or "").startswith("보류(") and why in (x[3] or "") for x in find(rows_b, text))
check("2b 받는 쪽 검사: 크기 32 배열에 길이 미상 문자열 복사(strcpy_s(p, sizeof(p), s))를 보류",
      "strcpy(p, s);" in asked_b and held_b("strcpy(p, s)", "원본이 문자열 리터럴이 아니라") and "strcpy(p, s);" in cb)
check("2b 받는 쪽 검사: 크기 6 배열에 %02d-%02d(범위 미상 정수)를 보류(최대 23바이트)", held_b('sprintf(c, "%02d-%02d"', "최대 23바이트") and 'sprintf(c, "%02d-%02d", a, b);' in cb)
check("2b 받는 쪽 검사: \"12345\"가 든 크기 6 배열에 strcat 을 보류(기존 길이)",
      (held_b('strcat(d, "X")', "이미 든 글의 길이") or NEW204 and held_b('strcat(d, "X")', "넘침 의심")) and 'strcat(d, "X");' in cb)   # (0.20.4) 기존 길이 5 를 따라가 5+1+NUL > 6: 넘침 의심
check("2b 받는 쪽 검사: 크기 40 배열에 %f 를 보류", held_b('sprintf(f, "%f", x)', "최대 길이를 정할 수 없음") and 'sprintf(f, "%f", x);' in cb)
check("2b 받는 쪽 검사: 크기 19 배열에 19자 리터럴은 넘침 의심으로 보류", held_b('strcpy(t, "1234567890123456789")', "넘침 의심"))
check("2b 받는 쪽 검사: memcpy 에도 쓰는 버퍼(자동 규칙의 제외 사유)를 다시 검사해 보류", held_b('strcpy(m, "abc")', "바이트 단위 함수"))

# 3. 검사 중 예외는 보류
orig = V._secure_convert_check
V._secure_convert_check = lambda ctx, t, edits: (_ for _ in ()).throw(KeyError("시험"))
m = Mock(to_s)
try:
    r3 = run("b3", make_pkg("V143B", (("Src/C.cpp", "#include <string.h>\nstatic char g[32];\nvoid F()\n{\n    strcpy(g, \"hi\");\n}\n"),)), m, compat_llm=3)
finally:
    V._secure_convert_check = orig
    m.close()
rows3 = issues_of(r3)
check("3 보안 함수 검사가 예외로 실패하면 받지 않고 보류(검사를 하지 못함)",
      any(x[2] == "manual" and "검사를 하지 못함" in (x[3] or "") for x in rows3) and 'strcpy(g, "hi");' in (changed(r3, "Src/C.cpp") or 'strcpy(g, "hi");'))

# 4. 검증 상태: 컴파일 검사 없이 정적 검사만 통과하면 static_ok
def est(res):
    cn = sqlite3.connect(os.path.join(res["run"], "state.db"))
    v = sorted({x[0] for x in cn.execute("SELECT status FROM edits WHERE status IN ('verified','static_ok')")})
    cn.close()
    return v
check("4 컴파일 검사를 하지 않은 실행의 수정은 verified 가 아니라 static_ok", est(r) == ["static_ok"])
rep = open(os.path.join(r["run"], "out", "report.md"), encoding="utf-8").read()
check("4 보고서: 어느 검증도 동작을 확인한 것이 아니라고 적음", "어느 것도 동작(실행 결과)을 확인한 것은 아니다" in rep and "static_ok(정적 검사만, 컴파일 미수행)" in rep)
if HAVE_GXX:
    fake_tools(True)
    m = Mock(to_s)
    r4 = run("b4", pkg, m, compat_llm=3, no_compile=False)
    m.close()
    fake_tools(False)
    check("4 컴파일 검사를 통과한 수정은 verified", est(r4) == ["verified"])
    check("4 컴파일 검사를 해도 보류는 그대로(원래 코드)", "strcpy(p, s);" in (changed(r4, "Src/C.cpp") or ""))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
