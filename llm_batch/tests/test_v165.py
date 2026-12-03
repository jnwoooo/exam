"""0.16.5: 2026-12-03 재리뷰 14건의 재현을 그대로 시험한다. 문서 76.
사용: python test_v165.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


def err(**kw):
    """build_env 의 입력 오류 글(없으면 "")"""
    try:
        env(**kw)
        return ""
    except V.UserInputError as e:
        return str(e)


def hits(rid, code, e, name="t.cpp"):
    """규칙의 탐지 결과: (잡힌 글, 바꿀 글)"""
    d = V.make_doc(name, code.encode("utf-8"))
    return [(d.text[h["start"]:h["end"]], h.get("after")) for h in V.rule_hits(R[rid], d, e)]


def apply(rid, code, e):
    """규칙의 치환을 적용한 글"""
    d = V.make_doc("t.cpp", code.encode("utf-8"))
    out, last = [], 0
    for h in sorted(V.rule_hits(R[rid], d, e), key=lambda h: h["start"]):
        out.append(d.text[last:h["start"]] + h.get("after", d.text[h["start"]:h["end"]]))
        last = h["end"]
    return "".join(out) + d.text[last:]


check("판 0.16.5 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 5))
# 1. 제거 조건이 표준 전환 조건까지 막지 않음
e1 = env(from_vs="2022", to_vs="2026", from_cpp="c++14", to_cpp="c++17", to_msvc="14.50")
check("1: VS2022/C++14 -> VS2026/MSVC 14.50/C++17 에서 tr1 치환(R-T1-TR1-NAMESPACE)이 C++17 전환으로 켜짐",
      V.rule_state(R["R-T1-TR1-NAMESPACE"], e1)[0] and "std::shared_ptr" in apply("R-T1-TR1-NAMESPACE", "std::tr1::shared_ptr<int> p;", e1))
# 2. 같은 표준의 컴파일러 업데이트
e2 = env(from_vs="2019", to_vs="2022", from_cpp="c++17", to_cpp="c++17", to_msvc="14.38", scope="warn")
e2b = env(from_vs="2019", to_vs="2022", from_cpp="c++17", to_cpp="c++17", to_msvc="14.36", scope="warn")
check("2: VS2019/C++17 -> VS2022 14.38/C++17: STL4043 설정 안내와 수동 짝이 켜짐(14.36 이면 꺼짐)",
      V.rule_state(R["R-T0-STDEXT-ARR-ITERS"], e2)[0] and V.rule_state(R["R-T3-STDEXT-ARR-ITERS-FIX"], e2)[0]
      and not V.rule_state(R["R-T0-STDEXT-ARR-ITERS"], e2b)[0])
# 3. 업데이트별 표준 지원
check("3: --to-msvc 14.10 --to-cpp c++17, 14.20 + c++20 은 입력 오류. 14.11, 14.29 는 받음",
      "14.11" in err(from_vs="2008", to_vs="2017", to_msvc="14.10", to_cpp="c++17") and err(from_vs="2008", to_vs="2017", to_msvc="14.11", to_cpp="c++17") == ""
      and "14.29" in err(from_vs="2008", to_vs="2019", to_msvc="14.20", to_cpp="c++20") and err(from_vs="2008", to_vs="2019", to_msvc="14.29", to_cpp="c++20") == "")
# 4. _MSC_VER 분기
src4 = "#if _MSC_VER == 1943\nint a;\n#endif\n"
e4 = env(from_vs="2008", to_vs="2022", to_msvc="14.38")
check("4: --to-msvc 14.38 이면 _MSC_VER == 1943 은 거짓으로 확정(원본도 거짓이라 탐지 없음). 판을 모르면 '업데이트에 따라 다름'",
      hits("R-T3-MSC-VER-BRANCH", src4, e4) == [] and any("업데이트에 따라 다름" in V.rule_hits(R["R-T3-MSC-VER-BRANCH"], V.make_doc("t.cpp", src4.encode()),
                                                                                         env(from_vs="2008", to_vs="2022"))[0]["detail"] for _ in [0]))
# 5. MFC 근거
e5 = env(from_vs="2008", to_vs="2022")
plain = "class Plain { void OnTimer(UINT id); };\nvoid Plain::OnTimer(UINT id) {}\n"
mfc = "class CMy : public CDialog { afx_msg void OnTimer(UINT id); };\nvoid CMy::OnTimer(UINT id) {}\n"
check("5: 일반 클래스 Plain::OnTimer(UINT) 는 바꾸지 않고, MFC 클래스(CDialog 상속)는 선언과 정의를 함께 UINT_PTR 로",
      apply("R-T1-MFC-ONTIMER", plain, e5) == plain and apply("R-T1-MFC-ONTIMER", mfc, e5).count("UINT_PTR") == 2)
check("5: MFC 파일(afx 헤더)인데 MFC 클래스인지 모르는 것은 수동 검토(R-T3-MFC-SIG-CHECK), MFC 를 쓰지 않는 파일은 아무것도 내지 않음",
      len(hits("R-T3-MFC-SIG-CHECK", "#include <afxwin.h>\n" + plain, e5)) == 2 and hits("R-T3-MFC-SIG-CHECK", plain, e5) == [])
# 6. std::iterator 와 이미 있는 별칭
e6 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
it6 = apply("R-T2-ITERATOR-BASE", "struct I : std::iterator<std::forward_iterator_tag, int> { using value_type = long; };", e6)
check("6: 이미 using value_type 이 있으면 typedef int value_type 을 넣지 않음(나머지 넷만)",
      "typedef int value_type" not in it6 and "using value_type = long" in it6 and "typedef std::forward_iterator_tag iterator_category" in it6)
check("6: 본문이 std::iterator 를 형식으로 쓰면 바꾸지 않음",
      all("after" not in h for h in V.rule_hits(R["R-T2-ITERATOR-BASE"], V.make_doc("t.cpp", b"struct J : std::iterator<std::forward_iterator_tag, int> { typedef std::iterator<std::forward_iterator_tag, int> base; };"), e6)))   # (0.16.15) 보류(수동 검토)로 낸다


# 7. 끈 자동 수정 규칙
class _RC:
    """규칙 목록만 가진 실행 맥락"""
    def __init__(self, rules):
        self.rules = rules


keep_ctx = V._DET.get("ctx")
try:
    V._DET["ctx"] = _RC([r for r in V.RULES if r["id"] != "R-T1-UNCAUGHT-EXC"])
    h7 = hits("R-T3-STD17-DEPRECATED-FIX", "bool b = std::uncaught_exception();", e6)
    V._DET["ctx"] = _RC(list(V.RULES))
    h7b = hits("R-T3-STD17-DEPRECATED-FIX", "bool b = std::uncaught_exception();", e6)
finally:
    V._DET["ctx"] = keep_ctx
check("7: 자동 수정 규칙(R-T1-UNCAUGHT-EXC)을 이번 실행에서 끄면 수동 짝의 탐지가 남음(켜져 있으면 빠짐)", len(h7) == 1 and h7b == [])

# 11. 헤더 전처리: conform, other, 매핑에 없는 STL
class _St:
    """메타만 받는 저장소"""
    def __init__(self):
        self.meta = {}

    def set_meta(self, k, v):
        self.meta[k] = v


class _SCtx:
    """scan_deprecations 가 쓰는 것만 가진 실행 맥락"""
    def __init__(self, base):
        self.base, self.cfg, self.tools = base, {"limits": {}}, {"cl_in_path": "cl"}
        self.env = env(from_vs="2008", to_vs="2022", to_cpp="c++17")
        self.store = _St()
        self.rules = [dict(r) for r in V.RULES]
        self.rule_by_id = {r["id"]: r for r in self.rules}

    def p(self, *a):
        return os.path.join(self.base, *a)


PP = ('__declspec(deprecated("For ISO C conformance use _zzconf instead.")) int __cdecl zzconf(int);\n'   # 계열 판정: 아래 문구로 conform
      '__declspec(deprecated("to conform with the ISO C standard, use _zzc2")) int __cdecl zzc2(int);\n'
      '__declspec(deprecated("something else entirely")) int __cdecl zzother(int);\n'
      'struct [[deprecated("warning STL4998: std::zzstl is going away")]] zzstl { };\n')
keep = (V._depscan_supported, V._depscan_run, V.get_vs_env)
V._depscan_supported = lambda ctx: True
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V._depscan_run = lambda cmd, e, cwd: (0, PP, "")
try:
    c11 = _SCtx(os.path.join(work, "scan"))
    os.makedirs(c11.p("out"))
    V.scan_deprecations(c11)
    r11 = c11.rule_by_id["R-T3-DEPSCAN-NEW"]
    d11 = V.make_doc("t.cpp", b"int a = zzc2(1) + zzother(2); std::zzstl s;")
    got = [d11.text[h["start"]:h["end"]] for h in V.rule_hits(r11, d11, c11.env)]
finally:
    V._depscan_supported, V._depscan_run, V.get_vs_env = keep
check("11: conform·other 계열과 매핑에 없는 STL 이름도 수동 검토 규칙(R-T3-DEPSCAN-NEW)이 실제 호출·사용을 잡음",
      any("zzc2" in g for g in got) and any("zzother" in g for g in got) and any("zzstl" in g for g in got))
# 12. .lib 판
check("12: _MSC_VER 1944 는 VS2022, 1929 는 VS2019, 1950 은 VS2026, 1912 는 VS2017",
      [V.lib_facts('/FAILIFMISMATCH:"_MSC_VER=%s"' % v, "")["msc_vs"] for v in ("1944", "1929", "1950", "1912")] == [2022, 2019, 2026, 2017])
fc = V.lib_facts('/DEFAULTLIB:"MSVCRT"', "COFF SYMBOL TABLE\n001 00000000 SECT1 notype () External | _cfunc\n")
check("12: 툴셋 기록이 없어도 C 이름뿐이면 옛 판으로 단정하지 않음(cpp=False)", fc["msc_vs"] is None and fc["cpp"] is False)


# 13. .lib 대조는 쓰는 프로젝트·구성만, machine, 상한 고지
class _LSt:
    """files 표만 흉내 내는 저장소"""
    def __init__(self, paths):
        self.paths = paths

    def q(self, sql, *a):
        return [{"path": p} for p in self.paths]


class _LCtx:
    """lib_checks 가 쓰는 것만 가진 실행 맥락"""
    def __init__(self, base, paths, lim=60):
        self.base, self.package = base, base
        self.cfg, self.tools = {"limits": {"lib_check": lim}}, {"cl_in_path": "cl"}
        self.env = env(from_vs="2008", to_vs="2022")
        self.store = _LSt(paths)

    def p(self, *a):
        return os.path.join(self.base, *a)


DIR_MT = '/FAILIFMISMATCH:"_MSC_VER=1930"\n/FAILIFMISMATCH:"RuntimeLibrary=MT_StaticRelease"\n'
keep_db = V._dumpbin_run
V._dumpbin_run = lambda tools, args, timeout=120: {"/directives": DIR_MT, "/symbols": "COFF SYMBOL TABLE\n",
                                                   "/headers": "             8664 machine (x64)\n"}[args[0]]
try:
    os.makedirs(os.path.join(work, "lib", "out"))
    projects = {"A/A.vcxproj": {"configs": [{"name": "Release|Win32", "runtime": "2", "libs": ["x.lib"], "cl": {}}]},
                "B/B.vcxproj": {"configs": [{"name": "Release|Win32", "runtime": "0", "libs": [], "cl": {}}]}}
    out13 = V.lib_checks(_LCtx(os.path.join(work, "lib"), ["L/x.lib", "L/y.lib"], lim=1), projects)
    items = [x["item"] for x in out13]
finally:
    V._dumpbin_run = keep_db
check("13: 쓰는 구성(A /MD)과 견줘 /MT .lib 의 불일치를 냄(무관한 B 의 /MT 에 가려지지 않음)",
      any("런타임 /MT 로 만든 .lib(쓰는 구성은 /MD)" in i for i in items))
check("13: x64 .lib 를 Win32 구성이 쓰면 LNK1112, 상한을 넘은 .lib 수를 알림",
      any("x64 용 .lib 를 다른 플랫폼 구성이 씀" in i for i in items) and any("검사하지 않은 .lib 1개" in i for i in items))
# 14. 대상 VS 조건과 재배포 안내
pr = {"configs": [{"name": "D|Win32", "cl": {}, "cl_opts": "/Gm", "runtime": "2"}], "files": [], "name": "P", "rules_files": []}
i10 = [x["item"] for x in V.project_checks({"P/P.vcproj": pr}, V.build_env(argparse.Namespace(from_vs="2008", to_vs="2010")))]
i19 = [x["item"] for x in V.project_checks({"P/P.vcproj": pr}, V.build_env(argparse.Namespace(from_vs="2008", to_vs="2019")))]
check("14: 추가 옵션의 /Gm 은 대상 VS2019 이상에서만(VS2010 대상이면 내지 않음)",
      not any("/Gm" in i for i in i10) and any("/Gm" in i for i in i19))
r14 = V.redist_checks(work, ["bin/msvcr100.dll", "bin/msvcr90.dll"], 2010)
check("14: 대상 VS2010 이면 msvcr100 은 내지 않고 msvcr90 만, 안내는 외부 구성 요소면 함께 배포",
      [x["item"] for x in r14] == ["옛 재배포 파일(bin/msvcr90.dll, VS2008 런타임)"] and "함께 배포" in r14[0]["note"])

# ---------------------------------------------------------------- 8·9·10: 원본 컴파일 오류(흉내 낸 Windows)
pkg = os.path.join(work, "PKG165")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), ("#include \"A.h\"\n#include <string.h>\nstatic x = 0;\n"
                                                  "void f(char* buf) { strcpy(buf, missing_symbol); }\n").replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "A.h"), "#pragma once\nstatic hx = 0;\n".replace("\n", "\r\n").encode("cp949"))
mode = {"cl_ok": True, "fix": "good"}
lock = threading.Lock()


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 'static x'·'static hx' 줄은 C4430, missing_symbol 은 C2065. 따옴표 include 는 같은 폴더, 그다음 /I 폴더에서 찾는다"""
    if not mode["cl_ok"]:
        return False, [], "개발자 환경 없음"
    diags = []

    def scan(path):
        for no, line in enumerate(open(path, encoding="cp949").read().replace("\r\n", "\n").split("\n"), 1):
            if re.match(r"static (x|hx) =", line):
                diags.append({"file": path, "line": no, "kind": "error", "code": "C4430", "msg": "형식 지정자가 없습니다."})
            if "missing_symbol" in line:
                diags.append({"file": path, "line": no, "kind": "error", "code": "C2065", "msg": "'missing_symbol': 선언되지 않은 식별자입니다."})
            mm = re.match(r'#include "([^"]+)"', line)
            if mm:
                for dd in [os.path.dirname(path)] + [f[2:] for f in flags if f.startswith("/I")]:
                    cand = os.path.join(dd, mm.group(1))
                    if os.path.isfile(cand):
                        scan(cand)
                        break
    scan(src_abs)
    return True, diags, "\n".join("%s(%d): error %s: %s" % (d["file"], d["line"], d["code"], d["msg"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM. good: static 줄에 int 를 넣음. bad: 원본 줄 앞에 주석 10줄을 넣어 오류를 옮기고, 헤더 줄은 주석만 붙임"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks = []
        for l in code.split("\n"):
            if re.match(r"static (x|hx) =", l):
                new = l.replace("static ", "static int ") if mode["fix"] == "good" else (
                    "\n".join(["// 옮김"] * 10 + [l]) if "hx" not in l else l + " // 고침")
                blocks.append("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (l, new))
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


def run():
    """흉내 낸 환경에서 끝까지 돌린다"""
    ctx = V._make_ctx(V._selftest_ns(work, pkg, url, scope="all", to_cpp="c++17"))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        rows = [dict(r) for r in ctx.store.q("SELECT path, rule_id, line, status, note FROM issues")]
        meta = ctx.store.get_meta("build_errors", {})
    finally:
        ctx.store.close()
        V._SINK.close()
    rd = lambda *p: open(os.path.join(ctx.run_dir, "out", *p), encoding="utf-8").read() if os.path.isfile(os.path.join(ctx.run_dir, "out", *p)) else ""
    return rows, meta, rd


try:
    mode.update(cl_ok=False)
    keep_smoke = V.smoke_test_compiler
    rows8, meta8, rd8 = run()
    check("8: 원본을 컴파일하지 못하면(ran=False) '오류 없음' 이 아니라 실패로 적고 메타에 failed 를 남김",
          "실패(컴파일하지 못함)" in rd8("build_errors.md") and "오류 없음" not in rd8("build_errors.md") and meta8.get("failed", 0) >= 1)
    mode.update(cl_ok=True, fix="good")
    rows9, meta9, rd9 = run()
    check("9: 보안 CRT 설정 안내(T0)가 있는 줄의 별개 C2065 도 sLLM 에 보냄",
          any(r["rule_id"] == "R-T3-BUILD-ERR" and r["path"] == "Src/A.cpp" and r["line"] == 4 for r in rows9))
    check("10: 헤더의 오류(C4430)도 잡아 고치고, 다시 컴파일해 없어졌으면 고친 것으로 둠",
          any(r["rule_id"] == "R-T3-BUILD-ERR" and r["path"] == "Src/A.h" and r["status"] == "fixed" for r in rows9))
    mode.update(fix="bad")
    rows10, meta10, rd10 = run()
    check("10: 고친 뒤 오류가 10줄 아래로 옮겨져 남으면 수동 검토로 돌림(줄 번호 ±3 이 아니라 같은 오류의 건수로 봄)",
          any(r["rule_id"] == "R-T3-BUILD-ERR" and r["path"] == "Src/A.cpp" and r["line"] == 3 and r["status"] == "manual"
              and "같은 오류(C4430)" in (r["note"] or "") for r in rows10))
    check("10: 헤더 이슈도 그 번역 단위를 결과본으로 다시 컴파일해, 남았으면 수동 검토로 돌림",
          any(r["rule_id"] == "R-T3-BUILD-ERR" and r["path"] == "Src/A.h" and r["status"] == "manual" for r in rows10)
          and "고친 뒤에도 남은 오류" in rd10("build_errors.md"))
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
