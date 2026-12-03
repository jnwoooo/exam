"""0.16.4: 외부 .lib 점검(dumpbin)과 원본 컴파일 오류를 sLLM 이 고치기(R-T3-BUILD-ERR, --compat-llm 3 이고 컴파일러가 있을 때). 문서 75.
사용: python test_v164.py <vupdate.py 가 있는 폴더> <작업 폴더>
컴파일러(cl), dumpbin, sLLM 은 흉내 낸다(실제 Windows 의 cl·dumpbin 에서는 확인하지 않음)."""
import json, os, shutil, sys, threading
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


check("판 0.16.4 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 4))
# ---------------------------------------------------------------- 1. dumpbin 출력 읽기
DIR_OLD = 'Linker Directives\n-----------------\n/DEFAULTLIB:"LIBC"\n/DEFAULTLIB:"OLDNAMES"\n'
DIR_NEW = ('Linker Directives\n-----------------\n/FAILIFMISMATCH:"_MSC_VER=1600"\n/FAILIFMISMATCH:"_ITERATOR_DEBUG_LEVEL=0"\n'
           '/FAILIFMISMATCH:"RuntimeLibrary=MT_StaticRelease"\n/DEFAULTLIB:"libcpmt"\n/DEFAULTLIB:"LIBCMT"\n')
SYM_OLD = ("COFF SYMBOL TABLE\n000 00000000 ABS    notype       Static       | @feat.00\n"
           "008 00000000 UNDEF  notype ()    External     | ___iob_func\n"
           "009 00000000 UNDEF  notype ()    External     | _sprintf\n"
           "00A 00000000 SECT1  notype ()    External     | ?Put@@YAXPBG@Z (void __cdecl Put(unsigned short const *))\n")
SYM_NEW = ("COFF SYMBOL TABLE\n000 00000001 ABS    notype       Static       | @feat.00\n"
           "00A 00000000 SECT1  notype ()    External     | ?Put@@YAXPB_W@Z (void __cdecl Put(wchar_t const *))\n")
fo, fn = V.lib_facts(DIR_OLD, SYM_OLD), V.lib_facts(DIR_NEW, SYM_NEW)
check(".lib 읽기(옛): 툴셋 기록 없음, 런타임 LIBC(/ML), wchar_t 를 unsigned short, __iob_func·_sprintf 참조, SAFESEH 아님",
      fo["msc_vs"] is None and fo["runtime"] == "4" and fo["wchar"] == "ushort" and fo["iob"] and fo["legacy_stdio"] == ["_sprintf"]
      and fo["safeseh"] is False)
check(".lib 읽기(새): VS2010(_MSC_VER 1600), /MT, wchar_t 내장, SAFESEH",
      fn["msc_vs"] == 2010 and fn["runtime"] == "0" and fn["wchar"] == "builtin" and not fn["iob"] and fn["safeseh"] is True)

# ---------------------------------------------------------------- 2. 흉내 낸 Windows 에서 끝에서 끝까지
pkg = os.path.join(work, "PKG164")
SRC = ("#include <functional>\n#include <windows.h>\nstatic x = 0;\nint y = missing_symbol;\n"
       "int f(int a) { return std::bind1st(std::plus<int>(), 1)(a); }\n")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), SRC.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Bad.cpp"), b"#include \"nothere.h\"\r\nint z = 0;\r\n")
V.write_bytes(os.path.join(pkg, "Lib", "old.lib"), b"!<arch>\n")
VCP = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
       '<Configuration Name="Release|Win32" CharacterSet="1"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/>'
       '<Tool Name="VCLinkerTool" AdditionalDependencies="..\\Lib\\old.lib new.lib"/></Configuration></Configurations>'
       '<Files><File RelativePath="..\\Src\\A.cpp"/><File RelativePath="..\\Src\\Bad.cpp"/></Files></VisualStudioProject>')
V.write_bytes(os.path.join(pkg, "Proj", "P.vcproj"), VCP.encode("cp949"))
V.write_bytes(os.path.join(pkg, "Lib", "new.lib"), b"!<arch>\n")
stat = {"cl": 0, "llm": 0, "prompts": []}
lock = threading.Lock()


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 'static x' 줄 C4430, missing_symbol 줄 C2065, SDK 헤더의 오류(패키지 밖), 없는 헤더 C1083"""
    with lock:
        stat["cl"] += 1
    diags = []
    for no, line in enumerate(open(src_abs, encoding="cp949").read().split("\n"), 1):
        if line.startswith("static x"):
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C4430", "msg": "형식 지정자가 없습니다. int로 가정합니다."})
        if "missing_symbol" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'missing_symbol': 선언되지 않은 식별자입니다."})
        if "nothere.h" in line:
            diags.append({"file": src_abs, "line": no, "kind": "fatal error", "code": "C1083", "msg": "포함 파일을 열 수 없습니다. 'nothere.h'"})
    if "A.cpp" in src_abs:
        diags.append({"file": "C:\\SDK\\um\\windows.h", "line": 10, "kind": "error", "code": "C2061", "msg": "구문 오류: 식별자 'X'"})
    return True, diags, "\n".join("%s(%d): %s %s: %s" % (d["file"], d["line"], d["kind"], d["code"], d["msg"]) for d in diags)


def fake_dumpbin(tools, args, timeout=120):
    """모의 dumpbin: old.lib 는 옛 것, new.lib 는 VS2010 /MT"""
    old = "old.lib" in args[-1]
    if args[0] == "/headers":
        return "FILE HEADER VALUES\n             14C machine (x86)\n"
    return (DIR_OLD if old else DIR_NEW) if args[0] == "/directives" else (SYM_OLD if old else SYM_NEW)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: C4430 줄에 int 를 넣고, bind1st 를 std::bind 로 바꾼다. 나머지는 NO_CHANGE"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        prompt = body["messages"][-1]["content"]
        with lock:
            stat["llm"] += 1
            stat["prompts"].append(prompt)
        code = prompt.split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks = []
        for l in code.split("\n"):
            if l.startswith("static x"):
                blocks.append("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (l, l.replace("static x", "static int x")))
            if "bind1st(" in l:
                blocks.append("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (
                    l, l.replace("std::bind1st(std::plus<int>(), 1)", "std::bind(std::plus<int>(), 1, std::placeholders::_1)")))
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
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V._dumpbin_run, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V._dumpbin_run = fake_dumpbin
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"


def run(**over):
    """흉내 낸 환경에서 끝까지 돌린다"""
    with lock:
        stat.update(cl=0, llm=0, prompts=[])
    ns = V._selftest_ns(work, pkg, url, **dict({"scope": "all", "to_cpp": "c++17"}, **over))
    ctx = V._make_ctx(ns)
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        rows = [dict(r) for r in ctx.store.q("SELECT rule_id, line, status, note FROM issues WHERE path='Src/A.cpp'")]
    finally:
        ctx.store.close()
        V._SINK.close()
    rd = lambda *p: open(os.path.join(ctx.run_dir, "out", *p), encoding="utf-8").read() if os.path.isfile(os.path.join(ctx.run_dir, "out", *p)) else ""
    return code, rows, rd, ctx


try:
    code, rows, rd, ctx = run()
    open(os.path.join(work, "prompts.txt"), "w", encoding="utf-8").write("\n=====\n".join(stat["prompts"]))
    a_txt = V.read_bytes(os.path.join(ctx.run_dir, "out", "changed", "Src", "A.cpp")).decode("cp949") \
        if os.path.isfile(os.path.join(ctx.run_dir, "out", "changed", "Src", "A.cpp")) else ""
    be = rd("build_errors.md")
    check("원본 컴파일 오류: 컴파일러가 있고 --compat-llm 3 이면 원본 번역 단위를 컴파일해 out/build_errors.md 에 적음",
          ctx.env.get("cl_ok") and "C4430" in be and "C2065" in be)
    check("원본 컴파일 오류: 패키지 밖(SDK 헤더)과 설정으로 푸는 오류(C1083)는 보내지 않고 사유를 적음",
          "패키지 밖" in be and "C1083" in be and "설정·환경으로 푸는 오류" in be)
    check("원본 컴파일 오류: C4430 줄을 sLLM 이 고침(static int x)", "static int x = 0;" in a_txt
          and any(r["rule_id"] == "R-T3-BUILD-ERR" and r["line"] == 3 and r["status"] == "fixed" for r in rows))
    check("원본 컴파일 오류: 요청에 오류 코드·메시지·고치는 방법이 들어감",
          any("C4430" in p and "고치는 방법" in p and "int 를 적는다" in p for p in stat["prompts"]))
    check("원본 컴파일 오류: sLLM 이 고치지 않은(NO_CHANGE) C2065 는 고친 것으로 치지 않음",
          any(r["rule_id"] == "R-T3-BUILD-ERR" and r["line"] == 4 and r["status"] != "fixed" for r in rows))
    check("함수 어댑터(bind1st)는 컴파일러가 있으면 sLLM 규칙(R-T3-STD17-FUNC-LLM)이 고침",
          "std::bind(std::plus<int>(), 1, std::placeholders::_1)" in a_txt
          and any(r["rule_id"] == "R-T3-STD17-FUNC-LLM" and r["status"] == "fixed" for r in rows)
          and not any(r["rule_id"] == "R-T3-STD17-FUNC-M" for r in rows))
    ps, lc = rd("project_settings.md"), rd("lib_check.md")
    check(".lib 점검: 옛 .lib(툴셋 기록 없음, LIBC, wchar_t unsigned short, __iob_func, SAFESEH 없음)를 프로젝트 설정 점검에 올림",
          all(k in ps for k in ("Lib/old.lib", "툴셋 기록이 없는 C++ .lib", "단일 스레드 CRT(LIBC)", "wchar_t 를 unsigned short", "__iob_func", "SAFESEH")))
    check(".lib 점검: 쓰는 구성(Release|Win32, /MD)과 견줘 /MT 로 만든 new.lib 의 런타임 불일치를 냄", "런타임 /MT 로 만든 .lib(쓰는 구성은 /MD)" in ps)
    check(".lib 점검: VS2010 으로 만든 .lib 는 VS2015 이상과 링크되지 않는다고 알림. 표(out/lib_check.md)",
          "VS2010 로 만든 .lib" in ps and "_MSC_VER 1600" in lc and "Lib/new.lib" in lc)
    check("대상 MSVC 판을 컴파일러의 판 줄에서 읽음(VS2022 의 14.44)", ctx.env.get("msvc") == 44)
    n_cl_3 = stat["cl"]
    keep_llm = LLM.do_POST
    src_fix = {"to": "static x = 0; /* 고침 */"}

    def bad_post(self):
        """고쳤다고 답하지만 오류가 남는 고침(static x 를 그대로 둔다)"""
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks = ["<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (l, src_fix["to"]) for l in code.split("\n") if l.startswith("static x")]
        data = json.dumps({"choices": [{"message": {"content": "\n".join(blocks) or "NO_CHANGE"}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    LLM.do_POST = bad_post
    code5, rows5, rd5, ctx5 = run()
    LLM.do_POST = keep_llm
    check("원본 컴파일 오류: 고친 뒤 다시 컴파일해 같은 오류가 남으면 수동 검토로 돌리고 적음",
          any(r["rule_id"] == "R-T3-BUILD-ERR" and r["line"] == 3 and r["status"] == "manual" and "같은 오류(C4430)" in (r["note"] or "")
              for r in rows5) and "고친 뒤에도 남은 오류" in rd5("build_errors.md"))
    code2, rows2, rd2, ctx2 = run(compat_llm=2)
    check("--compat-llm 2 면 원본 컴파일 오류를 모으지 않음(sLLM 규칙 꺼짐)",
          rd2("build_errors.md") == "" and not any(r["rule_id"] == "R-T3-BUILD-ERR" for r in rows2) and stat["cl"] < n_cl_3)
    code3, rows3, rd3, ctx3 = run(no_compile=True)
    check("--no-compile 이면 컴파일 검사가 없어 R-T3-BUILD-ERR 과 함수 어댑터 sLLM 규칙이 꺼지고 수동 규칙이 맡음",
          rd3("build_errors.md") == "" and any(r["rule_id"] == "R-T3-STD17-FUNC-M" for r in rows3)
          and not any(r["rule_id"] in ("R-T3-BUILD-ERR", "R-T3-STD17-FUNC-LLM") for r in rows3))
    code4, rows4, rd4, ctx4 = run(scope="build")
    check("--scope build 에서도 원본 컴파일 오류(1단계)는 고침(함수 어댑터는 2단계라 all 에서만)",
          any(r["rule_id"] == "R-T3-BUILD-ERR" and r["status"] == "fixed" for r in rows4)
          and not any(r["rule_id"].startswith("R-T3-STD17-FUNC") for r in rows4))
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V._dumpbin_run, V.cl_banner = keep
    srv.shutdown()

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
