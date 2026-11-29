# 최종 코드로 기준 실행(r14)을 재처리해 본다: 모드 conf(모두 확인함) / t1(T-001만 예+코멘트)
import sys, json, threading, os, re, subprocess, filecmp, sqlite3
sys.path.insert(0, "/home/claude/build/v090/work")                      # 최종 vupdate.py
import vupdate as V
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
CALLS = []                                                              # 모의 sLLM 이 받은 물음
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass                                     # 서버 로그 끔
    def do_GET(self): self._s({"data": [{"id": "mock"}]})               # 모델 목록
    def do_POST(self):                                                  # 수정 요청: 늘 NO_CHANGE
        b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        u = b["messages"][-1]["content"]
        CALLS.append(u)
        out = "NO_CHANGE"
        if MODE.endswith("fix"):                                   # 대상 줄(WriteLog)에 꼬리 주석을 다는 답
            bl = []
            for m in re.finditer(r"^- \d+번째 줄 \[ASK-4-1\]: (.*)$", u, re.M):
                code = u.split("-----BEGIN CODE-----", 1)[1]
                line = next(x for x in code.splitlines() if x.strip() == m.group(1).strip())
                bl.append("<<<<<<< SEARCH\n%s\n=======\n%s // 재처리\n>>>>>>> REPLACE" % (line, line))
            out = "\n".join(bl) or out
        self._s({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 100, "completion_tokens": 5}})
    def _s(self, o):                                                    # JSON 응답 보내기
        b = json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
SHIM = "/home/claude/build/v090/work/tests/study08/shim.h"              # cl 대신 g++ 용 대용 헤더
COMPILES = []                                                           # 실제로 돈 컴파일
def gxx_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):            # cl 흉내
    args = ["g++", "-fsyntax-only", "-x", "c++", "-w", "-include", SHIM]
    for f in flags:
        if f.startswith("/I"): args.append("-I" + f[2:].strip('"').replace("\\", "/"))
        elif f.startswith("/D"): args.append("-D" + f[2:])
    p = subprocess.run(args + [src_abs], capture_output=True, cwd=cwd, timeout=60)
    text = p.stderr.decode("utf-8", "replace")
    diags = [{"file": m.group(1), "line": int(m.group(2)), "kind": m.group(3), "code": "G%04d" % (len(m.group(4)) % 9999), "msg": m.group(4)}
             for m in re.finditer(r"(?m)^(.*?):(\d+):(?:\d+:)?\s*(fatal error|error):\s*(.*)$", text)]
    COMPILES.append(src_abs)
    return True, diags, text
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "", "sdk_math_h": "fake", "mfc_afxwin_h": "", "vs_root": "fake", "vsdevcmd": "fake", "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": os.environ.get("PATH", "")}
V.run_cl_syntax = gxx_cl
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
base, mode = sys.argv[1], sys.argv[2]
MODE = mode
parts = open(os.path.join(base, "out", "retry_list.md"), encoding="utf-8").read().split("### ")
for i, p in enumerate(parts):                                           # 목록 채우기
    if not p.startswith("T-"): continue
    if mode == "conf": p = p.replace("- 다시: \n", "- 다시: 확인함\n")
    elif mode.startswith("t1") and p.startswith("T-001"):
        if "d" in mode[2:]: p = p.replace("- diff 함께: 아니오", "- diff 함께: 예")
        p = p.replace("- 다시: \n", "- 다시: 예\n").replace("- 코멘트: \n", "- 코멘트: WriteLog 는 const char* 하나만 받는 원래 선언에 맞춰 __LINE__ 을 넣지 말고 그대로 둔다\n")
    parts[i] = p
lst = "/tmp/rt2/list_%s.md" % mode
open(lst, "w", encoding="utf-8").write("### ".join(parts))
ns = V._selftest_ns("/tmp/rt2/w_" + mode, None, url, retry=base, retry_list=lst, package=None, from_vs=None, to_vs=None)
ctx = V._make_ctx(ns)
try: code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
finally: ctx.store.close(); V._SINK.close()
def edits(d):                                                           # 살아 있는 수정 목록
    c = sqlite3.connect(os.path.join(d, "state.db"))
    r = set(c.execute("SELECT path, origin, ref, before, after, status FROM edits WHERE status IN ('accepted','applied','verified','held')"))
    c.close(); return r
def tree(d):                                                            # 바뀐 파일 내용
    out = {}
    for root, _x, fs in os.walk(os.path.join(d, "out", "changed")):
        for f in fs: p = os.path.join(root, f); out[os.path.relpath(p, os.path.join(d, "out", "changed"))] = open(p, "rb").read()
    return out
eb, en = edits(base), edits(ctx.run_dir); tb, tn = tree(base), tree(ctx.run_dir)
open("/tmp/rt2/calls_%s.txt" % mode, "w").write("\n=========\n".join(CALLS)); open("/tmp/rt2/comp_%s.txt" % mode, "w").write("\n".join(COMPILES))
print("모드", mode, "종료", code, "새 폴더", os.path.basename(ctx.run_dir), "sLLM 호출", len(CALLS), "새 컴파일", len(COMPILES))
print("  바뀐 파일 수 기준/새", len(tb), len(tn), "내용 같음", tb == tn)
print("  기준에만 있는 수정", len(eb - en), "새로만 있는 수정", len(en - eb))
for e in sorted(eb - en): print("    -", e[0], e[2], e[5])
for e in sorted(en - eb): print("    +", e[0], e[2], e[5])
for c in CALLS: print("  물음 파일:", sorted(set(re.findall(r"(?:MesApp|PlcApp)/\S+?\.(?:cpp|h)", c)))[:6], "코멘트 들어감:", "원래 선언에 맞춰" in c)
print("  재처리 표시 수정:", sorted((e[0], e[4][-20:]) for e in en - eb))
print("  기준 폴더 state.db 그대로:", os.path.getmtime(os.path.join(base, "state.db")) < os.path.getmtime(os.path.join(ctx.run_dir, "state.db")))
os._exit(0)
