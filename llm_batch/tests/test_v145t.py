"""0.14.5: 보안 함수 보류 조건의 추적 옵션(--scrt-track, 문서 58). 끈 실행과 켠 실행을 견준다."""
import glob, json, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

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


def evid(user):
    m = re.search(r"\[근거: 보안 함수로 바꿀 수 있는지\][^\n]*\n((?:- [^\n]*\n?)+)", user)
    return m.group(1) if m else ""


def conv(user):
    """[근거]가 '바꿀 수 있다(크기 인자는 X)' 면 X 로, 아니면 sizeof(목적지)로 바꿔 본다(받는 쪽 검사가 막는지 보려고)"""
    ev, out = evid(user), []
    for ln in code_of(user).split("\n"):
        if ln.strip() not in targets(user):
            continue
        def one(m):
            fn, dest = m.group(1), m.group(2).strip()
            call_head = "%s(%s," % (fn, dest)
            em = re.search(re.escape(call_head) + r"[^\n]*?: 바꿀 수 있다\(크기 인자는 ((?:[^()]|\([^()]*\))*)\)", ev)
            if not em:
                return m.group(0)                               # HOLD 인 호출은 바꾸지 않는다(도구 판정의 보류로 남는지 본다)
            return "%s_s(%s, %s," % (fn, dest, em.group(1))
        new = re.sub(r"\b(strcpy|sprintf)\s*\(\s*([^,()]+(?:\[[^\]]*\])?)\s*,", one, ln)
        if new != ln:
            out.append(block(ln, new))
    return "\n".join(out) or "NO_CHANGE"


HDR = """#pragma once
struct REC { char szTime[20]; int n; };
struct PKT { char szId[8]; int k; };
"""
NET = """#include <string.h>
#include "T.h"
extern char g_raw[32];
void Net(PKT* p, int s, char* buf)
{
    memcpy(buf, p, sizeof(PKT));
    memcpy(g_raw, buf, 32);
}
"""
SRC = """#include <stdio.h>
#include <string.h>
#include "T.h"
static char g2[4][16];
static char g16[16];
char g_pub[32];
char g_raw[32];
void Q1(REC* pRec)
{
    strcpy(pRec->szTime, "2026-11-30 11:47:00");
}
""" + FILL + """void Q2(PKT* p)
{
    strcpy(p->szId, "abc");
}
""" + FILL + """void Q3(int i)
{
    strcpy(g2[i], "hello");
}
""" + FILL + """void Q4()
{
    strcpy(g_pub, "x");
}
""" + FILL + """void Q5()
{
    strcpy(g_raw, "x");
}
""" + FILL + """void Q6()
{
    char buf[32];
    char* p = buf;
    strcpy(p, "abc");
}
""" + FILL + """void Q7()
{
    char* q = new char[16];
    strcpy(q, "abc");
    delete[] q;
}
""" + FILL + """void Q8()
{
    char buf[32];
    char* p = buf;
    p++;
    strcpy(p, "x");
}
""" + FILL + """void PutT(char* pOut)
{
    strcpy(pOut, "2026-11-30 11:47:00");
}
""" + FILL + """void C1()
{
    char t[20];
    PutT(t);
    char t2[32];
    PutT(t2);
}
""" + FILL + """void PutU(char* pOut)
{
    strcpy(pOut, "2026-11-30 11:47:00");
}
""" + FILL + """void C2()
{
    char t[19];
    PutU(t);
}
""" + FILL + """void CopyIn(const char* pszSrc)
{
    strcpy(g16, pszSrc);
}
""" + FILL + """void C3()
{
    char a[8] = "abc";
    CopyIn(a);
    CopyIn("hello");
}
"""
pkg = make_pkg("V145T", (("Src/T.h", HDR), ("Src/Net.cpp", NET), ("Src/Q.cpp", SRC)))
res = {}
for tag, opt in (("off", None), ("on", "all")):
    m = Mock(conv)
    over = {"compat_llm": 3}
    if opt:
        over["scrt_track"] = opt
    r = run(tag, pkg, m, **over)
    m.close()
    r["rows"], r["code_q"] = issues_of(r), changed(r, "Src/Q.cpp") or ""
    r["ev"] = "\n".join(evid(u) for u in m.prompts if "[요청 원문]" not in u)
    res[tag] = r
on, off = res["on"], res["off"]
print("== 켠 실행의 근거\n" + on["ev"])
print("== 켠 실행의 바뀐 줄\n" + "\n".join(x for x in on["code_q"].split("\n") if "_s(" in x))
for x in on["rows"]:
    if x[1] == "R-T3-CRT-SECURE-REST":
        print("  ", x[0], x[2], (x[3] or "")[:150])


def held(r, text, why=""):
    return any(x[2] == "manual" and (x[3] or "").startswith("보류(") and why in (x[3] or "") for x in r["rows"] if text in (x[4] or ""))


cq, co = on["code_q"], off["code_q"]
check("끔(기본): 필드·2차원·전역·포인터·함수 인자 목적지는 하나도 바꾸지 않음(0.14.4 와 같다)", "_s(" not in co)
check("끔: 보류 사유에 켜면 따라가 볼 수 있다는 안내(--scrt-track member=true)가 붙음", held(off, "pRec->szTime", "--scrt-track member=true"))
check("끔: 함수 인자 보류에 --scrt-track param=true 안내", held(off, "PutT", "") or any("--scrt-track param=true" in (x[3] or "") for x in off["rows"]))
check("member: REC.szTime[20] 에 19자 리터럴 -> strcpy_s(pRec->szTime, sizeof(pRec->szTime), …) 받음",
      'strcpy_s(pRec->szTime, sizeof(pRec->szTime), "2026-11-30 11:47:00");' in cq)
check("member: PKT 는 다른 파일에서 memcpy(…, sizeof(PKT)) 로 바이트 단위로 쓰임 -> 보류, 원래 코드",
      'strcpy(p->szId, "abc");' in cq and held(on, "p->szId", "바이트 단위"))
check("elem2d: static char g2[4][16] 의 g2[i] -> sizeof(g2[i])", 'strcpy_s(g2[i], sizeof(g2[i]), "hello");' in cq)
check("global: 다른 파일에서 바이트 단위로 쓰지 않는 전역 g_pub -> 받음", 'strcpy_s(g_pub, sizeof(g_pub), "x");' in cq)
check("global: 다른 파일에서 memcpy 로 쓰는 전역 g_raw -> 보류(Net.cpp)", 'strcpy(g_raw, "x");' in cq and held(on, "g_raw", "Net.cpp"))
check("pointer: char* p = buf(32) -> 크기 인자 sizeof(buf)", 'strcpy_s(p, sizeof(buf), "abc");' in cq)
check("pointer: char* q = new char[16] -> 크기 인자 16", 'strcpy_s(q, 16, "abc");' in cq)
check("pointer: p++ 로 옮긴 포인터 -> 보류", 'strcpy(p, "x");' in cq and held(on, 'strcpy(p, "x")', "옮기"))
check("param: PutT 를 부르는 곳 2곳(20, 32바이트) -> 가장 작은 20 으로 strcpy_s(pOut, 20, 19자) 받음",
      'strcpy_s(pOut, 20, "2026-11-30 11:47:00");' in cq)
check("param: PutU 를 19바이트 버퍼로 부름 -> 19자 + NUL 이 안 들어감: 원래 코드가 넘침 의심으로 보류",
      cq.count('strcpy(pOut, "2026-11-30 11:47:00");') == 1 and any("넘침 의심" in (x[3] or "") for x in on["rows"] if "PutU" in (x[4] or "") or x[0] > 0))
check("param(원본): CopyIn 을 char a[8] 과 \"hello\" 로 부름 -> 원본 최대 7자, 16바이트 static 에 받음", "strcpy_s(g16, sizeof(g16), pszSrc);" in cq)
check("[근거]에 따라가 확인한 종류와 위험도가 보임", "따라가 확인함(--scrt-track member, 위험도 중간)" in on["ev"] and "--scrt-track param, 위험도 높음" in on["ev"])
check("보고서에 켠 추적과 받은 수", re.search(r"보안 함수 보류 조건을 따라가 봤다\(--scrt-track global=true,elem2d=true,member=true,pointer=true,param=true\)", on["report"]))
try:
    V.parse_scrt_track("member=maybe")
    bad_opt = False
except V.UserInputError:
    bad_opt = True
check("옵션 값이 틀리면 알려 줌(member=maybe)", bad_opt and V.parse_scrt_track("member,param=false")["member"] and not V.parse_scrt_track("all,param=false")["param"])

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
