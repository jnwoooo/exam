"""0.12.1: 검증 단계(S8)의 원인 수정만 빼기(H-29), 같은 범위의 같은 이름 함께 빼고 다시 검사(H-30), 헤더는 include 하는 모든 소스로(H-35), stddef.h 이름 겹침

사용: python test_v121.py <vupdate.py 가 있는 폴더> <작업 폴더>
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








UH = """#pragma once
int MakeKey(char* pOut);
inline int Ver() { return 1; }
"""
KC = """#include <string.h>
#include "Util.h"
int MakeKey(char* pOut)
{
    strcpy(pOut, "K");
    return 1;
}
"""
AC = """#include "Util.h"
int UseA()
{
    char sz[8];
    return MakeKey(sz) + Ver();
}
"""
BC = """#include "Util.h"
int UseB()
{
    char sz[8];
    return MakeKey(sz);
}
"""
CC = """#include "../Src/Util.h"
int UseC()
{
    char sz[8];
    return MakeKey(sz);
}
"""
MAIN = "int UseA(); int UseB(); int UseC(); int main() { return UseA() + UseB() + UseC() == 5 ? 0 : 1; }"
FILES = (("Src/Util.h", UH), ("Src/Key.cpp", KC), ("Src/A.cpp", AC), ("Src/B.cpp", BC), ("Other/C.cpp", CC))


def targets(user):
    return [x.strip() for x in re.findall(r"(?m)^- \d+번째 줄 \[[^\]]+\]: (.*)$", user)]


def ans(user):
    if "[요청 원문]" in user:
        t = user.split("[요청 원문]")[1][:200]
        if "Ver" in t:
            return json.dumps({"intents": [{"type": "modify", "instruction": "Ver 가 돌려주는 값을 2 로 바꾼다", "names": ["Ver"], "words": [], "construct": "any", "files": []}]}, ensure_ascii=False)
        return json.dumps({"intents": [{"type": "modify", "instruction": "MakeKey 에 크기 인자 int nSize 를 더하고 호출을 맞춘다", "names": ["MakeKey"], "words": [], "construct": "any", "files": []}]}, ensure_ascii=False)
    if "Other/C.cpp" in user[:600] or "UseC" in code_of(user):
        return "NO_CHANGE"                                     # 모델이 C.cpp 의 호출을 놓친다
    tg, out = targets(user), []
    for ln in code_of(user).split("\n"):
        if ln.strip() not in tg:
            continue
        new = re.sub(r"MakeKey\(char\* pOut\)", "MakeKey(char* pOut, int nSize)", ln)
        new = re.sub(r"MakeKey\((sz)\)", r"MakeKey(\1, sizeof(\1))", new)
        if "inline int Ver()" in ln:
            new = ln.replace("return 1;", "return 2;")
        if new != ln:
            out.append(block(ln, new))
    return "\n".join(out) or "NO_CHANGE"


def outputs(res):
    fs = {}
    for rel, orig in FILES:
        fs[rel] = changed(res, rel) or orig
    return fs


def build_all(tag, fs):
    d = os.path.join(work, "gxx_" + tag)
    for name, text in list(fs.items()) + [("Src/main.cpp", MAIN)]:
        os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
        open(os.path.join(d, name), "w", encoding="utf-8", newline="\n").write(text)
    p = subprocess.run(["g++", "-w", "-o", os.path.join(d, "t")] + [os.path.join(d, x) for x in ("Src/Key.cpp", "Src/A.cpp", "Src/B.cpp", "Other/C.cpp", "Src/main.cpp")],
                       capture_output=True)
    if p.returncode:
        return "빌드 실패: " + p.stderr.decode("utf-8", "replace")[:300]
    return "실행 %d" % subprocess.run([os.path.join(d, "t")]).returncode


pk = make_pkg("S8", FILES)
fake_tools(True)
try:
    m = Mock(ans)
    r = run("s8", pk, m, ask=["MakeKey 에 크기 인자 int nSize 를 더하고 호출을 맞춰 주세요", "Ver 가 돌려주는 값을 2 로 바꿔 주세요"], no_compile=False)
    m.close()
finally:
    fake_tools(False)
fs = outputs(r)
print({k: v.replace("\n", " ")[:80] for k, v in fs.items()})
print([l for l in r["log"].splitlines() if "[S8" in l and ("원인" in l or "함께" in l or "다시 검사" in l or "불합격" in l)][:8])
b = build_all("s8", fs)
print("빌드", b)
check("H-35. 헤더는 include 하는 모든 소스로 컴파일: S6 이 보지 않은 고치지 않은 소스(Other/C.cpp)의 새 오류를 검증 단계가 잡음",
      any("Src/Util.h: 검증 불합격" in l for l in r["log"].splitlines()))
check("H-29. 원인 수정만 뺌: MakeKey 의 선언 수정은 빠지고, 같은 헤더의 다른 요청 수정(Ver 의 return 2)은 남음(전에는 헤더의 sLLM 수정을 모두 뺌)",
      "int nSize" not in fs["Src/Util.h"] and "return 2;" in fs["Src/Util.h"])
check("H-30. 같은 범위의 같은 이름 수정(Key.cpp 의 정의, A.cpp·B.cpp 의 호출)도 함께 빼고 그 파일들을 다시 검사함",
      all("nSize" not in fs[x] and "sizeof(sz)" not in fs[x] for x in ("Src/Key.cpp", "Src/A.cpp", "Src/B.cpp"))
      and "같은 범위의 같은 이름 수정" in r["log"] and "다시 검사합니다" in r["log"])
if HAVE_GXX:
    check("제2목표: 결과를 사람이 손대지 않고 g++ 로 빌드·실행(UseA 는 Ver 가 2 라 1+2, 합이 5)", b == "실행 0")

# stddef.h 이름 겹침: 패키지가 size_t 를 직접 정의했으면 stddef.h 를 넣지 않고 offsetof 치환도 하지 않음
H = """#pragma once
typedef unsigned int size_t;
#pragma pack(push, 1)
typedef struct _MSG_HDR {
    char szCode[4];
    char szLen[6];
    char cType;
} MSG_HDR;
#pragma pack(pop)
"""
SC = """#include <string.h>
#include "Msg.h"
int SendRaw(char* p, int n);
int Build()
{
    char b[16];
    memcpy(b, "R001", 4);
    memcpy(b + 4, "000100", 6);
    b[10] = 'Q';
    return SendRaw(b, 11);
}
"""
req = os.path.join(work, "clash_req.json")
open(req, "w", encoding="utf-8").write(json.dumps({"features": [{"id": "REQ-BUF", "type": "buffer_fields", "llm": "off"}]}))
rc = run("clash", make_pkg("CLASH", (("Src/Msg.h", H), ("Src/S.cpp", SC))), None, request=req)
scan = open(os.path.join(rc["run"], "out", "struct_scan.md"), encoding="utf-8").read()
oc = changed(rc, "Src/S.cpp") or ""
check("stddef.h 이름 겹침: 패키지가 size_t 를 직접 정의하면 stddef.h 를 넣지 않고 offsetof 치환도 하지 않음(사유를 적음)",
      "#include <stddef.h>" not in oc and "offsetof" not in oc and "겹칠 수 있어 넣지 않음" in scan)
H2 = H.replace("typedef unsigned int size_t;", "#define offsetof(s, m) ((int)&(((s*)0)->m))")
rd = run("ownoff", make_pkg("OWNOFF", (("Src/Msg.h", H2), ("Src/S.cpp", SC))), None, request=req)
od = changed(rd, "Src/S.cpp") or ""
check("패키지가 offsetof 를 직접 정의했으면 그것을 쓰고 stddef.h 는 넣지 않음", "offsetof(MSG_HDR" in od and "#include <stddef.h>" not in od)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
