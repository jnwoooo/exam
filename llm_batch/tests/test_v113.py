"""0.11.3: 같은 이름 함수의 범위(static 은 파일, 그 밖은 프로젝트), 소속을 모르면 막음(1-a 가), 한 요청의 같은 이름 함수는 함께(1-b 나)

사용: python test_v113.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 모의 서버다. 컴파일러는 쓰지 않는다(no_compile). 결과는 g++ 로 빌드해 본다(실제 cl, 실제 sLLM 으로는 확인되지 않음).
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








def vcproj(name, files):
    return ('<?xml version="1.0" encoding="Windows-1252"?>\n<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="%s">\n'
            '<Configurations><Configuration Name="Debug|Win32" ConfigurationType="1"><Tool Name="VCCLCompilerTool" AdditionalIncludeDirectories=".\\Inc"/>'
            '</Configuration></Configurations>\n<Files>\n%s</Files>\n</VisualStudioProject>\n'
            % (name, "".join('<File RelativePath=".\\%s"></File>\n' % f.replace("/", "\\") for f in files)))


UH = """#pragma once
int MakeKey(char* pOut);
"""
KC = """#include <string.h>
#include "Util.h"
int MakeKey(char* pOut)
{
    strcpy(pOut, "%s");
    return 1;
}
"""
UC = """#include "Util.h"
int Use%s()
{
    char sz[8];
    return MakeKey(sz);
}
"""
C1 = """static int Calc(int v)
{
    return v * 2;
}
int UseCalc1(int a)
{
    return Calc(a) + Calc(a + 1);
}
"""
C2 = """static int Calc(int v)
{
    return v + 100;
}
int UseCalc2(int a)
{
    return Calc(a);
}
"""
FILES = (("A/A.vcproj", vcproj("A", ["Src/Key.cpp", "Src/Use.cpp", "Inc/Util.h", "Src/Calc1.cpp", "Src/Calc2.cpp"])),
         ("A/Inc/Util.h", UH), ("A/Src/Key.cpp", KC % "A"), ("A/Src/Use.cpp", UC % "A"), ("A/Src/Calc1.cpp", C1), ("A/Src/Calc2.cpp", C2),
         ("B/B.vcproj", vcproj("B", ["Src/Key.cpp", "Src/Use.cpp", "Inc/Util.h"])),
         ("B/Inc/Util.h", UH), ("B/Src/Key.cpp", KC % "B"), ("B/Src/Use.cpp", UC % "B"))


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


pk = make_pkg("SCOPE", FILES)

# 1) 다른 프로젝트의 같은 이름(같은 꼴) 함수: A 만 고치고 전파도 A 안에서
MK = {"type": "modify", "instruction": "A 프로젝트의 MakeKey 에 크기 인자 int nSize 를 더한다", "names": ["MakeKey"], "words": [], "construct": "any", "files": ["A/*"]}
m = Mock(ans_factory(MK, [(r"MakeKey\(char\* pOut\)", "MakeKey(char* pOut, int nSize)")], [(r"MakeKey\((sz)\)", r"MakeKey(\1, sizeof(\1))")]))
r1 = run("proj", pk, m, ask=["A 프로젝트의 MakeKey 에 크기 인자 int nSize 를 더해 주세요"], impact="propagate")
m.close()
au, ak, ah = changed(r1, "A/Src/Use.cpp") or "", changed(r1, "A/Src/Key.cpp") or "", changed(r1, "A/Inc/Util.h") or ""
print([l for l in r1["impact"].splitlines() if "MakeKey" in l][:6])
check("1-나. 다른 프로젝트(B)에 같은 꼴의 MakeKey 가 있어도 A 의 변경을 막지 않음: A 의 선언·정의를 받고, 호출은 전파로 고침",
      "MakeKey(char* pOut, int nSize);" in ah and "MakeKey(char* pOut, int nSize)" in ak and "MakeKey(sz, sizeof(sz))" in au)
check("E3. 영향받는 곳을 A 프로젝트 안으로만 잡음: B 의 파일은 바뀌지 않음",
      all(changed(r1, x) is None for x in ("B/Src/Use.cpp", "B/Src/Key.cpp", "B/Inc/Util.h")) and "B/Src/Use.cpp" not in r1["impact"].split("## 함수의 범위")[0])
check("보고: impact.md 의 '함수의 범위와 같은 이름의 다른 함수' 절에 범위(프로젝트 A/A.vcproj)와 고치지 않은 B 의 정의를 적음",
      "## 함수의 범위와 같은 이름의 다른 함수" in r1["impact"] and "프로젝트 A/A.vcproj" in r1["impact"] and "B/Src/Key.cpp:3" in r1["impact"])
if HAVE_GXX:
    fa = {"Inc/Util.h": ah, "Src/Key.cpp": ak, "Src/Use.cpp": au, "Src/main.cpp": "int UseA(); int main() { return UseA() == 1 ? 0 : 1; }"}
    fb = {"Inc/Util.h": UH, "Src/Key.cpp": KC % "B", "Src/Use.cpp": UC % "B", "Src/main.cpp": "int UseB(); int main() { return UseB() == 1 ? 0 : 1; }"}
    oa = build_run("pa", {k: v for k, v in fa.items()}, ["Src/Key.cpp", "Src/Use.cpp", "Src/main.cpp"]) if False else None
    def bld(tag, fs):
        d = os.path.join(work, "gxx_" + tag)
        for name, text in fs.items():
            os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
            open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(text)
        p = subprocess.run(["g++", "-w", "-I", os.path.join(d, "Inc"), "-o", os.path.join(d, "t")] + [os.path.join(d, x) for x in fs if x.endswith(".cpp")], capture_output=True)
        return p.returncode == 0 and subprocess.run([os.path.join(d, "t")]).returncode == 0
    check("1-나. 결과를 프로젝트별로 g++ 빌드·실행: A(바뀜), B(그대로) 모두 됨", bld("pa", fa) and bld("pb", fb))

# 2) static 함수: 파일마다 따로
CA = {"type": "modify", "instruction": "Calc 함수에 int nMode 인자를 추가하고 호출하는 곳은 0을 넘긴다", "names": ["Calc"], "words": [], "construct": "any", "files": []}
dmap = [(r"static int Calc\(int v\)", "static int Calc(int v, int nMode)")]
cmap = [(r"Calc\(a\)", "Calc(a, 0)"), (r"Calc\(a \+ 1\)", "Calc(a + 1, 0)")]
m = Mock(ans_factory(CA, dmap, cmap))
r2 = run("static", pk, m, ask=["Calc 함수에 int nMode 인자를 추가하고 호출하는 곳은 0을 넘겨 주세요"], impact="propagate")
m.close()
c1, c2 = changed(r2, "A/Src/Calc1.cpp") or "", changed(r2, "A/Src/Calc2.cpp") or ""
print("static", [l for l in r2["impact"].splitlines() if "Calc" in l][:6])
check("1-나. 두 파일의 static Calc: 파일 범위로 갈라 각자 전파(0.11.2 는 '같은 이름 정의 2곳'으로 막음)",
      "static int Calc(int v, int nMode)" in c1 and "Calc(a, 0) + Calc(a + 1, 0)" in c1 and "static int Calc(int v, int nMode)" in c2 and "return Calc(a, 0);" in c2)
check("보고: 범위를 '파일 …(static)'으로 적음", "파일 A/Src/Calc1.cpp(static)" in r2["impact"] and "파일 A/Src/Calc2.cpp(static)" in r2["impact"])
if HAVE_GXX:
    check("1-나. static 결과를 g++ 빌드·실행", bld("st", {"Src/Calc1.cpp": c1, "Src/Calc2.cpp": c2,
                                                   "Src/main.cpp": "int UseCalc1(int); int UseCalc2(int); int main() { return UseCalc1(1) + UseCalc2(1) == 107 ? 0 : 1; }"}))

# 3) 1-b 나: 한쪽(Calc2)의 전파가 실패하면 같은 요청의 다른 쪽(Calc1)도 뺀다
m = Mock(ans_factory(CA, dmap, cmap, refuse=("Calc2.cpp",)))
r3 = run("group", pk, m, ask=["Calc 함수에 int nMode 인자를 추가하고 호출하는 곳은 0을 넘겨 주세요"], impact="propagate")
m.close()
print("group", [x["note"][:120] for x in r3["manual"]][:4])
check("1-b 나. 같은 요청의 같은 이름 함수 가운데 하나(Calc2)의 전파가 실패하면 다른 것(Calc1)의 변경도 함께 뺌",
      changed(r3, "A/Src/Calc1.cpp") is None and changed(r3, "A/Src/Calc2.cpp") is None
      and any("문서 43의 1-b" in (x["note"] or "") and x["path"] == "A/Src/Calc1.cpp" for x in r3["manual"])
      and "## 같은 요청의 같은 이름 함수를 함께 뺀 것" in r3["impact"])

# 4) 1-a 가: 프로젝트 파일이 없어 소속을 모르면 예전처럼 막는다
pk2 = make_pkg("LOOSE", [x for x in FILES if not x[0].endswith(".vcproj")])
m = Mock(ans_factory(MK, [(r"MakeKey\(char\* pOut\)", "MakeKey(char* pOut, int nSize)")], [(r"MakeKey\((sz)\)", r"MakeKey(\1, sizeof(\1))")]))
r4 = run("loose", pk2, m, ask=["A 프로젝트의 MakeKey 에 크기 인자 int nSize 를 더해 주세요"], impact="propagate")
m.close()
check("1-a 가. 프로젝트 파일이 없어 어느 프로젝트에 드는지 모르면 같은 이름 정의 2곳을 가르지 않고 막음(A 도 바뀌지 않음)",
      "int nSize" not in (changed(r4, "A/Src/Key.cpp") or "") and "범위로 가르지 못함" in r4["impact"])

# 5) report 는 0.11.2 와 같이 받고 적기만 한다. 범위 표는 report 에도 나온다
m = Mock(ans_factory(CA, dmap, cmap, refuse=("Calc2.cpp",)))
r5 = run("report", pk, m, ask=["Calc 함수에 int nMode 인자를 추가하고 호출하는 곳은 0을 넘겨 주세요"])
m.close()
check("report: 1-b 는 propagate 만(report 는 Calc1 의 변경을 받고 영향받는 곳을 적음), 범위 표는 report 에도 냄",
      "static int Calc(int v, int nMode)" in (changed(r5, "A/Src/Calc1.cpp") or "") and "파일 A/Src/Calc1.cpp(static)" in r5["impact"]
      and "## 같은 요청의 같은 이름 함수를 함께 뺀 것" not in r5["impact"])

# 6) 수정 하나를 뺄 때 같은 작업의 다른 줄 이슈에 그 사유를 덮어쓰지 않는다
UH2 = "#pragma once\nint MakeKey(char* pOut);\nvoid WriteLog(const char* pMsg);\n"
UC2 = """#include "Util.h"
int Two()
{
    char szA[8];
    MakeKey(szA);
    WriteLog(szA);
    return 0;
}
"""
pk3 = make_pkg("NOTE", (("Src/Util.h", UH2), ("Src/Two.cpp", UC2)))
LG = {"type": "modify", "instruction": "MakeKey 와 WriteLog 호출을 고친다", "names": ["MakeKey", "WriteLog"], "words": [], "construct": "call", "files": []}
m = Mock(ans_factory(LG, [(r"WriteLog\((szA)\)", r"WriteLog(\1, 1)"), (r"MakeKey\((szA)\);", r"MakeKey(\1);  ")], []))
r6 = run("note", pk3, m, ask=["MakeKey 와 WriteLog 호출을 고쳐 주세요"])
m.close()
mk = [x for x in r6["manual"] if x["line"] == 5]
wl = [x for x in r6["manual"] if x["line"] == 6]
print("note", r6["manual"])
check("수동 검토의 사유: 뺀 수정(WriteLog 줄)의 사유를 같은 작업의 다른 줄(MakeKey 줄) 이슈에 덮어쓰지 않음",
      wl and "WriteLog" in (wl[0]["note"] or "") and not any("WriteLog(szA, 1)" in (x["note"] or "") for x in mk))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
