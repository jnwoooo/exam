# 49: test_v122 의 inc13 기준 실행에서 겹침으로 빠진 요청 주제를 재처리(NO_CHANGE / 고치는 답)
import sys, json, threading, os, re, sqlite3
sys.path.insert(0, "/home/claude/build/v090/work")
import vupdate as V
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
base, tid, mode = sys.argv[1], sys.argv[2], sys.argv[3]
CALLS = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self): self._s({"data": [{"id": "mock"}]})
    def do_POST(self):
        u = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["messages"][-1]["content"]
        CALLS.append(u)
        self._s({"choices": [{"message": {"content": "NO_CHANGE"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 100, "completion_tokens": 5}})
    def _s(self, o):
        b = json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
t = open(os.path.join(base, "out", "retry_list.md"), encoding="utf-8").read().split("### ")
t = [p.replace("- 다시: \n", "- 다시: 예\n", 1) if p.startswith(tid) else p for p in t]
lst = "/tmp/rv/l49_%s.md" % tid; open(lst, "w", encoding="utf-8").write("### ".join(t))
ctx = V._make_ctx(V._selftest_ns("/tmp/rv/w49", None, "http://127.0.0.1:%d/v1" % srv.server_address[1], retry=base, retry_list=lst, package=None, from_vs=None, to_vs=None))
try: code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
finally: ctx.store.close(); V._SINK.close()
def ch(d):
    p = os.path.join(d, "out", "changed", "Src", "K.cpp")
    return open(p, "rb").read().decode("cp949", "replace") if os.path.isfile(p) else None
print("호출", len(CALLS), "결과 같음", ch(base) == ch(ctx.run_dir))
print("--- 기준\n", ch(base), "\n--- 재처리\n", ch(ctx.run_dir))
os.system("grep -h '범위 안이라\\|재처리 sLLM 단계' %s/logs/run.log | cut -c1-260" % ctx.run_dir)
os._exit(0)
