"""0.16.9: 2026-12-03 0.16.8 오수정 5건의 재현을 그대로 시험한다. 문서 80.
사용: python test_v169.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


check("판 0.16.9 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 9))
e1 = env(from_vs="2008", to_vs="2022")

# ---------------------------------------------------------------- 1. 한정자와 함수 이름이 다른 줄
s1 = "class W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::\n    OnTimer(UINT n) {}\n"
s1b = "namespace UI { class W : public CWnd { afx_msg void OnActivateApp(BOOL b, HTASK t); }; }\nvoid UI::W\n  ::OnActivateApp(BOOL b, HTASK t) {}\n"
o1, o1b = apply("R-T1-MFC-ONTIMER", s1, e1), apply("R-T1-MFC-ACTIVATEAPP", s1b, e1)
check("1: 'void W::' 다음 줄의 'OnTimer(UINT n)' 정의도 선언과 함께 고침(이름공간과 줄을 나눈 '::OnActivateApp' 도)",
      o1.count("UINT_PTR n") == 2 and o1b.count("DWORD t") == 2)

# ---------------------------------------------------------------- 2. noexcept 가 붙은 별칭 인자 정의
s2 = "typedef UINT MYID;\nclass W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::OnTimer(MYID n) noexcept {}\n"
s2b = "typedef UINT MYID;\nclass W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::OnTimer(MYID n) noexcept(true) {}\n"
hold2 = V.rule_hits(R["R-T3-MFC-SIG-CHECK"], V.make_doc("t.cpp", s2.encode()), e1)
check("2: 정의가 'void W::OnTimer(MYID n) noexcept {' 이면(별칭 인자라 꼴에 안 걸림) 선언도 고치지 않고 수동 검토. noexcept(true) 도",
      apply("R-T1-MFC-ONTIMER", s2, e1) == s2 and apply("R-T1-MFC-ONTIMER", s2b, e1) == s2b and len(hold2) >= 1)

# ---------------------------------------------------------------- 3. noexcept(false) 외부 멤버 정의
e3 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
s3 = "struct HIt : std::iterator<std::forward_iterator_tag, int> { int get() const; void put(); };"
m3 = ("m.cpp", '#include "h.h"\nint HIt::get() const noexcept(false) { iterator* p = 0; return 0; }\n')
m3b = ("m.cpp", '#include "h.h"\nvoid HIt::put() throw() { typedef iterator Base; }\n')
m3c = ("m.cpp", '#include "h.h"\nauto HIt::get() const -> int { iterator* p = 0; return 0; }\n')
check("3: 클래스 밖 멤버 정의에 noexcept(false), throw(), -> 반환형이 붙어도 본문의 iterator 사용을 보고 상속을 없애지 않음",
      apply("R-T2-ITERATOR-BASE", s3, e3, "h.h", [m3]) == s3 and apply("R-T2-ITERATOR-BASE", s3, e3, "h.h", [m3b]) == s3
      and apply("R-T2-ITERATOR-BASE", s3, e3, "h.h", [m3c]) == s3)

# ---------------------------------------------------------------- 4·5. 고친 뒤 다시 보기(흉내 낸 Windows)
def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 줄의 zz…·qq 마다 C2065 "'이름': undeclared identifier" (같은 줄에 둘이면 메시지가 다른 진단 둘)"""
    tu = open(src_abs, encoding="cp949").read().replace("\r\n", "\n")
    diags = []
    for no, line in enumerate(tu.split("\n"), 1):
        for nm in re.findall(r"\b(zz\w*|qq)\b", line):
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'%s': undeclared identifier" % nm})
    return True, diags, "\n".join("%s(%d): error %s: %s" % (d["file"], d["line"], d["code"], d["msg"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 'int a = zz;' 는 'zz2'(문구만 바뀌고 그대로 오류), 'int b = zz + qq;' 는 zz 만 고침(qq 는 남음)"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks, ls = [], code.split("\n")
        for i, l in enumerate(ls):
            new = l.replace("int a = zz;", "int a = zz2;") if "int a = zz;" in l else \
                l.replace("int b = zz + qq;", "int b = 0 + qq;") if "int b = zz + qq;" in l else None
            if new is not None and i >= 2:
                blocks.append("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % ("\n".join(ls[i - 2:i + 1]), "\n".join(ls[i - 2:i] + [new])))
        data = json.dumps({"choices": [{"message": {"content": "\n".join(blocks) or "NO_CHANGE"}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


pkg = os.path.join(work, "PKG169")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), b"#include <stdlib.h>\r\nint f()\r\n{\r\n    int a = zz;\r\n    return a;\r\n}\r\n")
V.write_bytes(os.path.join(pkg, "Src", "B.cpp"), b"#include <stdlib.h>\r\nint g()\r\n{\r\n    int b = zz + qq;\r\n    return b;\r\n}\r\n")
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
        rows = {r["path"]: dict(r) for r in ctx.store.q("SELECT path, line, status, note, detail FROM issues WHERE rule_id='R-T3-BUILD-ERR'")}
        det = ctx.store.get_meta("build_errors_detail", {}) or {}
        md = open(os.path.join(ctx.run_dir, "out", "build_errors.md"), encoding="utf-8").read()
    finally:
        ctx.store.close()
        V._SINK.close()
    a, b = rows.get("Src/A.cpp") or {}, rows.get("Src/B.cpp") or {}
    check("4: 고친 글이 같은 자리 오류의 문구만 바꾸면('zz' -> 'zz2') 남은 것으로 보고 수동 검토(고친 것으로 두지 않음)",
          a.get("status") == "manual" and "이 자리에 남음" in (a.get("note") or ""))
    bes = (det.get("errors") or {}).get("Src/B.cpp") or []
    check("5: 같은 줄·같은 코드의 다른 진단('zz', 'qq')을 둘 다 모으고(표에도 둘) 한 이슈로 보냄. zz 만 풀리고 qq 가 남으면 수동 검토",
          sorted(e["msg"] for e in bes) == ["'qq': undeclared identifier", "'zz': undeclared identifier"]
          and "'qq'" in (b.get("detail") or "") and "'zz'" in (b.get("detail") or "") and b.get("status") == "manual"
          and "'qq': undeclared identifier" in md and "'zz': undeclared identifier" in md)
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
