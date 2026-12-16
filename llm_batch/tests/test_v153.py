"""0.15.3: API 명세를 호출별로 sLLM 에 붙이고, 받는 쪽에서 명세로 확인한다(문서 63).
  실제로 나온 결함: sLLM 이 _itoa 를 _itoa_s(buffer, sizeof(buffer), value, radix) 로 바꿨다(정식 꼴은 _itoa_s(value, buffer, size, radix)).
  보안 CRT 규칙이 아닌 작업에서 바꿔 받는 쪽 검사를 거치지 않았다.
사용: python test_v153.py <vupdate.py 가 있는 폴더> <작업 폴더>"""
import json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))


class Mock:
    """answer(user, n) 가 돌려주는 글로 답한다(n 은 몇 번째 호출인가)"""

    def __init__(self, answer):
        self.prompts, outer = [], self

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
                self._send({"choices": [{"message": {"content": answer(user, len(outer.prompts))}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


def blk(a, b):
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (a, b)


def make_pkg(name, text):
    root = os.path.join(work, name)
    V.write_bytes(os.path.join(root, "Src", "A.cpp"), text.replace("\n", "\r\n").encode("cp949"))
    return root


def run(tag, pkg, mock, **over):
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, mock.url, from_vs="2008", no_compile=True, max_parallel=1, **over))
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        log = open(os.path.join(ctx.run_dir, "logs", "run.log"), encoding="utf-8", errors="replace").read()
        rd = ctx.run_dir
    finally:
        ctx.store.close()
        V._SINK.close()
    p = os.path.join(rd, "out", "changed", "Src", "A.cpp")
    out = open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else ""
    return code, out, log


# ---------------------------------------------------------------- 1. 명세 표와 고르기
check("_itoa_s 의 정식 꼴: 값이 첫 인자, 버퍼, 크기, 진법(Microsoft 문서)", V.API_SPECS["_itoa_s"][0].startswith("errno_t _itoa_s(int value, char* buffer, size_t size, int radix)"))
blk1 = V._api_spec_block("- 4번째 줄 [R-T3-WINDOWLONG]: SetWindowLong(h, GWL_USERDATA, 0);", "    _itoa(n, buf, 10);\n    SetWindowLong(h, GWL_USERDATA, 0);")
check("호출별 명세: 대상 줄의 함수(SetWindowLong -> SetWindowLongPtr)를 먼저, 조각의 _itoa -> _itoa_s 를 다음에. 다른 함수는 붙이지 않음",
      blk1.index("SetWindowLongPtr(HWND") < blk1.index("_itoa_s(int value") and "strcpy_s" not in blk1 and blk1.count("\n- ") == 2)
check("명세가 없는 함수만 있으면 붙이지 않음", V._api_spec_block("- 1번째 줄: foo(1);", "bar(2);") == "")
e_bad = {"before": "    _itoa(n, buf, 10);", "after": "    _itoa_s(buf, sizeof(buf), n, 10);"}
e_ok = {"before": "    _itoa(n, buf, 10);", "after": "    _itoa_s(n, buf, sizeof(buf), 10);"}
check("받는 쪽: _itoa_s(buf, sizeof(buf), n, 10) 는 인자 순서가 명세와 달라 받지 않음, 정식 꼴은 통과",
      "인자 순서가 명세와 다르다" in "".join(V._api_arg_check({}, [e_bad])) and V._api_arg_check({}, [e_ok]) == [])
check("받는 쪽: 인자 수가 다르거나 크기 인자가 다른 인자(원본)의 크기면 걸림. 다른 이름(포인터가 가리키는 배열)은 보안 함수 검사에 맡김",
      "인자 수가 명세와 다르다" in "".join(V._api_arg_check({}, [{"before": "x", "after": "localtime_s(&t);"}]))
      and "다른 인자의 크기다" in "".join(V._api_arg_check({}, [{"before": "x", "after": "strcpy_s(a, sizeof(c), c);"}]))
      and V._api_arg_check({}, [{"before": "x", "after": "strcpy_s(p, sizeof(buf), c);"}]) == [])

# ---------------------------------------------------------------- 2. 보안 CRT 규칙이 아닌 작업(실제로 나온 꼴)
SRC = "#include <windows.h>\n#include <stdlib.h>\nvoid F(HWND h, int n)\n{\n    char buf[16];\n    _itoa(n, buf, 10);\n    SetWindowLong(h, GWL_USERDATA, 0);\n}\n"
pk = make_pkg("P1", SRC)


def ans1(user, k):
    if "[코드" not in user:
        return "NO_CHANGE"
    fix = blk("    SetWindowLong(h, GWL_USERDATA, 0);", "    SetWindowLongPtr(h, GWLP_USERDATA, 0);")
    if "명세와 맞지 않는 호출" in user:
        return fix                                            # 다시 물으면 명세대로: 확실하지 않은 줄은 두고 창 함수만
    return blk("    _itoa(n, buf, 10);", "    _itoa_s(buf, sizeof(buf), n, 10);") + "\n" + fix


m = Mock(ans1)
code, out, log = run("w", pk, m, compat_llm=3, platform="x64", deprecated="suppress")
m.srv.shutdown()
NEW210 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 21, 0)
if NEW210:                                                      # (0.21.0) 규칙 작업의 명세는 대상 줄의 호출과 그 대체 함수만(대상이 아닌 줄 _itoa 의 명세는 붙이지 않는다)
    check("프롬프트: [API 명세] 에 대상 줄의 SetWindowLongPtr 정식 꼴만 붙음(대상이 아닌 줄의 _itoa_s 는 붙이지 않음)",
          any("[API 명세]" in p and "SetWindowLongPtr(HWND hWnd" in p for p in m.prompts)
          and not any("_itoa_s(int value, char* buffer, size_t size, int radix)" in p for p in m.prompts))
else:
    check("프롬프트: [API 명세] 에 SetWindowLongPtr 와 _itoa_s 의 정식 꼴이 붙음",
          any("[API 명세]" in p and "SetWindowLongPtr(HWND hWnd" in p and "_itoa_s(int value, char* buffer, size_t size, int radix)" in p for p in m.prompts))
check("다른 규칙(R-T3-WINDOWLONG)의 작업에서 쓴 _itoa_s(buf, sizeof(buf), ...) 블록은 받지 않고(사유를 로그에), 창 함수의 블록은 받음",
      "_itoa_s(buf" not in out and "    _itoa(n, buf, 10);" in out and "SetWindowLongPtr(h, GWLP_USERDATA, 0);" in out
      and "명세와 맞지 않는 호출: _itoa_s" in log)

# ---------------------------------------------------------------- 3. 보안 CRT 규칙의 작업: 틀린 꼴은 기각, 정식 꼴은 받음
SRC2 = "#include <stdlib.h>\nvoid G(int n)\n{\n    char buf[16];\n    _itoa(n, buf, 10);\n}\n"
pk2 = make_pkg("P2", SRC2)


def ans2(user, k):
    if "[코드" not in user:
        return "NO_CHANGE"
    if "명세와 맞지 않는 호출" in user:
        return blk("    _itoa(n, buf, 10);", "    _itoa_s(n, buf, sizeof(buf), 10);")
    return blk("    _itoa(n, buf, 10);", "    _itoa_s(buf, sizeof(buf), n, 10);")


m = Mock(ans2)
code, out2, log2 = run("r", pk2, m, compat_llm=3)
m.srv.shutdown()
check("보안 CRT 규칙의 작업: 첫 답의 틀린 꼴은 기각, 다시 물어 받은 정식 꼴 _itoa_s(n, buf, sizeof(buf), 10) 을 넣음",
      "_itoa_s(n, buf, sizeof(buf), 10);" in out2 and "_itoa_s(buf" not in out2 and len(m.prompts) >= 2)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
