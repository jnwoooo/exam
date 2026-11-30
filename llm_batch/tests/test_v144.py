"""0.14.4: 정의·근거 전달과 검사의 일치(실제 시험에서 나온 문제, 문서 57).
선언 찾기, 정의 요청의 검색, [근거], 지침과 검사, HOLD, 로그 이름.

사용: python test_v143.py <vupdate.py 가 있는 폴더> <작업 폴더>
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
FILL = "".join("// 채움 %d\n" % i for i in range(45))


def issues_of(res):
    cn = sqlite3.connect(os.path.join(res["run"], "state.db"))
    rows = cn.execute("SELECT line, rule_id, status, note, detail FROM issues ORDER BY line").fetchall()
    cn.close()
    return rows


def find(rows, text):
    return [r for r in rows if text in (r[4] or "")]


def to_s(user):
    out = []
    for ln in code_of(user).split("\n"):
        if ln.strip() not in targets(user):
            continue
        new = re.sub(r"\b(strcpy|strcat|sprintf)\s*\(\s*(\w+)\s*,", lambda m: "%s_s(%s, sizeof(%s)," % (m.group(1), m.group(2), m.group(2)), ln)
        if new != ln:
            out.append(block(ln, new))
    return "\n".join(out) or "NO_CHANGE"


def evidence(user):
    m = re.search(r"\[근거: 보안 함수로 바꿀 수 있는지\][^\n]*\n((?:- [^\n]*\n?)+)", user)
    return m.group(1) if m else ""


# ---------------------------------------------------------------- 1. 선언 찾기: for 문 안
SRC1 = """void F(int n)
{
    char szA[19];
    for (int i = 0; i < n; i++) {
        for (int idx = 0; idx < 3; idx++)
        {
            strcpy(szA, "x");
        }
    }
}
void C::G() const
{
    int k = 0;
    while (k) { k--; }
}
void H() throw()
{
    char b[4];
    if (b[0]) { b[1] = 0; }
}
"""
st1 = V.mask_preprocessor(V.mask_code(SRC1)[0])
r = V.find_decl(st1, SRC1.index('strcpy(szA'), "szA")
check("1 for 문 두 겹 안에서 지역 배열 szA[19] 를 찾음(i++)·idx++) 를 함수 머리로 보지 않음)", r and r["kind"] == "local" and "szA[19]" in r["text"])
check("1 for 의 초기화 선언(int i)을 찾음", (V.find_decl(st1, SRC1.index("idx < 3"), "i") or {}).get("kind") == "local")
check("1 함수 인자 n 을 찾음", (V.find_decl(st1, SRC1.index('strcpy(szA'), "n") or {}).get("kind") == "param")
check("1 const 멤버 함수 안의 while 블록에서 지역 변수", (V.find_decl(st1, SRC1.index("k--"), "k") or {}).get("kind") == "local")
check("1 throw() 함수 안의 if 블록에서 지역 배열", (V.find_decl(st1, SRC1.index("b[1] = 0"), "b") or {}).get("kind") == "local")
check("1 함수 밖 이름은 outside", (V.find_decl(st1, SRC1.index("k--"), "zz") or {}).get("kind") == "outside")

# 1b. 실제 경로의 재현: for 안에서 지역 선언을 놓치면 같은 이름의 다른 배열(파일 범위 static 64바이트)로 판정해 받아 버린다
SRC1B = """#include <string.h>
static char szT[64];
void R(int n)
{
    char szT[19];
    for (int i = 0; i < n; i++) {
        strcpy(szT, "2026-11-30 11:47:00.123");
    }
}
"""
m = Mock(to_s)
r1b = run("r1b", make_pkg("V144R", (("Src/R.cpp", SRC1B),)), m, compat_llm=3)
m.close()
c1b = changed(r1b, "Src/R.cpp") or SRC1B
rows1b = issues_of(r1b)
check("1b for 안의 19바이트 지역 배열에 23자 시각: 같은 이름의 64바이트 static 배열로 잘못 판정해 받지 않음(원래 코드가 넘침 의심으로 보류)",
      'strcpy(szT, "2026-11-30 11:47:00.123");' in c1b and any("넘침 의심" in (x[3] or "") for x in rows1b))

# ---------------------------------------------------------------- 2·6. 정의 요청: 같은 이름만, 타입 먼저, 변수는 선언. 로그 이름
HDR = """#pragma once
struct ST_A_B
{
    char szName[20];
    int nKind;
};
class STxAxB
{
public:
    int st_a_b();
};
"""
SRC2 = """#include <string.h>
#include "T.h"
int STxAxB::st_a_b() { return 1; }
static char g_buf[16];
void P(char* pOut)
{
    char szTime[19];
    for (int i = 0; i < 2; i++) {
        strcpy(g_buf, "abc");
    }
}
"""
need_seq = {"n": 0}
seen = []


def ans2(user):
    seen.append(user)
    if "[요청 원문]" in user:
        return "NO_CHANGE"
    need_seq["n"] += 1
    if need_seq["n"] == 1:
        return "NEED_CONTEXT: ST_A_B"
    if need_seq["n"] == 2:
        return "NEED_CONTEXT: szTime"
    return to_s(user)


pkg2 = make_pkg("V144A", (("Src/T.h", HDR), ("Src/P.cpp", SRC2)))
m = Mock(ans2)
r2 = run("a", pkg2, m, compat_llm=3)
m.close()
asked2 = [u for u in seen if "[요청 원문]" not in u]
p2 = asked2[1] if len(asked2) > 1 else ""
check("2 NEED_CONTEXT: ST_A_B 에 구조체 정의를 줌('_' 를 와일드카드로, 대소문자 무시로 st_a_b 함수를 주지 않음)",
      "// Src/T.h\nstruct ST_A_B" in p2 and "szName[20]" in p2 and "(함수 STxAxB::st_a_b)" not in p2)
p3 = asked2[2] if len(asked2) > 2 else ""
check("2 변수 이름(szTime)을 요청하면 그 자리의 선언(지역 변수 char szTime[19])을 줌", "szTime 의 선언(지역 변수" in p3 and "char szTime[19]" in p3)
seen.clear()
m = Mock(lambda u: "NO_CHANGE" if "[요청 원문]" in u else ("NEED_CONTEXT: pOut" if "pOut 의 선언" not in u else to_s(u)))
r2b = run("a2", pkg2, m, compat_llm=3)
m.close()
p4 = next((u for u in m.prompts if "pOut 의 선언" in u), "")
check("2 포인터 인자(pOut)는 가리키는 버퍼의 크기를 모른다고 적음", "pOut 의 선언(함수 인자" in p4 and "버퍼의 크기(할당한 용량)는 이 선언으로 알 수 없다" in p4)
c2 = changed(r2, "Src/P.cpp") or ""
check("2 정의 보강 뒤 마지막 답의 변환(static 배열에 리터럴)은 받음", 'strcpy_s(g_buf, sizeof(g_buf), "abc");' in c2)
logs = sorted(os.path.basename(x) for x in glob.glob(os.path.join(r2["run"], "logs", "llm", "task*_prompt.txt")))
rlogs = sorted(os.path.basename(x) for x in glob.glob(os.path.join(r2["run"], "logs", "llm", "task*_response.txt")))
print("로그:", logs, rlogs)
check("6 정의 보강 두 번 + 마지막 답: 물음 로그 3개가 따로 남음(s01~s03)", len([x for x in logs if re.match(r"task\d{4}_s0[1-3]_a1_Src__P\.cpp_L\d+-\d+_prompt\.txt", x)]) == 3)
check("6 답 로그도 3개가 따로 남고 첫 답(NEED_CONTEXT: ST_A_B)이 덮어써지지 않음",
      len(rlogs) == 3 and any("NEED_CONTEXT: ST_A_B" in open(os.path.join(r2["run"], "logs", "llm", x), encoding="utf-8").read() for x in rlogs))

# 단위: find_symbol_snippet 의 정확한 이름
ctxs = {}
rr = None
try:
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "a_unit"), pkg2, "", from_vs="2008", no_compile=True))
    V.run_pipeline(ctx, ["S0", "S1", "S2"])
    rr = (V.find_symbol_snippet(ctx, "ST_A_B", "Src/P.cpp"), V.find_symbol_snippet(ctx, "st_a_b", "Src/P.cpp"),
          V.find_symbol_snippet(ctx, "STxAxB::st_a_b", "Src/P.cpp"), V.find_symbol_snippet(ctx, "ST_A_", "Src/P.cpp"))
    ctx.store.close()
    V._SINK.close()
except Exception as ex:
    print("단위 실행 실패:", ex)
check("2 단위: ST_A_B -> 구조체", rr and "struct ST_A_B" in rr[0])
check("2 단위: st_a_b(소문자) -> 함수 STxAxB::st_a_b(구조체 ST_A_B 가 아님)", rr and "st_a_b" in rr[1] and "struct ST_A_B" not in rr[1])
check("2 단위: 한정 이름 STxAxB::st_a_b -> 그 함수", rr and "함수 STxAxB::st_a_b" in rr[2])
check("2 단위: 일부만 같은 이름(ST_A_)은 찾지 않음", rr and rr[3] == "")

# ---------------------------------------------------------------- 3·4·5. [근거], 지침, HOLD, 19자 시각
SRC3 = """#include <stdio.h>
#include <string.h>
struct REC { char szTime[19]; };
static char g_time[19];
static char g_ok[16];
char g_shared[32];
extern void MakeTime(char* p);
void Q1(REC* pRec)
{
    char szNow[64];
    MakeTime(szNow);
    strcpy(pRec->szTime, szNow);
}
""" + FILL + """void Q2(const char* pszTime)
{
    strcpy(g_time, pszTime);
    printf("%s", g_time);
}
""" + FILL + """void Q3()
{
    char a[8] = "abc";
    strcpy(g_ok, a);
    sprintf(g_ok, "[%s]", a);
}
""" + FILL + """void Q4()
{
    char a[8] = "abc";
    char b[16];
    strcpy(b, a);
    sprintf(b, "%s-%d", a, 7);
    char c[8];
    strcpy(c, b);
}
""" + FILL + """void Q5()
{
    strcpy(g_shared, "x");
}
"""
pkg3 = make_pkg("V144B", (("Src/Q.cpp", SRC3),))
os.environ["VUPDATE_PREJUDGE"] = "0"                       # (0.14.6) [근거]의 HOLD 줄도 보내 본다(아래 끝에서 켠 실행과 견준다)
m = Mock(to_s)
r3 = run("b", pkg3, m, compat_llm=3)
m.close()
rows3 = issues_of(r3)
c3 = changed(r3, "Src/Q.cpp") or ""
asked3 = [u for u in m.prompts if "[요청 원문]" not in u]
ev = "\n".join(evidence(u) for u in asked3)
print("근거\n" + ev)
print("바뀐 줄\n" + "\n".join(ln for ln in c3.split("\n") if "_s(" in ln))
for x in rows3:
    print(" ", x[0], x[1], x[2], (x[3] or "")[:120])


def held3(text, why=""):
    return any(x[2] == "manual" and (x[3] or "").startswith("보류(") and why in (x[3] or "") for x in find(rows3, text))


check("3 물음에 [근거] 절이 붙음", "[근거: 보안 함수로 바꿀 수 있는지]" in "".join(asked3))
check("3 근거: 19바이트 static 배열에 길이 모르는 인자(pszTime) -> HOLD, 목적지 바이트와 원본 길이 모름을 적음",
      re.search(r"strcpy\(g_time, pszTime\): 바꾸지 않는다\(HOLD\).*19바이트.*원본 pszTime: 길이를 모름", ev))
check("3 근거: 뒤의 쓰임(printf(\"%s\", g_time))을 적음", "뒤의 쓰임: printf(" in ev)
check("3 근거: 크기 8 인 char 배열 원본 -> 최대 7자, 16바이트 static 배열에 '바꿀 수 있다'",
      re.search(r"strcpy\(g_ok, a\): 바꿀 수 있다\(크기 인자는 sizeof\(g_ok\)\).*크기 8 인 char 배열\(최대 7자\)", ev))
check("3 근거: sprintf(g_ok, \"[%s]\", a) 는 최대 9바이트로 '바꿀 수 있다'", re.search(r"sprintf\(g_ok, \"\[%s\]\", a\): 바꿀 수 있다.*최대 9바이트", ev))
check("3 근거: 멤버 목적지(pRec->szTime)는 이름 하나가 아니라 HOLD", re.search(r"strcpy\(pRec->szTime, szNow\): 바꾸지 않는다\(HOLD\)", ev))
check("3 근거: static 이 아닌 전역은 HOLD", re.search(r"strcpy\(g_shared, \"x\"\): 바꾸지 않는다\(HOLD\)", ev))
check("4 지침이 검사 조건과 같은 말로 바뀜('바꿀 수 있다'인 호출만, 나머지 HOLD)",
      "'바꿀 수 있다'고 판정한 호출만 바꾼다" in "".join(asked3) and "보안 함수로 바꿔도 동작이 같다고 판단되면 바꾼다" not in "".join(asked3))
check("4 실제 사례: 19바이트 배열에 다른 곳에서 만든 시각 문자열(길이 미상) -> 모델이 바꿔도 받지 않고 보류, 원래 코드",
      held3("strcpy(g_time, pszTime)", "원본이 문자열 리터럴이 아니라") and "strcpy(g_time, pszTime);" in c3)
check("5 멤버 배열에 64바이트 버퍼 복사: 모델이 NO_CHANGE 로 답해도 '수정 불필요'가 아니라 도구 판정의 보류로 남음, 원래 코드",
      held3("strcpy(pRec->szTime, szNow)", "필드다") and "strcpy(pRec->szTime, szNow);" in c3)
check("4 크기를 아는 char 배열 원본(최대 7자) -> 16바이트 static 배열 변환을 받음(검사와 근거가 같은 판정)",
      "strcpy_s(g_ok, sizeof(g_ok), a);" in c3 and 'sprintf_s(g_ok, sizeof(g_ok), "[%s]", a);' in c3)
check("4 자동 규칙도 같은 계산: 지역 8바이트 원본 -> 지역 16바이트 목적지(strcpy, %s-%d 숫자 리터럴)는 바꿈",
      "strcpy_s(b, sizeof(b), a);" in c3 and 'sprintf_s(b, sizeof(b), "%s-%d", a, 7);' in c3)
check("4 자동 규칙: 16바이트 원본을 8바이트 목적지에 -> 바꾸지 않음(보류)", "strcpy(c, b);" in c3 and held3("strcpy(c, b)"))

# HOLD 응답
def ans_hold(user):
    if "[요청 원문]" in user:
        return "NO_CHANGE"
    return "HOLD: 입력 시각의 최대 길이를 알 수 없음"


m = Mock(ans_hold)
r5 = run("c", pkg3, m, compat_llm=3)
m.close()
rows5 = issues_of(r5)
ns = [x[3] or "" for x in rows5 if x[2] == "manual"]
check("5 HOLD: 사유 -> '보류(근거 부족, 모델 판단): 사유' 로 남음", any(n.startswith("보류(근거 부족, 모델 판단): 입력 시각의 최대 길이를 알 수 없음") for n in ns))
check("5 HOLD 는 NO_CHANGE(변경없음)로 적지 않음", not any(x[2] in ("unchanged", "nochange") for x in rows5 if "g_time" in (x[4] or ""))
      and not any("변경없음" in (x[3] or "") for x in rows5 if "g_time" in (x[4] or "")))
check("5 HOLD 는 재처리 목록에 오르지 않고 수동 검토 보류 절에 남음",
      "근거 부족, 모델 판단" in open(os.path.join(r5["run"], "out", "manual_review.md"), encoding="utf-8").read())


def ans_mixed(user):
    if "[요청 원문]" in user:
        return "NO_CHANGE"
    out = to_s(user)
    blocks_ = [b for b in out.split("\n<<<<<<<") if "g_ok" in b]
    return ("<<<<<<<" + "\n<<<<<<<".join(blocks_)).replace("<<<<<<<<<<<<<<", "<<<<<<<") + "\nHOLD: 나머지 줄은 근거 부족" if blocks_ else "HOLD: 근거 부족"


m = Mock(ans_mixed)
r6 = run("d", pkg3, m, compat_llm=3)
m.close()
rows6 = issues_of(r6)
check("5 블록과 HOLD 를 함께 쓰면 블록이 없는 대상 줄은 '근거 부족' 보류(사람 확인 사유 'sLLM 응답에 이 지점의 수정이 없음'이 아님)",
      any("근거 부족, 모델 판단" in (x[3] or "") for x in rows6) and not any("수정이 없음" in (x[3] or "") for x in rows6))

os.environ.pop("VUPDATE_PREJUDGE", None)
m = Mock(to_s)
r7 = run("e", pkg3, m, compat_llm=3)
m.close()
rows7, c7 = issues_of(r7), changed(r7, "Src/Q.cpp") or ""
asked7 = "\n".join(u for u in m.prompts if "[요청 원문]" not in u)
check("(0.14.6) 미리 판정: 도구가 HOLD 로 판정한 줄(g_time, pRec->szTime, g_shared)은 sLLM 에 보내지 않고 같은 사유로 보류",
      "strcpy(g_time, pszTime)" not in asked7 and "pRec->szTime" not in asked7 and "g_shared" not in asked7
      and all(any(x[2] == "manual" and (x[3] or "").startswith("보류(") for x in rows7 if t in (x[4] or "")) for t in ("g_time", "pRec->szTime", "g_shared")))
check("(0.14.6) 미리 판정: 바꿀 수 있는 줄(g_ok)만 보내 받고, 호출 수가 줄어듦", 'sprintf_s(g_ok, sizeof(g_ok), "[%s]", a);' in c7
      and len([u for u in m.prompts if "[요청 원문]" not in u]) < len(asked3))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
