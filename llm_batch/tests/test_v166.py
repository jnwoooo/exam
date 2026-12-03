"""0.16.6: 2026-12-03 두 번째 재검토 13건의 재현을 그대로 시험한다. 문서 77.
사용: python test_v166.py <vupdate.py 가 있는 폴더> <작업 폴더>
컴파일러(cl), dumpbin, sLLM 은 흉내 낸다."""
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


def apply(rid, code, e):
    """규칙의 치환을 적용한 글"""
    d = V.make_doc("t.cpp", code.encode("utf-8"))
    out, last = [], 0
    for h in sorted(V.rule_hits(R[rid], d, e), key=lambda h: h["start"]):
        out.append(d.text[last:h["start"]] + h.get("after", d.text[h["start"]:h["end"]]))
        last = h["end"]
    return "".join(out) + d.text[last:]


check("판 0.16.6 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 6))


# 1. Windows 경로의 대소문자
class _PC:
    """_pkg_rel 이 쓰는 패키지 경로만 가진 맥락"""
    package = os.path.join(work, "Pkg")


keep_nc = V.os.path.normcase
try:
    V.os.path.normcase = lambda x: x.lower()                   # Windows 처럼 소문자로 견준다
    got1 = V._pkg_rel(_PC, os.path.join(_PC.package, "Src", "MyFile.cpp"), _PC.package, {"src/myfile.cpp": "Src/MyFile.cpp"})
finally:
    V.os.path.normcase = keep_nc
check("1: 진단 경로를 대소문자를 견주되 패키지의 이름 그대로(Src/MyFile.cpp) 돌려줌(소문자로 바꾸지 않음)", got1 == "Src/MyFile.cpp")

# 5. MFC 클래스와 이름공간
e5 = env(from_vs="2008", to_vs="2022")
src5 = ("namespace UI { class Panel : public CWnd { afx_msg void OnTimer(UINT id); }; }\n"
        "namespace Domain { class Panel { void OnTimer(UINT id); }; }\n"
        "void UI::Panel::OnTimer(UINT id) {}\nvoid Domain::Panel::OnTimer(UINT id) {}\n")
out5 = apply("R-T1-MFC-ONTIMER", src5, e5)
check("5: UI::Panel(CWnd 상속)만 UINT_PTR 로, 이름이 같은 Domain::Panel 은 그대로",
      "class Panel : public CWnd { afx_msg void OnTimer(UINT_PTR id)" in out5 and "void UI::Panel::OnTimer(UINT_PTR id)" in out5
      and "namespace Domain { class Panel { void OnTimer(UINT id); }; }" in out5 and "void Domain::Panel::OnTimer(UINT id)" in out5)
# 6. iterator 의 중첩 별칭
e6 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
out6 = apply("R-T2-ITERATOR-BASE", "struct I : std::iterator<std::forward_iterator_tag, int> { struct Nested { using value_type = long; }; };", e6)
check("6: 중첩 클래스에만 있는 value_type 은 I 의 별칭이 아니므로 typedef int value_type 을 넣음", "typedef int value_type;" in out6)
# 7. 같은 VS 연도 안의 업데이트
e7 = env(from_vs="2022", to_vs="2022", from_msvc="14.30", to_msvc="14.38", from_cpp="c++17", to_cpp="c++17", scope="warn")
try:
    env(from_vs="2022", to_vs="2022", to_cpp="c++17")
    m7 = ""
except V.UserInputError as ex:
    m7 = str(ex)
check("7: VS2022 14.30 -> 14.38(C++17 그대로)에서 STL4043 설정 안내와 수동 짝이 켜짐. 같은 연도에 --from-msvc 가 없으면 입력 오류",
      V.rule_state(R["R-T0-STDEXT-ARR-ITERS"], e7)[0] and V.rule_state(R["R-T3-STDEXT-ARR-ITERS-FIX"], e7)[0] and "--from-msvc" in m7)
# 8. unless 와 끈 규칙
e8 = env(from_vs="2008", to_vs="2022", to_cpp="c++17", scope="all")
e8.update(cl_ok=True)
check("8: 함수 어댑터 sLLM 규칙을 실행에서 끄면(rules_off) 수동 짝(R-T3-STD17-FUNC-M)이 켜짐",
      not V.rule_state(R["R-T3-STD17-FUNC-M"], e8)[0] and V.rule_state(R["R-T3-STD17-FUNC-M"], dict(e8, rules_off=["R-T3-STD17-FUNC-LLM"]))[0])


# 9·10·11. .lib
class _LSt:
    """files 표만 흉내 내는 저장소"""
    def __init__(self, paths):
        self.paths = paths

    def q(self, sql, *a):
        return [{"path": p} for p in self.paths]


class _LCtx:
    """lib_checks 가 쓰는 것만 가진 실행 맥락"""
    def __init__(self, base, paths, to_vs="2022"):
        self.base, self.package = base, base
        self.cfg, self.tools = {"limits": {"lib_check": 60}}, {"cl_in_path": "cl"}
        self.env = env(from_vs="2008", to_vs=to_vs)
        self.store = _LSt(paths)

    def p(self, *a):
        return os.path.join(self.base, *a)


fake = {}
keep_db = V._dumpbin_run
V._dumpbin_run = lambda tools, args, timeout=120: fake[args[0]](args[-1])
try:
    os.makedirs(os.path.join(work, "lib", "out"))
    fake.update({"/directives": lambda p: '/FAILIFMISMATCH:"_MSC_VER=1930"\n/FAILIFMISMATCH:"RuntimeLibrary=MD_DynamicRelease"\n',
                 "/symbols": lambda p: "COFF SYMBOL TABLE\n001 00000001 ABS notype Static | @feat.00\n",
                 "/headers": lambda p: "  machine (%s)\n" % ("x64" if "/x64/" in p.replace("\\", "/") else "x86")})
    vx = ('<Project><ItemGroup><ProjectConfiguration Include="Release|Win32"/><ProjectConfiguration Include="Release|x64"/></ItemGroup>'
          '<ItemDefinitionGroup Condition="\'$(Configuration)|$(Platform)\'==\'Release|Win32\'"><ClCompile><RuntimeLibrary>MultiThreadedDLL</RuntimeLibrary></ClCompile>'
          '<Link><AdditionalDependencies>vendor.lib</AdditionalDependencies><AdditionalLibraryDirectories>..\\lib\\$(Platform)</AdditionalLibraryDirectories></Link></ItemDefinitionGroup>'
          '<ItemDefinitionGroup Condition="\'$(Configuration)|$(Platform)\'==\'Release|x64\'"><ClCompile><RuntimeLibrary>MultiThreadedDLL</RuntimeLibrary></ClCompile>'
          '<Link><AdditionalDependencies>vendor.lib</AdditionalDependencies><AdditionalLibraryDirectories>..\\lib\\$(Platform)</AdditionalLibraryDirectories></Link></ItemDefinitionGroup></Project>')
    projects = {"P/P.vcxproj": V.parse_vcxproj(vx)}
    out9 = V.lib_checks(_LCtx(os.path.join(work, "lib"), ["lib/Win32/vendor.lib", "lib/x64/vendor.lib"]), projects)
    md9 = open(os.path.join(work, "lib", "out", "lib_check.md"), encoding="utf-8").read()
    check("9: 같은 이름의 lib/Win32/vendor.lib, lib/x64/vendor.lib 를 라이브러리 폴더($(Platform))로 풀어 각 구성에만 연결(플랫폼 충돌 없음)",
          not any("다른 플랫폼" in x["item"] for x in out9) and "P/P.vcxproj Release\\|Win32" in md9 and "P/P.vcxproj Release\\|x64" in md9)
    fake["/directives"] = lambda p: ('/FAILIFMISMATCH:"_MSC_VER=1930"\n/FAILIFMISMATCH:"RuntimeLibrary=MD_DynamicRelease"\n'
                                     '/FAILIFMISMATCH:"_MSC_VER=1930"\n/FAILIFMISMATCH:"RuntimeLibrary=MT_StaticRelease"\n')
    out10 = [x["item"] for x in V.lib_checks(_LCtx(os.path.join(work, "lib"), ["lib/Win32/vendor.lib"]), projects)]
    check("10: /MD 와 /MT 객체가 섞인 .lib 를 '런타임이 섞인 .lib' 로 내고 /MD 구성과의 대조에도 올림",
          any("런타임이 섞인 .lib(/MT, /MD)" in i for i in out10) and any("쓰는 구성은 /MD" in i for i in out10))
    fake["/directives"] = lambda p: '/DEFAULTLIB:"LIBCMT"\n'
    fake["/symbols"] = lambda p: "COFF SYMBOL TABLE\n001 00000000 UNDEF notype () External | _sprintf\n001 00000001 ABS notype Static | @feat.00\n"
    o10 = [x["item"] for x in V.lib_checks(_LCtx(os.path.join(work, "lib"), ["lib/Win32/vendor.lib"], to_vs="2010"), projects)]
    o15 = [x["item"] for x in V.lib_checks(_LCtx(os.path.join(work, "lib"), ["lib/Win32/vendor.lib"], to_vs="2015"), projects)]
    check("11: 옛 printf 기호(_sprintf)는 대상 VS2015 이상에서만 legacy_stdio_definitions 안내(VS2010 대상이면 내지 않음)",
          not any("옛 printf" in i for i in o10) and any("옛 printf" in i for i in o15))
finally:
    V._dumpbin_run = keep_db
# 12. 보통의 .vcxproj 구조
vx12 = ('<Project><ItemGroup><ProjectConfiguration Include="Debug|Win32"/></ItemGroup>'
        '<ItemDefinitionGroup Condition="\'$(Configuration)|$(Platform)\'==\'Debug|Win32\'"><ClCompile><Optimization>Disabled</Optimization></ClCompile>'
        '<Link><OutputFile>$(OutDir)Other.exe</OutputFile><AdditionalOptions>/OPT:NOWIN98 %(AdditionalOptions)</AdditionalOptions></Link>'
        '<PostBuildEvent><Command>copy $(InputName).dll x</Command></PostBuildEvent></ItemDefinitionGroup></Project>')
items12 = [x["item"] for x in V.project_checks({"P/Mine.vcxproj": V.parse_vcxproj(vx12)}, V.build_env(argparse.Namespace(from_vs="2008", to_vs="2022")))]
check("12: <ClCompile> 의 형제인 <Link>·<PostBuildEvent> 를 읽어 /OPT:NOWIN98, 출력 이름(MSB8012), $(InputName) 점검이 나옴",
      any("/OPT:NOWIN98" in i for i in items12) and any("출력 파일 이름(Other)" in i for i in items12) and any("$(InputName)" in i for i in items12))

# ---------------------------------------------------------------- 2·3·4·13: 원본 컴파일 오류(흉내 낸 Windows)
pkg = os.path.join(work, "PKG166")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), "#include <stdio.h>\nvoid f()\n{\n    static x = 0;\n}\nvoid g()\n{\n    static x = 0;\n}\n".replace("\n", "\r\n").encode("cp949"))
for n in ("B.cpp", "C.cpp"):
    V.write_bytes(os.path.join(pkg, "Src", n), b"int f() { return 0; }\r\n")
mode = {"fix": "partial", "merged_fail": False, "seen": 0}
lock = threading.Lock()


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 'static x' 로 시작하는 줄은 C4430(같은 메시지). 결과본(work/merged)을 못 컴파일하게 할 수 있다"""
    if mode["merged_fail"] and os.sep + "merged" + os.sep in src_abs:
        return False, [], "개발자 환경 없음"
    diags = [{"file": src_abs, "line": no, "kind": "error", "code": "C4430", "msg": "형식 지정자가 없습니다."}
             for no, line in enumerate(open(src_abs, encoding="cp949").read().replace("\r\n", "\n").split("\n"), 1) if line.strip().startswith("static x")]
    return True, diags, "\n".join("%s(%d): error C4430" % (d["file"], d["line"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM. partial: 첫 줄만 고치고 둘째 줄은 공백만 바꿔(여전히 오류) 고쳤다고 답함. good: 둘 다 고침"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks = []
        ls = code.split("\n")
        for i, l in enumerate(ls):
            if l.strip().startswith("static x") and i >= 2:
                with lock:
                    mode["seen"] += 1
                    first = mode["seen"] == 1
                new = l.replace("static x", "static int x") if (mode["fix"] == "good" or first) else l.replace("static x", "static x ")
                blocks.append("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % ("\n".join(ls[i - 2:i + 1]), "\n".join(ls[i - 2:i] + [new])))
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
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: ""


def run(limit=None, again=False):
    """흉내 낸 환경에서 끝까지 돌린다. again: 끝난 뒤 메모리의 원본 진단을 지우고 다시 보기를 다시 한다(재처리와 같은 상태)"""
    mode["seen"] = 0
    ctx = V._make_ctx(V._selftest_ns(work, pkg, url, scope="all"))
    if limit is not None:
        ctx.cfg["limits"]["build_error_files"] = limit
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        if again:
            ctx.store.x("UPDATE issues SET status='fixed', note='' WHERE rule_id='R-T3-BUILD-ERR'")
            ctx.store.commit()
            ctx.build_errors, ctx.build_err_counts = None, {}
            V.build_error_recheck(ctx)
        rows = [dict(r) for r in ctx.store.q("SELECT path, rule_id, line, status, note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")]
        meta = ctx.store.get_meta("build_errors", {})
    finally:
        ctx.store.close()
        V._SINK.close()
    rd = lambda *p: open(os.path.join(ctx.run_dir, "out", *p), encoding="utf-8").read() if os.path.isfile(os.path.join(ctx.run_dir, "out", *p)) else ""
    return rows, meta, rd


try:
    rows2, meta2, rd2 = run()
    left2 = [r for r in rows2 if r["line"] == 8]                # 둘째 곳(고쳐지지 않은 곳)
    check("2: 같은 오류 2곳 가운데 1곳만 고쳐지면 남은 곳을 고친 것으로 두지 않음(0.16.8: 자리로 가려 남은 곳만 수동 검토)",
          len(rows2) == 2 and len(left2) == 1 and left2[0]["status"] == "manual" and "남음" in (left2[0]["note"] or ""))
    mode.update(fix="good", merged_fail=True)
    rows3, meta3, rd3 = run()
    check("3: 고친 뒤 다시 컴파일하지 못하면 '재확인 못함' 을 이슈와 build_errors.md 에 남김",
          rows3 and all("재확인 못함" in (r["note"] or "") for r in rows3) and "재확인하지 못한 수정" in rd3("build_errors.md"))
    mode.update(fix="partial", merged_fail=False)
    rows4, meta4, rd4 = run(again=True)
    check("4: 메모리의 원본 진단이 없어도(재처리) 저장소의 원본 진단으로 다시 보기를 함",
          len(rows4) == 2 and all(r["status"] == "manual" for r in rows4))
    mode.update(fix="good")
    rows13, meta13, rd13 = run(limit=1)
    md13 = rd13("build_errors.md")
    check("13: 번역 단위 3개에 상한 1 이면 '일부만 검사' 로 적고 대상·검사·미검사 수를 구분(전체 완료로 적지 않음)",
          "일부만 검사(상한 1)" in md13 and "대상 번역 단위 3개" in md13 and "검사하지 않은 것 2개" in md13
          and meta13.get("skipped") == 2 and meta13.get("state", "").startswith("일부만"))
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
