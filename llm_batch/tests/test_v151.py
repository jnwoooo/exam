"""0.15.1: 보안 CRT 줄을 바꾸지 않은 원인을 분명하게 적는다(판정은 0.15.0 과 같다).
사용: python test_v151.py <vupdate.py 가 있는 폴더> <작업 폴더>"""
import json, os, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW204 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 4)   # (0.20.4) strcat 의 기존 길이를 따라간다: 이 시험의 Cat 은 '붙일 글 길이 모름' 으로

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))


# ---------------------------------------------------------------- 1. 줄마다의 사유
N = lambda *a: V._scrt_need("sprintf", list(a), "cp949", lambda n: None)[2]
check("%f: 값에 따라 길이가 정해지지 않는다(double 최대 약 317자, %.1f 는 312자)",
      "값의 크기에 따라" in N('"%f"', "t") and "약 317자" in N('"%f"', "t") and "약 312자" in N('"%.1f"', "t"))
check("%s 의 인자가 문자열 상수면 길이로 셈(0.15.2), 길이를 모르는 이름은 사유", V._scrt_need("sprintf", ['"%s"', '"ABC"'], "cp949")[1] == 3
      and "%s 의 인자 pName 의 길이를 모른다" in N('"%s"', "pName"))
check("너비 *, %n, 형식이 변수", "인자(*)" in N('"%*d"', "w", "n") and "%n 이 있다" in N('"%d%n"', "1", "p")
      and "변수나 매크로" in V._scrt_need("sprintf", ["fmt"], "cp949")[2])
check("strcat, vsprintf 의 까닭(앞에 함수 이름을 겹쳐 붙이지 않음)", "앞의 쓰기를 따라가" in V._scrt_need("strcat", ["x"], "cp949")[2]
      and "va_list" in V._scrt_need("vsprintf_s", ["fmt", "ap"], "cp949")[2])
check("증명되는 줄은 그대로(상한이 있음)", V._scrt_need("sprintf", ['"%d-%s"', "1", "x"], "cp949", lambda n: 8)[1] == 1 + 1 + 7)

# ---------------------------------------------------------------- 2. 실행과 보고서의 원인 표
SRC = r'''#include <stdio.h>
#include <stdarg.h>
#include <string.h>
int Fill(char* pOut)
{
    strcpy(pOut, "abc");
    return 0;
}
void Temp(double t)
{
    char sz[32];
    sprintf(sz, "%.1f", t);
    puts(sz);
}
void Cat(const char* p)
{
    char sz[32];
    strcpy(sz, "A");
    strcat(sz, p);
    puts(sz);
}
void Log(const char* fmt, ...)
{
    char sz[256];
    va_list ap;
    va_start(ap, fmt);
    vsprintf(sz, fmt, ap);
    va_end(ap);
    puts(sz);
}
int Raw(void)
{
    char sz[16];
    char out[16];
    strcpy(sz, "abc");
    memcpy(out, sz, sizeof(sz));
    return out[0];
}
'''
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), SRC.replace("\n", "\r\n").encode("cp949"))


class Mock:
    """모든 수정 요청에 NO_CHANGE(사유 없음)로 답한다"""

    def __init__(self):
        self.prompts = []
        outer = self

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
                outer.prompts.append(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["messages"][-1]["content"])
                self._send({"choices": [{"message": {"content": "NO_CHANGE"}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": 100, "completion_tokens": 5}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


m = Mock()
ctx = V._make_ctx(V._selftest_ns(work, pkg, m.url, from_vs="2008", no_compile=True, max_parallel=1))
try:
    code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    notes = {r["line"]: r["note"] or "" for r in ctx.store.q("SELECT line, note FROM issues WHERE rule_id='R-T3-CRT-SECURE-REST'")}
    run_dir = ctx.run_dir
finally:
    ctx.store.close()
    V._SINK.close()
m.srv.shutdown()
rep = open(os.path.join(run_dir, "out", "report.md"), encoding="utf-8").read()
sec = rep[rep.find("### 보안 CRT 줄을 바꾸지 않은 원인"):]
sec = sec[:sec.find("\n## ")]
print(sec)
check("줄 사유: 부르는 곳 없는 함수 인자, %f, strcat, vsprintf, 바이트 단위 쓰임이 각각 분명한 글로",
      "부르는 곳을 패키지에서 찾지 못했다(밖에서 부르거나" in notes.get(6, "") and "값의 크기에 따라" in notes.get(12, "")
      and ("앞의 쓰기를 따라가" in notes.get(19, "") or NEW204 and "붙일 글의 길이를 모름" in notes.get(19, ""))   # (0.20.4) 기존 길이는 따라가 확인한다
      and "va_list" in notes.get(27, "") and "바이트 단위 함수" in notes.get(35, ""))
check("보고서: 원인 표에 원인별 줄 수와 다음 단계",
      "| 함수 인자인데 부르는 곳이 없음 | 1 |" in sec and "| %f 의 길이 | 1 |" in sec and ("| strcat 의 기존 길이 | 1 |" in sec or NEW204 and "| strcat 의 붙일 글 길이 모름 | 1 |" in sec)
      and "| vsprintf 의 형식 | 1 |" in sec and "| 버퍼를 바이트 단위로도 씀 | 1 |" in sec and "그대로 둔다(정책)" in sec)
check("보고서: 없앤 옵션(--disable-rule)을 안내하지 않음", "--disable-rule %s" % "R-T2" not in rep and "`--disable-rule" not in rep)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
