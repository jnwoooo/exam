"""0.12.2: A-2(재시도 실패는 원인만), C-31·32(가상 함수·콜백은 수동), 위치 옮기기, 13(새 이름의 include), 8(공용 헤더), A-4(이어서 실행)

사용: python test_v122.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 모의 서버, 컴파일러는 cl 대신 g++ -fsyntax-only 를 끼운 것이다(실제 cl, 실제 sLLM 으로는 확인되지 않음).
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



def targets(user):
    return [x.strip() for x in re.findall(r"(?m)^- \d+번째 줄 \[[^\]]+\]: (.*)$", user)]


def intents(*its):
    return json.dumps({"intents": [{"type": "modify", "instruction": i, "names": n, "words": [], "construct": c, "files": []} for i, n, c in its]}, ensure_ascii=False)


def editor(rules, intent_json, extra=None):
    def ans(user):
        if "[요청 원문]" in user:
            return intent_json
        if extra:
            x = extra(user)
            if x is not None:
                return x
        tg, out = targets(user), []
        for ln in code_of(user).split("\n"):
            if ln.strip() not in tg:
                continue
            new = ln
            for a_, b_ in rules:
                new = re.sub(a_, b_, new)
            if new != ln:
                out.append(block(ln, new))
        return "\n".join(out) or "NO_CHANGE"
    return ans


def gxx_build(tag, fs, srcs, inc=()):
    d = os.path.join(work, "gxx_" + tag)
    for name, text in fs.items():
        os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
        open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(text)
    p = subprocess.run(["g++", "-w"] + ["-I" + os.path.join(d, x) for x in inc] + ["-o", os.path.join(d, "t")] + [os.path.join(d, x) for x in srcs], capture_output=True)
    if p.returncode:
        return "빌드 실패: " + p.stderr.decode("utf-8", "replace")[:300]
    return "실행 %d" % subprocess.run([os.path.join(d, "t")]).returncode


# ---- A-2: 재시도 뒤에도 걸리면 원인(WriteLog 호출)만 빼고 같은 작업의 Calc 변경은 남긴다(빌드 환경)
C2 = """#include <stdio.h>
void WriteLog(const char* p);
static int Calc(int v)
{
    return v + 100;
}
int UseCalc2(int a)
{
    WriteLog("calc2");
    return Calc(a);
}
void WriteLog(const char* p) { printf("%s\\n", p); }
"""
m = Mock(editor([(r"static int Calc\(int v\)", "static int Calc(int v, int nMode)"), (r"return Calc\(a\);", "return Calc(a, 0);"),
                 (r'WriteLog\("calc2"\);', 'WriteLog(__LINE__, "calc2");')],
                intents(("Calc 에 int nMode 인자를 더하고 호출은 0 을 넘긴다", ["Calc"], "any"), ("WriteLog 호출에 __LINE__ 을 더한다", ["WriteLog"], "call"))))
fake_tools(True)
try:
    ra = run("a2", make_pkg("A2", (("Src/Calc2.cpp", C2),)), m, ask=["Calc 에 int nMode 인자를 더하고 호출은 0 을 넘겨 주세요", "WriteLog 호출에 __LINE__ 을 더해 주세요"], no_compile=False)
finally:
    fake_tools(False)
m.close()
oa = changed(ra, "Src/Calc2.cpp") or ""
print("A-2", oa)
check("A-2. 재시도 뒤에도 컴파일에 걸린 수정(WriteLog 호출)만 빼고, 같은 작업의 Calc 변경은 남김(전에는 작업 전체를 뺌)",
      "static int Calc(int v, int nMode)" in oa and "return Calc(a, 0);" in oa and 'WriteLog("calc2");' in oa and "원인 수정만 빼고 나머지를 둔 것 1건" in ra["impact"])
if HAVE_GXX:
    check("A-2. 결과를 g++ 로 빌드·실행", gxx_build("a2", {"Src/Calc2.cpp": oa, "Src/main.cpp": "int UseCalc2(int); int main() { return UseCalc2(1) == 101 ? 0 : 1; }"},
                                                ["Src/Calc2.cpp", "Src/main.cpp"]) == "실행 0")

# ---- C-31: 가상 함수의 머리 변경은 report 에서도 받지 않는다
BH = """#pragma once
class CBase
{
public:
    virtual int OnRecv(char* p) { return 0; }
};
class CDerived : public CBase
{
public:
    int OnRecv(char* p);
};
"""
DC = """#include "Base.h"
int CDerived::OnRecv(char* p)
{
    return 1;
}
"""
m = Mock(editor([(r"OnRecv\(char\* p\)", "OnRecv(char* p, int n)")], intents(("CDerived::OnRecv 에 int n 인자를 더한다", ["OnRecv"], "any"))))
rv = run("virt", make_pkg("VIRT", (("Src/Base.h", BH), ("Src/Derived.cpp", DC))), m, ask=["CDerived::OnRecv 에 int n 인자를 더해 주세요"])
m.close()
print("C-31", [l for l in rv["impact"].splitlines() if "OnRecv" in l][:3])
check("C-31. 가상 함수(재정의)의 머리 변경은 report 에서도 받지 않고 수동 검토(사유: 가상 함수)",
      "int n" not in (changed(rv, "Src/Derived.cpp") or "") and "기각(모든 모드: 수동 검토)" in rv["impact"] and "가상 함수의 머리 변경" in rv["impact"])

# ---- C-32: 콜백으로 넘기는 함수의 머리 변경
CB = """typedef int (*PFN)(int);
int Register(PFN f);
int OnTimer(int id)
{
    return id;
}
int Init()
{
    return Register((PFN)OnTimer);
}
"""
m = Mock(editor([(r"int OnTimer\(int id\)", "int OnTimer(int id, int n)")], intents(("OnTimer 에 int n 인자를 더한다", ["OnTimer"], "any"))))
rc = run("cb", make_pkg("CB", (("Src/Cb.cpp", CB),)), m, ask=["OnTimer 에 int n 인자를 더해 주세요"])
m.close()
check("C-32. 함수 포인터·콜백으로 넘기는 함수의 머리 변경은 report 에서도 받지 않고 수동 검토",
      "int n" not in (changed(rc, "Src/Cb.cpp") or "") and "함수 포인터·콜백으로 넘기는 함수의 머리 변경" in rc["impact"])

# ---- 위치 옮기기: 검증이 앞의 규칙 수정(_strdup)을 빼도 뒤의 sLLM 수정(LogMsg)은 제자리에 들어간다
RS = """#include <string.h>
char* Dup(const char* s)
{
    return strdup(s);
}
void Log(const char* p);
void LogMsg(const char* p);
int Use()
{
    Log("x");
    return 0;
}
"""
CL0 = V.run_cl_syntax


def strdup_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    ok, diags, raw = gxx_cl(tools, src_abs, cwd, flags, timeout, arch)
    for no, line in enumerate(open(src_abs, encoding="cp949", errors="replace").read().split("\n"), 1):
        if "_strdup(" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C3861", "msg": "'_strdup': identifier not found"})
    return ok, diags, raw


m = Mock(editor([(r'\bLog\("x"\);', 'LogMsg("x");')], intents(("Log 호출을 LogMsg 로 바꾼다", ["Log"], "call"))))
fake_tools(True)
V.run_cl_syntax = strdup_cl
try:
    rr = run("rebase", make_pkg("REB", (("Src/R.cpp", RS),)), m, ask=["Log 호출을 LogMsg 로 바꿔 주세요"], no_compile=False, deprecated="fix")
finally:
    fake_tools(False)
m.close()
orr = changed(rr, "Src/R.cpp") or ""
print("rebase", orr, [l for l in rr["log"].splitlines() if "위치를 옮겼" in l][:2])
check("위치 옮기기: 검증이 앞의 규칙 수정(strdup -> _strdup)을 빼도 뒤의 sLLM 수정(LogMsg)은 옮긴 자리에 들어감(전에는 조용히 빠짐)",
      "return strdup(s);" in orr and 'LogMsg("x");' in orr and "위치를 옮겼습니다" in rr["log"])

# ---- 13: 새 이름의 include
H13 = """#pragma once
#include "Base13.h"
int MakeKey(char* pOut);
"""
K13 = """#include <string.h>
#include "K.h"
int MakeKey(char* pOut)
{
    strcpy(pOut, "K");
    return 1;
}
int UseK()
{
    char sz[8];
    return MakeKey(sz);
}
"""
N13 = """#include "K.h"
int Net(const char* ip)
{
    unsigned long a = inet_addr(ip);
    return (int)a;
}
"""
W13 = """#include "K.h"
int Cmp(const wchar_t* a, const wchar_t* b)
{
    return wcscmp(a, b);
}
"""
pk13 = make_pkg("INC13", (("Src/Base13.h", "#pragma once\n"), ("Src/K.h", H13), ("Src/K.cpp", K13), ("Src/N.cpp", N13), ("Src/W.cpp", W13)))


def ans13(user):
    if "[새로 쓰인 이름]" in user:
        return "INCLUDE: <wchar.h>" if "_wcsicmp" in user else "NONE"
    return None


m = Mock(editor([(r"int MakeKey\(char\* pOut\)", "int MakeKey(char* pOut, size_t nSize)"), (r"MakeKey\((sz)\)", r"MakeKey(\1, sizeof(\1))"),
                 (r'strcpy\(pOut, "K"\);', 'strcpy_s(pOut, nSize, "K");'),
                 (r"unsigned long a = inet_addr\(ip\);", "unsigned long a = 0; inet_pton(2, ip, &a);"), (r"wcscmp\(a, b\)", "_wcsicmp(a, b)")],
                intents(("MakeKey 에 size_t nSize 를 더하고 strcpy 는 strcpy_s 로", ["MakeKey", "strcpy"], "any"), ("inet_addr 를 inet_pton 으로", ["inet_addr"], "any"),
                        ("wcscmp 를 대소문자 무시 비교로", ["wcscmp"], "any")), extra=ans13))
r13 = run("inc13", pk13, m, ask=["MakeKey 에 크기 인자를 더하고 strcpy 를 보안 함수로 바꿔 주세요", "inet_addr 를 새 함수로 바꿔 주세요", "wcscmp 를 대소문자를 무시하게 바꿔 주세요"])
m.close()
h13, k13, n13, w13 = (changed(r13, x) or "" for x in ("Src/K.h", "Src/K.cpp", "Src/N.cpp", "Src/W.cpp"))
print("13", h13, "|", w13[:120], [x["note"][:90] for x in r13["manual"] if x["rule_id"] == "AUTO-INCLUDE"])
check("13. 표: 헤더의 선언이 새로 쓴 size_t 를 위해 stddef.h 를 마지막 #include 다음 줄에 넣음",
      '#include "Base13.h"\n#include <stddef.h>\nint MakeKey(char* pOut, size_t nSize);' in h13)
check("13. 원래 코드가 같은 헤더의 이름(strcpy)을 쓰면 그 헤더는 보이는 것으로 보고 넣지 않음(strcpy_s 에 string.h 를 또 넣지 않음)",
      k13.count("#include <string.h>") == 1)
check("13. SDK 헤더(inet_pton -> ws2tcpip.h)는 넣지 않고 수동 검토로 남김",
      "ws2tcpip.h" not in n13 and any("ws2tcpip.h" in (x["note"] or "") and "자동으로 넣지 않음" in (x["note"] or "") for x in r13["manual"]))
check("13. 표에 없는 이름(_wcsicmp)은 컴파일러가 없을 때 파일 하나에 한 번 sLLM 에 묻고, 답(허용 목록 안의 wchar.h)을 넣음",
      "#include <wchar.h>" in w13 and sum(1 for p in m.prompts if "[새로 쓰인 이름]" in p) >= 1)
# 묶음: 그 이름을 쓴 수정이 빠지면 include 도 뺀다
K14 = K13.replace("return MakeKey(sz);", "return MakeKey(sz);")
m = Mock(editor([(r"return MakeKey\(sz\);", "size_t n = 8; return MakeKey(sz, n);")], intents(("MakeKey 호출에 크기를 넘긴다", ["MakeKey"], "call"))))
r14 = run("inc14", make_pkg("INC14", (("Src/Base13.h", "#pragma once\n"), ("Src/K.h", H13), ("Src/K.cpp", K13))), m, ask=["MakeKey 호출에 크기를 넘겨 주세요"])
m.close()
k14 = changed(r14, "Src/K.cpp")
print("14", k14)
check("13. 묶음: size_t 를 쓴 수정이 정합 검사로 빠지면 그 수정 때문에 넣은 stddef.h 도 함께 뺌", k14 is None or "stddef.h" not in k14)

# include 가 하나도 없는 헤더: #pragma once 다음 줄에 넣음, 같은 수동 검토를 두 번 남기지 않음
H15 = """#pragma once
int MakeKey(char* pOut);
"""
m = Mock(editor([(r"int MakeKey\(char\* pOut\);", "int MakeKey(char* pOut, size_t nSize);")], intents(("MakeKey 에 size_t nSize 를 더한다", ["MakeKey"], "any"))))
r15 = run("inc15", make_pkg("INC15", (("Src/K.h", H15),)), m, ask=["MakeKey 에 크기 인자를 더해 주세요"])
m.close()
check("13. include 가 하나도 없는 헤더는 #pragma once 다음 줄에 넣음", (changed(r15, "Src/K.h") or "").startswith("#pragma once\n#include <stddef.h>\nint MakeKey(char* pOut, size_t nSize);"))

# ---- 8: 공용 헤더(두 프로젝트가 함께 부르는 헤더)의 선언 변경을 두 프로젝트에 전파
CU = """#pragma once
int MakeKey(char* pOut);
"""
KC8 = """#include <string.h>
#include "../../Common/Util.h"
int MakeKey(char* pOut)
{
    strcpy(pOut, "%s");
    return 1;
}
"""
UC8 = """#include "../../Common/Util.h"
int Use%s()
{
    char sz[8];
    return MakeKey(sz);
}
"""
F8 = (("Common/Util.h", CU),
      ("A/A.vcproj", vcproj("A", ["Src/Key.cpp", "Src/Use.cpp"])), ("A/Src/Key.cpp", KC8 % "A"), ("A/Src/Use.cpp", UC8 % "A"),
      ("B/B.vcproj", vcproj("B", ["Src/Key.cpp", "Src/Use.cpp"])), ("B/Src/Key.cpp", KC8 % "B"), ("B/Src/Use.cpp", UC8 % "B"))


def ans8(user):
    p = re.search(r"([AB]/Src/\w+\.cpp|Common/Util\.h)", user[:800])
    if "바뀐 선언에 맞춘다" not in user and p and p.group(1) not in ("Common/Util.h", "A/Src/Key.cpp"):
        return "NO_CHANGE"                                     # 첫 차례에는 공용 헤더와 A 의 정의만 고친다(나머지는 전파가 맞춘다)
    return None


m = Mock(editor([(r"MakeKey\(char\* pOut\)", "MakeKey(char* pOut, int nSize)"), (r"MakeKey\((sz)\)", r"MakeKey(\1, sizeof(\1))")],
                intents(("MakeKey 에 int nSize 를 더한다", ["MakeKey"], "any")), extra=ans8))
r8 = run("shared", make_pkg("SHARED", F8), m, ask=["MakeKey 에 int nSize 를 더해 주세요"], impact="propagate")
m.close()
o8 = {x: changed(r8, x) or "" for x in ("Common/Util.h", "A/Src/Key.cpp", "B/Src/Key.cpp", "A/Src/Use.cpp", "B/Src/Use.cpp")}
print("8", {k: ("nSize" in v or "sizeof" in v) for k, v in o8.items()}, [l for l in r8["impact"].splitlines() if "공용 헤더" in l][:2])
check("8. 공용 헤더의 선언 변경: 그 헤더를 쓰는 두 프로젝트를 한 범위로 보아 B 의 정의와 두 프로젝트의 호출까지 전파(전에는 판정 못 함으로 막음)",
      all("int nSize" in o8[x] for x in ("Common/Util.h", "A/Src/Key.cpp", "B/Src/Key.cpp")) and all("sizeof(sz)" in o8[x] for x in ("A/Src/Use.cpp", "B/Src/Use.cpp"))
      and "공용 헤더를 거쳐 함께 봄" in r8["impact"])
if HAVE_GXX:
    oks = []
    for p in "AB":
        fs = {"Common/Util.h": o8["Common/Util.h"] or CU, "%s/Src/Key.cpp" % p: o8["%s/Src/Key.cpp" % p] or KC8 % p, "%s/Src/Use.cpp" % p: o8["%s/Src/Use.cpp" % p] or UC8 % p,
              "%s/Src/main.cpp" % p: "int Use%s(); int main() { return Use%s() == 1 ? 0 : 1; }" % (p, p)}
        oks.append(gxx_build("sh" + p, fs, ["%s/Src/Key.cpp" % p, "%s/Src/Use.cpp" % p, "%s/Src/main.cpp" % p]))
    check("8. 결과를 프로젝트별로 g++ 빌드·실행", oks == ["실행 0", "실행 0"])
m = Mock(editor([(r"MakeKey\(char\* pOut\)", "MakeKey(char* pOut, int nSize)"), (r"MakeKey\((sz)\)", r"MakeKey(\1, sizeof(\1))")],
                intents(("MakeKey 에 int nSize 를 더한다", ["MakeKey"], "any")), extra=ans8))
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "shared1"), make_pkg("SHARED1", F8), m.url, from_vs="2008", no_compile=True, max_parallel=2,
                                 ask=["MakeKey 에 int nSize 를 더해 주세요"], impact="propagate"))
ctx.cfg["limits"]["impact_max_projects"] = 1
try:
    V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    run1 = ctx.run_dir
finally:
    ctx.store.close()
    V._SINK.close()
m.close()
check("8. 한도(limits.impact_max_projects=1)를 넘으면 예전처럼 막음", "int nSize" not in (changed({"run": run1}, "Common/Util.h") or ""))

# ---- A-4: 이어서 실행(--resume)에서도 1-b(같은 요청의 같은 이름)가 같은 결과를 낸다
C1 = """static int Calc(int v)
{
    return v * 2;
}
int UseCalc1(int a)
{
    return Calc(a) + Calc(a + 1);
}
"""
C2b = """static int Calc(int v)
{
    return v + 100;
}
int UseCalc2(int a)
{
    return Calc(a);
}
"""
FA = (("A/A.vcproj", vcproj("A", ["Src/Calc1.cpp", "Src/Calc2.cpp"])), ("A/Src/Calc1.cpp", C1), ("A/Src/Calc2.cpp", C2b))


CALLS = [(r"Calc\(a\)", "Calc(a, 0)"), (r"Calc\(a \+ 1\)", "Calc(a + 1, 0)")]


def ans_g(user):
    if "바뀐 선언에 맞춘다" in user:                           # 전파 작업: 호출을 맞춘다. Calc2 는 맞추지 못한다(-> 1-b 로 Calc1 도 빠져야 한다)
        if "Calc2.cpp" in user:
            return "NO_CHANGE"
        return editor(CALLS, "")(user)
    return None


def mk():
    return Mock(editor([(r"static int Calc\(int v\)", "static int Calc(int v, int nMode)")],
                       intents(("Calc 에 int nMode 를 더하고 호출은 0 을 넘긴다", ["Calc"], "any")), extra=ans_g))


pkA = make_pkg("RESUME", FA)
m = mk()
full = run("full", pkA, m, ask=["Calc 에 int nMode 를 더하고 호출은 0 을 넘겨 주세요"], impact="propagate")
m.close()
m = mk()
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "res"), pkA, m.url, from_vs="2008", no_compile=True, max_parallel=1,
                                 ask=["Calc 에 int nMode 를 더하고 호출은 0 을 넘겨 주세요"], impact="propagate", max_calls=2))
try:
    code1 = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    rd = ctx.run_dir
finally:
    ctx.store.close()
    V._SINK.close()
lst = os.path.join(rd, "out", "retry_list.md")                # (0.14.0) 이어서 실행 대신 재처리: 모든 주제에 '예'
txt = open(lst, encoding="utf-8").read().replace("- 다시: \n", "- 다시: 예\n")
open(lst, "w", encoding="utf-8").write(txt)
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "res"), None, m.url, max_parallel=1, retry=rd))
try:
    code2 = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    rd2 = ctx.run_dir
finally:
    ctx.store.close()
    V._SINK.close()
m.close()
same = all(changed(full, x) == changed({"run": rd2}, x) for x in ("A/Src/Calc1.cpp", "A/Src/Calc2.cpp"))
print("A-4", code1, code2, changed({"run": rd2}, "A/Src/Calc1.cpp"))
check("A-4. 재처리(0.14.0): 예산으로 멈춘(종료 코드 4) 뒤 모든 주제를 고른 --retry 의 결과가 한 번에 돈 결과와 같음(1-b 로 Calc 두 파일 모두 빠짐)",
      code1 == 4 and same and changed(full, "A/Src/Calc1.cpp") is None)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
