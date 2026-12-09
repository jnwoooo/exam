"""0.16.11: 2026-12-03 0.16.10 재확인 3건의 재현을 그대로 시험한다. 문서 82.
사용: python test_v1611.py <vupdate.py 가 있는 폴더> <작업 폴더>
컴파일러(cl), sLLM 은 흉내 낸다."""
import argparse, json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록
R = {r["id"]: r for r in V.RULES}                              # 규칙 ID -> 규칙


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def env(**kw):
    """build_env 로 환경값을 만든다(compat 3)"""
    e = V.build_env(argparse.Namespace(**kw))
    e["compat"] = 3
    return e


def apply(rid, code, e, rel="t.cpp", others=()):
    """규칙의 치환을 적용한 글. others: 패키지의 다른 파일 [(경로, 글)]"""
    d = V.make_doc(rel, code.encode("utf-8"))
    docs = [d] + [V.make_doc(r, c.encode("utf-8")) for r, c in others]
    keep = V._pkg_docs
    V._pkg_docs = lambda doc: docs                             # 패키지 전체를 보는 검사가 이 파일들을 보게 한다
    try:
        hits = sorted(V.rule_hits(R[rid], d, e), key=lambda h: h["start"])
    finally:
        V._pkg_docs = keep
    out, last = [], 0
    for h in hits:
        out.append(d.text[last:h["start"]] + h.get("after", d.text[h["start"]:h["end"]]))
        last = h["end"]
    return "".join(out) + d.text[last:]


check("판 0.16.11 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 11))

# ---------------------------------------------------------------- 2. 함수 try 블록의 catch 본문
e2 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
s2 = "struct HIt : std::iterator<std::forward_iterator_tag, int> { int get() const; };"
m2 = ("m.cpp", '#include "h.h"\nint HIt::get() const try { return 0; } catch (const std::exception& e) { return 2; } catch (...) { typedef iterator B; return 1; }\n')
m2b = ("m.cpp", '#include "h.h"\nint HIt::get() const try { return 0; } catch (...) { return 1; }\n')
check("2: 함수 try 블록의 catch 본문(둘째 catch 포함)에서 물려받은 이름 iterator 를 쓰면 상속을 없애지 않음. 쓰지 않으면 바꿈",
      apply("R-T2-ITERATOR-BASE", s2, e2, "h.h", [m2]) == s2 and "typedef int value_type;" in apply("R-T2-ITERATOR-BASE", s2, e2, "h.h", [m2b]))

# ---------------------------------------------------------------- 3. .lib 경로의 매크로
pr3 = {"App/App.vcxproj": {"configs": [{"name": "Release|x64", "libs": ["vendor.lib"], "libdirs": ["..\\lib\\$(Platform)$(Configuration)"]},
                                       {"name": "Debug|x64", "libs": ["vendor.lib"], "libdirs": ["..\\lib\\$(Platform)\\$(Configuration)\\"]}]}}
u3, _n3 = V._lib_users(pr3, ["lib/x64Release/vendor.lib", "lib/x64/Release/vendor.lib", "lib/x64/Debug/vendor.lib"], {})
check("3: lib\\$(Platform)$(Configuration) 는 lib/x64Release(매크로 값을 그대로 붙임), lib\\$(Platform)\\$(Configuration)\\ 는 lib/x64/Debug",
      [c["name"] for _p, c in u3.get("lib/x64release/vendor.lib", [])] == ["Release|x64"]
      and [c["name"] for _p, c in u3.get("lib/x64/debug/vendor.lib", [])] == ["Debug|x64"] and "lib/x64/release/vendor.lib" not in u3)

# ---------------------------------------------------------------- 1. 이웃한 두 줄이 모두 바뀐 경우의 재확인(흉내 낸 Windows)
def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 'zz' 를 쓰는 줄과 옛 itoa( 줄은 같은 C2039 메시지"""
    tu = open(src_abs, encoding="cp949").read().replace("\r\n", "\n")
    diags = [{"file": src_abs, "line": no, "kind": "error", "code": "C2039", "msg": "'zz': is not a member of 'tr1'"}
             for no, line in enumerate(tu.split("\n"), 1) if re.search(r"\bzz\b", line) or re.search(r"(?<![\w_])itoa\(", line)]
    return True, diags, "\n".join("%s(%d): error %s" % (d["file"], d["line"], d["code"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 'int a = zz;' 를 'int a = zz + 0;' 로(그대로 오류) 고쳤다고 답함"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks, ls = [], code.split("\n")
        for i, l in enumerate(ls):
            if "int a = zz;" in l and i >= 2:
                blocks.append("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % ("\n".join(ls[i - 2:i + 1]), "\n".join(ls[i - 2:i] + [l.replace("zz;", "zz + 0;")])))
        data = json.dumps({"choices": [{"message": {"content": "\n".join(blocks) or "NO_CHANGE"}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


pkg = os.path.join(work, "PKG1611")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), b"#include <stdlib.h>\r\nint f(char* b)\r\n{\r\n    int a = zz;\r\n    itoa(1, b, 10);\r\n    return a;\r\n}\r\n")
srv = ThreadingHTTPServer(("127.0.0.1", 0), LLM)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: ""
try:
    ctx = V._make_ctx(V._selftest_ns(work, pkg, url, scope="all"))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        rows = [dict(r) for r in ctx.store.q("SELECT path, line, status, note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")]
        t1 = [dict(r) for r in ctx.store.q("SELECT line, status FROM issues WHERE rule_id='R-T1-CRT-NONSTDC'")]
        merged = open(os.path.join(ctx.run_dir, "out", "changed", "Src", "A.cpp"), encoding="cp949").read()
    finally:
        ctx.store.close()
        V._SINK.close()
    check("1: 이웃한 4줄(sLLM 이 고쳤으나 오류가 남음)과 5줄(T1 이 itoa -> _itoa 로 풂)이 함께 바뀌어도, 남은 오류를 5줄의 것으로 돌리지 않고 4줄 이슈를 수동 검토로",
          (("int a = zz + 0;" in merged) if tuple(int(x) for x in V.VERSION.split(".")) < (0, 17, 6)   # 0.17.5 까지: 효과 없는 고침을 둠
           else ("int a = zz;" in merged and "zz + 0" not in merged))                                # (0.17.6) 효과 없는 고침은 되돌림(T1 수정은 그대로)
          and "_itoa(1, b, 10);" in merged and any(r["line"] == 5 and r["status"] == "fixed" for r in t1)
          and len(rows) == 1 and rows[0]["line"] == 4 and rows[0]["status"] == "manual" and "남음" in (rows[0]["note"] or ""))
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

# 줄 대응 단위: 줄 수가 같고 차례대로 닮은 구간은 하나씩, 가리지 못하면 구간 전체
mp = V._line_map_sets(["a", "int a = zz;", "itoa(1, b, 10);", "z"], ["a", "int a = zz + 0;", "_itoa(1, b, 10);", "z"])
check("1: 줄 대응(_line_map_sets): 이웃한 두 줄이 바뀌어도 줄마다 이음(2->2, 3->3)", mp[2] == {2} and mp[3] == {3})
check("1: 여러 원본 줄로 이어지는 자리에 고친 이슈의 줄이 있으면 고쳐졌다고 하지 않음",
      V._recheck_by_location({4: {4, 5}, 5: {4, 5}}, [(4, "m"), (5, "m")], {(4, "m")}, {4}, [{"line": 4, "msg": "m"}])[0] == {4})

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
