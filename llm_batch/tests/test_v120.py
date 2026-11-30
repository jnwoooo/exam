"""0.12.0: 리팩토링 뒤의 동작 확인과 R2(S6 끝 정리를 바뀌지 않을 때까지 번갈아)

사용: python test_v120.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 모의 서버다. 컴파일러는 쓰지 않는다(no_compile). 실제 cl, 실제 sLLM 으로는 확인되지 않음.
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



def bld(tag, fs):
    d = os.path.join(work, "gxx_" + tag)
    for name, text in fs.items():
        os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
        open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(text)
    p = subprocess.run(["g++", "-w", "-I", os.path.join(d, "Inc"), "-o", os.path.join(d, "t")] + [os.path.join(d, x) for x in fs if x.endswith(".cpp")], capture_output=True)
    return p.returncode == 0 and subprocess.run([os.path.join(d, "t")]).returncode == 0


MKALL = {"type": "modify", "instruction": "MakeKey 에 크기 인자 int nSize 를 더한다", "names": ["MakeKey"], "words": [], "construct": "any", "files": []}
DM = [(r"MakeKey\(char\* pOut\)", "MakeKey(char* pOut, int nSize)")]
CM = [(r"MakeKey\((sz)\)", r"MakeKey(\1, sizeof(\1))")]


def ans_scope(mode):
    """첫 차례: A 만 머리를 바꾸고 B 는 고치지 않는다(모델이 놓침). 범위 확인 물음: mode 에 따라 고침 / 해당 없음 / 애매"""
    base = ans_factory(MKALL, DM, CM)
    def ans(user):
        if "[요청 원문]" in user:
            return base(user)
        if "[같은 요청의 다른 범위]" in user:
            if mode == "change":
                return base(user)
            if mode == "na":
                return "NO_CHANGE\n해당 없음: B 의 MakeKey 는 키 형식이 고정 길이라 크기 인자가 필요 없다"
            return "NO_CHANGE"
        if "B/" in user.split("[코드 조각]")[0] + user[:400] and "바뀐 선언에 맞춘다" not in user:
            return "NO_CHANGE"
        return base(user)
    return ans


def path_of(user):
    m = re.search(r"(?m)^\[파일\]\s*(\S+)", user) or re.search(r"([AB]/(?:Src|Inc)/\w+\.(?:cpp|h))", user)
    return m.group(1) if m else ""


def ans_scope2(mode):
    base = ans_factory(MKALL, DM, CM)
    def ans(user):
        if "[요청 원문]" in user:
            return base(user)
        if "[같은 요청의 다른 범위]" in user:
            if mode == "change":
                return base(user)
            if mode == "na":
                return "NO_CHANGE\n해당 없음: B 의 MakeKey 는 키 형식이 고정 길이라 크기 인자가 필요 없다"
            return "NO_CHANGE"
        if path_of(user).startswith("B/") and "바뀐 선언에 맞춘다" not in user:
            return "NO_CHANGE"
        return base(user)
    return ans



# R2: 정합 검사가 B 의 MakeKey 를 모두 뺀 뒤 1-b 를 다시 보아 A 도 뺀다
KB = """#include <string.h>
int MakeKey(char* pOut)
{
    strcpy(pOut, "B");
    return 1;
}
int Self()
{
    char s[4];
    return MakeKey(s);
}
"""
F3 = tuple((p, t) for p, t in FILES if p.startswith("A/")) + (("B/B.vcproj", vcproj("B", ["Src/Key.cpp"])), ("B/Src/Key.cpp", KB))   # B 는 정의와 호출이 한 작업(영향받는 곳 없음)
pk3 = make_pkg("R2", F3)


def ans_r2(user):
    if "[요청 원문]" in user:
        return json.dumps({"intents": [MKALL]}, ensure_ascii=False)
    prop = "바뀐 선언에 맞춘다" in user
    tg, out = targets(user), []
    for ln in code_of(user).split("\n"):
        if ln.strip() not in tg:
            continue
        new = ln
        for a_, b_ in (CM if prop else DM + [(r"return MakeKey\(s\);", "return MakeKey(s, \"x\");")]):   # B 의 정의와 같은 작업의 호출을 틀리게(인자 수는 맞고 종류가 틀림: int 에 문자열)
            new = re.sub(a_, b_, new)
        if new != ln:
            out.append(block(ln, new))
    return "\n".join(out) or "NO_CHANGE"


m = Mock(ans_r2)
r2 = run("r2", pk3, m, ask=["MakeKey 에 크기 인자 int nSize 를 더해 주세요"], impact="propagate")
m.close()
print("R2", [x["note"][:100] for x in r2["manual"]][:5])
print([l for l in r2["log"].splitlines() if "S6 끝 정리" in l or "정합 검사(" in l or "같은 요청의 같은 이름" in l][:8])
check("R2. 정합 검사가 B 의 MakeKey(정의·호출)를 빼면 1-b 를 다시 보아 A 의 MakeKey 도 뺌(0.11.5 는 A 만 들어간 채로 끝남)",
      changed(r2, "B/Src/Key.cpp") is None and "int nSize" not in (changed(r2, "A/Src/Key.cpp") or "") and "int nSize" not in (changed(r2, "A/Inc/Util.h") or "")
      and any("인자 수 정합 검사" in (x["note"] or "") for x in r2["manual"]))
check("R2. 로그에 다시 본 차례를 남김", "S6 끝 정리 2차" in r2["log"])
ma = [x for x in r2["manual"] if x["path"].startswith("A/") and x["rule_id"] == "ASK-1-1" and x["line"] in (2, 3)]
print("ma", [(x["path"], x["line"], (x["note"] or "")[:80]) for x in ma])
check("정합 검사 2 의 범위: B 에 남은 호출 MakeKey(s) 때문에 A 의 선언 수정을 정합 검사가 빼지 않음(A 는 1-b 로 빠짐)",
      ma and all("문서 43의 1-b" in (x["note"] or "") and "B/Src/Key.cpp MakeKey(s)" not in (x["note"] or "") for x in ma))
if HAVE_GXX:
    def bld2(tag, fs, srcs):
        d = os.path.join(work, "gxx_" + tag)
        for name, text in fs.items():
            os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
            open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(text)
        q = subprocess.run(["g++", "-w", "-I", os.path.join(d, "Inc"), "-o", os.path.join(d, "t")] + [os.path.join(d, x) for x in srcs], capture_output=True)
        return q.returncode == 0 and subprocess.run([os.path.join(d, "t")]).returncode == 0
    fa = {"Inc/Util.h": changed(r2, "A/Inc/Util.h") or UH, "Src/Key.cpp": changed(r2, "A/Src/Key.cpp") or KC % "A", "Src/Use.cpp": changed(r2, "A/Src/Use.cpp") or UC % "A",
          "Src/main.cpp": "int UseA(); int main() { return UseA() == 1 ? 0 : 1; }"}
    fb = {"Src/Key.cpp": changed(r2, "B/Src/Key.cpp") or KB, "Src/main.cpp": "int Self(); int main() { return Self() == 1 ? 0 : 1; }"}
    check("R2. 결과를 프로젝트별로 g++ 빌드·실행", bld2("r2a", fa, ["Src/Key.cpp", "Src/Use.cpp", "Src/main.cpp"]) and bld2("r2b", fb, ["Src/Key.cpp", "Src/main.cpp"]))

# 리팩토링: 선언 찾기는 한 벌(_overload_table 이 _decl_rows 를 씀), 수정 빼기 도우미, S6 끝 정리 함수
src_v = open(os.path.join(sys.argv[1], "vupdate.py"), encoding="utf-8").read()
ot = src_v[src_v.index("def _overload_table("):src_v.index("def _ovl_ptype(")]
check("리팩토링: _overload_table 은 _decl_rows 를 쓰고 정규식을 따로 두지 않음", "_decl_rows(d)" in ot and "re.compile" not in ot)
check("리팩토링: S6 끝 정리는 _s6_finalize 하나(0.14.0: 보통 실행과 재처리의 두 곳에서 부름), 작업 다시 열기는 _reopen_task 하나",
      src_v.count("        _s6_finalize(ctx)\n") == 2 and src_v.count("        _reopen_task(ctx, t, ") == 2)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
