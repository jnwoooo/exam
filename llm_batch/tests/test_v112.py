"""0.11.2: propagate 의 겹침(같은 요청이 이미 맞춘 호출), 인자 수 정합 검사(선언과 호출이 함께), 전처리기 줄만 넣은 수정

사용: python test_v112.py <vupdate.py 가 있는 폴더> <작업 폴더>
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







import sqlite3
UH = """#pragma once
int MakeKey(char* pOut);
void WriteLog(const char* pMsg);
"""
KC = """#include <string.h>
#include <stdio.h>
#include "Util.h"
int MakeKey(char* pOut)
{
    pOut[0] = 'K'; pOut[1] = 0;
    return 1;
}
void WriteLog(const char* pMsg)
{
    printf("%s\\n", pMsg);
}
"""
UC = """#include "Util.h"
int KeyLen()
{
    char szKey[16];
    return MakeKey(szKey);
}
int KeyTwice()
{
    char szA[8];
    char szB[8];
    MakeKey(szA);
    WriteLog(szA);
    return MakeKey(szB);
}
"""
ASK = "MakeKey 함수에 버퍼 크기 인자(int nSize)를 추가하고 호출하는 곳도 맞춰 주세요."


def ans_factory(log_extra=False):
    def ans(user):
        if "[요청 원문]" in user:
            return json.dumps({"intents": [{"type": "modify", "instruction": "MakeKey 함수에 버퍼 크기 인자(int nSize)를 추가하고 호출하는 곳도 맞춘다",
                                            "names": ["MakeKey"] + (["WriteLog"] if log_extra else []), "words": [], "construct": "any", "files": []}]}, ensure_ascii=False)
        out = []
        for ln in code_of(user).split("\n"):
            tg = re.findall(r"(?m)^- \d+번째 줄 \[[^\]]+\]: (.*)$", user)
            if not any(ln.strip() == x.strip() for x in tg):
                continue
            new = ln.replace("MakeKey(char* pOut)", "MakeKey(char* pOut, int nSize)")
            new = re.sub(r"MakeKey\((sz\w+)\)", r"MakeKey(\1, sizeof(\1))", new)
            if log_extra:
                new = re.sub(r"WriteLog\((sz\w+)\)", r"WriteLog(\1, 1)", new)
            if new != ln:
                out.append(block(ln, new))
        return "\n".join(out) or "NO_CHANGE"
    return ans


pk = make_pkg("PROP", (("Src/Util.h", UH), ("Src/Key.cpp", KC), ("Src/KeyUse.cpp", UC)))
m = Mock(ans_factory())
rp = run("prop", pk, m, ask=[ASK], impact="propagate")
m.close()
u2, k2, h2 = changed(rp, "Src/KeyUse.cpp") or "", changed(rp, "Src/Key.cpp") or "", changed(rp, "Src/Util.h") or ""
print(rp["impact"][:1500])
check("1-가. propagate: 요청이 선언과 호출을 함께 고치면, 전파가 호출을 충돌로 보지 않고(이미 바뀐 선언에 맞춤) 모두 받음",
      "MakeKey(char* pOut, int nSize);" in h2 and "MakeKey(char* pOut, int nSize)" in k2 and "return MakeKey(szKey, sizeof(szKey));" in u2
      and "MakeKey(szA, sizeof(szA));" in u2 and "다른 sLLM 수정과 겹치" not in rp["impact"])
check("1-가. 로그에 '다른 작업이 이미 바뀐 선언에 맞춰 고쳤다'를 남김", "이미 바뀐 선언에 맞춰 고쳤습니다" in rp["log"])

# E1: 선언이 빠지면 같은 요청의 호출 수정도 함께 빠진다(컴파일러 없이)
V.IMPACT_MAX_SITES, keep = 0, V.IMPACT_MAX_SITES              # 영향받는 곳의 한도를 0 으로: 변경 묶음이 실패해 선언의 수정이 빠지는 경우를 만든다
m = Mock(ans_factory())
rf = run("propfail", pk, m, ask=[ASK], impact="propagate")
m.close()
V.IMPACT_MAX_SITES = keep
u3, k3, h3 = changed(rf, "Src/KeyUse.cpp"), changed(rf, "Src/Key.cpp"), changed(rf, "Src/Util.h")
print("E1", [x["note"][:90] for x in rf["manual"]])
check("E1. 선언의 수정이 빠지면(변경 묶음 실패) 그 선언에 맞춰 고친 호출도 인자 수 정합 검사에서 함께 빠짐(컴파일러 없이도 결과가 맞음)",
      (u3 is None or "sizeof(szKey)" not in u3) and (h3 is None or "int nSize" not in h3) and (k3 is None or "int nSize" not in k3)
      and any("인자 수 정합 검사" in (x["note"] or "") for x in rf["manual"]))
if HAVE_GXX:
    def build_all(tag, res):
        files = {"Src/Util.h": changed(res, "Src/Util.h") or UH, "Src/Key.cpp": changed(res, "Src/Key.cpp") or KC, "Src/KeyUse.cpp": changed(res, "Src/KeyUse.cpp") or UC,
                 "Src/main.cpp": "int KeyLen(); int KeyTwice(); int main() { return KeyLen() + KeyTwice() == 2 ? 0 : 1; }"}
        return build_run(tag, files, ["Src/Key.cpp", "Src/KeyUse.cpp", "Src/main.cpp"])
    check("E1. 결과를 g++ 로 빌드·실행: 받은 경우(1-가)와 빠진 경우(E1) 모두 빌드됨", not build_all("p1", rp).startswith("컴파일 실패") and not build_all("p2", rf).startswith("컴파일 실패"))

# E1-2(propagate): 정의만 바뀌고 헤더의 선언은 그대로(모델이 선언 줄을 고치지 않음): 링크가 깨지므로 정의의 수정과 그에 맞춘 호출을 함께 뺀다
def ans_defonly(user):
    if "[요청 원문]" in user:
        return ans_factory()(user)
    if "Util.h" in user.split("-----BEGIN CODE-----")[0].split("[코드 조각]")[-1]:
        return "NO_CHANGE"
    return ans_factory()(user)
m = Mock(ans_defonly)
rdo = run("defonly", pk, m, ask=[ASK], impact="propagate")
m.close()
k5, u5 = changed(rdo, "Src/Key.cpp"), changed(rdo, "Src/KeyUse.cpp")
print("E1-2", [x["note"][:120] for x in rdo["manual"]][:4])
check("E1-2. propagate: 정의만 바뀌고 헤더의 선언이 그대로면(링크가 깨짐) 정의의 수정과 그에 맞춘 호출을 함께 뺌(전파 실패가 먼저 잡고, 정합 검사 1-2 는 그 뒤의 안전망)",
      (k5 is None or "int nSize" not in k5) and (u5 is None or "sizeof(szKey)" not in u5)
      and any("선언과 정의가 맞지 않으면" in (x["note"] or "") or "영향 전파 실패" in (x["note"] or "") for x in rdo["manual"]))

# report 는 선언을 바꾼 수정을 빼지 않는다(영향받는 곳을 impact.md 에 적어 사람에게 넘김)
m = Mock(ans_defonly)
rdr = run("defonly_r", pk, m, ask=[ASK])
m.close()
check("report: 정의만 바뀌어도 선언의 수정을 빼지 않고(정합 검사 1-2·2 는 propagate 만) impact.md 에 영향받는 곳(Src/Util.h)을 적음",
      "int nSize" in (changed(rdr, "Src/Key.cpp") or "") and "Src/Util.h" in rdr["impact"]
      and not any("선언과 정의가 맞지 않으면" in (x["note"] or "") for x in rdr["manual"]))

# E2: 맞는 선언이 없는 호출(컴파일러 없이)
m = Mock(ans_factory(log_extra=True))
re2 = run("arity", pk, m, ask=[ASK])
m.close()
u4 = changed(re2, "Src/KeyUse.cpp") or ""
print("E2", u4[-300:])
check("E2. 맞는 선언이 없게 된 호출(WriteLog(szA, 1))은 컴파일러가 없어도 인자 수 정합 검사에서 빠짐. 나머지(MakeKey)는 들어감",
      "WriteLog(szA, 1)" not in u4 and "MakeKey(szB, sizeof(szB))" in u4
      and any("인자 수 정합 검사" in (x["note"] or "") and "WriteLog" in (x["note"] or "") for x in re2["manual"]))
check("E2. 수정 뒤 검사 요약(impact.md)에 인자 수 정합 검사로 뺀 수를 적음", "인자 수 정합 검사(0.11.2): 맞지 않아 뺀 sLLM 수정 1건" in re2["impact"])

# E4: 전처리기 줄만 넣은 수정(#include <stddef.h>)은 옆 선언의 변경으로 보지 않음
H = """#pragma once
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
pke = make_pkg("INC", (("Src/Msg.h", H), ("Src/S.cpp", SC)))
req = os.path.join(work, "inc_req.json")
open(req, "w", encoding="utf-8").write(json.dumps({"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]}))
ri = run("inc", pke, None, request=req)
print("E4", [l for l in ri["impact"].splitlines() if "SendRaw" in l][:2])
check("E4. offsetof 를 쓰려고 넣은 #include 가 옆 선언(SendRaw)의 함수 머리 변경으로 잡히지 않음",
      "#include <stddef.h>" in (changed(ri, "Src/S.cpp") or "") and "SendRaw" not in ri["impact"])

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
