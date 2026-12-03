"""0.16.17: 2026-12-03 위험도 높은 검증 결함 4건의 재현을 시험한다. 문서 88.
  1. 오류를 다른 파일로 옮긴 수정이 해결로 처리됨(진단 비교에 파일·대응 위치, 최종 재검사의 이슈 파일 밖 오류)
  2. 헤더를 include 하는 소스 일부를 검사하지 못해도 L3·전체 통과
  3. --platform x64 인데 Win32 구성의 정의(PLATFORM_CONFIG=32)로 검사
  4. 지역 람다 strcpy·getch 를 CRT 함수로 보고 바꿈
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


check("판 0.16.17 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 17))
lock = threading.Lock()
calls = []                                                     # 모의 cl 호출 기록 (파일 이름, 정의, 아키텍처)
MSG = "형식 지정자가 없습니다. int로 가정합니다."
mode = {"fail_src": ""}                                         # 이 이름의 소스는 컴파일하지 못한다(시험 2)


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 'static x' 줄에 C4430. 소스에 MOVED 가 있으면 같은 오류를 B.h 2줄에 낸다(오류를 다른 파일로 옮긴 수정)"""
    with lock:
        calls.append((os.path.basename(src_abs), [f for f in flags if f.startswith("/DPLATFORM_CONFIG")], arch))
    if mode["fail_src"] and os.path.basename(src_abs) == mode["fail_src"]:
        return False, [], "컴파일러를 실행하지 못함(모의)"
    text = open(src_abs, encoding="cp949").read()
    diags = []
    for no, line in enumerate(text.split("\n"), 1):
        if line.startswith("static x"):
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C4430", "msg": MSG})
    if "MOVED" in text:
        diags.append({"file": os.path.join(os.path.dirname(src_abs), "B.h"), "line": 2, "kind": "error", "code": "C4430", "msg": MSG})
    return True, diags, "\n".join("%s(%d): %s %s: %s" % (d["file"], d["line"], d["kind"], d["code"], d["msg"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 'static x = 0;' 을 'static int x = 0; /* MOVED */' 로(오류를 B.h 로 옮기는 고침). 나머지는 NO_CHANGE"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks = ["<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (l, "static int x = 0; /* MOVED */")
                  for l in code.split("\n") if l.startswith("static x")]
        data = json.dumps({"choices": [{"message": {"content": "\n".join(blocks) or "NO_CHANGE"}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), LLM)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner, V._compile_run)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"


def run(pkg, **over):
    """흉내 낸 환경에서 끝까지 돌린다. 돌려주는 값: (종료 코드, 이슈, 검증, 보고서 읽기)"""
    del calls[:]
    ns = V._selftest_ns(work, pkg, url, **dict({"scope": "all", "to_cpp": "c++17"}, **over))
    ctx = V._make_ctx(ns)
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        iss = [dict(r) for r in ctx.store.q("SELECT path, rule_id, line, status, note FROM issues")]
        ver = [dict(r) for r in ctx.store.q("SELECT path, level, result, detail FROM verifications")]
        fl = {r["path"]: dict(r) for r in ctx.store.q("SELECT path, status, verify_level FROM files")}
    finally:
        ctx.store.close()
        V._SINK.close()
    rd = lambda *p: open(os.path.join(ctx.run_dir, "out", *p), encoding="utf-8").read() if os.path.isfile(os.path.join(ctx.run_dir, "out", *p)) else ""
    return code, iss, ver, fl, rd


try:
    # ------------------------------------------------------------ 1. 오류를 다른 파일로 옮긴 수정
    p1 = os.path.join(work, "P1")
    put(p1, "Src/A.cpp", '#include "B.h"\nstatic x = 0;\nint main() { return 0; }\n')
    put(p1, "Src/B.h", "#pragma once\nint g();\n")
    put(p1, "Proj/P.vcproj", vcproj("P", ["..\\Src\\A.cpp", "..\\Src\\B.h"], [("Release|Win32", "WIN32")]))
    code1, iss1, ver1, fl1, rd1 = run(p1)
    be = [r for r in iss1 if r["rule_id"] == "R-T3-BUILD-ERR" and r["path"] == "Src/A.cpp" and r["line"] == 2]
    a_out = rd1("changed", "Src", "A.cpp")
    check("1: 컴파일 검사(L3)가 수정 전후 진단을 파일·대응 위치로 견줘, A.cpp 의 C4430 이 B.h 로 옮겨 간 것을 새 오류로 봄(고침을 빼고 해결로 치지 않음)",
          be and be[0]["status"] != "fixed" and "MOVED" not in a_out and code1 != V.EXIT_OK)
    V._compile_run = lambda ctx, plan: (True, "모의: 컴파일 검사 통과로 둠")   # 컴파일 검사를 통과로 두고 최종 재검사만 본다
    code1b, iss1b, ver1b, fl1b, rd1b = run(p1)
    V._compile_run = keep[5]
    be = [r for r in iss1b if r["rule_id"] == "R-T3-BUILD-ERR" and r["path"] == "Src/A.cpp" and r["line"] == 2]
    check("1: 최종 재검사(원본 오류 다시 컴파일)도 이슈 파일 밖(B.h)의 원래 없던 오류를 놓치지 않고 수동 검토로 돌림(사유에 B.h:2)",
          be and be[0]["status"] == "manual" and "Src/B.h:2 C4430" in (be[0]["note"] or "") and code1b == V.EXIT_REVIEW)

    # ------------------------------------------------------------ 2. 헤더를 include 하는 소스 일부를 검사하지 못함
    p2 = os.path.join(work, "P2")
    put(p2, "Inc/H.h", "#include <memory>\ntypedef std::tr1::shared_ptr<int> P;\n")
    put(p2, "Src/S1.cpp", '#include "../Inc/H.h"\nint a = 1;\n')
    put(p2, "Src/S2.cpp", '#include "../Inc/H.h"\nint b = 2;\n')
    put(p2, "Proj/P.vcproj", vcproj("P", ["..\\Src\\S1.cpp", "..\\Src\\S2.cpp", "..\\Inc\\H.h"], [("Release|Win32", "WIN32")]))
    mode["fail_src"] = "S2.cpp"
    code2, iss2, ver2, fl2, rd2 = run(p2, compat_llm=1)
    mode["fail_src"] = ""
    rep2 = rd2("report.md")
    l3 = [v for v in ver2 if v["path"] == "Inc/H.h" and v["level"] == "L3"]
    check("2: H.h 를 include 하는 S2.cpp 를 컴파일하지 못하면 H.h 의 L3 는 통과가 아니라 미수행(검증 수준 L2)",
          l3 and l3[-1]["result"].startswith("미수행") and "Src/S2.cpp" in l3[-1]["detail"] and fl2["Inc/H.h"]["verify_level"] == "L2")
    check("2: 검사하지 못한 소스와 사유를 보고서(맨 위 알림, 2절 표)에 적고 완료 판정은 확인 필요(종료 코드 1)",
          "컴파일 검사를 다 하지 못한 변경 파일이 1개" in rep2 and "Src/S2.cpp: 컴파일러를 실행하지 못함" in rep2 and code2 == V.EXIT_REVIEW)
    code2b, _i, ver2b, fl2b, rd2b = run(p2, compat_llm=1)
    check("2: 모두 검사하면 L3 통과, 종료 코드 0(대조)", fl2b["Inc/H.h"]["verify_level"] == "L3" and code2b == V.EXIT_OK)

    # ------------------------------------------------------------ 3. 요청 플랫폼의 구성
    p3 = os.path.join(work, "P3")
    put(p3, "Src/S.cpp", "#include <memory>\ntypedef std::tr1::shared_ptr<int> P;\nint main() { return 0; }\n")
    both = [("Release|Win32", "WIN32;PLATFORM_CONFIG=32"), ("Release|x64", "WIN64;PLATFORM_CONFIG=64")]
    put(p3, "Proj/P.vcproj", vcproj("P", ["..\\Src\\S.cpp"], both))
    put(p3, "Proj2/Q.vcproj", vcproj("Q", ["..\\Src\\S.cpp"], both))   # 같은 소스를 싣는 보조 프로젝트
    code3, iss3, ver3, fl3, rd3 = run(p3, platform="x64")
    defs3 = {tuple(d) for _n, d, _a in calls}
    check("3: --platform x64 이면 Release|Win32 와 Release|x64 가 모두 있어도 x64 구성의 정의(PLATFORM_CONFIG=64)와 x64 로 검사(주·보조 프로젝트, 사전·최종 검사 모두)",
          calls and defs3 == {("/DPLATFORM_CONFIG=64",)} and {a for _n, _d, a in calls} == {"x64"}
          and len({n for n, _d, _a in calls}) >= 1 and fl3["Src/S.cpp"]["verify_level"] == "L3")
    code3b, *_r, rd3b = run(p3, platform="x86")
    check("3: --platform x86 이면 Win32 구성(PLATFORM_CONFIG=32), x86",
          {tuple(d) for _n, d, _a in calls} == {("/DPLATFORM_CONFIG=32",)} and {a for _n, _d, a in calls} == {"x86"})
    p3c = os.path.join(work, "P3C")
    put(p3c, "Src/S.cpp", "#include <memory>\ntypedef std::tr1::shared_ptr<int> P;\nint main() { return 0; }\n")
    put(p3c, "Proj/P.vcproj", vcproj("P", ["..\\Src\\S.cpp"], [("Release|Win32", "WIN32;PLATFORM_CONFIG=32")]))
    code3c, iss3c, ver3c, fl3c, rd3c = run(p3c, platform="x64")
    check("3: x64 구성이 없으면 Win32 구성으로 추정해 검사하고 그 사실을 검사 결과와 보고서 2절에 적음",
          {tuple(d) for _n, d, _a in calls} == {("/DPLATFORM_CONFIG=32",)}
          and any("구성 추정" in (v["detail"] or "") for v in ver3c if v["level"] == "L3")
          and "요청 플랫폼의 프로젝트 구성이 없어" in rd3c("report.md") and "Release\\|Win32 구성의 정의" in rd3c("report.md"))
    p3d = os.path.join(work, "P3D")
    put(p3d, "Src/S.cpp", "#include <memory>\ntypedef std::tr1::shared_ptr<int> P;\nint main() { return 0; }\n")
    put(p3d, "Proj/P.vcproj", vcproj("P", ["..\\Src\\S.cpp"], [("Release|x64", "WIN64;PLATFORM_CONFIG=64")]))
    run(p3d)
    check("3: --platform 을 주지 않으면(keep) 고른 구성의 플랫폼으로 검사(x64 구성만 있으면 x64)",
          {a for _n, _d, a in calls} == {"x64"} and {tuple(d) for _n, d, _a in calls} == {("/DPLATFORM_CONFIG=64",)})
    proj = {"configs": [{"name": "Debug|Win32"}, {"name": "Release|Win32"}, {"name": "Debug|x64"}, {"name": "Release|x64"}]}

    def pc(p, plat=None):
        """pick_config 의 고른 구성 이름(옛 판처럼 플랫폼 인자가 없으면 None)"""
        try:
            return V.pick_config(p, plat)["name"] if plat else V.pick_config(p)["name"]
        except TypeError:
            return None
    check("3: pick_config: x64 -> Release|x64, x86·keep -> Release|Win32, x64 만 Debug 이면 Debug|x64",
          pc(proj, "x64") == "Release|x64" and pc(proj, "x86") == "Release|Win32" and pc(proj) == "Release|Win32"
          and pc({"configs": [{"name": "Release|Win32"}, {"name": "Debug|x64"}]}, "x64") == "Debug|x64")
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner, V._compile_run = keep
    srv.shutdown()

# ---------------------------------------------------------------- 4. 지역 람다·변수·같은 이름 함수로 가려진 CRT 이름
R = {r["id"]: r for r in V.RULES}


def hits(rid, src, others=()):
    """규칙의 탐지 결과(C++17, 범위 all). others: 패키지의 다른 파일 [(경로, 글)]"""
    e = V.build_env(argparse.Namespace(from_vs="2008", to_vs="2022", to_cpp="c++17", scope="all"))
    e["compat"] = 3
    d = V.make_doc("t.cpp", src.encode("utf-8"))
    docs = [d] + [V.make_doc(r, c.encode("utf-8")) for r, c in others]
    keep_d = V._pkg_docs
    V._pkg_docs = lambda doc: docs
    try:
        return sorted(V.rule_hits(R[rid], d, e), key=lambda h: h["start"])
    finally:
        V._pkg_docs = keep_d


LAM = '#include <string.h>\nvoid f()\n{\n    auto strcpy = [](char* d, const char*) { d[0] = \'Z\'; d[1] = 0; };\n    char b[32];\n    strcpy(b, "ok");\n}\n'
h4 = hits("R-T2-CRT-SECURE-LOCAL", LAM)
check("4: 지역 람다 strcpy 를 부르는 strcpy(b, \"ok\") 는 strcpy_s 로 바꾸지 않고 보류(사유에 t.cpp:4 의 람다)",
      len(h4) == 1 and "after" not in h4[0] and "t.cpp:4" in h4[0].get("hold", "") and "람다" in h4[0]["hold"])
check("4: sLLM 으로 보내는 나머지 호출 규칙(R-T3-CRT-SECURE-REST)도 보류",
      all("hold" in h for h in hits("R-T3-CRT-SECURE-REST", LAM)))
L = 'void f()\n{\n    char b[32];\n    strcpy(b, "hello");\n}\n'
kinds = lambda src, others=(): ["fix" if "after" in h else "hold" for h in hits("R-T2-CRT-SECURE-LOCAL", src, others)]
check("4: 매개변수(void (*strcpy)(…)), std::function 변수, 다른 이름공간의 같은 이름(using my::strcpy)으로 가려지면 보류",
      kinds(L, [("o.h", "void g(void (*strcpy)(char*, const char*));\n")]) == ["hold"]
      and kinds("std::function<void(char*, const char*)> strcpy;\n" + L) == ["hold"]
      and kinds("using my::strcpy;\n" + L) == ["hold"])
check("4: 이 파일에서 보이지 않는 다른 .cpp 안의 지역 람다는 막지 않고, using std::strcpy, ::strcpy·&&·*strcpy(…) 호출은 선언으로 보지 않음",
      kinds(L, [("o.cpp", "void g() { auto strcpy = [](char*, const char*) {}; }\n")]) == ["fix"]
      and kinds("using std::strcpy;\n" + L) == ["fix"]
      and kinds("void h(char* d) { if (d && strcpy(d, \"a\")) {} char c = *strcpy(d, \"b\"); ::strcpy(d, \"c\"); }\n" + L) == ["fix"])
G = "#include <conio.h>\nint f() { auto getch = []() { return 'Z'; }; return getch(); }\n"
check("4: POSIX 이름(getch)도 지역 람다로 가려지면 _getch 로 바꾸지 않고 보류 규칙으로(같은 원인 계열)",
      hits("R-T1-CRT-NONSTDC", G) == [] and len(hits("R-T3-CRT-NONSTDC-HOLD", G)) == 1
      and [h.get("after") for h in hits("R-T1-CRT-NONSTDC", "#include <conio.h>\nint f() { return getch(); }\n")] == ["_getch"])

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
