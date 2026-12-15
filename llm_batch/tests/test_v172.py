"""0.17.2: 2026-12-09 --compat-llm 3 이면 단계를 돌기 전에 sLLM 연결을 확인하고, 닿지 않으면 작업을 시작하지 않고 멈추는 것을 시험한다. 문서 98.
사용: python test_v172.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 이 파일 안의 모의 서버다. 실제 사내 sLLM 으로는 확인하지 않는다."""
import json, os, shutil, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록
PING = getattr(V, "LLM_PING_USER", "연결 확인: OK 라고만 답하세요.")   # 옛 판에는 없다


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


class Mock:
    """모의 sLLM. models: /models 응답 코드(200 이면 목록), chat: 채팅 응답 코드. 받은 (방식, 경로, 물음)을 모은다"""

    def __init__(self, models=200, chat=200, ids=("gemma4-31b",)):
        self.seen = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, obj):
                b = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                outer.seen.append(("GET", self.path, ""))
                if models != 200:
                    return self._send(models, {"error": "x"})
                self._send(200, {"data": [{"id": i} for i in ids]})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                outer.seen.append(("POST", self.path, body.get("messages", [{}])[-1].get("content", "")))
                if chat != 200:
                    return self._send(chat, {"error": "x"})
                self._send(200, {"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 5, "completion_tokens": 1}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()


pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "a.cpp"), b"#include <string.h>\r\nvoid f(char* d, const char* s)\r\n{\r\n    strcpy(d, s);\r\n}\r\n")


def run(tag, url, **over):
    """파이프라인을 돌리고 (종료 코드, 끝난 단계, 로그 글, 걸린 초)"""
    t0 = time.time()
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, from_vs="2008", no_compile=True, **over))
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES] if not over.get("dry_run") else ["S0", "S1", "S2", "S9"])
        done = ctx.store.get_meta("stages_done", [])
        gate = ctx.store.get_meta("llm_gate", None)
        run_dir = ctx.run_dir
    finally:
        ctx.store.close()
        V._SINK.close()
    log = open(os.path.join(run_dir, "logs", "run.log"), encoding="utf-8", errors="replace").read() if os.path.isfile(os.path.join(run_dir, "logs", "run.log")) else ""
    return code, done, log, time.time() - t0, gate, run_dir


def closed_port_url():
    """아무도 듣지 않는 주소"""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return "http://127.0.0.1:%d/v1" % port


# 1. 주소 없음
code, done, log, sec, gate, rd = run("noaddr", "")
check("주소 없음 + --compat-llm 3(기본): 단계를 돌지 않고 멈춤(종료 코드 2)", code == V.EXIT_FAIL and done == [])
check("주소 없음: 사유(주소 없음)와 다음 할 일(llmcheck, --compat-llm 2 이하, --no-llm)을 로그에 남김",
      "sLLM 연결 확인 실패: sLLM 주소가 없음" in log and "--compat-llm 2 이하 또는 --no-llm" in log and "vupdate llmcheck" in log)
check("주소 없음: 스냅샷을 만들지 않음(S0 전에 멈춤)", not os.path.isdir(os.path.join(rd, "snapshot")))

# 2. 닿지 않는 주소(연결 거부)
code, done, log, sec, gate, rd = run("closed", closed_port_url())
check("닿지 않는 주소: 멈춤(종료 코드 2), 단계 0개", code == V.EXIT_FAIL and done == [])
check("닿지 않는 주소: 사유 '서버에 닿지 않음'", "서버에 닿지 않음" in log and gate and gate.get("ok") is False)
check("닿지 않는 주소: 한 번 더 확인하고도 빨리 끝남(20초 안)", sec < 20)

# 3. 키 거부(401)
m = Mock(models=401, chat=401)
code, done, log, sec, gate, rd = run("auth", m.url)
m.close()
check("키 거부(401): 멈춤, 사유에 키 확인 안내", code == V.EXIT_FAIL and done == [] and "sLLM 키가 없거나 거부됨" in log)

# 4. 모델 목록 응답: 통과하고 끝까지 돎
m = Mock()
code, done, log, sec, gate, rd = run("ok", m.url)
m.close()
NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 5)   # (0.19.5) 목록이 정상이어도 생성(짧은 채팅)을 확인하고 상태를 적는다
if NEW:
    check("모델 목록 응답: 생성까지 확인해 통과(상태 '생성 가능'), 모든 단계를 돎", code in (V.EXIT_OK, V.EXIT_REVIEW, V.EXIT_PENDING) and done[-1:] == ["S9"]
          and "sLLM 연결 확인: %s ([생성 가능] 모델 목록: 정상(모델 gemma4-31b 있음). 생성(짧은 채팅): 성공" % m.url in log and (gate or {}).get("state") == "생성 가능")
    check("모델 목록 응답: 생성 확인 채팅을 한 번 씀(0.19.5)", len([s for s in m.seen if s[2] == PING]) == 1)
else:
    check("모델 목록 응답: 연결 확인 통과, 모든 단계를 돎", code in (V.EXIT_OK, V.EXIT_REVIEW, V.EXIT_PENDING) and done[-1:] == ["S9"]
          and "sLLM 연결 확인: %s (모델 목록 응답(모델 gemma4-31b 있음)" % m.url in log)
    check("모델 목록 응답: 연결 확인에 채팅을 쓰지 않음", not [s for s in m.seen if s[2] == PING])

# 5. 모델 목록이 없는 주소(404) + 채팅 응답: 짧은 채팅으로 확인하고 통과
m = Mock(models=404)
code, done, log, sec, gate, rd = run("ping", m.url)
m.close()
check("모델 목록 404 + 채팅 응답: 짧은 채팅 한 번으로 확인하고 통과", done[-1:] == ["S9"] and [s for s in m.seen if s[2] == PING]
      and ("짧은 채팅 응답 받음" in log or "목록 없음(HTTP 404). 생성(짧은 채팅): 성공" in log))

# 6. 모델 목록 404 + 채팅도 404(주소 경로가 틀림): 멈춤
m = Mock(models=404, chat=404)
code, done, log, sec, gate, rd = run("badpath", m.url)
m.close()
check("모델 목록 404 + 채팅 404(경로가 틀린 주소): 멈춤", code == V.EXIT_FAIL and done == [] and ("짧은 채팅 실패" in log or "생성(짧은 채팅): 실패" in log))

# 7. 목록에 설정한 모델이 없음: 멈추지 않고 설명만(별칭을 쓰는 중계 서버)
m = Mock(ids=("other-model",))
code, done, log, sec, gate, rd = run("alias", m.url)
m.close()
check("목록에 설정한 모델이 없음: 생성되면 멈추지 않고 로그에 알림", done[-1:] == ["S9"] and ("설정한 모델(gemma4-31b)이 목록에 없음" in log or "모델 없음(설정 gemma4-31b" in log))

# 8. 확인하지 않는 경우
cp = closed_port_url()
for tag, over, name in (("nollm", {"no_llm": True}, "--no-llm"), ("compat2", {"compat_llm": 2}, "--compat-llm 2"),
                        ("compat1", {"compat_llm": 1}, "--compat-llm 1"), ("dry", {"dry_run": True}, "--dry-run")):
    code, done, log, sec, gate, rd = run(tag, cp, **over)
    check("%s: 닿지 않는 주소여도 연결 확인 없이 돎" % name, code != V.EXIT_FAIL and "sLLM 연결 확인" not in log and done)

# 9. 명령줄: 종료 코드 2 와 안내
en = dict(os.environ, VUPDATE_TEST_OUT=os.path.join(work, "cli"))   # 결과 폴더를 시험 폴더로(시험 전용 환경변수)
en.pop("VUPDATE_LLM_ENDPOINT", None)
r = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "--console-encoding", "utf-8", "run", "--package", pkg,
                    "--from-vs", "2008", "--to-vs", "2022", "--no-compile", "--llm-endpoint", closed_port_url()],
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, env=en)
check("명령줄: 닿지 않으면 종료 코드 2, 화면에 사유", r.returncode == 2 and "sLLM 연결 확인 실패" in (r.stdout + r.stderr))

# 10. 도움말
hp = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "run", "--help"], capture_output=True, text=True, encoding="utf-8", errors="replace")
check("도움말: --compat-llm 에 연결 확인 설명", "단계를 돌기 전에 sLLM 에 닿는지" in " ".join(hp.stdout.split()))
check("판 0.17.2 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 2))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("%s  %s" % ("통과" if ok else "실패", n))
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
