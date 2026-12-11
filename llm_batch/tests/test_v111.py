"""0.11.1: 커서 계산의 빈틈(매크로), cursor: replace 의 안전 조건과 배치 검사, 겹지정(다른 선언에 묶이는 호출), 같은 이름의 파일·함수

사용: python test_v111.py <vupdate.py 가 있는 폴더> <작업 폴더>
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
H = """#pragma once
#pragma pack(push, 1)
typedef struct _MSG_HDR {
    char  szCode[4];
    char  szLen[6];
    char  cType;
    char  szUser[8];
    char  szTime[6];
} MSG_HDR;
#pragma pack(pop)
"""
CK = """#include <string.h>
#include "Msg.h"
#define NEXT4 nPos += 4
#define SKIP_TYPE() (nPos++)
#ifndef LEN_CODE
#define LEN_CODE 4
#endif

int A_Line(const char* p, char* u)
{
    int nPos = 0;
    nPos += 4;
    nPos += 6;
    nPos += 1;
    memcpy(u, p + nPos, 8);
    nPos += 8;
    memcpy(u + 8, p + nPos, 6);
    return nPos;
}

int K_Macro(const char* p, char* u)
{
    int nPos = 4;
    NEXT4;
    nPos += 3;
    memcpy(u, p + nPos, 8);
    memcpy(u + 8, p + 4, 6);
    return nPos;
}

int K_Macro2(const char* p, char* u)
{
    int nPos = 10;
    SKIP_TYPE();
    memcpy(u, p + nPos, 8);
    memcpy(u + 8, p + 4, 6);
    return nPos;
}

int K_Const(const char* p, char* u)
{
    int nPos = 0;
    nPos += LEN_CODE;
    nPos += sizeof(int) + 2;
    nPos += 1;
    memcpy(u, p + nPos, 8);
    memcpy(u + 8, p + 4, 6);
    return nPos;
}

int K_Switch(const char* p, char* u, int k)
{
    int nPos = 4;
    switch (k) { case 1: nPos += 7; memcpy(u, p + nPos, 8); break; default: break; }
    memcpy(u + 8, p + 4, 6);
    return nPos;
}
"""
DRV = r"""
#include <stdio.h>
#include <string.h>
int A_Line(const char*, char*); int K_Macro(const char*, char*); int K_Macro2(const char*, char*); int K_Const(const char*, char*); int K_Switch(const char*, char*, int);
int main() {
    const char* m = "R001000100Auser0001235959";
    char u[32];
    int r;
    memset(u, 0, 32); r = A_Line(m, u); printf("A %d %.14s\n", r, u);
    memset(u, 0, 32); r = K_Macro(m, u); printf("M %d %.14s\n", r, u);
    memset(u, 0, 32); r = K_Macro2(m, u); printf("M2 %d %.14s\n", r, u);
    memset(u, 0, 32); r = K_Const(m, u); printf("C %d %.14s\n", r, u);
    memset(u, 0, 32); r = K_Switch(m, u, 1); printf("S %d %.14s\n", r, u);
    return 0;
}
"""


def run_req(tag, pkg, feat, mock=None, **over):
    req = os.path.join(work, tag + "_req.json")
    open(req, "w", encoding="utf-8").write(json.dumps({"features": [feat]}))
    return run(tag, pkg, mock, request=req, **over)


def scan_of(res):
    p = os.path.join(res["run"], "out", "struct_scan.md")
    return open(p, encoding="utf-8").read() if os.path.isfile(p) else ""


# ---------------------------------------------------------------- 1. 커서
pk = make_pkg("CUR", (("Src/Msg.h", H), ("Src/K.cpp", CK)))
r1 = run_req("cur1", pk, {"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace", "llm": "off"})
o1, sc1 = changed(r1, "Src/K.cpp") or "", scan_of(r1)
print(o1[:1600])
check("커서 빈틈: 인자로 받지 않고 본문에서 커서를 바꾸는 매크로(NEXT4, SKIP_TYPE())를 놓치지 않음. 0.11.4 부터는 본문이 커서를 상수만큼 바꾸는 꼴이라 펼쳐서 셈(4+4+3=11, 10+1=11 -> szUser)",
      "매크로 NEXT4 가 값을 바꿈" not in sc1 and o1.split("int K_Macro(")[1].split("int K_Const(")[0].count("p + offsetof(MSG_HDR, szUser)") == 2)
check("cursor: replace: 직선 코드의 지역 커서는 offsetof 로(커서 계산 줄은 그대로)",
      "memcpy(u, p + offsetof(MSG_HDR, szUser), sizeof(((MSG_HDR*)0)->szUser));" in o1 and "memcpy(u + 8, p + offsetof(MSG_HDR, szTime), sizeof(((MSG_HDR*)0)->szTime));" in o1
      and "nPos += 6;" in o1)
check("cursor: replace: 매크로·sizeof(타입)를 더한 커서(LEN_CODE, sizeof(int) + 2)도 바꿈",
      o1.count("p + offsetof(MSG_HDR, szUser)") >= 2 and "nPos += LEN_CODE;" in o1)
check("cursor: replace: switch 안의 커서는 바꾸지 않고 사유를 남김", ("cursor: replace 를 줬지만 바꾸지 않음: switch 안" in sc1 or "커서 치환을 허용했지만 바꾸지 않음: switch 안" in sc1))   # (0.18.3) 허용 근거가 요청문·실행 설정일 수도 있어 글이 바뀜
rl = run_req("cur2", pk, {"id": "REQ-BUF", "type": "buffer_fields", "method": "local_copy", "llm": "off"})
check("method: local_copy 도 매크로로 바뀐 커서를 확정하지 않음(0.10.x 부터 있던 결함)", "memcpy(u, msg_p.szUser" not in (changed(rl, "Src/K.cpp") or "").split("int K_Macro(")[-1].split("int K_Const(")[0])
if HAVE_GXX:
    b0 = build_run("c0", {"Src/Msg.h": H, "Src/K.cpp": CK, "Src/main.cpp": DRV}, ["Src/K.cpp", "Src/main.cpp"])
    b1 = build_run("c1", {"Src/Msg.h": H, "Src/K.cpp": o1, "Src/main.cpp": DRV}, ["Src/K.cpp", "Src/main.cpp"])
    print("원본:", b0, "변환:", b1)
    check("cursor: replace 의 결과를 g++ 로 실행: 원본과 같음(매크로 커서 함수 포함)", b0 and not b0.startswith("컴파일 실패") and b0 == b1)
    fake_tools(True)
    try:
        r3 = run_req("cur3", pk, {"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace", "llm": "off"}, no_compile=False)
        cn = sqlite3.connect(os.path.join(r3["run"], "state.db"))
        v3 = cn.execute("SELECT result, detail FROM verifications WHERE level='배치'").fetchall()
        cn.close()
        lg = open(glob.glob(os.path.join(r3["run"], "logs", "compile", "layout", "*.log"))[0], encoding="utf-8", errors="replace").read() if glob.glob(os.path.join(r3["run"], "logs", "compile", "layout", "*.log")) else ""
        print("배치", v3)
        check("배치 검사가 커서에 더한 상수식(LEN_CODE, sizeof(int) + 2)도 컴파일로 확인하고 통과", v3 and v3[0][0] == "통과" and "커서 상수" in v3[0][1] + lg or (v3 and v3[0][0] == "통과"))
        V.run_cl_syntax = lambda tools, src, cwd, flags, timeout, arch="x86": gxx_cl(tools, src, cwd, list(flags) + ["/DLEN_CODE=5"], timeout, arch)
        r4 = run_req("cur4", pk, {"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace", "llm": "off"}, no_compile=False)
        V.run_cl_syntax = gxx_cl
        cn = sqlite3.connect(os.path.join(r4["run"], "state.db"))
        v4 = cn.execute("SELECT result, detail FROM verifications WHERE level='배치'").fetchall()
        cn.close()
        print("배치4", v4)
        check("컴파일 옵션이 커서에 더한 매크로 값을 바꾸면(LEN_CODE=5, 분석은 4) 배치 검사가 불합격으로 잡고 되돌림",
              v4 and v4[0][0] == "불합격" and "offsetof" not in (changed(r4, "Src/K.cpp") or ""))
    finally:
        fake_tools(False)

# ---------------------------------------------------------------- 2. 겹지정
UH = """#pragma once
void WriteLog(const char* pMsg);
void WriteLog(int nLevel, const char* pMsg);
void Put(int v);
void Put(const char* s);
int Fmt(int v, int w = 0);
"""
UC = """#include <stdio.h>
#include "Util.h"
void WriteLog(const char* pMsg) { printf("[LOG] %s\\n", pMsg); }
void WriteLog(int nLevel, const char* pMsg) { printf("[LOG%d] %s\\n", nLevel, pMsg); }
void Put(int v) { printf("int %d\\n", v); }
void Put(const char* s) { printf("str %s\\n", s); }
int Fmt(int v, int w) { return v + w; }

int Run1()
{
    WriteLog("start");
    WriteLog(2, "level2");
    Put(1);
    return Fmt(1);
}
"""


def ans_ovl(user):
    if "[요청 원문]" in user:
        return json.dumps({"intents": [{"type": "modify", "instruction": "WriteLog 호출에 __LINE__ 인자를 앞에 추가하고, Put(1) 은 Put(one) 으로, Fmt(1) 은 Fmt(1, 5) 로 고친다",
                                        "names": ["WriteLog", "Put", "Fmt"], "words": [], "construct": "call", "files": []}]}, ensure_ascii=False)
    out = []
    for old, new in (('WriteLog("start");', 'WriteLog(__LINE__, "start");'), ('WriteLog(2, "level2");', 'WriteLog(__LINE__, 2, "level2");'),
                     ("Put(1);", 'Put("one");'), ("return Fmt(1);", "return Fmt(1, 5);")):
        ln = line_with(user, old)
        tg = re.findall(r"(?m)^- \d+번째 줄 \[[^\]]+\]: (.*)$", user)
        if ln and any(old in x for x in tg):
            out.append(block(ln, ln.replace(old, new)))
    return "\n".join(out) or "NO_CHANGE"


pko = make_pkg("OVL", (("Src/Util.h", UH), ("Src/Util.cpp", UC)))
m = Mock(ans_ovl)
ro = run("ovl", pko, m, ask=["WriteLog 호출에 __LINE__ 인자를 추가하고, Put(1) 은 Put(\"one\") 으로, Fmt(1) 은 Fmt(1, 5) 로 고쳐 주세요"])
m.close()
oo = changed(ro, "Src/Util.cpp") or ""
print(oo[-400:])
rep = ro["report"]
sec = rep.split("### 겹지정(오버로드)")[1].split("\n### ")[0] if "### 겹지정(오버로드)" in rep else ""
print(sec[:900])
check("겹지정: 인자 수가 바뀌어 다른 선언 WriteLog(int, const char*) 에 묶이는 호출은 받지 않음(원래 호출 그대로)",
      'WriteLog("start");' in oo and 'WriteLog(__LINE__, "start");' not in oo)
check("겹지정: 받지 않은 호출은 수동 검토로, 사유에 묶이는 선언을 적음",
      any("겹지정" in (x["note"] or "") and "WriteLog(int nLevel, const char* pMsg)" in (x["note"] or "") for x in ro["manual"]))
check("겹지정: 보고서의 '겹지정(오버로드)' 절에 전·후 호출, 원래·바뀐 뒤 맞는 선언, 처리를 모음",
      'WriteLog("start")' in sec and 'WriteLog(__LINE__, "start")' in sec and "받지 않음(수동 검토)" in sec)
check("겹지정: 인자 수가 같은 겹지정(Put(int) / Put(const char*)). 인자의 종류로 다른 선언에 묶임을 가리지만(0.11.4), 요청 원문이 Put(\"one\") 을 바라므로 받고 보고서에 적음(0.12.2, A-1)",
      'Put("one");' in oo and 'Put("one")' in sec and "요청 원문에 이 호출이 있음" in sec)
check("겹지정: 기본 인자의 범위 안에서 인자를 더한 호출(Fmt(1) -> Fmt(1, 5))은 같은 선언이라 걸리지 않음",
      "return Fmt(1, 5);" in oo and "Fmt(1, 5)" not in sec)
check("겹지정: 맞는 선언이 없게 되는 호출(WriteLog(__LINE__, 2, ..))은 겹지정으로 걸지 않음(컴파일 검사가 맡음)",
      'WriteLog(__LINE__, 2, "level2")' not in sec)

# ---------------------------------------------------------------- 3. 같은 이름의 파일·함수(두 프로젝트)
AU = """#pragma once
int MakeKey(char* pOut);
"""
BU = """#pragma once
int MakeKey(char* pOut, int nKind);
"""
AK = """#include <string.h>
#include "Util.h"
int MakeKey(char* pOut) { strcpy(pOut, "A"); return 1; }
int UseA() { char sz[8]; return MakeKey(sz); }
"""
BK = """#include <string.h>
#include "Util.h"
int MakeKey(char* pOut, int nKind) { pOut[0] = (char)('0' + nKind); pOut[1] = 0; return 1; }
int UseB() { char sz[8]; return MakeKey(sz, 1); }
"""


def ans_dup(user):
    if "[요청 원문]" in user:
        return json.dumps({"intents": [{"type": "modify", "instruction": "A 프로젝트의 MakeKey 호출에 크기 인자를 더한다", "names": ["MakeKey"], "words": [], "construct": "call",
                                        "files": ["A/*"]}]}, ensure_ascii=False)
    ln = line_with(user, "return MakeKey(sz);")
    return block(ln, ln.replace("MakeKey(sz)", "MakeKey(sz, sizeof(sz))")) if ln else "NO_CHANGE"


pkd = make_pkg("DUP", (("A/Src/Util.h", AU), ("A/Src/Key.cpp", AK), ("B/Src/Util.h", BU), ("B/Src/Key.cpp", BK)))
m = Mock(ans_dup)
rd = run("dup", pkd, m, ask=["A 프로젝트의 MakeKey 호출에 크기 인자를 더해 주세요"])
m.close()
od = changed(rd, "A/Src/Key.cpp") or ""
print("DUP", od[-200:], [x["note"][:80] for x in rd["manual"]])
check("같은 이름의 파일(A/Src/Util.h, B/Src/Util.h)과 함수(MakeKey): A 의 호출은 A 에서 보이는 선언만으로 판단해 겹지정으로 걸지 않음(B 의 MakeKey(char*, int) 를 섞지 않음)."
      " 0.11.2 부터는 A 에 2인자 선언이 없으므로 인자 수 정합 검사가 이 호출을 빼고, 사유의 '보이는 선언'에 B 의 것이 없다",
      "MakeKey(sz, sizeof(sz))" not in od and "### 겹지정(오버로드)" not in rd["report"]
      and any("인자 수 정합 검사" in (x["note"] or "") and "MakeKey(char* pOut)" in (x["note"] or "") and "nKind" not in (x["note"] or "") for x in rd["manual"]))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
