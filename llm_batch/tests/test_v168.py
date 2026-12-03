"""0.16.8: 2026-12-03 0.16.7 재확인 5건의 재현을 그대로 시험한다. 문서 79.
사용: python test_v168.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


check("판 0.16.8 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 8))

# ---------------------------------------------------------------- 1. 이름공간 안의 OnNcHitTest
e1 = env(from_vs="2008", to_vs="2022")
src1 = ("namespace UI { class W : public CWnd { afx_msg UINT OnNcHitTest(CPoint p); }; }\n"
        "UINT UI::W::OnNcHitTest(CPoint p) { return HTCLIENT; }\n")
out1 = apply("R-T1-MFC-NCHITTEST", src1, e1)
src1b = ("class W : public CWnd { afx_msg UINT OnNcHitTest(CPoint p); };\ntypedef UINT HT;\nHT W::OnNcHitTest(CPoint p) { return 0; }\n")
out1b = apply("R-T1-MFC-NCHITTEST", src1b, e1)
hold1b = apply("R-T3-MFC-SIG-CHECK", src1b, e1) != src1b or bool(V.rule_hits(R["R-T3-MFC-SIG-CHECK"], V.make_doc("t.cpp", src1b.encode()), e1))
src1c = ("class CMyView : public CView { afx_msg void OnTimer(UINT nID); };\nclass CMyView2 : public CMyView { afx_msg void OnTimer(UINT nID); };\n"
         "void CMyView::OnTimer(UINT nID) {}\nvoid CMyView2::OnTimer(UINT nID) { CMyView::OnTimer(nID); }\n")
out1c = apply("R-T1-MFC-ONTIMER", src1c, e1)
check("1: 이름공간 안 클래스의 선언과 정의(UINT UI::W::OnNcHitTest)를 함께 LRESULT 로. 짝이 꼴에 안 걸리면(typedef 반환형) 둘 다 그대로 두고 수동 검토. 기반 호출(CMyView::OnTimer(n);)은 짝으로 보지 않음",
      "afx_msg LRESULT OnNcHitTest(CPoint p)" in out1 and "LRESULT UI::W::OnNcHitTest(CPoint p)" in out1
      and out1b == src1b and hold1b and out1c.count("UINT_PTR nID") == 4)

# ---------------------------------------------------------------- 2. 중첩 MFC 클래스와 바깥 클래스
src2 = ("class Holder { class Win : public CWnd { afx_msg void OnTimer(UINT n); }; void OnTimer(UINT n); };\n"
        "void Holder::OnTimer(UINT n) {}\nvoid Holder::Win::OnTimer(UINT n) {}\n")
out2 = apply("R-T1-MFC-ONTIMER", src2, e1)
check("2: 중첩 클래스 Win(afx_msg)만 MFC. 그것을 담은 일반 클래스 Holder 의 OnTimer 는 그대로",
      "afx_msg void OnTimer(UINT_PTR n); }; void OnTimer(UINT n); };" in out2 and "void Holder::OnTimer(UINT n) {}" in out2
      and "void Holder::Win::OnTimer(UINT_PTR n) {}" in out2)

# ---------------------------------------------------------------- 3. iterator 상속 의존성
e3 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
s3a = "struct It : std::iterator<std::forward_iterator_tag, int> { typedef iterator B; };"
s3h = "struct HIt : std::iterator<std::forward_iterator_tag, int> { int v; };"
use = ("use.cpp", '#include "h.h"\nvoid f(HIt& x) { std::iterator<std::forward_iterator_tag, int>* b = &x; }\n')
nouse = ("use.cpp", '#include "h.h"\nvoid f(HIt& x) { std::vector<int>::iterator q; }\n')
mdef = ("m.cpp", '#include "h.h"\nint HIt::get() const { iterator* p = 0; return 0; }\n')
check("3: 본문이 물려받은 이름(typedef iterator B;)을 쓰거나, 헤더의 클래스를 다른 .cpp 가 std::iterator<> 로 바꿔 쓰거나 클래스 밖 멤버 정의가 iterator 를 쓰면 상속을 없애지 않음. 그런 곳이 없으면 바꿈",
      apply("R-T2-ITERATOR-BASE", s3a, e3) == s3a and apply("R-T2-ITERATOR-BASE", s3h, e3, "h.h", [use]) == s3h
      and apply("R-T2-ITERATOR-BASE", s3h, e3, "h.h", [mdef]) == s3h
      and "typedef int value_type;" in apply("R-T2-ITERATOR-BASE", s3h, e3, "h.h", [nouse]))

# ---------------------------------------------------------------- 4·5. 고친 뒤 다시 보기(흉내 낸 Windows)
CASE = {"name": ""}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl.
    D: 'zz' 를 쓰는 줄과 옛 itoa( 줄은 C2065 'zz' (같은 메시지. itoa 줄은 이름이 그 줄에 없어 sLLM 에 보내지 않는다)
    E: 헤더의 TYPE::missing 은 A 를 쓰는 a.cpp 에서 'A', B 를 쓰는 b.cpp 에서 'B' 의 C2039. 고친 꼴(missing_a)은 A 에서만 풀린다"""
    tu = open(src_abs, encoding="cp949").read().replace("\r\n", "\n")
    diags = []
    if CASE["name"] == "D":
        for no, line in enumerate(tu.split("\n"), 1):
            if re.search(r"\bzz\b", line) or re.search(r"(?<![\w_])itoa\(", line):
                diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'zz': undeclared identifier"})
    else:
        t = re.search(r"#define TYPE (\w+)", tu)
        h = os.path.join(os.path.dirname(src_abs), "H.h")
        if not os.path.isfile(h):
            h = os.path.join(pkg_e, "Src", "H.h")
        for no, line in enumerate(open(h, encoding="cp949").read().replace("\r\n", "\n").split("\n"), 1):
            bad = ("TYPE::missing;" in line) if t.group(1) == "A" else ("missing" in line)
            if bad:
                diags.append({"file": h, "line": no, "kind": "error", "code": "C2039", "msg": "'missing': is not a member of '%s'" % t.group(1)})
    return True, diags, "\n".join("%s(%d): error %s" % (d["file"], d["line"], d["code"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 'int a = zz;' 는 'zz + 0'(그대로 오류), 'TYPE::missing;' 은 'TYPE::missing_a();'(A 에서만 풀림)로 고쳤다고 답함"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks, ls = [], code.split("\n")
        for i, l in enumerate(ls):
            new = l.replace("int a = zz;", "int a = zz + 0;") if "int a = zz;" in l else \
                l.replace("TYPE::missing;", "TYPE::missing_a();") if "TYPE::missing;" in l else None
            if new is not None and i >= 2:
                blocks.append("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % ("\n".join(ls[i - 2:i + 1]), "\n".join(ls[i - 2:i] + [new])))
        data = json.dumps({"choices": [{"message": {"content": "\n".join(blocks) or "NO_CHANGE"}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


pkg_d = os.path.join(work, "PKGD")
V.write_bytes(os.path.join(pkg_d, "Src", "A.cpp"),
              b"#include <stdlib.h>\r\nint f()\r\n{\r\n    int a = zz;\r\n    return a;\r\n}\r\nvoid g(char* b)\r\n{\r\n    itoa(1, b, 10);\r\n}\r\n")
pkg_e = os.path.join(work, "PKGE")
V.write_bytes(os.path.join(pkg_e, "Src", "H.h"), b"#pragma once\r\n// shared\r\ninline int hv() { return TYPE::missing; }\r\n")
V.write_bytes(os.path.join(pkg_e, "Src", "a.cpp"), b'#define TYPE A\r\n#include "H.h"\r\nint fa() { return 0; }\r\n')
V.write_bytes(os.path.join(pkg_e, "Src", "b.cpp"), b'#define TYPE B\r\n#include "H.h"\r\nint fb() { return 0; }\r\n')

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


def run(pkg):
    """흉내 낸 환경에서 끝까지 돌린다"""
    ctx = V._make_ctx(V._selftest_ns(work, pkg, url, scope="all"))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        rows = [dict(r) for r in ctx.store.q("SELECT path, line, status, note, detail FROM issues WHERE rule_id='R-T3-BUILD-ERR'")]
        other = [dict(r) for r in ctx.store.q("SELECT path, line, status, rule_id FROM issues WHERE rule_id='R-T1-CRT-NONSTDC'")]
    finally:
        ctx.store.close()
        V._SINK.close()
    return rows, other


try:
    CASE["name"] = "D"
    rows4, other4 = run(pkg_d)
    check("4: 같은 오류 2곳 중 첫째(4줄)만 보낸 뒤 둘째(9줄 itoa)가 다른 수정으로 없어져도, 첫째가 남았으면 수정 완료로 두지 않음",
          any(o["line"] == 9 and o["status"] == "fixed" for o in other4) and len(rows4) == 1 and rows4[0]["line"] == 4
          and rows4[0]["status"] == "manual" and "남음" in (rows4[0]["note"] or ""))
    CASE["name"] = "E"
    rows5, _o = run(pkg_e)
    check("5: 같은 헤더 줄의 오류가 a.cpp 에서 'A', b.cpp 에서 'B' 로 메시지가 다를 때, A 만 풀리고 B 가 남으면 수동 검토(사유에 b.cpp). sLLM 에도 두 메시지를 줌",
          len(rows5) == 1 and rows5[0]["status"] == "manual" and "Src/b.cpp" in (rows5[0]["note"] or "")
          and "'A'" in (rows5[0]["detail"] or "") and "'B'" in (rows5[0]["detail"] or ""))
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
