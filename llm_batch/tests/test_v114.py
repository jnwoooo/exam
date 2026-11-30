"""0.11.4: A1(다) 같은 요청의 다른 범위 확인 물음, C1 인자 종류로 묶이는 선언, C2 커서 매크로 펼치기, C3 헤더 밖 페이로드, C5 설정으로 해결

사용: python test_v114.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


pk = make_pkg("SCOPE", FILES)
UH0, KC0, UC0 = UH, KC, UC
res = {}
for mode in ("change", "na", "unclear"):
    m = Mock(ans_scope2(mode))
    res[mode] = run("a1_" + mode, pk, m, ask=["MakeKey 에 크기 인자 int nSize 를 더해 주세요"], impact="propagate")
    m.close()
    print(mode, [x["note"][:110] for x in res[mode]["manual"]][:4])
rc, rn, ru = res["change"], res["na"], res["unclear"]
sec = lambda r: r["impact"].split("## 같은 요청이 고치지 않은 같은 이름 함수의 범위")[1] if "## 같은 요청이 고치지 않은" in r["impact"] else ""
check("A1 다(고침): 첫 차례에 모델이 B 의 MakeKey 를 놓치면 전용 물음을 보내고, 고친 답은 받아 B 의 호출까지 전파",
      "MakeKey(char* pOut, int nSize)" in (changed(rc, "B/Src/Key.cpp") or "") and "MakeKey(char* pOut, int nSize);" in (changed(rc, "B/Inc/Util.h") or "")
      and "MakeKey(sz, sizeof(sz))" in (changed(rc, "B/Src/Use.cpp") or "") and "MakeKey(sz, sizeof(sz))" in (changed(rc, "A/Src/Use.cpp") or "")
      and "머리를 바꿈" in sec(rc))
if HAVE_GXX:
    check("A1 다(고침): 결과를 프로젝트별로 g++ 빌드·실행", all(bld("a1%s" % p, {"Inc/Util.h": changed(rc, p + "/Inc/Util.h") or UH0, "Src/Key.cpp": changed(rc, p + "/Src/Key.cpp") or KC0 % p,
                                                                     "Src/Use.cpp": changed(rc, p + "/Src/Use.cpp") or UC0 % p,
                                                                     "Src/main.cpp": "int Use%s(); int main() { return Use%s() == 1 ? 0 : 1; }" % (p, p)}) for p in "AB"))
check("A1 다(해당 없음): '해당 없음: 이유' 답이면 A 의 변경은 그대로 받고, B 는 그대로 두고 이유를 수동 검토와 impact.md 에 적음",
      "MakeKey(char* pOut, int nSize)" in (changed(rn, "A/Src/Key.cpp") or "") and changed(rn, "B/Src/Key.cpp") is None
      and any("해당 없음으로 답함" in (x["note"] or "") and "키 형식이 고정 길이" in (x["note"] or "") for x in rn["manual"]) and "해당 없음: B 의 MakeKey" in sec(rn))
check("A1 다(애매): 머리를 바꾸지도 이유를 쓰지도 않으면 1-b 나처럼 A 의 변경도 함께 뺌",
      changed(ru, "A/Src/Key.cpp") is None and changed(ru, "A/Src/Use.cpp") is None and changed(ru, "B/Src/Key.cpp") is None
      and any("문서 44의 A1" in (x["note"] or "") for x in ru["manual"]) and "답이 애매함" in sec(ru))
m = Mock(ans_scope2("na"))
rr = run("a1_report", pk, m, ask=["MakeKey 에 크기 인자 int nSize 를 더해 주세요"])
m.close()
check("A1 report(가): 묻지 않고 A 의 변경을 받으며, B 를 '묻지 않음'으로 impact.md 에 적음",
      "MakeKey(char* pOut, int nSize)" in (changed(rr, "A/Src/Key.cpp") or "") and changed(rr, "B/Src/Key.cpp") is None
      and "묻지 않음(영향도 report 는 적기만 함. --fix-level 3 이면 고친다)" in sec(rr) and "[같은 요청의 다른 범위]" not in "".join(m.prompts))

# ---- C1: 인자의 종류
UH = """#pragma once
void Put(int v);
void Put(const char* s);
void SetLevel(int n);
"""
UC = """#include <stdio.h>
#include "Util.h"
void Put(int v) { printf("int %d\\n", v); }
void Put(const char* s) { printf("str %s\\n", s); }
void SetLevel(int n) { printf("lv %d\\n", n); }
int Run1(int a, int b)
{
    Put(1);
    Put(a);
    SetLevel(1);
    return 0;
}
"""
K1 = {"type": "modify", "instruction": "Put 와 SetLevel 호출을 고친다", "names": ["Put", "SetLevel"], "words": [], "construct": "call", "files": []}
m = Mock(ans_factory(K1, [(r"Put\(1\);", 'Put("one");'), (r"Put\(a\);", "Put(b);"), (r"SetLevel\(1\);", 'SetLevel("high");')], []))
rk = run("kind", make_pkg("KIND", (("Src/Util.h", UH), ("Src/Util.cpp", UC))), m, ask=["Put 와 SetLevel 호출을 고쳐 주세요"])
m.close()
ok_ = changed(rk, "Src/Util.cpp") or ""
osec = rk["report"].split("### 겹지정(오버로드)")[1].split("\n### ")[0] if "### 겹지정(오버로드)" in rk["report"] else ""
print("C1", ok_[-160:], osec[-600:])
check("C1. 인자 수가 같은 겹지정: 수 리터럴 -> 문자열 리터럴(Put(1) -> Put(\"one\"))은 묶이는 선언이 바뀜을 가려 받지 않음",
      "Put(1);" in ok_ and "인자의 종류로 묶이는 선언이 바뀜" in osec)
check("C1. 변수 a -> b 는 (0.13.0) 두 변수의 선언(int 인자)으로 같은 선언에 묶임을 가려 받고 '확인 필요'에 올리지 않음(C-12)",
      "Put(b);" in ok_ and "`Put(b)`" not in osec)
check("C1. 인자 수는 맞는데 종류가 어떤 선언에도 맞지 않는 호출(SetLevel(\"high\"), 선언은 int)은 정합 검사가 뺌",
      "SetLevel(1);" in ok_ and any("인자 종류(문자열·수)에 맞는 선언이 없다" in (x["note"] or "") for x in rk["manual"]))

# ---- C2, C3: 커서 매크로 펼치기, 헤더 밖 페이로드
MH = """#pragma once
#pragma pack(push, 1)
typedef struct _MSG_HDR {
    char  szCode[4];
    char  szLen[6];
    char  cType;
    char  szUser[8];
    char  szTime[6];
} MSG_HDR;
#pragma pack(pop)
#define HDR_LEN 25
"""
MC = """#include <string.h>
#include "Msg.h"
#define NEXT_TYPE() (nPos += 1)
#define SKIP_LEN nPos += 6
#define LEN_CODE 4
#define NEXT_TWO nPos += 2; nCnt++
int SendRaw(char* p, int n);

int ParseRes2(const char* pBuf, char* pUser)
{
    int nPos = 0;
    nPos += LEN_CODE;
    SKIP_LEN;
    NEXT_TYPE();
    memcpy(pUser, pBuf + nPos, 8);
    memcpy(pUser + 8, pBuf + 4, 6);
    return nPos;
}

int ParseRes3(const char* pBuf, char* pUser)
{
    int nPos = 0, nCnt = 0;
    nPos += 9;
    NEXT_TWO;
    memcpy(pUser, pBuf + nPos, 8);
    memcpy(pUser + 8, pBuf + 4, 6);
    return nPos + nCnt;
}

int BuildReq(const char* pBody)
{
    char szBuf[256];
    memcpy(szBuf, "R001", 4);
    memcpy(szBuf + 4, "000100", 6);
    szBuf[10] = 'Q';
    memcpy(szBuf + HDR_LEN, pBody, strlen(pBody));
    return SendRaw(szBuf, HDR_LEN + (int)strlen(pBody));
}
"""
DRV2 = r"""
#include <stdio.h>
#include <string.h>
int ParseRes2(const char*, char*); int ParseRes3(const char*, char*); int BuildReq(const char*);
static char g_out[300]; static int g_n;
int SendRaw(char* p, int n) { memcpy(g_out, p, n); g_n = n; return n; }
int main() {
    const char* m = "R001000100Auser0001235959";
    char u[32];
    memset(u, 0, 32); int r = ParseRes2(m, u); printf("P2 %d %.14s\n", r, u);
    memset(u, 0, 32); r = ParseRes3(m, u); printf("P3 %d %.14s\n", r, u);
    r = BuildReq("BODY"); printf("B %d %.4s %.4s %c %.4s\n", r, g_out, g_out + 4, g_out[10], g_out + 25);
    return 0;
}
"""
pkc = make_pkg("CUR", (("Src/Msg.h", MH), ("Src/M.cpp", MC)))
req = os.path.join(work, "cur_req.json")
open(req, "w", encoding="utf-8").write(json.dumps({"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace", "llm": "off"}]}))
rcur = run("cur", pkc, None, request=req)
oc = changed(rcur, "Src/M.cpp") or ""
scan = open(os.path.join(rcur["run"], "out", "struct_scan.md"), encoding="utf-8").read()
print("C2", oc[:900])
check("C2. 커서를 상수만큼 바꾸는 인자 없는 매크로(NEXT_TYPE(), SKIP_LEN)는 펼쳐서 셈: 4+6+1=11 -> szUser(cursor: replace)",
      "memcpy(pUser, pBuf + offsetof(MSG_HDR, szUser), sizeof(((MSG_HDR*)0)->szUser));" in oc.split("int ParseRes3(")[0] and "NEXT_TYPE();" in oc)
check("C2. 문장이 둘인 매크로(NEXT_TWO: nPos += 2; nCnt++)는 펼치지 않고 값을 모름으로 둠",
      "memcpy(pUser, pBuf + nPos, 8);" in oc.split("int ParseRes3(")[1].split("int BuildReq(")[0] and "매크로 NEXT_TWO 가 값을 바꿈" in scan)
check("C3. 길이를 모르는 헤더 밖 접근(memcpy(szBuf + HDR_LEN, pBody, strlen(pBody)))은 페이로드로 보고 수동 검토에 올리지 않음",
      "헤더(MSG_HDR, 25바이트) 밖의 접근(페이로드" in scan and not any(x["line"] == 36 for x in rcur["manual"]))
if HAVE_GXX:
    b0 = build_run("c0", {"Src/Msg.h": MH, "Src/M.cpp": MC, "Src/main.cpp": DRV2}, ["Src/M.cpp", "Src/main.cpp"])
    b1 = build_run("c1", {"Src/Msg.h": MH, "Src/M.cpp": oc, "Src/main.cpp": DRV2}, ["Src/M.cpp", "Src/main.cpp"])
    print("원본:", b0, "변환:", b1)
    check("C2·C3. 결과를 g++ 로 실행: 원본과 같음", b0 and not b0.startswith("컴파일 실패") and b0 == b1)

# ---- C5: 설정으로 해결되는 줄
CC = """#include <string.h>
#include <stdio.h>
void Copy(char* pOut, const char* pIn)
{
    strcpy(pOut, pIn);
}
int Local()
{
    char sz[16];
    strcpy(sz, "ab");
    return (int)strlen(sz);
}
"""
def ans_c5(user):
    out = []
    for ln in code_of(user).split("\n"):
        if "strcpy(pOut, pIn);" in ln:
            out.append(block(ln, ln.replace("strcpy(pOut, pIn);", "strcpy_s(pOut, sizeof(pOut), pIn);")))
    return "\n".join(out) or "NO_CHANGE"
m = Mock(ans_c5)
r5 = run("c5", make_pkg("C5", (("Src/C.cpp", CC),)), m, compat_llm=3)
m.close()
mr = open(os.path.join(r5["run"], "out", "manual_review.md"), encoding="utf-8").read()
print("C5", [x["note"][:100] for x in r5["manual"]], mr[:600])
check("C5. 설정으로 경고가 꺼지는 규칙의 줄(포인터 대상 strcpy): 도구가 증명하지 못한 줄이라 sLLM 제안을 받지 않고 보류(0.14.5. 원래 코드, 경고는 설정으로 끈다)",
      any(x["line"] == 5 and (x["note"] or "").startswith("보류(안전성 미입증)") for x in r5["manual"]) and "## 보류:" in mr and "_CRT_SECURE_NO_WARNINGS" in mr)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
