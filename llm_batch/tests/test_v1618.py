"""0.16.18: 2026-12-03 위험도 높은 오수정 9건의 재현을 시험한다. 문서 89.
  1 깊은 include·매크로 include 의 헤더 사용처, 2 정수 typedef 의 NULL, 3 decltype 안 not1, 4 iterator 별칭·람다·공백,
  5 iterator 형식 별칭(참조 축약·선언 순서), 6 이름공간 별칭 make_pair, 7 static OnTimer, 8 ::std 보존, 9 주석 속 #define 과 UDL
사용: python test_v1617.py <vupdate.py 가 있는 폴더> <작업 폴더>
컴파일러(cl), sLLM 은 흉내 낸다(실제 Windows 의 cl 에서는 확인하지 않음)."""
import argparse, json, os, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(pkg, rel, text):
    """패키지에 파일을 CRLF, CP949 로 쓴다"""
    V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))


def vcproj(name, files, cfgs):
    """.vcproj 글. cfgs: [(구성 이름, 정의)]"""
    c = "".join('<Configuration Name="%s" CharacterSet="2"><Tool Name="VCCLCompilerTool" PreprocessorDefinitions="%s" RuntimeLibrary="2"/></Configuration>'
                % (n, d) for n, d in cfgs)
    f = "".join('<File RelativePath="%s"/>' % x for x in files)
    return ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="%s"><Configurations>%s</Configurations>'
            '<Files>%s</Files></VisualStudioProject>' % (name, c, f))


check("판 0.16.18 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 18))
lock = threading.Lock()
calls = []                                                     # 모의 cl 이 컴파일한 소스 이름


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: B*.cpp 는 같은 검사 폴더의 Inc/H.h 에 tr1 이 없으면(수정 뒤) 2줄에 C2039 를 낸다(헤더 수정이 그 사용처를 깨뜨림)"""
    root = os.path.dirname(os.path.dirname(src_abs))
    name = os.path.basename(src_abs)
    with lock:
        calls.append(name)
    diags = []
    h = os.path.join(root, "Inc", "H.h")
    if name.startswith("B") and os.path.isfile(h) and "tr1" not in open(h, encoding="cp949").read():
        diags.append({"file": src_abs, "line": 2, "kind": "error", "code": "C2039", "msg": "'shared_ptr': 'tr1'의 멤버가 아닙니다."})
    return True, diags, "\n".join("%s(%d): %s %s: %s" % (d["file"], d["line"], d["kind"], d["code"], d["msg"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 늘 NO_CHANGE"""
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        data = json.dumps({"choices": [{"message": {"content": "NO_CHANGE"}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), LLM)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"


def run(pkg, **over):
    """흉내 낸 환경에서 끝까지 돌린다. 돌려주는 값: (종료 코드, 파일 상태, 결과본 읽기)"""
    del calls[:]
    ns = V._selftest_ns(work, pkg, url, **dict({"scope": "all", "to_cpp": "c++17", "compat_llm": 1}, **over))
    ctx = V._make_ctx(ns)
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        fl = {r["path"]: dict(r) for r in ctx.store.q("SELECT path, status, verify_level FROM files")}
    finally:
        ctx.store.close()
        V._SINK.close()
    rd = lambda *p: open(os.path.join(ctx.run_dir, "out", *p), encoding="utf-8").read() if os.path.isfile(os.path.join(ctx.run_dir, "out", *p)) else ""
    return code, fl, rd


def mkpkg(name, b_src, extra=()):
    """H.h(tr1 을 쓰는 헤더), 그것을 바로 쓰는 A.cpp, 사용처 B.cpp(b_src). extra: 더 넣을 파일 [(경로, 글)]"""
    p = os.path.join(work, name)
    put(p, "Inc/H.h", "#include <memory>\ntypedef std::tr1::shared_ptr<int> P;\n")
    put(p, "Src/A.cpp", '#include "../Inc/H.h"\nint a = 1;\n')
    put(p, "Src/B.cpp", b_src)
    for r, t in extra:
        put(p, r, t)
    files = ["..\\Src\\A.cpp", "..\\Src\\B.cpp", "..\\Inc\\H.h"] + ["..\\" + r.replace("/", "\\") for r, _t in extra]
    put(p, "Proj/P.vcproj", vcproj("P", files, [("Release|Win32", "WIN32")]))
    return p


try:
    chain = [("Inc/L%d.h" % k, '#include "L%d.h"\n' % (k + 1)) for k in range(1, 9)] + [("Inc/L9.h", '#include "H.h"\n')]
    code1, fl1, rd1 = run(mkpkg("P1", '#include "../Inc/L1.h"\nP p;\n', chain))
    check("1: 9 단계 include(B.cpp > L1.h > … > L9.h > H.h)로 H.h 를 쓰는 B.cpp 도 컴파일해, 깨지는 수정을 빼고 H.h 를 L3·완료로 두지 않음",
          "B.cpp" in calls and "tr1" in (rd1("changed", "Inc", "H.h") or "tr1") and fl1["Inc/H.h"]["verify_level"] != "L3")
    code1b, fl1b, rd1b = run(mkpkg("P1B", '#define APP_HEADER "../Inc/H.h"\n#include APP_HEADER\nP p;\n'))
    check("1: #include APP_HEADER(패키지의 #define 값으로 푼다)로 H.h 를 쓰는 B.cpp 도 컴파일해 깨지는 수정을 뺌",
          "B.cpp" in calls and fl1b["Inc/H.h"]["verify_level"] != "L3")
    code1c, fl1c, rd1c = run(mkpkg("P1C", '#include APP_HEADER\nP p;\n'))
    check("1: 값을 패키지에서 찾지 못한 #include APP_HEADER(/D 로 주는 값 등)는 잠재 사용처로 보고 함께 컴파일",
          "B.cpp" in calls and fl1c["Inc/H.h"]["verify_level"] != "L3")
    code1d, fl1d, rd1d = run(mkpkg("P1D", "int b = 2;\nint c = 3;\n"))
    check("1: 대조: H.h 를 쓰지 않는 B.cpp 는 헤더 검증에서 컴파일하지 않고 H.h 는 L3, 종료 코드 0",
          "B.cpp" not in calls and fl1d["Inc/H.h"]["verify_level"] == "L3" and code1d == V.EXIT_OK)
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

R = {r["id"]: r for r in V.RULES}


def env(**kw):
    """build_env 로 환경값(compat 3)"""
    e = V.build_env(argparse.Namespace(**kw))
    e["compat"] = 3
    return e


E17 = env(from_vs="2008", to_vs="2022", to_cpp="c++17", scope="all")
E08 = env(from_vs="2008", to_vs="2022")


def hits(rid, src, others=(), rel="t.cpp", e=None):
    """규칙의 탐지 결과 [(after 또는 None, 보류 사유)]. others: 패키지의 다른 파일"""
    d = V.make_doc(rel, src.encode("utf-8"))
    docs = [d] + [V.make_doc(r, c.encode("utf-8")) for r, c in others]
    keep_d = V._pkg_docs
    V._pkg_docs = lambda doc: docs
    try:
        return [(h.get("after"), h.get("hold") or "") for h in sorted(V.rule_hits(R[rid], d, e or E17), key=lambda h: h["start"])]
    finally:
        V._pkg_docs = keep_d


h2 = hits("R-T2-MAKE-PAIR-NULL", "#include <utility>\nvoid f() { std::pair<HRESULT, int> p = std::make_pair(NULL, 1); "
          "std::pair<LPARAM, int> q = std::make_pair(NULL, 2); std::pair<HWND, int> w = std::make_pair(NULL, 3); }")
check("2: pair<HRESULT, int>, pair<LPARAM, int> 의 NULL 은 정수라 그대로, HWND 만 nullptr", h2 == [("nullptr", "")])
h2b = hits("R-T2-MAKE-PAIR-NULL", "typedef long HMY;\nvoid f() { std::pair<HMY, int> p = std::make_pair(NULL, 1); std::pair<PFOO, int> q = std::make_pair(NULL, 1); "
           "std::pair<HZZZ, int> r = std::make_pair(NULL, 1); }", [("x.h", "typedef struct Foo* PFOO;\n")])
check("2: 패키지 typedef 를 따라감(HMY = long 은 그대로, PFOO = Foo* 는 nullptr), 정의를 모르는 HZZZ 는 보류",
      [a for a, _w in h2b] == ["nullptr", None] and "HZZZ" in h2b[1][1])
h3 = hits("R-T1-NOT-FN", "void f() { typedef decltype(std::not1(p)) T; auto n = sizeof(std::find_if(b, e, std::not1(p))); "
          "using U = decltype(std::sort(b, e, std::not2(c))); std::find_if(b, e, std::not1(p)); }")
check("3: decltype(…)·sizeof(…) 안의 not1·not2 는 람다로 바꾸지 않고 보류, 알고리즘에 바로 쓴 것만 바꿈",
      [a is None for a, _w in h3] == [True, True, True, False] and "decltype" in h3[0][1] and "sizeof" in h3[1][1])
I = "struct I : std::iterator<std::forward_iterator_tag, int> { int f(); };"
it = lambda others: [a is None for a, _w in hits("R-T2-ITERATOR-BASE", I, others, "h.h")]
a7 = "typedef I A1;\n" + "".join("typedef A%d A%d;\n" % (k - 1, k) for k in range(2, 8))
check("4: 별칭 7 단계 뒤의 A7::iterator, C++20 분기의 I<람다>::iterator, 클래스 이름과 ::iterator 사이 공백 301 개는 상속을 지우지 않고 보류",
      it([("a.h", a7), ("m.cpp", "A7::iterator* p;\n")]) == [True]
      and it([("m.cpp", "#if __cplusplus >= 202002L\nI<[](){return 1;}()>::iterator* p;\n#endif\n")]) == [True]
      and it([("m.cpp", "I" + " " * 301 + "::iterator* p;\n")]) == [True])
check("4: 대조: iterator 를 쓰지 않는 사용처만 있으면 바꿈", it([("m.cpp", "int x = I().f();\n")]) == [False])
h5 = hits("R-T2-ITERATOR-BASE", "struct J : std::iterator<std::forward_iterator_tag, int&, std::ptrdiff_t, int*> { };", rel="h.h")
check("5: T = int&, 명시적 포인터: reference 를 int&& 가 아니라 value_type&(참조 축약으로 int&)로",
      h5 and h5[0][0] and "typedef value_type& reference;" in h5[0][0] and "&&" not in h5[0][0])
h5b = hits("R-T2-ITERATOR-BASE", "struct L : std::iterator<std::forward_iterator_tag, void(*)()> { using value_type = void(*)(); };", rel="h.h")
check("5: 클래스가 복합 value_type 을 따로 정했으면 그보다 앞에 value_type* 를 쓰지 않고 보류",
      h5b and h5b[0][0] is None and "value_type" in h5b[0][1])
h6 = hits("R-T2-MAKE-PAIR", "#include <utility>\nnamespace s = std;\nusing std::make_pair;\nvoid f() { auto a = s::make_pair<int, int>(1, 2); "
          "auto b = my::make_pair<int, int>(1, 2); }")
check("6: s::make_pair<int, int>(…)(namespace s = std) 는 한정자까지 std::pair<int, int> 로, my::make_pair 는 보류",
      h6 == [("std::pair<int, int>", ""), (None, h6[1][1])] and "my::" in h6[1][1])
check("6: 고친 글에 s::std::pair 같은 잘못된 이름이 생기지 않음(바꾸는 범위가 한정자부터)",
      [h["start"] for h in V.rule_hits(R["R-T2-MAKE-PAIR"], V.make_doc("t.cpp", b"namespace s = std;\nauto a = s::make_pair<int, int>(1, 2);\n"), E17)]
      == ["namespace s = std;\nauto a = s::make_pair<int, int>(1, 2);\n".index("s::make_pair")])
M7 = "class W : public CWnd { public: static void OnTimer(UINT n); };\nvoid W::OnTimer(UINT n) {}\ntypedef void (*CB)(UINT);\nCB cb = &W::OnTimer;\n"
check("7: MFC 파생 클래스의 static void OnTimer(UINT) 는 처리 함수가 아니라 선언·정의 모두 바꾸지도 보류하지도 않음",
      hits("R-T1-MFC-ONTIMER", M7, e=E08) == [] and hits("R-T3-MFC-SIG-CHECK", M7, e=E08) == [])
check("7: 대조: afx_msg void OnTimer(UINT) 는 선언·정의 모두 UINT_PTR",
      [a for a, _w in hits("R-T1-MFC-ONTIMER", "class W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::OnTimer(UINT n) {}\n", e=E08)] == ["UINT_PTR", "UINT_PTR"])
h8 = hits("R-T1-UNCAUGHT-EXC", "void f() { struct std { static bool uncaught_exception(); }; if (::std::uncaught_exception()) g(); if (std::uncaught_exception()) h(); }")
check("8: ::std::uncaught_exception() 은 ::std:: 를 지켜 (::std::uncaught_exceptions() > 0), 지역 std 가 있으면 한정하지 않은 std:: 는 보류",
      h8 == [("(::std::uncaught_exceptions() > 0)", ""), (None, h8[1][1])] and "std 라는 이름" in h8[1][1])
check("8: 대조: 지역 std 가 없으면 std::uncaught_exception() 은 (std::uncaught_exceptions() > 0)",
      hits("R-T1-UNCAUGHT-EXC", "if (std::uncaught_exception()) h();") == [("(std::uncaught_exceptions() > 0)", "")])
check("9: 주석 속 #define _tag 를 매크로 근거로 쓰지 않아 \"ab\"_tag 를 떼지 않고 보류. 실제 #define 이면 뗌(대조)",
      [a for a, _w in hits("R-T1-LITERAL-SPACE", '/*\n#define _tag x\n*/\nconst char* p = "ab"_tag;\n')] == [None]
      and [a for a, _w in hits("R-T1-LITERAL-SPACE", '#define _tag x\nconst char* p = "ab"_tag;\n')] == ['" '])
check("9: 주석 속 operator\"\" _tag 도 사용자 정의 리터럴의 근거로 쓰지 않음(보류)",
      [a for a, _w in hits("R-T1-LITERAL-SPACE", 'const char* p = "ab"_tag;\n', [("u.h", '/* unsigned operator"" _tag(const char*, size_t); */\n')])] == [None])

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
