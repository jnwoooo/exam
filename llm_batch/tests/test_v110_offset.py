"""전문 버퍼의 offsetof 치환(0.11.0): 대응을 확인한 숫자 위치·길이를 같은 값의 구조체 이름 식으로 바꾸고, 다시 읽어 대조하고, 컴파일로 배치를 확인한다

사용: python test_v110_offset.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 모의 서버, 컴파일러는 cl 대신 g++ -fsyntax-only 를 끼운 것이다(실제 cl, 실제 sLLM 으로는 확인되지 않음).
"""
import json, os, re, shutil, subprocess, sys, threading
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





# ================================================================ offsetof 치환
H = open("/tmp/fe/pkg/Inc/Msg.h", "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile("/tmp/fe/pkg/Inc/Msg.h") else None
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
C = """#include <string.h>
#include "Msg.h"
int Send(char* p, int n);
int Recv(char* p, int n);
void Log(const char* s);

int BuildReq(const char* user)
{
    char buf[256];
    memset(buf, ' ', sizeof(buf));
    memcpy(buf, "R001", 4);
    memcpy(buf + 4, "000100", 6);
    buf[10] = 'Q';
    memcpy(buf + 11, user, 8);
    memcpy(buf + 19, "120000", 6);
    buf[13] = 'x';
    memcpy(buf + 25, "payload", 7);
    return Send(buf, 32);
}

int ParseRes(char* buf)
{
    char code[5], user[9];
    memcpy(code, buf, 4); code[4] = 0;
    memcpy(user, buf + 11, 8); user[8] = 0;
    if (buf[10] != 'A') return -1;
    Log(code);
    Log(user);
    return memcmp(buf + 19, "000000", 6);
}

int Echo(char* buf, int n)
{
    if (memcmp(buf, "R001", 4) != 0) return -1;
    buf[10] = 'A';
    memcpy(buf + 19, "235959", 6);
    Log(buf + 25);
    return Send(buf, n);
}

int Poll()
{
    char rbuf[128];
    if (Recv(rbuf, sizeof(rbuf)) <= 0) return 0;
    if (rbuf[10] == 'E') return -1;
    char user[9];
    memcpy(user, rbuf + 11, 8); user[8] = 0;
    Log(user);
    return 1;
}

int Cursor(char* buf)
{
    int pos = 11;
    memcpy(buf + pos, "cursor01", 8);
    memcpy(buf + 4, "000200", 6);
    return 0;
}
"""
DRIVER = r"""
#include <stdio.h>
#include <string.h>
static char g_sent[4][64]; static int g_n = 0; static char g_log[8][64]; static int g_l = 0;
int Send(char* p, int n) { memcpy(g_sent[g_n++], p, n > 64 ? 64 : n); return n; }
int Recv(char* p, int n) { memset(p, 0, n); memcpy(p, "R001000100Euser0001120000", 25); return 25; }
void Log(const char* s) { snprintf(g_log[g_l++], 64, "%s", s); }
int BuildReq(const char*); int ParseRes(char*); int Echo(char*, int); int Poll(); int Cursor(char*);
int main() {
    char a[64], b[64];
    int r1 = BuildReq("user0001");
    memcpy(a, "R001000100Auser0001000000tail....", 33); int r2 = ParseRes(a);
    memcpy(b, "R001000100Quser0001120000payload", 32); int r3 = Echo(b, 32);
    int r4 = Poll();
    char c[64]; memset(c, '.', 64); int r5 = Cursor(c);
    printf("%d %d %d %d %d\n", r1, r2, r3, r4, r5);
    for (int i = 0; i < g_n; i++) { fwrite(g_sent[i], 1, 32, stdout); printf("\n"); }
    for (int i = 0; i < g_l; i++) printf("%s\n", g_log[i]);
    fwrite(c, 1, 32, stdout); printf("\n");
    return 0;
}
"""


def run_req(tag, pkg, feat, **over):
    req = os.path.join(work, tag + "_req.json")
    open(req, "w", encoding="utf-8").write(json.dumps({"features": [feat]}))
    return run(tag, pkg, None, request=req, **over)


def exec_bytes(tag, msg_cpp, msg_h):
    return build_run(tag, {"Src/Msg.h": msg_h, "Src/Msg.cpp": msg_cpp, "Src/main.cpp": DRIVER},
                     ["Src/Msg.cpp", "Src/main.cpp"])


pk = make_pkg("OFF", (("Src/Msg.h", H), ("Src/Msg.cpp", C)))
r0 = run_req("off0", pk, {"id": "REQ-BUF", "type": "buffer_fields"})
out = changed(r0, "Src/Msg.cpp") or ""
print(out[:2000])
check("기본(cast 없음): 대응을 확인한 숫자 위치·길이를 offsetof·필드 크기로 바꿈. 버퍼, 송신 길이, 구조체 밖(25 이후)은 그대로",
      "memcpy(buf + offsetof(MSG_HDR, szUser), user, sizeof(((MSG_HDR*)0)->szUser));" in out
      and "buf[offsetof(MSG_HDR, cType)] = 'Q';" in out and "buf[offsetof(MSG_HDR, szUser) + 2] = 'x';" in out
      and 'memcpy(buf + 25, "payload", 7);' in out and "Send(buf, 32);" in out and "memset(buf, ' ', sizeof(buf));" in out)
check("위치 0 은 그대로 두고 길이만 필드 크기로(buf + 0 을 만들지 않음)", 'memcpy(buf, "R001", sizeof(((MSG_HDR*)0)->szCode));' in out)
check("탐지 보강: 조건식 안의 호출(if (memcmp(buf ..)))과 요소 읽기(buf[10] != ..)도 바꿈",
      'if (memcmp(buf, "R001", sizeof(((MSG_HDR*)0)->szCode)) != 0)' in out and "if (buf[offsetof(MSG_HDR, cType)] != 'A')" in out
      and "if (rbuf[offsetof(MSG_HDR, cType)] == 'E')" in out)
check("위치가 숫자가 아닌 접근(커서 변수 pos)은 바꾸지 않음. 같은 함수의 숫자 위치는 바꿈",
      'memcpy(buf + pos, "cursor01", 8);' in out and 'memcpy(buf + offsetof(MSG_HDR, szLen), "000200", sizeof(((MSG_HDR*)0)->szLen));' in out)
check("stddef.h 가 닿지 않으면 마지막 #include 뒤에 한 줄 넣음", '#include "Msg.h"\n#include <stddef.h>\n' in out)
check("로컬 복사·캐스팅은 넣지 않음(기본)", "msg_" not in out and "(MSG_HDR*)buf" not in out and "pmsg_" not in out)
if HAVE_GXX:
    b0, b1 = exec_bytes("orig", C, H), exec_bytes("conv", out, H)
    print("원본:", b0[:300], "\n변환:", b1[:300])
    check("g++ 로 원본과 변환본을 실행: 송신 바이트, 반환값, 로그, 커서로 쓴 바이트가 모두 같음", b0 and not b0.startswith("컴파일 실패") and b0 == b1)

if HAVE_GXX:
    fake_tools(True)
    try:
        r1 = run_req("off1", pk, {"id": "REQ-BUF", "type": "buffer_fields"}, no_compile=False)
        v = [l for l in r1["log"].splitlines() if "배치" in l] + [l for l in r1["report"].splitlines() if "배치 검사" in l]
        db = os.path.join(r1["run"], "state.db")
        import sqlite3
        cn = sqlite3.connect(db)
        vs = cn.execute("SELECT level, result, detail FROM verifications WHERE level='배치'").fetchall()
        cn.close()
        print("배치", vs)
        check("검증 단계: 컴파일러로 배치 검사(offsetof·필드 크기 = 분석 값) 통과. 수정이 그대로 들어감",
              vs and vs[0][1] == "통과" and "offsetof(MSG_HDR, szUser)" in (changed(r1, "Src/Msg.cpp") or ""))
        # 분석기와 컴파일러의 배치가 다른 경우: 필드 길이를 매크로로 정하고, 프로젝트의 컴파일 옵션(/D)이 다른 값을 준다.
        # 분석기는 헤더의 기본값(8)을, 컴파일러는 옵션 값(10)을 본다. 원본의 숫자(8)는 실제 배치와 이미 어긋나 있다: offsetof 로 바꾸면 바이트가 달라진다
        H2 = """#pragma once
#ifndef USER_LEN
#define USER_LEN 8
#endif
typedef struct _REC {
    char szCode[4];
    char szUser[USER_LEN];
    char szTime[6];
} REC;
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
"""
        pk2 = make_pkg("OFF2", (("Src/Rec.h", H2), ("Src/Rec.cpp", C2)))
        V.run_cl_syntax = lambda tools, src, cwd, flags, timeout, arch="x86": gxx_cl(tools, src, cwd, list(flags) + ["/DUSER_LEN=10"], timeout, arch)
        r2 = run_req("off2", pk2, {"id": "REQ-BUF", "type": "buffer_fields"}, no_compile=False)
        V.run_cl_syntax = gxx_cl
        cn = sqlite3.connect(os.path.join(r2["run"], "state.db"))
        vs2 = cn.execute("SELECT level, result, detail FROM verifications WHERE level='배치'").fetchall()
        cn.close()
        out2 = changed(r2, "Src/Rec.cpp")
        print("배치2", vs2, (out2 or "(변경 없음)")[:300], [x["note"][:80] for x in r2["manual"]])
        check("배치 검사 불합격(컴파일러가 본 szTime 의 위치 14 != 분석 12): offsetof 치환을 모두 빼고 수동 검토로. 원본 숫자 그대로 나감",
              vs2 and vs2[0][1] == "불합격" and (out2 is None or "offsetof" not in out2) and any("배치 검사 불합격" in (x["note"] or "") for x in r2["manual"]))
    finally:
        fake_tools(False)

r4 = run_req("off4", pk, {"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace"})
out4 = changed(r4, "Src/Msg.cpp") or ""
check("cursor: replace: 구조 분석이 값을 확정한 커서 위치(pos = 11)도 offsetof 로. 커서 변수의 선언은 그대로",
      'memcpy(buf + offsetof(MSG_HDR, szUser), "cursor01", sizeof(((MSG_HDR*)0)->szUser));' in out4 and "int pos = 11;" in out4)
if HAVE_GXX:
    check("cursor: replace 의 결과도 g++ 실행 결과가 원본과 같음", exec_bytes("orig4", C, H) == exec_bytes("conv4", out4, H))
r3 = run_req("off3", pk, {"id": "REQ-BUF", "type": "buffer_fields", "cast": "add"})
check("cast: add 를 주면 지금처럼 겹쳐 보기 포인터로(필드 접근 꼴)", "pmsg_buf->szUser" in (changed(r3, "Src/Msg.cpp") or ""))

# ---------------------------------------------------------------- 구조 분석 보강(1~8)
CX = """#include <string.h>
#include "Msg.h"
#ifndef POS_USER
#define POS_USER 11
#endif
#define LEN_USER 8
int Send(char* p, int n);
int strcpy_s(char* d, unsigned long n, const char* s);

int X1(char* buf)
{
    int n = sizeof(buf[0]) * 4;
    memcpy(buf, "R001", 4);
    memcpy(buf + POS_USER, "abcdefgh", LEN_USER);
    switch (buf[10]) { case 'Q': n++; break; default: break; }
    buf[10] |= 0x20;
    strcpy(buf + 19, "12345");
    memcpy(buf + 25, "PAYLOAD", 7);
    return n + Send(buf, 32);
}

int X2(char* buf, int k)
{
    if (k)
    {
        MSG_HDR* pH = (MSG_HDR*)buf;
        memcpy(pH->szCode, "R002", 4);
        memcpy(buf + 4, "000300", 6);
    }
    memcpy(buf + 11, "zzzzzzzz", 8);
    buf[10] = 'Z';
    return Send(buf, 25);
}

int X3(const char* s)
{
    char tag[16];
    strcpy(tag, s);
    if (tag[1] == '/') return 1;
    if (strncmp(tag + 1, "ab", 2) == 0) return 3;
    return tag[0] == '<' ? 2 : 0;
}
"""
DRIVER_X = r"""
#include <stdio.h>
#include <string.h>
static char g_sent[4][64]; static int g_n = 0;
int Send(char* p, int n) { memcpy(g_sent[g_n++], p, n > 64 ? 64 : n); return n; }
int strcpy_s(char* d, unsigned long n, const char* s) { strncpy(d, s, n); d[n - 1] = 0; return 0; }
int X1(char*); int X2(char*, int); int X3(const char*);
int main() {
    char a[64], b[64], c[64];
    memset(a, '.', 64); memcpy(a, "R001000100Quser0001120000", 25); int r1 = X1(a);
    memset(b, '.', 64); int r2 = X2(b, 1); memset(c, '-', 64); int r3 = X2(c, 0);
    printf("%d %d %d %d %d %d\n", r1, r2, r3, X3("</ab>"), X3("<abc"), X3("xyz"));
    for (int i = 0; i < g_n; i++) { fwrite(g_sent[i], 1, 32, stdout); printf("\n"); }
    return 0;
}
"""
pkx = make_pkg("OFFX", (("Src/Msg.h", H), ("Src/X.cpp", CX)))
rx = run_req("offx", pkx, {"id": "REQ-BUF", "type": "buffer_fields"})
ox = changed(rx, "Src/X.cpp") or ""
print(ox[:1800])
check("1. sizeof 안의 요소(sizeof(buf[0]))는 바꾸지 않음", "int n = sizeof(buf[0]) * 4;" in ox)
check("5. 상수 매크로 위치·길이(POS_USER, LEN_USER)도 offsetof·필드 크기로", 'memcpy(buf + offsetof(MSG_HDR, szUser), "abcdefgh", sizeof(((MSG_HDR*)0)->szUser));' in ox)
check("8. 조건식(switch)과 요소의 복합 대입(|=)도 바꿈", "switch (buf[offsetof(MSG_HDR, cType)])" in ox and "buf[offsetof(MSG_HDR, cType)] |= 0x20;" in ox)
check("7. NUL 을 더 쓰는 strcpy 는 위치만 바꿈(끝의 NUL 은 원래처럼)", 'strcpy(buf + offsetof(MSG_HDR, szTime), "12345");' in ox)
check("6. 기존 겹쳐 보기 포인터: 범위 안은 그 필드로, 범위 밖은 같은 구조체 기준의 offsetof 로",
      'memcpy(pH->szLen, "000300", 6);' in ox and 'memcpy(buf + offsetof(MSG_HDR, szUser), "zzzzzzzz", sizeof(((MSG_HDR*)0)->szUser));' in ox
      and "buf[offsetof(MSG_HDR, cType)] = 'Z';" in ox)
check("4. 헤더 밖(페이로드)은 그대로 두고 수동 검토에 올리지 않음",
      'memcpy(buf + 25, "PAYLOAD", 7);' in ox and not any("X1 함수" in (x["note"] or "") + str(x) for x in rx["manual"]) and "헤더(MSG_HDR, 25바이트) 밖의 접근(페이로드)" in open(os.path.join(rx["run"], "out", "struct_scan.md"), encoding="utf-8").read())
check("3. 요소 읽기로만 대상이 된 텍스트 버퍼(tag)는 구조체가 없으면 수동 검토에 올리지 않음",
      not [x for x in rx["manual"] if "tag" in str(x)] and "if (tag[1] == '/') return 1;" in ox)
scan0 = open(os.path.join(r0["run"], "out", "struct_scan.md"), encoding="utf-8").read()
check("2. 사유 문구: 커서 변수는 '커서 변수'로 적고 cursor: replace 를 안내함(상수 매크로에는 안내하지 않음)",
      ("위치가 커서 변수(pos). 커서 위치는 바꾸지 않는다(요청의 cursor: replace 로 바꿀 수 있음)" in scan0 or "위치가 커서 변수(pos). 커서 위치는 바꾸지 않는다(요청 파일의 cursor: replace" in scan0))   # (0.18.3) 안내 글에 요청문·실행 설정도 적음
if HAVE_GXX:
    bx0 = build_run("x0", {"Src/Msg.h": H, "Src/X.cpp": CX, "Src/main.cpp": DRIVER_X}, ["Src/X.cpp", "Src/main.cpp"])
    bx1 = build_run("x1", {"Src/Msg.h": H, "Src/X.cpp": ox, "Src/main.cpp": DRIVER_X}, ["Src/X.cpp", "Src/main.cpp"])
    print("X 원본:", bx0[:200], "\nX 변환:", bx1[:200])
    check("1~8 의 결과를 g++ 로 실행: 송신 바이트와 반환값이 원본과 같음", bx0 and not bx0.startswith("컴파일 실패") and bx0 == bx1)
    fake_tools(True)
    try:
        import sqlite3
        rxc = run_req("offxc", pkx, {"id": "REQ-BUF", "type": "buffer_fields"}, no_compile=False)
        cn = sqlite3.connect(os.path.join(rxc["run"], "state.db"))
        vx = cn.execute("SELECT result, detail FROM verifications WHERE level='배치'").fetchall()
        cn.close()
        print("배치X", vx)
        check("5. 배치 검사가 상수 매크로의 값도 컴파일로 확인하고 통과", vx and vx[0][0] == "통과" and "offsetof(MSG_HDR, szUser)" in (changed(rxc, "Src/X.cpp") or ""))
        V.run_cl_syntax = lambda tools, src, cwd, flags, timeout, arch="x86": gxx_cl(tools, src, cwd, list(flags) + ["/DPOS_USER=12"], timeout, arch)
        rxd = run_req("offxd", pkx, {"id": "REQ-BUF", "type": "buffer_fields"}, no_compile=False)
        V.run_cl_syntax = gxx_cl
        cn = sqlite3.connect(os.path.join(rxd["run"], "state.db"))
        vd = cn.execute("SELECT result, detail FROM verifications WHERE level='배치'").fetchall()
        cn.close()
        print("배치XD", vd)
        check("5. 컴파일 옵션이 매크로 값을 바꾸면(POS_USER=12, 분석은 11) 배치 검사가 불합격으로 잡고 그 파일의 치환을 모두 뺌",
              vd and vd[0][0] == "불합격" and "offsetof" not in (changed(rxd, "Src/X.cpp") or ""))
    finally:
        fake_tools(False)

# ---------------------------------------------------------------- 9. 대응은 확인했지만 규칙이 식의 꼴을 고쳐 쓰지 못한 접근: 정해 준 꼴로 sLLM 에 맡기고 검증
CF = """#include <string.h>
#include "Msg.h"
int Send(char* p, int n);

int F1(char* buf, const char* user)
{
    char szPre[4];
    memset(buf, ' ', 32);
    memcpy(buf, "R001", 4);
    memcpy(buf + sizeof(szPre), "000100", 6);
    memcpy(buf + (int)11, user, 8);
    buf[10] = 'Q';
    memcpy(szPre, buf, 4);
    return Send(buf, 32);
}
"""
DRIVER_F = r"""
#include <stdio.h>
#include <string.h>
static char g_sent[64];
int Send(char* p, int n) { memcpy(g_sent, p, n); return n; }
int F1(char*, const char*);
int main() { char b[64]; memset(b, '.', 64); int r = F1(b, "user0001"); printf("%d ", r); fwrite(g_sent, 1, 32, stdout); printf("\n"); return 0; }
"""


def fix_answer(mode):
    st_ = {"n": 0}

    def ans(user):
        if "규칙이 식의 꼴 때문에 바꾸지 못해 맡긴다" not in user:
            return "NO_CHANGE"
        st_["n"] += 1
        if mode == "nochange":
            return "NO_CHANGE"
        l1, l2 = line_with(user, "sizeof(szPre), \"000100\""), line_with(user, "(int)11, user")
        field = "szTime" if (mode == "wrong" and st_["n"] == 1) else "szLen"
        out = []
        if l1:
            out.append(block(l1, l1.replace("sizeof(szPre)", "offsetof(MSG_HDR, %s)" % field)))
        if l2:
            if mode == "outside":
                l3 = line_with(user, "buf[")
                out.append(block(l2 + "\n" + l3, l2.replace("(int)11", "offsetof(MSG_HDR, szUser)") + "\n" + l3.replace("'Q'", "'R'")))
            else:
                out.append(block(l2, l2.replace("(int)11", "offsetof(MSG_HDR, szUser)")))
        return "\n".join(out) or "NO_CHANGE"
    return ans


def run_fix(tag, mode, **over):
    m = Mock(fix_answer(mode))
    req = os.path.join(work, tag + "_req.json")
    open(req, "w", encoding="utf-8").write(json.dumps({"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]}))
    res = run(tag, pkf, m, request=req, **over)
    m.close()
    return res, m


pkf = make_pkg("OFFF", (("Src/Msg.h", H), ("Src/F.cpp", CF)))
rf, mf = run_fix("fix1", "good")
of = changed(rf, "Src/F.cpp") or ""
asks = [p for p in mf.prompts if "규칙이 식의 꼴 때문에 바꾸지 못해 맡긴다" in p]
print(of[:900])
check("9. 대응을 확인했지만 식의 꼴(sizeof(지역 변수), 캐스팅) 때문에 규칙이 못 바꾼 접근은 정해 준 offsetof 꼴과 필드 표를 붙여 sLLM 에 맡김",
      asks and "offsetof(MSG_HDR, szLen)" in asks[0] and "offsetof(MSG_HDR, szUser)" in asks[0] and "위 줄 말고는 바꾸지 않는다" in asks[0])
check("9. 받은 답(정해 준 꼴)은 줄 제한·접근표 대조를 통과해 들어감. 규칙으로 바꿀 수 있는 줄은 규칙이 바꿈",
      'memcpy(buf + offsetof(MSG_HDR, szLen), "000100", 6);' in of and "memcpy(buf + offsetof(MSG_HDR, szUser), user, 8);" in of
      and "buf[offsetof(MSG_HDR, cType)] = 'Q';" in of and any("offsetof 치환(sLLM)" in (e["note"] or "") for e in rf["edits"] if e["origin"] == "llm"))
if HAVE_GXX:
    f0 = build_run("f0", {"Src/Msg.h": H, "Src/F.cpp": CF, "Src/main.cpp": DRIVER_F}, ["Src/F.cpp", "Src/main.cpp"])
    f1 = build_run("f1", {"Src/Msg.h": H, "Src/F.cpp": of, "Src/main.cpp": DRIVER_F}, ["Src/F.cpp", "Src/main.cpp"])
    check("9. sLLM 이 고친 결과도 g++ 실행 결과가 원본과 같음", f0 and not f0.startswith("컴파일 실패") and f0 == f1)
rw, mw = run_fix("fix2", "wrong")
ow = changed(rw, "Src/F.cpp") or ""
fb = [p for p in mw.prompts if "[이전 응답이 기각된 이유]" in p and "규칙이 식의 꼴" in p]
check("9. 다른 필드(szTime)로 고친 답은 접근표 대조에서 걸려 사유를 붙여 다시 물음. 다시 받은 답은 들어감",
      fb and "위치·길이가 원래와 다르다" in fb[0] and "offsetof(MSG_HDR, szTime)" not in ow and 'memcpy(buf + offsetof(MSG_HDR, szLen), "000100", 6);' in ow)
ro, mo = run_fix("fix3", "outside")
oo = changed(ro, "Src/F.cpp") or ""
fbo = [p for p in mo.prompts if "[이전 응답이 기각된 이유]" in p and "규칙이 식의 꼴" in p]
check("9. 맡긴 줄 밖(buf[10] = 'Q' 줄)까지 바꾼 답은 줄 제한에서 걸림. 끝내 그러면 수동 검토로, 그 줄은 바뀌지 않음",
      fbo and "맡긴 줄 밖" in fbo[0] and "'R'" not in oo and any("sLLM" in (x["note"] or "") and x["line"] in (11, 12) for x in ro["manual"]))
rn, mn = run_fix("fix4", "nochange")
check("9. NO_CHANGE 면 수동 검토로(대응 확인한 접근이라 건너뜀으로 두지 않음)",
      any(x["line"] in (10, 11) for x in rn["manual"]) and "sizeof(szPre)" in (changed(rn, "Src/F.cpp") or CF))
if HAVE_GXX:
    fake_tools(True)
    try:
        import sqlite3
        rfc, _m = run_fix("fix5", "good", no_compile=False)
        cn = sqlite3.connect(os.path.join(rfc["run"], "state.db"))
        vf = cn.execute("SELECT result, detail FROM verifications WHERE level='배치'").fetchall()
        cn.close()
        print("배치F", vf)
        check("9. sLLM 이 쓴 offsetof 도 검증 단계의 배치 검사에 들어가 통과", vf and vf[0][0] == "통과" and "offsetof(MSG_HDR, szUser), user" in (changed(rfc, "Src/F.cpp") or ""))
    finally:
        fake_tools(False)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
