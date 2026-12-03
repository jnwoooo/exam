"""성능 점검: 패키지 하나를 모의 sLLM(NO_CHANGE)으로 끝까지 돌리며 cProfile. 사용: python tools/perf_prof.py <vupdate 폴더> <패키지> <작업> <결과.prof> [cl]
cl: 모의 컴파일러(진단 없음, 즉시)를 써서 컴파일 검사가 켜진 경로도 잰다"""
import cProfile, json, os, sys, threading, time, shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
vdir, pkg, work, out = [os.path.abspath(x) for x in sys.argv[1:5]]
use_cl = "cl" in sys.argv[5:]
sys.path.insert(0, vdir)
import vupdate as V
calls = [0]
class LLM(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        calls[0] += 1
        data = json.dumps({"choices": [{"message": {"content": "NO_CHANGE"}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), LLM)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
ncl = [0]
if use_cl:
    V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "", "cl_in_path": "", "vs_path_given": vs_path}
    V.smoke_test_compiler = lambda ctx: (True, "정상(모의)")
    V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
    def fcl(tools, src, cwd, flags, timeout, arch="x86"):
        ncl[0] += 1
        return True, [], ""
    V.run_cl_syntax = fcl
    V.cl_banner = lambda tools: ""
shutil.rmtree(work, ignore_errors=True)
ctx = V._make_ctx(V._selftest_ns(work, pkg, url, scope="all"))
t0 = time.time()
pr = cProfile.Profile()
pr.enable()
try:
    V.run_pipeline(ctx, [s for s, _n in V.STAGES])
finally:
    pr.disable()
    pr.dump_stats(out)
    n_iss = ctx.store.one("SELECT COUNT(*) FROM issues")
    ctx.store.close(); V._SINK.close()
print("총 %.1f초, sLLM 호출 %d, cl 호출 %d, 이슈 %d" % (time.time() - t0, calls[0], ncl[0], n_iss))
log = os.path.join(ctx.run_dir, "logs", "run.log")
for line in open(log, encoding="utf-8"):
    if "완료 (" in line and "=====" in line:
        print("  " + line.split("]", 2)[-1].strip())
