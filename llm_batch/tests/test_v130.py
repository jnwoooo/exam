"""0.13.0: 37 선언 이름을 정확히 같은 한 낱말로, C-12 변수 타입 겹지정, D-15 인자 있는 매크로, 36·39 확인 사례 로그, H-28 구조체 단위 빼기, 38 이어하기, A-5 엉성한 모의 모델

사용: python test_v130.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 모의 서버, 컴파일러는 g++ 의 문법 검사로 흉내 낸다(실제 cl, 실제 sLLM 으로는 확인되지 않음).
"""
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


# ---- 37: 선언 이름은 정확히 같은 한 낱말(대소문자 구분)로만 찾는다
S37 = """int F(int x)
{
    char *pn, n;
    int Count;
    char* count;
    int nVal, *pVal;
    use(pn, n, Count, count, nVal, pVal);
    return 0;
}
"""
s37 = V.mask_preprocessor(V.mask_code(S37)[0])
p37 = S37.find("use(")
d = {k: V.find_decl(s37, p37, k) for k in ("n", "pn", "Count", "count", "nVal", "pVal")}
print("37", {k: (v and (v["is_pointer"], v["is_array"])) for k, v in d.items()})
check("37. char *pn, n; 에서 n 은 pn 안의 n 이 아니다: n 은 포인터가 아니고 pn 은 포인터",
      d["n"] and not d["n"]["is_pointer"] and d["pn"]["is_pointer"])
check("37. 대소문자가 다른 두 이름(Count 는 int, count 는 char*)을 섞지 않음",
      d["Count"] and not d["Count"]["is_pointer"] and d["count"]["is_pointer"] and V._var_kind(d["Count"]) == "num" and V._var_kind(d["count"]) == "cstr")
check("37. int nVal, *pVal; 의 nVal 은 수, pVal 은 포인터", V._var_kind(d["nVal"]) == "num" and V._var_kind(d["pVal"]) == "ptr")
check("37. 선언자 앞 글(_decl_before)은 낱말 경계로 자른다", V._decl_before("char *pn, n", "n") == "char *pn, " and V._decl_before("int N, n", "n") == "int N, ")

# ---- C-12, 39: 변수 타입으로 겹지정을 가른다. 멤버·전역은 확인 사례 [39]
UH = """#pragma once
void Put(int v);
void Put(const char* s);
"""
UC = """#include <stdio.h>
#include "Util.h"
int g_v = 3;
const char* g_s = "g";
void Put(int v) { printf("int %d\\n", v); }
void Put(const char* s) { printf("str %s\\n", s); }
int Run2(int n, const char* s, char* buf)
{
    char sz[8] = "x";
    Put(n);
    Put(s);
    Put(g_v);
    return 0;
}
"""
K2 = {"type": "modify", "instruction": "Put 호출을 고친다", "names": ["Put"], "words": [], "construct": "call", "files": []}
m = Mock(ans_factory(K2, [(r"Put\(n\);", "Put(sz);"), (r"Put\(s\);", "Put(buf);"), (r"Put\(g_v\);", "Put(g_s);")], []))
rk = run("c12", make_pkg("C12", (("Src/Util.h", UH), ("Src/Util.cpp", UC))), m, ask=["Put 호출을 고쳐 주세요"])
m.close()
ok_ = changed(rk, "Src/Util.cpp") or ""
osec = rk["report"].split("### 겹지정(오버로드)")[1].split("\n### ")[0] if "### 겹지정(오버로드)" in rk["report"] else ""
print("C12", ok_[-160:], "\n", osec[-600:])
check("C-12. Put(n) -> Put(sz)(int 인자 -> char 배열)는 다른 선언에 묶임을 변수 선언으로 가려 받지 않음",
      "Put(n);" in ok_ and "`Put(sz)`" in osec and "받지 않음" in osec.split("`Put(sz)`")[1].split("\n")[0])
check("C-12. Put(s) -> Put(buf)(const char* -> char*)는 같은 선언이라 받고 겹지정 표에 올리지 않음", "Put(buf);" in ok_ and "`Put(buf)`" not in osec)
check("C-12. 전역 변수(g_v -> g_s)는 지금처럼 받고 '확인 필요'", "Put(g_s);" in ok_ and "확인 필요" in osec.split("`Put(g_s)`")[1].split("\n")[0])
cs = cases(rk) or ""
print("cases c12", cs.split("#\n")[-1][:400])
check("39. 확인 사례 파일에 [39] 줄: 파일:줄, 바뀐 호출, 전역 선언, 멤버·전역까지 봤다면 내렸을 판단(다른 선언 -> 수동 검토)",
      "[39][S6.sLLM수정][_case39] Src/Util.cpp:12 호출 'Put(g_v)' -> 'Put(g_s)'" in cs and "g_v=" in cs and "다른 선언에 묶임" in cs)
check("36·39. 사례 파일 첫머리에 찾는 법과 결정할 것이 있음", cs.startswith("# 실제 시험 뒤 확인할 사례") and "findstr /L" in cs and "결정할 것" in cs)
check("36·39. 끝 로그에 사례 건수", "실제 시험 뒤 확인할 사례:" in rk["log"] and "[39] 1건" in rk["log"])
if HAVE_GXX:
    DRV = 'int Run2(int, const char*, char*);\nint main() { char b[4] = "b"; return Run2(1, "s", b); }\n'
    b0 = build_run("c12o", {"Src/Util.h": UH, "Src/Util.cpp": UC, "Src/m.cpp": DRV}, ["Src/Util.cpp", "Src/m.cpp"])
    b1 = build_run("c12n", {"Src/Util.h": UH, "Src/Util.cpp": ok_, "Src/m.cpp": DRV}, ["Src/Util.cpp", "Src/m.cpp"])
    print("원본:", b0, "변환:", b1)
    check("C-12. g++ 로 실행: 원본은 int 1/str s/int 3, 변환은 Put(n) 그대로라 첫 줄이 같음", b1.startswith("int 1\nstr b\n"))

# ---- D-15, 36: 인자 있는 매크로를 펼쳐 커서 값을 센다. 문장의 일부면 펼치지 않는다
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
"""
MC = """#include <string.h>
#include "Msg.h"
#define ADV(v, k) ((v) += (k))
#define ADV2(v, k) ((v) += (k)); ((v) += 1)

int ParseRes4(const char* pBuf, char* pUser)
{
    int nPos = 0;
    ADV(nPos, 4);
    ADV(nPos, 6 + 1);
    memcpy(pUser, pBuf + nPos, 8);
    memcpy(pUser + 8, pBuf + 4, 6);
    return nPos;
}

int ParseRes5(const char* pBuf, char* pUser)
{
    int nPos = 0, r;
    nPos += 10;
    r = ADV(nPos, 1);
    memcpy(pUser, pBuf + nPos, 8);
    memcpy(pUser + 8, pBuf + 4, 6);
    return r;
}

int ParseRes6(const char* pBuf, char* pUser)
{
    int nPos = 0;
    ADV2(nPos, 9);
    memcpy(pUser, pBuf + nPos, 8);
    memcpy(pUser + 8, pBuf + 4, 6);
    return nPos;
}
"""
DRV3 = r"""
#include <stdio.h>
#include <string.h>
int ParseRes4(const char*, char*); int ParseRes5(const char*, char*); int ParseRes6(const char*, char*);
int main() {
    const char* m = "R001000100Auser0001235959";
    char u[32];
    memset(u, 0, 32); int r = ParseRes4(m, u); printf("P4 %d %.14s\n", r, u);
    memset(u, 0, 32); r = ParseRes5(m, u); printf("P5 %d %.14s\n", r, u);
    memset(u, 0, 32); r = ParseRes6(m, u); printf("P6 %d %.14s\n", r, u);
    return 0;
}
"""
req = os.path.join(work, "cur_req.json")
open(req, "w", encoding="utf-8").write(json.dumps({"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace", "llm": "off"}]}))
pkd = make_pkg("D15", (("Src/Msg.h", MH), ("Src/M.cpp", MC)))
rd = run("d15", pkd, None, request=req)
od = changed(rd, "Src/M.cpp") or ""
scan = open(os.path.join(rd["run"], "out", "struct_scan.md"), encoding="utf-8").read()
cs = cases(rd) or ""
print("D15", od[:1200], "\n", cs.split("#\n")[-1][:800])
p4 = od.split("int ParseRes5(")[0]
p5 = od.split("int ParseRes5(")[1].split("int ParseRes6(")[0] if "int ParseRes6(" in od else ""
p6 = od.split("int ParseRes6(")[1] if "int ParseRes6(" in od else ""
check("D-15. ADV(nPos, 4); ADV(nPos, 6 + 1); 를 펼쳐 4+7=11 -> szUser 로 바꿈(cursor: replace)",
      "memcpy(pUser, pBuf + offsetof(MSG_HDR, szUser), sizeof(((MSG_HDR*)0)->szUser));" in p4 and "ADV(nPos, 4);" in p4)
check("D-15. 문장의 일부(r = ADV(nPos, 1);)는 펼치지 않고 값을 모름으로 둠(바꾸지 않음)", "memcpy(pUser, pBuf + nPos, 8);" in p5)
check("D-15. 문장이 둘인 인자 매크로(ADV2)는 펼치지 않음", "memcpy(pUser, pBuf + nPos, 8);" in p6)
check("36. 확인 사례 [36]: 펼친 두 곳(파일:줄, 함수, 호출, 펼친 글)", cs.count("[36][S5.영향분석]") == 2 and "Src/M.cpp:9 함수 ParseRes4: 매크로 호출 'ADV(nPos, 4)' 를 'nPos += 4'" in cs)
check("36. 컴파일러가 없을 때 S8 의 [36] 줄에 '미수행 -> 사람이 확인'", "[36][S8.검증]" in cs and "미수행" in cs and "사람이 확인해야 한다" in cs)
if HAVE_GXX:
    b0 = build_run("d0", {"Src/Msg.h": MH, "Src/M.cpp": MC, "Src/main.cpp": DRV3}, ["Src/M.cpp", "Src/main.cpp"])
    b1 = build_run("d1", {"Src/Msg.h": MH, "Src/M.cpp": od, "Src/main.cpp": DRV3}, ["Src/M.cpp", "Src/main.cpp"])
    print("원본:", b0, "변환:", b1)
    check("D-15. g++ 로 실행: 원본과 같음", b0 and not b0.startswith("컴파일 실패") and b0 == b1)

# ---- H-28: 배치 검사 불합격은 그 구조체의 치환만 뺀다
H2 = """#pragma once
#ifndef USER_LEN
#define USER_LEN 8
#endif
typedef struct _REC {
    char szCode[4];
    char szUser[USER_LEN];
    char szTime[6];
} REC;
typedef struct _ACK {
    char szCode[4];
    char szRes[2];
    char szMsg[10];
} ACK;
"""
C2 = """#include <string.h>
#include "Rec.h"
int PutRec(char* buf, const char* u)
{
    memcpy(buf, "R001", 4);
    memcpy(buf + 4, u, 8);
    memcpy(buf + 12, "120000", 6);
    return 18;
}
int PutAck(char* buf, const char* msg)
{
    memcpy(buf, "A001", 4);
    memcpy(buf + 4, "00", 2);
    memcpy(buf + 6, msg, 10);
    return 16;
}
"""
req2 = os.path.join(work, "buf_req.json")
open(req2, "w", encoding="utf-8").write(json.dumps({"features": [{"id": "REQ-BUF", "type": "buffer_fields", "llm": "off"}]}))
if HAVE_GXX:
    fake_tools(True)
    try:
        pk2 = make_pkg("H28", (("Src/Rec.h", H2), ("Src/Rec.cpp", C2)))
        rp = run("h28_pass", pk2, None, request=req2, no_compile=False)
        V.run_cl_syntax = lambda tools, src, cwd, flags, timeout, arch="x86": gxx_cl(tools, src, cwd, list(flags) + ["/DUSER_LEN=10"], timeout, arch)
        rf = run("h28_fail", pk2, None, request=req2, no_compile=False)
        V.run_cl_syntax = gxx_cl
    finally:
        fake_tools(False)
    o_p, o_f = changed(rp, "Src/Rec.cpp") or "", changed(rf, "Src/Rec.cpp") or ""
    print("H28 pass", layout_rows(rp), "\nfail", layout_rows(rf), "\n", o_f)
    check("H-28. 두 구조체 모두 맞으면 둘 다 offsetof 로 바꾸고 배치 검사 통과",
          "offsetof(REC, szUser)" in o_p and "offsetof(ACK, szMsg)" in o_p and layout_rows(rp) and layout_rows(rp)[0][1] == "통과")
    check("H-28. REC 만 어긋나면(USER_LEN=10) REC 의 치환만 빼고 ACK 의 치환은 남김",
          "offsetof(REC" not in o_f and "memcpy(buf + 12, \"120000\", 6);" in o_f and "offsetof(ACK, szMsg)" in o_f)
    check("H-28. 남은 ACK 로 다시 검사해 통과로 기록되고, REC 는 수동 검토에 사유가 남음",
          [r for r in layout_rows(rf) if r[1] == "통과" and "남은 구조체 다시 검사" in r[2]] and "배치 검사 불합격" in manual_notes(rf) and "REC" in rf["log"])
    check("H-28. stddef.h 의 include 는 남는 치환이 있으므로 남김(빼지 않음)", "stddef.h" in o_f or "stddef.h" in (changed(rf, "Src/Rec.h") or "") or "#include <stddef.h>" not in o_p)

# ---- 38: 이어서 실행해도 C-12 의 판단이 같다
m = Mock(ans_factory(K2, [(r"Put\(n\);", "Put(sz);"), (r"Put\(s\);", "Put(buf);"), (r"Put\(g_v\);", "Put(g_s);")], []))
pk3 = make_pkg("C12R", (("Src/Util.h", UH), ("Src/Util.cpp", UC)))
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "res"), pk3, m.url, from_vs="2008", no_compile=True, max_parallel=1,
                                 ask=["Put 호출을 고쳐 주세요"], max_calls=1))
try:
    code1 = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    rdir = ctx.run_dir
finally:
    ctx.store.close()
    V._SINK.close()
ns = V._selftest_ns(os.path.join(work, "res"), pk3, m.url, from_vs="2008", no_compile=True, max_parallel=1)
ns.resume = rdir
ctx = V._make_ctx(ns)
try:
    code2 = V.run_pipeline(ctx, [s for s, _n in V.STAGES], resume=True)
finally:
    ctx.store.close()
    V._SINK.close()
m.close()
print("38", code1, code2)
check("38. 예산으로 멈춘 뒤 이어서 실행한 결과가 한 번에 돈 결과와 같음(C-12 의 판단 포함)",
      code1 == 4 and changed({"run": rdir}, "Src/Util.cpp") == ok_)

# ---- A-5: 엉성하게 답하는 모의 모델. 멈추지 않고, 대상 밖을 고치지 않으며, 원본을 건드리지 않는다
SL = """#include <string.h>
#include <stdio.h>
static int Old(int v) { return v + 1; }
static int New(int v) { return v + 1; }
int S1(int a)
{
    int r = Old(a);
    return r;
}
int S2(int a)
{
    int k = 7;
    int r = Old(a) * 2;
    return r + k;
}
int S3(int a)
{
    int r = Old(a + 1);
    return r;
}
int S4(int a)
{
    int r = Old(a - 1);
    return r;
}
int S5(int a)
{
    int r = Old(a * 3);
    return r;
}
int S6(int a)
{
    int r = Old(a / 2);
    return r;
}
"""
K5 = {"type": "modify", "instruction": "Old 호출을 New 로 바꾼다", "names": ["Old"], "words": [], "construct": "call", "files": []}
SLOP = {"n": 0}


def ans_sloppy(user):
    if "[요청 원문]" in user:                                  # 의도는 말을 붙이고 코드 울타리로 감싸 답한다
        return "네, 요청을 분석했습니다.\n```json\n%s\n```\n위와 같습니다." % json.dumps({"intents": [K5]}, ensure_ascii=False)
    tg = [t for t in targets(user) if "Old(" in t]
    if not tg:
        return "NO_CHANGE"
    ln = next((x for x in code_of(user).split("\n") if x.strip() == tg[0]), None)
    if ln is None:
        return "NO_CHANGE"
    new = ln.replace("Old(", "New(")
    k = ("S1" if "Old(a)" in ln and "* 2" not in ln else "S2" if "* 2" in ln else "S3" if "a + 1" in ln else
         "S4" if "a - 1" in ln else "S5" if "a * 3" in ln else "S6")
    if k == "S1":                                              # 말과 코드 울타리를 붙인다(블록 자체는 맞음)
        return "수정했습니다.\n```cpp\n%s\n```\n확인 바랍니다." % block(ln, new)
    if k == "S2":                                              # 대상 밖의 줄(int k = 7;)도 슬쩍 바꾼다
        kl = next(x for x in code_of(user).split("\n") if "int k = 7;" in x)
        return block(kl + "\n" + ln, kl.replace("7", "8") + "\n" + new)
    if k == "S3":                                              # 없는 글을 찾으라고 한다(환각)
        return block(ln.replace("a + 1", "a+1"), new)
    if k == "S4":                                              # 끝 표지가 빠진 블록
        return "<<<<<<< SEARCH\n%s\n=======\n%s\n" % (ln, new)
    if k == "S5":                                              # 같은 블록을 두 번
        return block(ln, new) + "\n" + block(ln, new)
    return "물론입니다! Old 를 New 로 바꾸면 됩니다."           # S6: 블록 없이 말만


m = Mock(ans_sloppy)
pk5 = make_pkg("SLOPPY", (("Src/S.cpp", SL),))
h0 = {p: open(p, "rb").read() for p in glob.glob(os.path.join(pk5, "**", "*"), recursive=True) if os.path.isfile(p)}
r5 = run("sloppy", pk5, m, ask=["Old 호출을 New 로 바꿔 주세요"])
m.close()
o5 = changed(r5, "Src/S.cpp") or ""
h1 = {p: open(p, "rb").read() for p in glob.glob(os.path.join(pk5, "**", "*"), recursive=True) if os.path.isfile(p)}
print("A5", r5["code"], "\n", o5, "\n", manual_notes(r5)[:900])
fn = lambda name: o5.split("int %s(" % name)[1].split("\n}")[0] if ("int %s(" % name) in o5 else ""
check("A-5. 엉성한 답에도 멈추지 않음(종료 코드 0 또는 1, 예상하지 못한 오류 없음)", r5["code"] in (0, 1) and "예상하지 못한 오류" not in r5["log"])
check("A-5. 원본 패키지는 그대로", h0 == h1)
check("A-5. 의도 답을 말·코드 울타리로 감싸도 읽음(요청이 작업으로 이어짐)", "New(" in o5 or "Old 호출" in r5["report"])
check("A-5. 말과 울타리를 붙인 맞는 블록(S1)은 받음", "int r = New(a);" in fn("S1"))
check("A-5. 대상 밖 줄을 바꾼 블록(S2: int k = 7 -> 8)은 받지 않음", "int k = 7;" in fn("S2") and "int k = 8;" not in o5)
check("A-5. 없는 글을 찾는 블록(S3), 끝 표지가 빠진 블록(S4), 말만 한 답(S6)은 바꾸지 않고 수동 검토",
      "Old(a + 1)" in fn("S3") and "Old(a - 1)" in fn("S4") and "Old(a / 2)" in fn("S6"))
check("A-5. 같은 블록 두 번(S5)은 한 번만 바꾸거나 받지 않음(깨진 글이 없음)", fn("S5").count("New(") <= 1 and "NewNew" not in o5 and "New(New(" not in o5)
if HAVE_GXX:
    DRV5 = "#include <stdio.h>\nint S1(int);int S2(int);int S3(int);int S4(int);int S5(int);int S6(int);\nint main(){printf(\"%d %d %d %d %d %d\\n\",S1(1),S2(1),S3(1),S4(1),S5(1),S6(1));return 0;}\n"
    b0 = build_run("s0", {"S.cpp": SL, "m.cpp": DRV5}, ["S.cpp", "m.cpp"])
    b1 = build_run("s1", {"S.cpp": o5, "m.cpp": DRV5}, ["S.cpp", "m.cpp"])
    print("원본:", b0, "변환:", b1)
    check("A-5. g++ 로 실행: 원본과 같음", b0 and not b0.startswith("컴파일 실패") and b0 == b1)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
