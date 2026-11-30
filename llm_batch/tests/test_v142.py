"""0.14.2: 재처리 47~55 결정의 반영(문서 55). 49 고친 줄 위에서 다시 묻기, 50 설정 때문에 막힘(F6), 48 대상 없음,
53 재처리 불가, 51 밀어내기, 52 컴파일 기록(폴더를 뺀 키, 처음 실행에서도 다시 씀, 진단 경로), 54 탐지만 한 실행.

사용: python test_v142.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


import sqlite3, types


def guide_of(user):
    m = re.search(r"\n\[수정 지침\]\n(.*?)\n\[수정 대상 줄\]", user, re.S)
    return m.group(1) if m else ""


def by_guide(maps, extra=None):
    """[수정 지침]에 이름이 든 요청의 바꾸기만 대상 줄에 한다. maps: [(지침에 든 낱말, 찾을 정규식, 바꿀 글)]"""
    def ans(user):
        if "[요청 원문]" in user:
            return extra(user)
        g, out = guide_of(user), []
        for ln in code_of(user).split("\n"):
            if ln.strip() not in targets(user):
                continue
            new = ln
            for word, a, b in maps:
                if word in g:
                    new = re.sub(a, b, new)
            if new != ln:
                out.append(block(ln, new))
        return "\n".join(out) or "NO_CHANGE"
    return ans


def intents_for(table):
    """요청문의 앞글자 -> 의도"""
    def f(user):
        txt = user.split("[요청 원문]", 1)[1]
        for head, it in table:
            if head in txt[:300]:
                return json.dumps({"intents": [it]}, ensure_ascii=False)
        return json.dumps({"intents": []})
    return f


def it(instr, names, construct="any", files=()):
    return {"type": "modify", "instruction": instr, "names": names, "words": [], "construct": construct, "files": list(files)}


def edits_of(res):
    cn = sqlite3.connect(os.path.join(res["run"], "state.db"))
    rows = cn.execute("SELECT id, path, before, after, status, note FROM edits ORDER BY id").fetchall()
    cn.close()
    return rows


def file_status(res, rel):
    cn = sqlite3.connect(os.path.join(res["run"], "state.db"))
    r = cn.execute("SELECT status, verify_level FROM files WHERE path=?", (rel,)).fetchone()
    cn.close()
    return r


if HAVE_GXX:
    fake_tools(True)

# =========================================================== 1. 49 한 줄에 두 요청: 고친 줄 위에서 다시 묻기
KH = "#pragma once\nvoid WriteLog(int n);\nvoid WriteLogEx(int n);\n"
KC = """#include <stdio.h>
#include "K.h"
static int MakeKey(char* pOut)
{
    pOut[0] = 'K'; pOut[1] = 0;
    return 1;
}
int UseK()
{
    char sz[8];
    WriteLog(MakeKey(sz));
    return 0;
}
"""
ASK_MK, ASK_WL = "MakeKey 에 size_t nSize 인자를 더해 주세요", "WriteLog 를 WriteLogEx 로 바꿔 주세요"
INT1 = [("MakeKey 에", it("MakeKey 에 size_t nSize 인자를 더하고 호출은 sizeof 를 넘긴다", ["MakeKey"])),
        ("WriteLog 를", it("WriteLog 호출을 WriteLogEx 로 바꾼다", ["WriteLog"], "call"))]
MAPS1 = [("MakeKey", r"MakeKey\(char\* pOut\)", "MakeKey(char* pOut, size_t nSize)"), ("MakeKey", r"MakeKey\(sz\)", "MakeKey(sz, sizeof(sz))"),
         ("WriteLog", r"\bWriteLog\(", "WriteLogEx(")]
pkg1 = make_pkg("V142A", (("Src/K.h", KH), ("Src/K.cpp", KC)))
CFG1 = os.path.join(work, "server_one.json")                # 작업 하나에 대상 줄 하나: 한 줄의 두 요청이 다른 작업이 된다(실제로는 묶음 크기·전파 작업에서 생김)
_c = json.load(open(os.path.join(vdir, "config", "server.json"), encoding="utf-8"))
_c["limits"]["task_max_targets"] = 1
open(CFG1, "w", encoding="utf-8").write(json.dumps(_c, ensure_ascii=False))
m = Mock(by_guide(MAPS1, intents_for(INT1)))
b1 = run("b1", pkg1, m, ask=[ASK_MK, ASK_WL], no_compile=not HAVE_GXX, server_config=CFG1)
m.close()
k0 = changed(b1, "Src/K.cpp") or ""
tp1, lst1 = topics(b1)
tfail = next((t for t, c in tp1.items()), None)
print("1 기준", k0, tp1, manual_notes(b1)[:400])
check("1 기준: 한 줄의 두 요청이 다른 작업이 되어 하나만 들어가고 다른 하나는 실패 주제로 오름",
      tfail and ("MakeKey(sz, sizeof(sz))" in k0) != ("WriteLogEx(" in k0))
BASE1 = b1["run"]
m = Mock(by_guide(MAPS1, intents_for(INT1)))
r1 = retry("r1", BASE1, m, retry_list=mark(BASE1, {tfail: ("예", None)}, path=os.path.join(work, "l1.md")))
m.close()
k1 = changed(r1, "Src/K.cpp") or ""
asked = [u for u in m.prompts if "UseK" in code_of(u)]
print("1 재처리", k1)
check("1 재처리: 고친 줄 위에서 다시 물어 한 줄에 두 요청이 함께 들어감(WriteLogEx(MakeKey(sz, sizeof(sz))))",
      "WriteLogEx(MakeKey(sz, sizeof(sz)));" in k1 and "static int MakeKey(char* pOut, size_t nSize)" in k1)
on11 = [u for u in asked if any(("MakeKey(sz, sizeof(sz))" in ln or "WriteLogEx(MakeKey(sz))" in ln) for ln in targets(u))]
check("1 물음: 대상 줄이 이미 고친 줄(다른 요청이 고친 줄)임을 알리고, 대상 줄은 고친 뒤의 줄", on11 and "다른 요청이 이미 고친 줄" in on11[0])
ed1 = edits_of(r1)
check("1 기준 수정은 합친 수정으로 바뀜(빠진 기준 수정의 사유: 합침)", any(e[4] == "rejected" and "에 합침" in (e[5] or "") for e in ed1))
if HAVE_GXX:
    check("1 합친 결과가 컴파일 검사를 통과(L3)", file_status(r1, "Src/K.cpp") == ("변경됨", "L3"))

# 고칠 것 없음: 기준 그대로
m = Mock(lambda u: intents_for(INT1)(u) if "[요청 원문]" in u else "NO_CHANGE")
r1b = retry("r1b", BASE1, m, retry_list=mark(BASE1, {tfail: ("예", None)}, path=os.path.join(work, "l1b.md")))
m.close()
check("1 NO_CHANGE: 결과가 기준과 같음(고친 줄을 빼지 않음)", changed(r1b, "Src/K.cpp") == k0)

# 합친 수정이 컴파일에서 걸려 빠지면 기준 수정을 되살린다
if HAVE_GXX:
    def bad(u):
        if "[요청 원문]" in u:
            return intents_for(INT1)(u)
        ln = line_with(u, "MakeKey(sz")
        return block(ln, ln.replace("MakeKey(sz", "MakeKey(sz, 1, 2").replace("WriteLog(", "WriteLogEx(")) if ln else "NO_CHANGE"
    m = Mock(bad)
    r1c = retry("r1c", BASE1, m, retry_list=mark(BASE1, {tfail: ("예", None)}, path=os.path.join(work, "l1c.md")))
    m.close()
    print("1c", changed(r1c, "Src/K.cpp"), r1c["log"].count("되살립니다"))
    check("1 합친 수정이 컴파일에서 걸려 빠지면 덮었던 기준 수정을 되살림(결과가 기준과 같음)",
          changed(r1c, "Src/K.cpp") == k0 and "되살립니다" in r1c["log"])
    check("1 되살린 뒤에도 기준의 검증 상태(L3)", file_status(r1c, "Src/K.cpp") == file_status(b1, "Src/K.cpp"))

# =========================================================== 2. 50 설정 때문에 막힘(F6)
LOGH = "#pragma once\nvoid LogLine(const char* pMsg);\n"
LOGC = '#include <stdio.h>\n#include "Log.h"\nvoid LogLine(const char* pMsg)\n{\n    puts(pMsg);\n}\n'
TOOLC = '#include "Log.h"\nint ToolMain()\n{\n    LogLine("t");\n    return 0;\n}\n'
K2 = it("LogLine 에 int nLine 인자를 추가한다", ["LogLine"], "any", ["Src/Log.h", "Src/Log.cpp"])
ans2 = ans_factory(K2, [(r"LogLine\(const char\* pMsg\)", "LogLine(const char* pMsg, int nLine)")], [(r'LogLine\("t"\)', 'LogLine("t", __LINE__)')])
pkg2 = make_pkg("V142B", (("Src/Log.h", LOGH), ("Src/Log.cpp", LOGC), ("Src/Tool.cpp", TOOLC)))
m = Mock(ans2)
b2 = run("b2", pkg2, m, ask=["LogLine 에 int nLine 인자를 추가해 주세요"], impact="limit", no_compile=True)
tp2, lst2 = topics(b2)
t2 = next(iter(tp2), None)
check("2 기준(limit): 막힌 요청은 F6 '설정 때문에 막힘'과 안내(--fix-level 3, 0.15.0)", t2 and "F6" in tp2[t2] and "--fix-level 3 을 주면" in lst2)
m.prompts.clear()
r2 = retry("r2", b2["run"], m, retry_list=mark(b2["run"], {t2: ("예", None)}, path=os.path.join(work, "l2.md")), fix_level="3")
asked2 = [u for u in m.prompts if "[요청 원문]" not in u]
m.close()
print("2 재처리", changed(r2, "Src/Log.h"), changed(r2, "Src/Tool.cpp"))
check("2 재처리(--fix-level 3): 선언과 정의를 바꾸고 부르는 곳도 함께 고침",
      "LogLine(const char* pMsg, int nLine)" in (changed(r2, "Src/Log.h") or "") and 'LogLine("t", __LINE__)' in (changed(r2, "Src/Tool.cpp") or ""))
check("2 재처리 물음: 지난 사유(선언을 바꿀 수 없다) 대신 설정을 바꿨다는 안내",
      asked2 and "이번에는 영향도 propagate(--fix-level 3)로 묻는다" in asked2[0] and "선언을 바꿀 수 없다" not in asked2[0])
check("2 재처리 로그: 설정을 바꾼다고 알림(다시 묻는 곳에만)", "다시 묻는 곳에만 쓰고" in r2["log"])
m = Mock(ans2)
r2b = retry("r2b", b2["run"], m, retry_list=mark(b2["run"], {t2: ("예", "선언은 두고 고친다")}, path=os.path.join(work, "l2b.md")))
m.close()
tp2b, _l = topics(r2b)
check("2 설정을 바꾸지 않은 재처리: 여전히 limit 이라 막히고 다음 목록에 F6 로 다시 오름", any("F6" in c for c in tp2b.values()))

# =========================================================== 3. 48 대상 없음 / 비슷한 이름 / 글자는 있음
SRC3 = '#include <stdio.h>\n// OldCalc 는 예전에 쓰던 이름이다\nstatic int Calc(int v)\n{\n    return v * 2;\n}\nint Use(int a)\n{\n    return Calc(a);\n}\n'
INT3 = [("Zeta 함수", it("Zeta 함수에 int nMode 인자를 추가한다", ["Zeta"])), ("Calcc 함수", it("Calcc 함수에 int nMode 인자를 추가한다", ["Calcc"])),
        ("OldCalc 함수", it("OldCalc 함수에 int nMode 인자를 추가한다", ["OldCalc"]))]
m = Mock(lambda u: intents_for(INT3)(u) if "[요청 원문]" in u else "NO_CHANGE")
b3 = run("b3", make_pkg("V142C", (("Src/A.cpp", SRC3),)), m,
         ask=["Zeta 함수에 int nMode 인자를 추가해 주세요", "Calcc 함수에 int nMode 인자를 추가해 주세요", "OldCalc 함수에 int nMode 인자를 추가해 주세요"], no_compile=True)
m.close()
tp3, lst3 = topics(b3)
print("3", tp3, lst3[lst3.find("### "):][:900])
check("3 대상 없음: 요청문의 이름(Zeta)이 패키지 어디에도 없고 비슷한 이름도 없으면 참고 칸에만(다시 칸 없음)",
      "## 참고: 이 패키지에 대상이 없는 요청" in lst3 and "Zeta" in lst3.split("## 참고")[1] and not any("Zeta" in x for x in re.findall(r"(?m)^### T-.*$", lst3)))
check("3 비슷한 이름(오타 Calcc): F5 로 남고 비슷한 이름 Calc 를 알림",
      re.search(r"- 참고: 'Calcc' 는 없고 비슷한 이름 Calc\(Src/A\.cpp:\d+\)", lst3) and len([t for t, c in tp3.items() if "F5" in c]) == 2)
check("3 글자는 있음(주석의 OldCalc): F5 로 남고 그 자리를 알림", re.search(r"- 참고: 'OldCalc' 는 Src/A\.cpp:2 에 있으나 대상으로 찾지 못함", lst3))

# =========================================================== 4. 53 재처리 불가
ctx4 = types.SimpleNamespace(run_dir="X", _retry_absent=[])
t4 = {"id": "T-001", "key": "k", "cats": ["F5"], "title": "요청 ASK-1", "ask_text": "a", "comment": "",
      "sites": [{"key": "s", "path": "", "line": 0, "cat": "F5", "status": "manual", "note": "재처리에서는 구조 분석(buffer_fields)을 하지 않음. 새로 실행해야 한다"}],
      "norerun": True}
txt4 = V._retry_list_text(ctx4, [t4])
check("4 재처리 불가: 목록에 '재처리 불가' 안내만 있고 '- 다시:' 칸이 없음", "- 재처리 불가:" in txt4 and "- 다시:" not in txt4.split("### T-001")[1])
fork4 = BASE1 + "_f4"
shutil.copytree(BASE1, fork4)
cn = sqlite3.connect(os.path.join(fork4, "state.db"))
cn.execute("UPDATE meta SET value=? WHERE key='retry_topics'", (json.dumps([t4], ensure_ascii=False),))
cn.commit()
cn.close()
open(os.path.join(work, "l4.md"), "w", encoding="utf-8").write("### T-001  [F5 요청을 이해하지 못함]  요청 ASK-1\n- 다시: 예\n- 코멘트: 다른 요청문\n")
e4 = retry_err(fork4, retry_list=os.path.join(work, "l4.md"))
check("4 재처리 불가 주제에 '예'를 적어도 다시 하지 않음(고른 주제가 없음)", e4 and "고른 주제가 없습니다" in e4)
shutil.rmtree(fork4, ignore_errors=True)

# =========================================================== 5. 51 밀어내기 + 끝난 실행의 정리
fork5 = BASE1.replace("runs", "runs5")
shutil.copytree(BASE1, fork5)
check("5 끝난 실행은 snapshot, work 를 지움(결과 out, state.db, 로그는 남김)",
      not os.path.isdir(os.path.join(BASE1, "snapshot")) and not os.path.isdir(os.path.join(BASE1, "work"))
      and os.path.isdir(os.path.join(BASE1, "out")) and os.path.isfile(os.path.join(BASE1, "state.db")))
m = Mock(lambda u: intents_for(INT1)(u) if "[요청 원문]" in u else "NO_CHANGE")
r5 = retry("r5", fork5, m, keep=False, retry_list=mark(fork5, {tfail: ("예", None)}, path=os.path.join(work, "l5.md")))
check("5 재처리: 스냅샷을 원본 패키지에서 다시 만들어 끝까지 돌고, 결과는 기준과 같음(NO_CHANGE)",
      r5["code"] in (V.EXIT_OK, V.EXIT_REVIEW) and changed(r5, "Src/K.cpp") == k0 and "재처리는 원본 패키지에서" in r5["log"])
check("5 재처리가 끝나면 기준 폴더에 다음 폴더를 적은 표시를 둠", os.path.isfile(os.path.join(fork5, V.RETRY_MOVED))
      and r5["run"] in open(os.path.join(fork5, V.RETRY_MOVED), encoding="utf-8").read())
e5 = retry_err(fork5, retry_list=mark(fork5, {tfail: ("예", None)}, path=os.path.join(work, "l5b.md")))
check("5 밀려난 폴더로 재처리하면 마지막 폴더를 알려 주고 멈춤", e5 and "가장 마지막 실행 폴더" in e5 and r5["run"] in e5)
tp5, _l = topics(r5)
t5 = next(iter(tp5), None)
r5b = retry("r5b", r5["run"], m, keep=False, retry_list=mark(r5["run"], {t5: ("예", None)}, path=os.path.join(work, "l5c.md"))) if t5 else None
check("5 마지막 폴더로는 다시 재처리됨(이어 밀어내기)", r5b and r5b["code"] in (V.EXIT_OK, V.EXIT_REVIEW) and os.path.isfile(os.path.join(r5["run"], V.RETRY_MOVED)))
fork5c = BASE1.replace("runs", "runs5c")
shutil.copytree(BASE1, fork5c)
orig_s8 = V.STAGE_FUNCS["S8"]
V.STAGE_FUNCS["S8"] = lambda ctx: (_ for _ in ()).throw(RuntimeError("시험: 검증 단계 실패"))
try:
    r5c = _retry("r5c", fork5c, m, retry_list=mark(fork5c, {tfail: ("예", None)}, path=os.path.join(work, "l5d.md")))
finally:
    V.STAGE_FUNCS["S8"] = orig_s8
m.close()
check("5 단계 오류로 멈춘 실행은 snapshot, work 를 남기고(원인을 볼 재료), 기준 폴더도 밀어내지 않음",
      r5c["code"] == V.EXIT_FAIL and os.path.isdir(os.path.join(r5c["run"], "snapshot")) and os.path.isdir(os.path.join(r5c["run"], "work"))
      and not os.path.isfile(os.path.join(fork5c, V.RETRY_MOVED)))
os.environ["VUPDATE_KEEP_WORK"] = "1"
m = Mock(lambda u: intents_for(INT1)(u) if "[요청 원문]" in u else "NO_CHANGE")
b5k = run("b5k", pkg1, m, ask=[ASK_MK, ASK_WL], no_compile=True, server_config=CFG1)
m.close()
del os.environ["VUPDATE_KEEP_WORK"]
check("5 VUPDATE_KEEP_WORK(또는 limits.keep_work)면 snapshot, work 를 남김", os.path.isdir(os.path.join(b5k["run"], "snapshot")) and os.path.isdir(os.path.join(b5k["run"], "work")))

# =========================================================== 6. 52 컴파일 기록: 처음 실행에서도 다시 씀, 원본에 있던 오류
if HAVE_GXX:
    SRC6 = '#include <stdio.h>\nint OLD_ERR = missing_symbol;\nvoid K2()\n{\n    char buf[32];\n    gets(buf);\n}\n'
    def ans6(u):
        ln = line_with(u, "gets(buf)")
        return block(ln, ln.replace("gets(buf)", "fgets(buf, sizeof(buf), stdin)")) if ln and ln.strip() in targets(u) else "NO_CHANGE"
    pkg6 = make_pkg("V142D", (("Src/Ok.cpp", SRC6),))
    res6 = {}
    for tag, reuse in (("on", True), ("off", False)):
        orig_get = V._cc_get
        if not reuse:
            V._cc_get = lambda ctx, key: None
        CL["n"] = 0
        m = Mock(ans6)
        try:
            r = run("b6" + tag, pkg6, m, compat_llm=3, no_compile=False)
        finally:
            V._cc_get = orig_get
            m.close()
        res6[tag] = (CL["n"], changed(r, "Src/Ok.cpp"), file_status(r, "Src/Ok.cpp"), sorted((e[1], e[3], e[4]) for e in edits_of(r)))
    print("6", res6["on"][0], res6["off"][0], res6["on"][2], res6["off"][2])
    check("6 처음 실행에서 같은 입력의 컴파일을 다시 씀(%d회 -> %d회)" % (res6["off"][0], res6["on"][0]), res6["on"][0] < res6["off"][0])
    check("6 다시 써도 결과·검증·수정이 같음(원본에 있던 오류는 새 오류가 아님: L3)",
          res6["on"][1:] == res6["off"][1:] and res6["on"][2] == ("변경됨", "L3") and "fgets(buf" in (res6["on"][1] or ""))
    fake_tools(False)

# =========================================================== 7. 54 탐지만 한 실행
ctx7 = V._make_ctx(V._selftest_ns(os.path.join(work, "dry"), pkg1, "", from_vs="2008", dry_run=True))
try:
    V.run_pipeline(ctx7, ["S0", "S1", "S2", "S9"])
finally:
    ctx7.store.close()
    V._SINK.close()
check("7 탐지만 한 실행은 재처리 목록을 쓰지 않음", not os.path.isfile(os.path.join(ctx7.run_dir, "out", "retry_list.md")))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
