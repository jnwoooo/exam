"""0.16.7: 2026-12-03 세 번째 재검토 11건의 재현을 그대로 시험한다. 문서 78.
사용: python test_v167.py <vupdate.py 가 있는 폴더> <작업 폴더>
컴파일러(cl), dumpbin, sLLM 은 흉내 낸다."""
import argparse, json, os, re, shutil, sys, threading, types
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


def env_err(**kw):
    """build_env 의 입력 오류 글(없으면 '')"""
    try:
        V.build_env(argparse.Namespace(**kw))
        return ""
    except V.UserInputError as ex:
        return str(ex)


def apply(rid, code, e):
    """규칙의 치환을 적용한 글"""
    d = V.make_doc("t.cpp", code.encode("utf-8"))
    out, last = [], 0
    for h in sorted(V.rule_hits(R[rid], d, e), key=lambda h: h["start"]):
        out.append(d.text[last:h["start"]] + h.get("after", d.text[h["start"]:h["end"]]))
        last = h["end"]
    return "".join(out) + d.text[last:]


check("판 0.16.7 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 7))

# ---------------------------------------------------------------- 1. 재처리의 규칙 선택 순서
class _Stop(Exception):
    """재처리 준비만 보고 멈춘다"""


class _RSt:
    """재처리가 읽는 저장소 값만 흉내 낸다"""
    meta = {"tools": {"cl_modern": "fake-cl.exe"}, "grade": "나", "msvc": {},
            "deprecation_scan_pats": {"R-T3-DEPSCAN-NEW": r"(?<![\w.>:])(?:old_api_x)\s*\("}}

    def get_meta(self, k, d=None):
        return self.meta.get(k, d)

    def set_meta(self, k, v):
        self.meta[k] = v


ctx1 = types.SimpleNamespace(store=_RSt(), retry={"base": "x"}, opts={}, exceptions={}, rules=[],
                             env=env(from_vs="2008", to_vs="2022", scope="all"), rule_by_id={r["id"]: r for r in V.RULES})
seen1 = {}
keep_rs = V.reselect_rules


def _cap(ctx):
    """진짜 규칙 다시 고르기를 하고, 그때의 값을 적은 뒤 멈춘다"""
    seen1["cl_ok"] = ctx.env.get("cl_ok")
    keep_rs(ctx)
    seen1["on"] = [r["id"] for r in ctx.rules]
    seen1["pat"] = ctx.rule_by_id["R-T3-DEPSCAN-NEW"].get("pattern", "")
    raise _Stop()


V.reselect_rules = _cap
try:
    V.run_pipeline(ctx1, [s for s, _n in V.STAGES])
except _Stop:
    pass
finally:
    V.reselect_rules = keep_rs
check("1: 재처리는 컴파일 검사 가능(cl_ok)을 먼저 정하고 규칙을 고름(R-T3-BUILD-ERR 이 켜짐). 기준 실행의 헤더 전처리 패턴도 다시 넣음",
      seen1.get("cl_ok") is True and "R-T3-BUILD-ERR" in seen1.get("on", []) and "old_api_x" in seen1.get("pat", ""))

# ---------------------------------------------------------------- 2. 같은 VS2026 안의 제거 시점
e2 = env(from_vs="2026", to_vs="2026", from_msvc="14.50", to_msvc="14.51", to_cpp="c++14")
rem = [r for r in V.RULES if str((r.get("when") or {}).get("removed")) == "2026"]
e2b = env(from_vs="2026", to_vs="2026", from_msvc="14.51", to_msvc="14.52", to_cpp="c++14")
check("2: VS2026 14.50 -> 14.51(C++14 그대로)에서 제거 규칙(tr1, hash_map, experimental/filesystem, stdext)이 모두 켜지고 1단계. 14.51 -> 14.52 에서는 꺼짐",
      len(rem) >= 5 and all(V.rule_state(r, e2)[0] for r in rem) and all(V.rule_level(r, e2) == 1 for r in rem)
      and not any(V.rule_state(r, e2b)[0] for r in rem))

# ---------------------------------------------------------------- 3. 컴파일러가 오류로 끝남
keep3 = (V.get_vs_env, V.subprocess.run)
res3 = {}
try:
    V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
    for tag, rc, out in (("cmd", 2, b"cl : Command line error D8021 : invalid numeric argument '/Wx'\r\n"),
                         ("src", 2, b"c1xx: fatal error C1083: Cannot open source file: 'x.cpp': No such file or directory\r\n"),
                         ("ok", 0, b"x.cpp\r\n"), ("err", 2, b"x.cpp(3): error C2065: 'y': undeclared identifier\r\n")):
        V.subprocess.run = lambda *a, rc=rc, out=out, **k: types.SimpleNamespace(returncode=rc, stdout=out, stderr=b"")
        res3[tag] = V.run_cl_syntax({"cl_modern": "cl"}, os.path.join(work, "x.cpp"), work, [], 10)
finally:
    V.get_vs_env, V.subprocess.run = keep3
check("3: 종료 코드가 0 이 아닌데 위치 있는 오류 줄이 없으면(D8021, c1xx C1083) '실행 못함'. 보통의 결과와 위치 있는 오류는 그대로",
      res3["cmd"][0] is False and "D8021" in res3["cmd"][2] and res3["src"][0] is False and "C1083" in res3["src"][2]
      and res3["ok"][0] is True and res3["ok"][1] == [] and res3["err"][0] is True and res3["err"][1][0]["code"] == "C2065")

# ---------------------------------------------------------------- 5·6·7. MFC, iterator
e5 = env(from_vs="2008", to_vs="2022")
src5 = ("namespace UI { class Wnd : public CWnd { }; }\n"
        "class P : public UI::Wnd { void OnTimer(UINT id); };\n"
        "namespace Data { class CView { }; }\n"
        "class Q : public Data::CView { void OnTimer(UINT id); };\n"
        "class X : public Ext::CView { void OnTimer(UINT id); };\n")
out5 = apply("R-T1-MFC-ONTIMER", src5, e5)
check("5: 기반 클래스의 한정명을 씀. UI::Wnd(CWnd 상속)를 상속한 P 는 고치고, 이름만 같은 Data::CView·Ext::CView 를 상속한 Q·X 는 그대로",
      "class P : public UI::Wnd { void OnTimer(UINT_PTR id); };" in out5
      and "class Q : public Data::CView { void OnTimer(UINT id); };" in out5 and "class X : public Ext::CView { void OnTimer(UINT id); };" in out5)
src6 = ("class W : public CWnd { afx_msg void OnTimer(UINT n); };\nclass P { void OnTimer(UINT n); };\n"
        "void W::OnTimer(UINT n){} void P::OnTimer(UINT n){}\n")
out6 = apply("R-T1-MFC-ONTIMER", src6, e5)
check("6: 같은 줄의 'void W::OnTimer(){} void P::OnTimer(){}' 에서 W 의 것만 고치고 P 의 것은 그대로(앞 함수의 W:: 를 쓰지 않음)",
      "void W::OnTimer(UINT_PTR n){} void P::OnTimer(UINT n){}" in out6 and "class P { void OnTimer(UINT n); };" in out6)
e7 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
in_body = "struct I : std::iterator<std::forward_iterator_tag, int> { void f() { std::iterator<std::forward_iterator_tag, int>* b = this; } };"
out_cls = ("struct J : std::iterator<std::forward_iterator_tag, int> { void g(); };\n"
           "void J::g() { std::iterator<std::forward_iterator_tag, int>* b = this; }\n")
plain = "struct K : std::iterator<std::forward_iterator_tag, int> { struct N { using value_type = long; }; };"
check("7: 멤버 함수 본문이나 같은 파일의 클래스 밖에서 기반 형식(std::iterator<…>)을 쓰면 상속을 없애지 않음. 쓰지 않으면 그대로 바꿈(중첩 별칭은 무시)",
      apply("R-T2-ITERATOR-BASE", in_body, e7) == in_body and apply("R-T2-ITERATOR-BASE", out_cls, e7) == out_cls
      and "typedef int value_type;" in apply("R-T2-ITERATOR-BASE", plain, e7))

# ---------------------------------------------------------------- 8. $(SolutionDir)
pr8 = {"App/App.vcxproj": {"configs": [{"name": "Release|Win32", "libs": ["$(SolutionDir)lib\\x.lib"], "libdirs": []}]}}
pd8 = {"App/App.vcxproj": {"configs": [{"name": "Release|Win32", "libs": ["$(ProjectDir)lib\\x.lib"], "libdirs": []}]}}
libs8 = ["lib/x.lib", "App/lib/x.lib"]
u8, _n8 = V._lib_users(pr8, libs8, {"app/app.vcxproj": [""]})
u8b, n8b = V._lib_users(pr8, libs8, {})
u8c, _n8c = V._lib_users(pd8, libs8, {"app/app.vcxproj": [""]})
u8d, n8d = V._lib_users(pr8, ["App/lib/x.lib", "Other/x.lib"], {"app/app.vcxproj": [""]})
check("8: $(SolutionDir) 는 .sln 폴더(루트의 lib/x.lib)로, $(ProjectDir) 는 프로젝트 폴더로 풂. .sln 을 모르는데 후보가 둘 다 있으면 연결하지 않음. 푼 경로에 없으면 같은 이름의 다른 파일과 잇지 않음",
      list(u8) == ["lib/x.lib"] and not u8b and "x.lib" in n8b and list(u8c) == ["app/lib/x.lib"] and not u8d and "x.lib" in n8d)

# ---------------------------------------------------------------- 9. x64 의 옛 stdio 기호
sy64 = "COFF SYMBOL TABLE\n008 00000000 UNDEF notype () External | sprintf\n009 00000000 UNDEF notype External | __imp_fprintf\n"
sy86 = "COFF SYMBOL TABLE\n008 00000000 UNDEF notype () External | _sprintf\n009 00000000 UNDEF notype () External | sprintf\n"


class _LSt:
    """files 표만 흉내 내는 저장소"""
    def __init__(self, paths):
        self.paths = paths

    def q(self, sql, *a):
        return [{"path": p} for p in self.paths if ".sln" not in sql or p.lower().endswith(".sln")]   # (0.16.7) .sln 조회는 .sln 만


class _LCtx:
    """lib_checks 가 쓰는 것만 가진 실행 맥락"""
    def __init__(self, base, paths):
        self.base, self.package = base, base
        self.cfg, self.tools = {"limits": {"lib_check": 60}}, {"cl_in_path": "cl"}
        self.env = env(from_vs="2008", to_vs="2022")
        self.store = _LSt(paths)

    def p(self, *a):
        return os.path.join(self.base, *a)


keep_db = V._dumpbin_run
fake = {"/directives": lambda p: '/DEFAULTLIB:"LIBCMT"\n', "/symbols": lambda p: sy64, "/headers": lambda p: "  machine (x64)\n"}
V._dumpbin_run = lambda tools, args, timeout=120: fake[args[0]](args[-1])
try:
    os.makedirs(os.path.join(work, "lib9", "out"))
    o9 = [x["item"] for x in V.lib_checks(_LCtx(os.path.join(work, "lib9"), ["v64.lib"]), {})]
finally:
    V._dumpbin_run = keep_db
check("9: x64 의 장식 없는 sprintf, __imp_fprintf 를 옛 printf 기호로 잡음. x86 은 _sprintf 만(장식 없는 이름은 x86 의 C 이름이 아님)",
      V.lib_facts("", sy64, "x64")["legacy_stdio"] == ["__imp_fprintf", "sprintf"] and V.lib_facts("", sy86, "x86")["legacy_stdio"] == ["_sprintf"]
      and any("옛 printf" in i for i in o9))

# ---------------------------------------------------------------- 10. deprecated 수집기의 선언 이름
t10 = ('template<class T> struct [[deprecated("warning STL4999: old")]] old_trait : std::true_type {};\n'
       'template<class F> struct [[deprecated("warning STL4998: x")]] result_of<F(int)> : base<F> {};\n'
       'using alias_t [[deprecated("warning STL4996: z")]] = int;\n'
       '[[deprecated("warning STL4995: w"), nodiscard]] std::pair<int,int> make_old(int);\n'
       '__declspec(deprecated("This function or variable may be unsafe.")) char* __cdecl strcpy(char* d, const char* s);\n'
       '[[deprecated("warning STL4991: fp2")]] typedef void (__cdecl *old_fp2)(int);\n')
f10 = V.parse_deprecations(t10)
check("10: 클래스 머리는 키워드 다음 이름(old_trait, result_of. true_type·F 가 아님), using·함수·typedef 함수 포인터도 그 이름",
      list(f10["stl"]) == ["old_trait", "result_of", "alias_t", "make_old", "old_fp2"] and list(f10["secure"]) == ["strcpy"])

# ---------------------------------------------------------------- 11. --from-msvc 와 원본 표준
m11 = env_err(from_vs="2026", to_vs="2026", from_msvc="14.50", to_msvc="14.52", from_cpp="c++23", to_cpp="c++23")
m11b = env_err(from_vs="2026", to_vs="2026", from_msvc="14.52", to_msvc="14.53", from_cpp="c++23", to_cpp="c++23")
m11c = env_err(from_vs="2022", to_vs="2026", from_msvc="14.20", to_msvc="14.51")
check("11: 원본 c++23 을 --from-msvc 14.50 에서 막고(14.52 부터) 14.52 는 받음. 원본 범위 밖 판은 --from-msvc·원본 VS 로 알림",
      "--from-cpp" in m11 and "14.52" in m11 and m11b == "" and "--from-msvc 14.20" in m11c and "원본 VS 2022" in m11c)

# ---------------------------------------------------------------- 4. 여러 번역 단위의 헤더 오류(흉내 낸 Windows)
pkg = os.path.join(work, "PKG167")
V.write_bytes(os.path.join(pkg, "Src", "H.h"), b"#pragma once\r\n// shared\r\nstatic x = 0;\r\n")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), b'#include "H.h"\r\nint fa() { return 0; }\r\n')
V.write_bytes(os.path.join(pkg, "Src", "B.cpp"), b'#define STRICT_B 1\r\n#include "H.h"\r\nint fb() { return 0; }\r\n')
mode = {"b_rejects_fix": True}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 번역 단위가 include 한 H.h 의 'static x' 줄은 C4430. B.cpp 는 고친 'static int x' 도 같은 오류로 낸다(다른 설정의 번역 단위)"""
    tu = open(src_abs, encoding="cp949").read()
    h = os.path.join(os.path.dirname(src_abs), "H.h")
    if not os.path.isfile(h):
        h = os.path.join(pkg, "Src", "H.h")
    diags = []
    if '#include "H.h"' in tu:
        for no, line in enumerate(open(h, encoding="cp949").read().replace("\r\n", "\n").split("\n"), 1):
            bad = line.strip().startswith("static x") or (mode["b_rejects_fix"] and "STRICT_B" in tu and line.strip().startswith("static int x"))
            if bad:
                diags.append({"file": h, "line": no, "kind": "error", "code": "C4430", "msg": "형식 지정자가 없습니다."})
    return True, diags, "\n".join("%s(%d): error C4430" % (d["file"], d["line"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 'static x' 줄을 'static int x' 로 고친다"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks, ls = [], code.split("\n")
        for i, l in enumerate(ls):
            if l.strip().startswith("static x") and i >= 2:
                blocks.append("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % ("\n".join(ls[i - 2:i + 1]),
                                                                                "\n".join(ls[i - 2:i] + [l.replace("static x", "static int x")])))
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
    ctx = V._make_ctx(V._selftest_ns(work, pkg, url, scope="all"))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        rows = [dict(r) for r in ctx.store.q("SELECT path, line, status, note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")]
        det = ctx.store.get_meta("build_errors_detail", {}) or {}
    finally:
        ctx.store.close()
        V._SINK.close()
    return rows, det


try:
    rows4, det4 = run()
    ent = (det4.get("errors") or {}).get("Src/H.h") or [{}]
    check("4: 헤더 오류가 난 번역 단위(A.cpp, B.cpp)를 모두 적고, 고친 뒤 B.cpp 에서 남으면 수정 완료로 두지 않음(수동 검토)",
          sorted(ent[0].get("tus") or []) == ["Src/A.cpp", "Src/B.cpp"] and len(rows4) == 1 and rows4[0]["status"] == "manual"
          and "Src/B.cpp" in (rows4[0]["note"] or ""))
    mode["b_rejects_fix"] = False
    rows4b, _d = run()
    check("4: 두 번역 단위에서 모두 풀리면 고친 것으로 둠", len(rows4b) == 1 and rows4b[0]["status"] == "fixed")
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
