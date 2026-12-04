"""실제 패키지를 모의 sLLM(NO_CHANGE)으로 끝까지 돌린다. 사용: python realrun.py <vupdate 폴더> <패키지> <작업> [키=값 ...]"""
import json, os, sys, threading, time, shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
vdir, pkg, work = [os.path.abspath(x) for x in sys.argv[1:4]]
over = dict(a.split("=", 1) for a in sys.argv[4:])
sys.path.insert(0, vdir)
import vupdate as V
class LLM(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        data = json.dumps({"choices": [{"message": {"content": "NO_CHANGE"}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), LLM)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
use_cl = over.pop("cl", "") == "1"
ncl = [0]
if use_cl:                                                     # 모의 cl(진단 없음): 컴파일 검사가 켜진 경로(등급 나)를 돈다
    V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "", "cl_in_path": "", "vs_path_given": vs_path}
    V.smoke_test_compiler = lambda ctx: (True, "정상(모의)")
    V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
    def fcl(tools, src, cwd, flags, timeout, arch="x86"):
        ncl[0] += 1
        return True, [], ""
    V.run_cl_syntax = fcl
    V.cl_banner = lambda tools: ""
shutil.rmtree(work, ignore_errors=True)
kw = {"scope": "all"}
for k, v in over.items():
    kw[k] = int(v) if v.isdigit() else v
ctx = V._make_ctx(V._selftest_ns(work, pkg, url, **kw))
t0 = time.time()
code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
st = ctx.store
rows = [dict(r) for r in st.q("SELECT rule_id, status, COUNT(*) n FROM issues GROUP BY rule_id, status")]
nfiles = st.one("SELECT COUNT(*) FROM files WHERE status IN ('변경됨','부분수정')")
json.dump({"code": code, "rows": rows, "run_dir": ctx.run_dir, "changed": nfiles, "secs": time.time() - t0}, open(os.path.join(work, "summary.json"), "w"), ensure_ascii=False)
st.close(); V._SINK.close(); srv.shutdown()
print("종료 %s, %.1f초, 변경 파일 %d, cl 호출 %d, run_dir %s" % (code, time.time() - t0, nfiles, ncl[0], ctx.run_dir))
