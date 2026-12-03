"""0.16.19: 2026-12-03 위험도 높은 오수정 6건의 재현을 시험한다. 문서 90.
  1 CRT 이름을 가리는 F&& 매개변수·괄호 선언자·매크로 선언·구조적 바인딩, 2 keep 에서 보조 프로젝트의 아키텍처, 3 result_of 의 별칭 인자,
  4 snprintf 매크로의 잘림 동작, 5 auto 형식 추론 변수 이름, 6 WINVER 복합식
사용: python test_v1619.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


check("판 0.16.19 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 19))
lock = threading.Lock()
calls = []                                                     # (소스 이름, 아키텍처)


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: x64 로 컴파일할 때 tr1 이 없는 S.cpp(수정 뒤)는 2줄에 x64 전용 오류를 낸다"""
    with lock:
        calls.append((os.path.basename(src_abs), arch))
    text = open(src_abs, encoding="cp949").read()
    diags = []
    if arch == "x64" and os.path.basename(src_abs) == "S.cpp" and "tr1" not in text:
        diags.append({"file": src_abs, "line": 2, "kind": "error", "code": "C4235", "msg": "x64 에서만 나는 오류(모의)"})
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
try:
    p2 = os.path.join(work, "P2")
    put(p2, "Src/S.cpp", "#include <memory>\ntypedef std::tr1::shared_ptr<int> P;\nint main() { return 0; }\n")
    put(p2, "Proj/P.vcproj", vcproj("P", ["..\\Src\\S.cpp"], [("Release|Win32", "WIN32")]))
    put(p2, "Proj2/Q.vcproj", vcproj("Q", ["..\\Src\\S.cpp"], [("Release|x64", "WIN64")]))   # 같은 소스를 싣는 x64 전용 보조 프로젝트
    del calls[:]
    ns = V._selftest_ns(work, p2, url, scope="all", to_cpp="c++17", compat_llm=1)
    ctx = V._make_ctx(ns)
    try:
        code2 = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        fl2 = {r["path"]: dict(r) for r in ctx.store.q("SELECT path, status, verify_level FROM files")}
        ver2 = [dict(r) for r in ctx.store.q("SELECT path, level, result, detail FROM verifications WHERE level='L3'")]
    finally:
        ctx.store.close()
        V._SINK.close()
    archs = {a for n, a in calls if n == "S.cpp"}
    check("2: --platform keep 에서 같은 소스를 싣는 Win32 주 프로젝트와 x64 보조 프로젝트를 각각 x86, x64 로 검사",
          archs == {"x86", "x64"})
    check("2: x64 보조 프로젝트에서만 나는 오류를 잡아 수정을 빼고 L3·종료 0 으로 끝내지 않음",
          fl2["Src/S.cpp"]["verify_level"] != "L3" and any("Q" in (v["detail"] or "") or "C4235" in (v["detail"] or "") for v in ver2))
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


fixed = lambda rid, src, others=(): [a for a, _w in hits(rid, src, others) if a is not None]
L = 'void f()\n{\n    char b[32];\n    strcpy(b, "hello");\n}\n'
check("1: 전달 참조 매개변수 F&& strcpy 를 부르는 strcpy(b, …) 는 strcpy_s 로 바꾸지 않고 보류",
      fixed("R-T2-CRT-SECURE-LOCAL", 'template<class F> void g(F&& strcpy) { char b[32]; strcpy(b, "x"); }\n') == [])
check("1: 괄호 선언자 auto (strcpy) = …, auto (getch) = … 로 가리면 보류(_getch 로 바꾸지 않음)",
      fixed("R-T2-CRT-SECURE-LOCAL", "auto (strcpy) = [](char* d, const char*) { d[0] = 'Z'; };\n" + L) == []
      and fixed("R-T1-CRT-NONSTDC", "#include <conio.h>\nauto (getch) = []() { return 'Z'; };\nint f() { return getch(); }\n") == [])
check("1: 패키지의 함수 꼴 매크로로 만든 선언(DECL_FN(strcpy), MK(getch))이 있으면 보류",
      fixed("R-T2-CRT-SECURE-LOCAL", "#define DECL_FN(n) void n(char*, const char*)\nDECL_FN(strcpy);\n" + L) == []
      and fixed("R-T1-CRT-NONSTDC", "#include <conio.h>\n#define MK(n) int n() { return 'Z'; }\nMK(getch)\nint f() { return getch(); }\n") == [])
check("1: 구조적 바인딩 auto [strcpy, y] = …, auto [getch, y] = … 로 가리면 보류",
      fixed("R-T2-CRT-SECURE-LOCAL", "void f() { auto [strcpy, y] = g(); char b[32]; strcpy(b, \"x\"); }\n") == []
      and fixed("R-T1-CRT-NONSTDC", "#include <conio.h>\nint f() { auto [getch, y] = g(); return getch(); }\n") == [])
check("1: 대조: a && strcpy(…), *strcpy(…), ::strcpy(…), 매크로 인자 안의 호출 CHECK(strcpy(…)) 은 선언이 아니라 바꿈",
      len(fixed("R-T2-CRT-SECURE-LOCAL", "#define CHECK(x) if (!(x)) abort()\nvoid h(char* d) { if (d && strcpy(d, \"a\")) {} char c = *strcpy(d, \"b\"); "
                "::strcpy(d, \"c\"); CHECK(strcpy(d, \"e\")); }\n" + L)) == 1
      and fixed("R-T1-CRT-NONSTDC", "#include <conio.h>\nint f() { return getch(); }\n") == ["_getch"])
check("덧(1 과 같은 계열): using namespace std 아래 지역 람다 make_pair 를 부르는 make_pair(NULL, 1) 의 NULL 은 바꾸지 않음. 대조: 가림 없으면 nullptr",
      fixed("R-T2-MAKE-PAIR-NULL", "#include <utility>\nusing namespace std;\nvoid f() { auto make_pair = [](int* a, int b) { return 0; }; "
            "std::pair<int*, int> p = make_pair(NULL, 1); }\n") == []
      and fixed("R-T2-MAKE-PAIR-NULL", "#include <utility>\nusing namespace std;\nvoid f() { std::pair<int*, int> p = make_pair(NULL, 1); }\n") == ["nullptr"])
h3 = hits("R-T2-RESULT-OF", "using C = const int;\ntypedef int A3[3];\nusing Fn = int(int);\ntypedef std::result_of<F(C)>::type T1;\n"
          "typedef std::result_of<F(A3)>::type T2;\ntypedef std::result_of<F(Fn)>::type T3;\ntemplate<class P> using R = typename std::result_of<F(P)>::type;\n")
check("3: 별칭으로 숨긴 const(C = const int)·배열(A3)·함수(Fn), 템플릿 매개변수(P)는 매개변수 조정과 같음을 증명하지 못해 보류",
      [a for a, _w in h3] == [None, None, None, None] and "const int" in h3[0][1] and "int[3]" in h3[1][1])
h3b = hits("R-T2-RESULT-OF", "struct S { };\ntypedef std::result_of<F(int, const char*, S, const S&, std::string)>::type T;\n")
check("3: 대조: 기본 형식·맨 바깥 cv 없는 포인터·패키지 클래스·참조·std 클래스는 invoke_result 로 바꿈",
      [a for a, _w in h3b] == ["std::invoke_result<F, int, const char*, S, const S&, std::string>"])
h4 = hits("R-T1-SNPRINTF-MACRO", "#define snprintf _snprintf\n", [("a.cpp", "void f() { char b[3]; snprintf(b, 3, \"%s\", \"abcd\"); g(b[2]); }\n")], "c.h")
check("4: 반환값을 쓰지 않아도 잘리면 버퍼 내용이 달라 #define snprintf _snprintf 를 가두지 않고 보류(가둘 꼴은 사유에)",
      [a for a, _w in h4] == [None] and "_MSC_VER < 1900" in h4[0][1] and "끝 0" in h4[0][1])
h5 = hits("R-T2-AUTO-STORAGE", "void f() {\n#if _MSC_VER >= 1600\n    auto DWORD = 7;\n    auto CString = 7;\n#endif\n    auto int n = 0;\n    auto DWORD x = 1;\n"
          "    auto DWORD(7);\n}\n")
check("5: 새 표준 분기의 auto DWORD = 7; auto CString = 7; 은 추론 변수라 그대로, auto int n, auto DWORD x 는 auto 를 지우고, auto DWORD(7) 은 보류",
      [a for a, _w in h5] == ["", "", None])
E7 = env(from_vs="2008", to_vs="2022", to_os="Windows 7")
h6 = hits("R-T2-WINVER-OLD", "#define WINVER 0x0400 + 0x0100\n#define _WIN32_WINNT (0x0400)\n#define WINVER 0x0400 // 옛 값\n", e=E7)
check("6: WINVER 0x0400 + 0x0100 은 앞 숫자만 바꾸지 않고 보류, (0x0400)·주석 뒤 단일 상수는 0x0601",
      [a for a, _w in h6] == [None, "0x0601", "0x0601"] and "식" in h6[0][1])

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
