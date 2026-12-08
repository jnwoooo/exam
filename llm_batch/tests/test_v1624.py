"""0.16.24: 2026-12-08 sLLM 키를 설정으로 받아 모든 sLLM 요청에 싣는 것을 시험한다. 문서 96.
사용: python test_v1624.py <vupdate.py 가 있는 폴더> <작업 폴더>
모델은 이 파일 안의 모의 서버다(받은 머리말을 모은다). 실제 사내 sLLM 의 인증 방식으로는 확인하지 않는다."""
import argparse, json, os, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록
KEY = "sk-test-0123456789abcdef"                               # 시험용 가짜 키(실제 키가 아님)


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


class Mock:
    """모의 sLLM. 요청마다 (경로, 머리말 사전)을 모은다. need 를 주면 그 머리말 값이 아닐 때 401 을 돌려준다"""

    def __init__(self, need=None):
        self.seen, self.need = [], need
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

            def _auth_ok(self):
                hd = {k.lower(): v for k, v in self.headers.items()}
                outer.seen.append((self.path, hd))
                return outer.need is None or hd.get(outer.need[0].lower()) == outer.need[1]

            def do_GET(self):
                if not self._auth_ok():
                    return self._send(401, {"error": "unauthorized"})
                self._send(200, {"data": [{"id": "mock", "max_model_len": 32000}]})

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length", 0)))
                if not self._auth_ok():
                    return self._send(401, {"error": "unauthorized"})
                self._send(200, {"choices": [{"message": {"content": '{"intents": []}'}, "finish_reason": "stop"}],
                                 "usage": {"prompt_tokens": 10, "completion_tokens": 2}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()


def cfg_of(llm_over):
    """서버 설정(기본 + llm 덮어쓰기)"""
    c = json.loads(json.dumps(V.DEFAULT_SERVER))
    c["llm"].update(llm_over)
    return c


def put(name, obj):
    """작업 폴더에 JSON 파일을 쓰고 경로를 돌려준다"""
    p = os.path.join(work, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    return p


os.environ.pop(V.ENV_LLM_API_KEY, None)                        # 바깥 환경의 키가 시험에 섞이지 않게
real_app_dir = V.app_dir
empty_dir = os.path.join(work, "app_empty")                    # .env 가 없는 도구 폴더
os.makedirs(empty_dir)
V.app_dir = lambda: empty_dir

# 1. 기본: 서버 설정의 api_key 를 Authorization: Bearer 로 싣는다(채팅과 모델 목록 모두)
m = Mock(need=("Authorization", "Bearer " + KEY))
c = cfg_of({"endpoint": m.url, "api_key": KEY})
src = V.resolve_llm_auth(c)
ok, body, _ms, _i = V.llm_chat(c["llm"], "s", "u")
lim, _ids = V.llm_probe(c["llm"])
m.close()
check("서버 설정의 키: 출처가 서버 설정", src == "서버 설정 llm.api_key")
check("서버 설정의 키: 채팅 요청에 Authorization: Bearer 키", ok and m.seen and m.seen[0][1].get("authorization") == "Bearer " + KEY)
check("서버 설정의 키: 모델 목록(/models) 요청에도 실음", lim == 32000 and any(p.endswith("/models") and h.get("authorization") == "Bearer " + KEY for p, h in m.seen))

# 2. 환경변수가 서버 설정보다 앞선다
m = Mock(need=("Authorization", "Bearer env-key-1"))
os.environ[V.ENV_LLM_API_KEY] = "env-key-1"
c = cfg_of({"endpoint": m.url, "api_key": KEY})
src = V.resolve_llm_auth(c)
ok, _b, _ms, _i = V.llm_chat(c["llm"], "s", "u")
os.environ.pop(V.ENV_LLM_API_KEY, None)
m.close()
check("환경변수 VUPDATE_LLM_API_KEY 가 서버 설정보다 앞섬", ok and src == "환경변수 VUPDATE_LLM_API_KEY" and c["llm"]["api_key"] == "env-key-1")

# 3. 도구 폴더의 .env(환경변수가 없을 때, 서버 설정보다 앞섬)
env_dir = os.path.join(work, "app_env")
os.makedirs(env_dir)
with open(os.path.join(env_dir, ".env"), "w", encoding="utf-8") as f:
    f.write("# 주석\nOTHER=1\nexport VUPDATE_LLM_API_KEY=\"dot-key-2\"\n")
V.app_dir = lambda: env_dir
c = cfg_of({"api_key": KEY})
src = V.resolve_llm_auth(c)
check(".env 의 키(따옴표, export 꼴)를 읽고 서버 설정보다 앞섬", src == "도구 폴더의 .env" and c["llm"]["api_key"] == "dot-key-2")
os.environ[V.ENV_LLM_API_KEY] = "env-key-3"
c = cfg_of({"api_key": KEY})
src = V.resolve_llm_auth(c)
os.environ.pop(V.ENV_LLM_API_KEY, None)
check("환경변수가 .env 보다 앞섬", c["llm"]["api_key"] == "env-key-3")
V.app_dir = lambda: empty_dir

# 4. 머리말 이름·앞 글·추가 머리말
m = Mock(need=("X-API-Key", KEY))
c = cfg_of({"endpoint": m.url, "api_key": KEY, "api_key_header": "X-API-Key", "api_key_prefix": "", "extra_headers": {"X-Tenant": "team1"}})
V.resolve_llm_auth(c)
ok, _b, _ms, _i = V.llm_chat(c["llm"], "s", "u")
m.close()
h = m.seen[0][1] if m.seen else {}
check("머리말 이름 X-API-Key, 앞 글 없음으로 키를 실음(Authorization 은 싣지 않음)", ok and h.get("x-api-key") == KEY and "authorization" not in h)
check("추가 머리말(extra_headers)을 실음", h.get("x-tenant") == "team1")

# 5. 키가 없으면 키 머리말을 싣지 않고, 틀린 설정은 입력 오류
m = Mock()
c = cfg_of({"endpoint": m.url})
src = V.resolve_llm_auth(c)
V.llm_chat(c["llm"], "s", "u")
m.close()
check("키가 없으면 출처 '없음'이고 Authorization 을 싣지 않음", src == "없음" and m.seen and "authorization" not in m.seen[0][1])


def bad(over):
    """틀린 설정이면 입력 오류 글, 아니면 빈 글"""
    try:
        V.resolve_llm_auth(cfg_of(over))
        return ""
    except V.UserInputError as e:
        return str(e)


check("틀린 머리말 이름(빈칸·쌍점)은 입력 오류", "api_key_header" in bad({"api_key": "k", "api_key_header": "X Api: Key"}))
check("키에 줄바꿈(머리말 끼워 넣기)은 입력 오류", "줄바꿈" in bad({"api_key": "k\r\nX-Evil: 1"}))
check("extra_headers 가 사전이 아니거나 값에 줄바꿈이면 입력 오류",
      "extra_headers" in bad({"extra_headers": ["a"]}) and "extra_headers" in bad({"extra_headers": {"X-A": "1\n2"}}))

# 6. 키가 거부되면(401) 키 설정을 확인하라는 안내를 남김
m = Mock(need=("Authorization", "Bearer right"))
c = cfg_of({"endpoint": m.url, "api_key": "wrong"})
V.resolve_llm_auth(c)
ok, body, _ms, info = V.llm_chat(c["llm"], "s", "u")
m.close()
check("401: 실패로 돌려주고 키 설정 안내를 붙임(다시 보내지 않음)",
      not ok and "HTTP 401" in body and "sLLM 키가 없거나 거부됨" in body and info.get("kind") == "bad_request" and len(m.seen) == 1)

# 7. 실행: run.json 에는 키와 추가 머리말 값을 *** 로, 로그에는 키 글자를 적지 않고, 요청문 분석 호출에 키를 실음
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "a.cpp"), b"int main()\r\n{\r\n    return 0;\r\n}\r\n")
m = Mock(need=("Authorization", "Bearer " + KEY))
scfg = put("server.json", {"llm": {"api_key": KEY, "extra_headers": {"X-Tenant": "secret-tenant"}}})
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "run"), pkg, m.url, from_vs="2010", no_compile=True, compat_llm=1,
                                 server_config=scfg, ask=["main 함수를 찾아 줘"]))
try:
    V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    run_dir = ctx.run_dir
finally:
    ctx.store.close()
    V._SINK.close()
m.close()
runj = open(os.path.join(run_dir, "run.json"), encoding="utf-8").read()
logs = ""
for root, _d, fs in os.walk(run_dir):
    for fn in fs:
        if fn.endswith((".log", ".md", ".json", ".txt", ".jsonl", ".csv")):
            logs += open(os.path.join(root, fn), encoding="utf-8", errors="replace").read()
check("실행: 요청문 분석 호출에 키를 실음", m.seen and all(h.get("authorization") == "Bearer " + KEY for _p, h in m.seen)
      and all(h.get("x-tenant") == "secret-tenant" for _p, h in m.seen))
check("실행: run.json 에 키와 추가 머리말 값이 *** 로 적힘", '"api_key": "***"' in runj and '"X-Tenant": "***"' in runj)
check("실행: 실행 폴더의 어느 파일에도 키·추가 머리말 값의 글자가 없음", KEY not in logs and "secret-tenant" not in logs)
check("실행: 로그에 키는 있음·글자 수·출처만 적음",
      "sLLM 키: 있음(%d자, 출처 서버 설정 llm.api_key). 머리말 Authorization: Bearer ***" % len(KEY) in logs)

# 8. llmcheck: 점검 결과에 키 상태(글자는 적지 않음)
m = Mock(need=("Authorization", "Bearer " + KEY))
os.environ[V.ENV_LLM_API_KEY] = KEY
try:
    V.cmd_llmcheck(argparse.Namespace(server_config=None, llm_endpoint=m.url, out=os.path.join(work, "chk"), caller="test", skip_over_limit=True))
except SystemExit:
    pass
except Exception as e:
    print("llmcheck 오류:", type(e).__name__, e)
finally:
    os.environ.pop(V.ENV_LLM_API_KEY, None)
    V._SINK.close()
m.close()
chk = ""
for root, _d, fs in os.walk(os.path.join(work, "chk")):
    for fn in fs:
        chk += open(os.path.join(root, fn), encoding="utf-8", errors="replace").read()
check("llmcheck: 키 상태(출처 환경변수)를 적고 키 글자는 적지 않음, 모든 요청에 키",
      "sLLM 키: 있음(%d자, 출처 환경변수 VUPDATE_LLM_API_KEY)" % len(KEY) in chk and KEY not in chk
      and m.seen and all(h.get("authorization") == "Bearer " + KEY for _p, h in m.seen))

# 9. 배포 파일
V.app_dir = real_app_dir
with open(os.path.join(vdir, "config", "server.json"), encoding="utf-8") as f:
    shipped = json.load(f)
check("배포 server.json: 키는 비어 있고 머리말 설정 항목이 있음",
      shipped["llm"]["api_key"] == "" and shipped["llm"]["api_key_header"] == "Authorization" and shipped["llm"]["api_key_prefix"] == "Bearer "
      and shipped["llm"]["extra_headers"] == {})
ex = os.path.join(vdir, ".env.example")
check(".env.example 이 있고 키 값은 비어 있음", os.path.isfile(ex) and "VUPDATE_LLM_API_KEY=\n" in open(ex, encoding="utf-8").read())
check("판 0.16.24 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 24))

bad_ = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("%s  %s" % ("통과" if ok else "실패", n))
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad_)))
sys.exit(1 if bad_ else 0)
