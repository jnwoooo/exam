"""0.14.6: SQL Server 판 규칙(--from-db/--to-db/--db-compat), 판정의 어긋남 5가지, 호출 최적화, 로그 이름·호출 목록, 실행 옵션 JSON(문서 59)."""
import glob, json, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW221 = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 1)   # (0.22.1) 종료 코드 1 의 뜻이 넓어지고(확인할 수정, 쓰이는 백업 이름 파일), 요청 대상의 미수정은 수동 검토, gets 는 지침의 꼴만 받는다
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


import sqlite3, json, subprocess
FILL = "".join("// 채움 %d\n" % i for i in range(45))


def issues_of(res):
    cn = sqlite3.connect(os.path.join(res["run"], "state.db"))
    rows = cn.execute("SELECT line, rule_id, status, note, detail FROM issues ORDER BY line").fetchall()
    cn.close()
    return rows


def rd(res, *p):
    f = os.path.join(res["run"], "out", *p)
    return open(f, encoding="utf-8").read() if os.path.isfile(f) else ""


def edit_lines(user, fn):
    out = []
    for ln in code_of(user).split("\n"):
        if ln.strip() in targets(user):
            new = fn(ln)
            if new != ln:
                out.append(block(ln, new))
    return "\n".join(out) or "NO_CHANGE"


# ---------------------------------------------------------------- A. SQL Server 판 규칙
SQL = r"""#include <windows.h>
#include <sql.h>
#include <string.h>
const char* g_conn = "Driver={SQL Server Native Client 10.0};Server=db1;Database=mes;Trusted_Connection=yes;";
void Q1(char* q)
{
    strcpy(q, "SELECT a.id, b.nm FROM ta a, tb b WHERE a.k *= b.k");
}
""" + FILL + r"""void Q2(char* q)
{
    strcpy(q, "SELECT k, v FROM t COMPUTE SUM(v)");
}
""" + FILL + r"""int Q3(int nErr)
{
    if (nErr == 8152) return 1;
    return 0;
}
"""


def db_ans(user):
    if "[요청 원문]" in user:
        return "NO_CHANGE"
    return edit_lines(user, lambda l: l.replace("FROM ta a, tb b WHERE a.k *= b.k", "FROM ta a LEFT OUTER JOIN tb b ON a.k = b.k")
                      .replace("nErr == 8152", "(nErr == 8152 || nErr == 2628)"))


pkg = make_pkg("V146DB", (("Src/Db.cpp", SQL),))
m = Mock(db_ans)
r = run("db3", pkg, m, compat_llm=3, from_db="SQL Server 2008", to_db="2025")   # (0.15.0) --db-compat 을 없앴다. DB 규칙도 --compat-llm 을 따른다
m.close()
c, rows, rep_ = changed(r, "Src/Db.cpp") or "", issues_of(r), r["report"]
sent = "\n".join(u for u in m.prompts if "[요청 원문]" not in u)
print("DB 바뀐 줄:", [x for x in c.split("\n") if "ODBC Driver" in x or "OUTER JOIN" in x or "2628" in x])
check("A T2: ODBC 연결 문자열의 SNAC 이름은 (0.16.16) 드라이버 설치를 확인해야 해 바꾸지 않고 수동 검토(바꿀 이름은 사유에)",
      'Driver={ODBC Driver 17 for SQL Server};Server=db1' not in c
      and any(x[1] == "R-T2-DB-ODBC-SNAC" and x[2] == "manual" for x in rows))
check("A T3(--compat-llm 3): 비 ANSI 외부 조인 줄을 지침과 함께 sLLM 에 보내 LEFT OUTER JOIN 으로 받음",
      "비 ANSI 외부 조인 *= 는 LEFT OUTER JOIN" in sent and "FROM ta a LEFT OUTER JOIN tb b ON a.k = b.k" in c)
check("A T3: 잘림 오류 8152 비교에 2628 을 더함(SQL Server 2019, 호환성 수준 150)", "(nErr == 8152 || nErr == 2628)" in c)
check("A 수동: COMPUTE 는 수동 목록(ROLLUP 으로 다시 써야 함)", any(x[1] == "R-T3-DB-COMPUTE" and x[2] == "manual" for x in rows))
check("A DB 규칙도 --compat-llm 을 따름(0.15.0: --db-compat 을 없앴다). 3 이면 sLLM 규칙이 켜지고 수동 짝 규칙은 꺼짐",
      any(x[1] == "R-T3-DB-OUTERJOIN" for x in rows) and not any(x[1] == "R-T3-DB-OUTERJOIN-M" for x in rows))
check("A 보고서: DB 규칙의 처리 단계별 집계가 따로 나옴", "### DB 규칙의 처리 단계별 집계(--compat-llm 3, SQL Server 2008 -> 2025)" in rep_)
check("A 설정: 새 드라이버의 암호화 기본값(R-T0-DB-ENCRYPT)이 프로젝트 설정 안내에 나옴", "Encrypt" in rd(r, "project_settings.md"))

m = Mock(db_ans)
r2 = run("db2", pkg, m, compat_llm=2, from_db="2008", to_db="2025")
m.close()
rows2 = issues_of(r2)
check("A --compat-llm 2: sLLM 을 부르지 않고 외부 조인·8152 는 수동 짝 규칙으로 목록에 올림, SNAC 이름은 수동 검토(0.16.16)",
      len([u for u in m.prompts if "[요청 원문]" not in u]) == 0 and any(x[1] == "R-T3-DB-OUTERJOIN-M" and x[2] == "manual" for x in rows2)
      and any(x[1] == "R-T3-DB-TRUNC2628-M" for x in rows2) and any(x[1] == "R-T2-DB-ODBC-SNAC" and x[2] == "manual" for x in rows2))
env = {"from_vs": 2008, "to_vs": 2022, "compat": 3}
st = lambda rid, f, t, lv=3: V.rule_state(next(x for x in V.RULES if x["id"] == rid), dict(env, db={"from": f, "to": t}, compat=lv))
check("A 판 구간: 2019 -> 2022 는 2012 의 변경(외부 조인)과 2019 의 변경(8152)을 이미 겪은 것으로 끔, SNAC(2022)는 켬",
      not st("R-T3-DB-OUTERJOIN", "2019", "2022")[0] and "이미 겪은" in st("R-T3-DB-TRUNC2628", "2019", "2022")[1]
      and st("R-T2-DB-ODBC-SNAC", "2019", "2022")[0])
check("A 판 구간: Oracle 이나 판을 주지 않으면 SQL Server 판 규칙은 꺼짐(이유를 보임)",
      not st("R-T3-DB-OUTERJOIN", "Oracle 11g", "Oracle 19c")[0] and "SQL Server 2008~2025" in st("R-T3-DB-OUTERJOIN", "", "")[1])
check("A SNAC 수동 규칙은 기계적 규칙이 켜지면 꺼짐(unless)", not st("R-T3-DB-SNAC-ODBC", "2008", "2025", 2)[0] and st("R-T3-DB-SNAC-ODBC", "", "", 2)[0])
check("A 판 읽기: 2008R2, SQL Server 2012, 2025", V.mssql_ver("SQL Server 2008 R2") == 2008.5 and V.mssql_ver("sql server 2012") == 2012 and V.mssql_ver("Oracle 19c") is None)

# ---------------------------------------------------------------- B1. 자동 규칙도 원본의 멤버·전역 배열 크기를 씀
SRC_B1 = """#include <string.h>
#include <stdio.h>
struct REC { char szName[16]; int n; };
static char g_name[12];
void B1(REC* pRec)
{
    char buf[32];
    strcpy(buf, pRec->szName);
    char b2[16];
    sprintf(b2, "[%s]", g_name);
    char sp[8];
    memset(sp, 0x20, sizeof(sp));
    char b3[32];
    strcpy(b3, sp);
}
"""
m = Mock(lambda u: "NO_CHANGE")
rb = run("b1", make_pkg("V146B1", (("Src/B.cpp", SRC_B1),)), m, compat_llm=2)
m.close()
cb = changed(rb, "Src/B.cpp") or ""
check("B1 자동 규칙(2단계): 원본이 구조체 필드 char[16] 이면 최대 15자로 증명해 바꿈(받는 쪽 검사와 같은 판정)", "strcpy_s(buf, sizeof(buf), pRec->szName);" in cb)
check("B1 자동 규칙: %s 의 인자가 static char[12] 이면 [ + 11 + ] 로 증명해 바꿈", 'sprintf_s(b2, sizeof(b2), "[%s]", g_name);' in cb)
check("B1 원본을 0 이 아닌 값으로 채우면(memset(sp, 0x20, …)) 끝에 0 이 없을 수 있어 길이를 모른다고 보고 바꾸지 않음", "strcpy(b3, sp);" in cb)

# ---------------------------------------------------------------- B2·C. 반환값을 쓰는 호출, 미리 판정
SRC_C = """#include <string.h>
#include <stdio.h>
static char g16[16];
void C1(char* pOut, const char* s)
{
    char* r = strcpy(g16, "abc");
    strcpy(pOut, s);
    strcpy(g16, "xyz");
}
"""
m = Mock(lambda u: "NO_CHANGE" if "[요청 원문]" in u else edit_lines(u, lambda l: l.replace('strcpy(g16, "xyz")', 'strcpy_s(g16, sizeof(g16), "xyz")')))
rc = run("c", make_pkg("V146C", (("Src/C.cpp", SRC_C),)), m, compat_llm=3)
m.close()
rows_c, cc = issues_of(rc), changed(rc, "Src/C.cpp") or ""
sent_c = "\n".join(u for u in m.prompts if "[요청 원문]" not in u)
tg_c = {x for u in m.prompts if "[요청 원문]" not in u for x in targets(u)}
ev_c = re.search(r"\[근거: 보안 함수로 바꿀 수 있는지\][^\n]*\n((?:- [^\n]*\n?)+)", sent_c)
print("C 근거:", ev_c and ev_c.group(1))
check("B2 반환값을 쓰는 호출(char* r = strcpy(...))은 [근거]가 '바꿀 수 있다'라 하지 않고, 미리 판정으로 보내지도 않음(설정으로 해결)",
      not any("char* r" in x for x in tg_c) and any(x[2] == "skipped" and "도구가 [근거]로 판정함" in (x[3] or "") for x in rows_c if "char* r" in (x[4] or "")))
check("C 미리 판정: 함수 인자 목적지(strcpy(pOut, s))는 보내지 않고 보류", not any("strcpy(pOut, s)" in x for x in tg_c) and
      any(x[2] == "manual" and (x[3] or "").startswith("보류(") for x in rows_c if "strcpy(pOut, s)" in (x[4] or "")))
check("C 미리 판정: 바꿀 수 있는 줄만 보내 받음", 'strcpy_s(g16, sizeof(g16), "xyz");' in cc and tg_c == {'strcpy(g16, "xyz");'})
check("C 보고서: 도구가 이미 판정해 보내지 않은 수", "도구가 [근거]로 이미 판정해 sLLM 에 보내지 않았다(보류 1, 고칠 대상 아님 1)" in rc["report"])

# ---------------------------------------------------------------- B3. 고칠 수 있는 결함은 한 번 더 묻는다
SRC_D = """#include <string.h>
static char g16[16];
void D1()
{
    strcpy(g16, "abc");
}
"""
nd = {"n": 0}


def ans_d(u):
    if "[요청 원문]" in u:
        return "NO_CHANGE"
    nd["n"] += 1
    if nd["n"] == 1:                                        # 첫 답: 인자 순서가 틀림
        return edit_lines(u, lambda l: l.replace('strcpy(g16, "abc")', 'strcpy_s(g16, "abc", sizeof(g16))'))
    return edit_lines(u, lambda l: l.replace('strcpy(g16, "abc")', 'strcpy_s(g16, sizeof(g16), "abc")'))


m = Mock(ans_d)
rd_ = run("d", make_pkg("V146D", (("Src/D.cpp", SRC_D),)), m, compat_llm=3)
m.close()
check("B3 인자 순서가 틀린 변환: '설정으로 해결'로 끝내지 않고 사유를 붙여 한 번 더 물어 받음(soft_retry=0 이어도)",
      nd["n"] == 2 and 'strcpy_s(g16, sizeof(g16), "abc");' in (changed(rd_, "Src/D.cpp") or "")
      and any("크기 인자는 sizeof(g16) 여야 한다" in u for u in m.prompts))

# ---------------------------------------------------------------- B4. 요청 대상의 사유 없는 NO_CHANGE
SRC_E = """#include <stdio.h>
void WriteLog(const char* p);
void E1(const char* p)
{
    WriteLog(p);
}
"""


def ask_ans(reply2):
    st_ = {"n": 0}

    def f(u):
        if "[요청 원문]" in u:
            return "```json\n%s\n```" % json.dumps({"intents": [{"type": "modify", "instruction": "WriteLog 를 부르기 전에 p 가 NULL 이면 돌아간다",
                                                                  "names": ["WriteLog"], "words": [], "construct": "call", "files": []}]}, ensure_ascii=False)
        st_["n"] += 1
        return "NO_CHANGE" if st_["n"] == 1 else reply2
    return f, st_


f, cnt = ask_ans("NO_CHANGE")
m = Mock(f)
re1 = run("e1", make_pkg("V146E", (("Src/E.cpp", SRC_E),)), m, ask=["WriteLog 를 부르기 전에 NULL 검사를 넣어 줘"])
m.close()
rows_e = issues_of(re1)
check("B4 요청 대상에 사유 없는 NO_CHANGE: 한 번 더 묻고(2회), 또 사유가 없으면 '요청 미충족'(수동)으로 남김(건너뜀이 아님)",
      cnt["n"] == 2 and any(x[2] == "manual" and "요청 미충족" in (x[3] or "") for x in rows_e) and any("요청문의 의도를 [수정 대상 줄]에 적용" in u for u in m.prompts))
f, cnt = ask_ans("NO_CHANGE: 이미 앞줄에서 p 를 검사한다")
m = Mock(f)
re2 = run("e2", make_pkg("V146E", (("Src/E.cpp", SRC_E),)), m, ask=["WriteLog 를 부르기 전에 NULL 검사를 넣어 줘"])
m.close()
if NEW221:                                             # (0.22.1) 까닭이 있어도 건너뜀이 아니라 수동 검토(요청이 이뤄졌는지 도구가 확인하지 못했다)
    check("B4 두 번째 답에 까닭이 있으면(NO_CHANGE: 까닭) 그 까닭과 함께 수동 검토에 올림(맞는지 사람이 확인)",
          any(x[2] == "manual" and "sLLM 이 고치지 않음(NO_CHANGE. 모델의 까닭: 이미 앞줄에서 p 를 검사한다)" in (x[3] or "") for x in issues_of(re2)))
else:
    check("B4 두 번째 답에 까닭이 있으면(NO_CHANGE: 까닭) 그 까닭과 함께 '고치지 않음'으로 받음",
          any(x[2] == "skipped" and "이미 요청대로: 이미 앞줄에서 p 를 검사한다" in (x[3] or "") for x in issues_of(re2)))

# ---------------------------------------------------------------- 로그 이름과 호출 목록
logs = sorted(os.path.basename(x) for x in glob.glob(os.path.join(rd_["run"], "logs", "llm", "task*_prompt.txt")))
idx = rd(rd_, "llm_index.md")
print("로그:", logs)
check("로그 파일 이름에 대상 파일과 조각의 줄(task0001_s01_a1_Src__D.cpp_L1-6_prompt.txt)", logs and all(re.match(r"task\d{4}_s\d\d_a\d_Src__D\.cpp_L\d+-\d+_prompt\.txt$", x) for x in logs))
check("out/llm_index.md: 호출마다 파일·줄·규칙·물음/답 파일·받은 수정", "| Src/D.cpp |" in idx and "R-T3-CRT-SECURE-REST" in idx and logs[0] in idx and "모두 2번" in idx)

# ---------------------------------------------------------------- B5. 컴파일: 기존 오류의 문구만 바뀐 것
src_f = '#include <string.h>\nvoid F1()\n{\n    char* p = strdup(5);\n}\n'


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    diags = []
    for no, line in enumerate(open(src_abs, encoding="utf-8").read().split("\n"), 1):
        mm = re.search(r"\b(_?strdup)\(5\)", line)
        if mm:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2664",
                          "msg": "'char *%s(const char *)': 인수 1을(를) 'int'에서 'const char *'(으)로 변환할 수 없습니다." % mm.group(1)})
    return True, diags, ""


saved = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "", "sdk_math_h": "fake",
                                                "mfc_afxwin_h": "", "vs_root": "fake", "vsdevcmd": "fake", "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
rf = run("f", make_pkg("V146F", (("Src/F.cpp", src_f),)), None, compat_llm=1, deprecated="fix", no_compile=False)
V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax = saved
cf = changed(rf, "Src/F.cpp") or ""
cn = sqlite3.connect(os.path.join(rf["run"], "state.db"))
ver = cn.execute("SELECT result, detail FROM verifications WHERE level='L3'").fetchall()
cn.close()
print("F 검증:", ver)
check("B5 기존 오류(C2664)의 문구만 바뀐 것(strdup -> _strdup)은 새 오류로 세지 않음: 수정을 넣고 L3 통과, 문구 변경을 적음",
      "_strdup(5)" in cf and ver and ver[0][0].startswith("통과") and "문구만 바뀜: C2664" in ver[0][1])

# ---------------------------------------------------------------- 실행 옵션 JSON
ropt = json.load(open(os.path.join(rd_["run"], "run.json"), encoding="utf-8")).get("options") or {}   # (0.15.0) out/run_options.json 대신 run.json 의 options
check("run.json 의 options: run 옵션 전체(옵션: 값), 주지 않은 것은 null(0.15.0)", str(ropt.get("compat-llm")) == "3" and "fix-level" in ropt and ropt.get("fix-level") is None
      and ropt.get("no-llm") is False and "db-compat" not in ropt and "scrt-track" not in ropt and not os.path.isfile(os.path.join(rd_["run"], "out", "run_options.json"))
      and len([k for k in ropt if not k.startswith("_")]) == len(V._run_actions()))


def json_to_args(obj):
    """Invoke-VupdateJson.ps1 과 같은 바꾸기(시험용 사본)"""
    flags, top, pre, run_ = ("dry-run", "no-compile", "no-llm"), ("console-encoding",), [], []
    for k, v in obj.items():
        if k.startswith("_") or v is None:
            continue
        dst = pre if k in top else run_
        if k in flags:
            if v is True or str(v) == "true":
                dst.append("--" + k)
            continue
        if isinstance(v, list):
            for x in v:
                if x is not None and str(x) != "":
                    dst += ["--" + k, str(x)]
            continue
        if isinstance(v, bool):
            v = "true" if v else "false"
        if str(v) == "":
            continue
        dst += ["--" + k, str(v)]
    return pre + ["run"] + run_


ns = V.build_parser().parse_args(json_to_args(ropt))
check("run.json 의 options 를 PS1 과 같은 꼴로 바꾸면 같은 run 옵션으로 읽힘", str(ns.compat_llm) == "3" and ns.package == ropt["package"] and ns.cmd == "run")
exdir = os.path.join(work, "optex")
V.cmd_options_example(type("A", (), {"out": exdir})())
ex = open(os.path.join(exdir, "run_options.example.jsonc"), encoding="utf-8").read()
exj = json.loads("\n".join(l for l in ex.split("\n") if not re.match(r"^\s*//", l)))
mini = json.load(open(os.path.join(exdir, "run_options.min.json"), encoding="utf-8"))
ns2 = V.build_parser().parse_args(json_to_args(mini))
check("options-example: 모든 run 옵션을 설명 주석과 함께(주석을 빼면 JSON), 최소 예시는 실제 요청문(ask)으로 실행 옵션이 됨",
      set(exj) == {k for k, _a in V._run_actions()} and "// --fix-level" in ex and "// --scrt-track" not in ex and ns2.ask == mini["ask"] and "구조체" in " ".join(ns2.ask))
ps = open(os.path.join(vdir, "Invoke-VupdateJson.ps1"), "rb").read()
check("Invoke-VupdateJson.ps1: BOM, CRLF, 주석 줄 빼기, 켬/끔·배열·null 처리", ps[:3] == b"\xef\xbb\xbf" and b"\r\n" in ps and b"\n" not in ps.replace(b"\r\n", b"")
      and "'^\\s*//'".encode() in ps and b"System.Array" in ps and b"$Flags" in ps)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
