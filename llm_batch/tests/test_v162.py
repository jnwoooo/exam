"""0.16.2: 검토(2026-12-03) 반영. 오류 6건(키워드 이름, gets 계열, 표준 헤더, checked_array_iterator 의 표준 조건, --to-cpp 검증,
헤더 전처리 수집의 실패 처리), C99 이름, --compat-llm 기본 3, 연도별 새 탐지, C++17/20 의 기계적 변환, 리스크 구분과 컴파일 검증 sLLM 규칙. 문서 73.
사용: python test_v162.py <vupdate.py 가 있는 폴더> <작업 폴더>
sLLM 과 컴파일 검사는 쓰지 않는다(주소 없음, --no-compile). 헤더 전처리와 컴파일러 유무는 함수를 바꿔 끼워 흉내 낸다."""
import argparse, json, os, re, shutil, sqlite3, subprocess, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def cli(*args, out=None):
    """vupdate.py 를 따로 띄운다(sLLM 주소는 비운다)"""
    en = dict(os.environ)
    en.pop("VUPDATE_LLM_ENDPOINT", None)                       # 실제 sLLM 주소는 쓰지 않는다
    if out:
        en["VUPDATE_TEST_OUT"] = out                           # 결과 폴더의 바탕
    p = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "--console-encoding", "utf-8"] + list(args),
                       capture_output=True, env=en, cwd=work)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def env(**kw):
    """build_env 로 환경값을 만든다(기본 2008 -> 2022)"""
    base = {"from_vs": "2008", "to_vs": "2022"}
    base.update(kw)
    return V.build_env(argparse.Namespace(**base))


def rule(rid):
    """규칙 ID 로 규칙을 찾는다"""
    return next(r for r in V.RULES if r["id"] == rid)


def on(rid, extra=None, **kw):
    """규칙이 켜지는가. extra: 환경값에 더 넣을 값(compat, cl_ok)"""
    e = env(**kw)
    e.update(extra or {})
    return V.rule_state(rule(rid), e)


def hits(rid, code, name="t.cpp", extra=None, **kw):
    """규칙의 탐지 결과: (잡힌 글, 바꿀 글, 보류 사유)"""
    e = env(**dict({"scope": "all", "to_cpp": "c++17" if int(kw.get("to_vs", 2022)) >= 2015 else None}, **kw))   # VS2015 앞은 표준을 줄 수 없다
    e.update(dict({"compat": 3}, **(extra or {})))
    d = V.make_doc(name, code.encode("utf-8"))
    return [(d.text[h["start"]:h["end"]], h.get("after"), h.get("hold", "")) for h in V.rule_hits(rule(rid), d, e)]


def apply(rid, code, **kw):
    """규칙의 치환을 적용한 글"""
    d = V.make_doc("t.cpp", code.encode("utf-8"))
    e = env(**dict({"scope": "all", "to_cpp": "c++17" if int(kw.get("to_vs", 2022)) >= 2015 else None}, **kw))   # VS2015 앞은 표준을 줄 수 없다
    e["compat"] = 3
    out, last = [], 0
    for h in sorted(V.rule_hits(rule(rid), d, e), key=lambda h: h["start"]):
        out.append(d.text[last:h["start"]] + h.get("after", d.text[h["start"]:h["end"]]))
        last = h["end"]
    return "".join(out) + d.text[last:]


# ---------------------------------------------------------------- 1. 판과 기본값
check("판 0.16.2 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 2))
check("--compat-llm 기본 3(환경값과 실행 옵션)", env()["compat"] == 3 and V.compat_level_of(None, 3) == 3
      and "3(기본" in V._COMPAT_HELP or "기본 3" in V._COMPAT_HELP)
try:
    env(from_vs="2005", to_vs="2010", to_cpp="c++20")
    msg = ""
except V.UserInputError as e:
    msg = str(e)
check("--to-cpp: VS2015 앞의 대상에 주면 입력 오류(조용히 버리지 않음)", "--to-cpp c++20" in msg and "VS2015" in msg)
code, text = cli("rules", "--from-vs", "2005", "--to-vs", "2010", "--to-cpp", "c++20")
check("--to-cpp 검증: rules 명령도 종료 코드 3", code == 3 and "--to-cpp" in text)

# ---------------------------------------------------------------- 2. 오류 6건과 C99
kw = "int decltype(int x) { return x; }\nstatic int constexpr(int a);\ndecltype(a) b = 1;\nstruct alignas(16) S { int x; };\n" \
     "void f() noexcept(true) {}\nauto g() -> decltype(f());\nstatic_assert(1, \"x\");\nvoid h() { if constexpr(true) {} }\n"
check("키워드 이름: 'int decltype(int x) {' 와 'static int constexpr(int a);' 를 잡고, 키워드 그대로의 쓰임은 잡지 않음",
      [x[0] for x in hits("R-T3-KEYWORD-NAME-2010", kw)] == ["decltype"] and [x[0] for x in hits("R-T3-KEYWORD-NAME-2015", kw)] == ["constexpr"])
check("gets 제거: gets, _getws, _getts 를 모두 잡음",
      [x[0] for x in hits("R-T3-GETS-REMOVED", "void f(){ char b[9]; wchar_t w[9]; gets(b); _getws(w); _getts(b); x.gets(b); }")]
      == ["gets(", "_getws(", "_getts("])
src = "#include <vector>\nusing namespace std;\nvoid f(vector<int>& v){ sort(v.begin(), v.end()); int m = std::max(1,2); copy(v.begin(), v.end(), back_inserter(v)); }"
check("표준 헤더: using namespace std 아래의 sort 를 잡고(권고), std::max·back_inserter 는 빌드가 깨지는 규칙(1단계)이 잡음",
      [x[0] for x in hits("R-T3-STD-HEADER-NEED", src)] == ["sort("]
      and [x[0] for x in hits("R-T3-STD-HEADER-BREAK", src)] == ["std::max(", "back_inserter("])
check("표준 헤더: 헤더 파일도 봄. 패키지에 같은 이름이 선언되면 잡지 않음",
      len(hits("R-T3-STD-HEADER-NEED", "inline void f(std::vector<int>& v){ std::sort(v.begin(), v.end()); }", name="a.h")) == 1
      and hits("R-T3-STD-HEADER-NEED", "using namespace std;\nvoid sort(int); void f(){ sort(1); }") == [])
check("표준 헤더: 빌드가 깨지는 규칙은 1단계라 기본 범위(build)에서 켜지고, 원본이 VS2013 이상이면 min/max 는 잡지 않음",
      V.rule_level(rule("R-T3-STD-HEADER-BREAK")) == 1 and on("R-T3-STD-HEADER-BREAK", scope="build")[0]
      and [x[0] for x in hits("R-T3-STD-HEADER-BREAK", src, from_vs="2013", to_cpp="c++14")] == [])
check("checked_array_iterator 경고(STL4043)는 C++17 이상에서만(C++14 에서는 설정 안내도 짝도 꺼짐)",
      not on("R-T0-STDEXT-ARR-ITERS", to_cpp="c++14")[0] and on("R-T0-STDEXT-ARR-ITERS", to_cpp="c++17")[0]
      and not on("R-T3-STDEXT-ARR-ITERS-FIX", to_cpp="c++14", scope="warn")[0])
c99 = "double nearbyint(double x)\n{ return x; }\ndouble log1p(double x)\n{ return x; }\ninline bool isnan(double x)\n{ return x != x; }\n"
check("C99 이름: 함수 정의 규칙이 매크로 규칙과 같은 목록(nearbyint, log1p)과 bool 반환형을 봄",
      len(hits("R-T3-C99-MATH-FUNC", c99, name="m.cpp")) == 3 and rule("R-T2-C99-MATH-MACRO")["names"] == V._C99_NAMES)

# ---------------------------------------------------------------- 3. 헤더 전처리 수집(흉내)
class _St:
    """메타만 받는 저장소"""
    def __init__(self):
        self.meta = {}

    def set_meta(self, k, v):
        self.meta[k] = v


class _Ctx:
    """scan_deprecations 가 쓰는 것만 가진 실행 맥락"""
    def __init__(self, base):
        self.base, self.cfg, self.tools = base, {"limits": {}}, {"cl_in_path": "cl"}
        self.env = env(to_cpp="c++17")
        self.store = _St()
        self.rules = [dict(r) for r in V.RULES]
        self.rule_by_id = {r["id"]: r for r in self.rules}

    def p(self, *a):
        return os.path.join(self.base, *a)


PP_CRT = '__declspec(deprecated("This function or variable may be unsafe. Consider using zz_s instead.")) char* __cdecl zzcpy(char*);\n'
PP_STL = 'template <class T> struct [[deprecated("warning STL4999: std::zzadapt is deprecated in C++17.")]] zzadapt { };\n'
calls = []
keep = (V._depscan_supported, V._depscan_run, V.get_vs_env)


def fake_run_fail(cmd, e, cwd):
    """cl /E 가 늘 실패"""
    calls.append(cmd)
    return 2, "", "fatal error C1083: Cannot open include file"


def fake_run_partial(cmd, e, cwd):
    """여러 헤더를 한 번에 하면 실패, 하나씩은 windows.h 만 실패. C++ 헤더 묶음은 성공"""
    tu = open(cmd[-1], encoding="utf-8").read()
    if "functional" in tu:
        return 0, PP_STL, ""
    if tu.count("#include") > 1 or "windows.h" in tu:
        return 2, "", "error"
    return 0, PP_CRT if "string.h" in tu else "int x;\n", ""


V._depscan_supported = lambda ctx: True
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
try:
    V._depscan_run = fake_run_fail
    c1 = _Ctx(os.path.join(work, "scan1"))
    os.makedirs(c1.p("out"))
    r1 = V.scan_deprecations(c1)
    md1 = open(c1.p("out", "deprecation_scan.md"), encoding="utf-8").read()
    check("헤더 전처리: cl /E 가 실패하면 빈 결과를 정상처럼 적지 않고 실패로 적은 뒤 내장 목록을 씀(헤더마다 다시 해 봄)",
          r1 is None and "실패" in md1 and "C1083" in md1 and "failed" in c1.store.meta.get("deprecation_scan", {})
          and len(calls) > 2)
    V._depscan_run = fake_run_partial
    c2 = _Ctx(os.path.join(work, "scan2"))
    os.makedirs(c2.p("out"))
    r2 = V.scan_deprecations(c2)
    md2 = open(c2.p("out", "deprecation_scan.md"), encoding="utf-8").read()
    check("헤더 전처리: 한 번에 실패하면 헤더마다 해서 되는 것만 모으고, 안 된 헤더(windows.h)를 적음",
          r2 is not None and "zzcpy" in r2["secure"] and "windows.h(" in md2)
    check("헤더 전처리: 새 보안 CRT 이름은 설정 안내 규칙과 수동 검토 규칙(R-T3-DEPSCAN-NEW)에 들어감",
          "zzcpy" in c2.rule_by_id["R-T0-CRT-SECURE"]["pattern"] and "zzcpy" in c2.rule_by_id["R-T3-DEPSCAN-NEW"]["pattern"]
          and "zzcpy" not in rule("R-T3-DEPSCAN-NEW")["pattern"])
    check("헤더 전처리: STL 이름(STL4xxx)은 C++17 사용 중단 설정 안내와 그 코드 처리 짝에 이어짐",
          "zzadapt" in c2.rule_by_id["R-T0-STD17-DEPRECATED"]["pattern"] and "zzadapt" in c2.rule_by_id["R-T3-STD17-DEPRECATED-FIX"]["pattern"])
finally:
    V._depscan_supported, V._depscan_run, V.get_vs_env = keep

# ---------------------------------------------------------------- 4. 연도별 새 탐지와 C++17/20 변환
check("pow(2, n) -> pow(2.0, n) 은 대상 VS2010 까지만(VS2012 부터는 C++11 오버로드로 풀림)",
      on("R-T1-POW-INT", to_vs="2010")[0] and not on("R-T1-POW-INT")[0]
      and apply("R-T1-POW-INT", "double d = pow(2, n);", to_vs="2010") == "double d = pow(2.0, n);")
check("MFC 시그니처: OnNcHitTest UINT -> LRESULT, OnTimer UINT -> UINT_PTR, OnActivateApp HTASK -> DWORD(1단계, 기본 범위에서 고침)",
      apply("R-T1-MFC-NCHITTEST", "class CW : public CWnd {};\nUINT CW::OnNcHitTest(CPoint p) { return 0; }").endswith("LRESULT CW::OnNcHitTest(CPoint p) { return 0; }")
      and apply("R-T1-MFC-ONTIMER", "class CW : public CWnd {};\nvoid CW::OnTimer(UINT nID) {}").endswith("void CW::OnTimer(UINT_PTR nID) {}")
      and apply("R-T1-MFC-ACTIVATEAPP", "afx_msg void OnActivateApp(BOOL b, HTASK t);") == "afx_msg void OnActivateApp(BOOL b, DWORD t);"
      and on("R-T1-MFC-ONTIMER", scope="build")[0])
cx = "struct It : public std::iterator<std::forward_iterator_tag, int> {\n    int* p;\n};\nvoid f() throw(A) { register int i = 0; " \
     "if (std::uncaught_exception()) std::find_if(b, e, std::not1(p)); typedef std::result_of<F(int)>::type R; }\n"
fixed = cx
for rid in ("R-T2-ITERATOR-BASE", "R-T1-DYN-EXCEPT-REMOVE", "R-T1-REGISTER-REMOVE", "R-T1-UNCAUGHT-EXC", "R-T1-NOT-FN", "R-T2-RESULT-OF"):
    fixed = apply(rid, fixed)
check("C++17: std::iterator 상속, throw(A), register, uncaught_exception, not1, result_of 를 규칙이 바꿈",
      "typedef int value_type;" in fixed and "std::iterator" not in fixed and "throw(A)" not in fixed and "register" not in fixed
      and "(std::uncaught_exceptions() > 0)" in fixed and "[vu_pred_ = (p)]" in fixed and "std::invoke_result<F, int>::type" in fixed)
check("C++17 변환은 4단계(--scope warn 이상)이고, 고친 곳은 C++20 제거·C++17 사용 중단 수동 목록에서 빠짐",
      not on("R-T1-REGISTER-REMOVE", to_cpp="c++17", scope="build")[0] and on("R-T1-REGISTER-REMOVE", to_cpp="c++17", scope="warn")[0]
      and hits("R-T3-STD20-REMOVED", "bool b = std::uncaught_exception(); auto n = std::not1(p);", to_cpp="c++20") == []
      and hits("R-T3-STD17-DEPRECATED-FIX", "bool b = std::uncaught_exception();") == [])
check("register, 동적 예외 지정은 설정 짝(R-T3-…-FIX)이 없어짐(규칙이 지운다)",
      not any(r["id"] in ("R-T3-REGISTER-FIX", "R-T3-DYN-EXCEPT-FIX") for r in V.RULES))
check("C++20: const 없는 멤버 operator==, 생성자를 선언한 구조체의 {…} 초기화를 잡음",
      len(hits("R-T3-OPEQ-NONCONST", "struct A { bool operator==(const A& o) { return true; } };", to_cpp="c++20")) == 1
      and len(hits("R-T3-CXX20-AGGREGATE", "struct P { P() = default; int x; };\nP p{1};", to_cpp="c++20")) == 1)
check("time_t: 32비트로 받기, 구조체 통째 입출력, x64 의 _USE_32BIT_TIME_T",
      len(hits("R-T3-TIME-T-TRUNC", "long t = time(NULL);")) == 1
      and len(hits("R-T3-TIME-T-STRUCT-IO", "struct R { time_t t; };\nvoid f(FILE* p, R* r) { fwrite(r, sizeof(R), 1, p); }")) == 1
      and on("R-T3-TIME32-X64", platform="x64")[0] and not on("R-T3-TIME32-X64", platform="x86")[0])
check("x64: 포인터 변수의 32비트 캐스팅(SetWindowLong 줄은 sLLM 규칙에 맡김), size_t 를 int 에, printf 의 %d 에 크기 값",
      len(hits("R-T3-PTR-TRUNC-VAR", "void f(char* p, HWND h) {\n DWORD d = (DWORD)p;\n SetWindowLong(h, 0, (LONG)p);\n}", platform="x64")) == 1
      and len(hits("R-T3-SIZE-TO-INT", "int n = strlen(s);", platform="x64")) == 1
      and len(hits("R-T3-PRINTF-SIZE", "printf(\"%d\", v.size());", platform="x64")) == 1)
check("MFC ON_MESSAGE: 처리 함수 선언이 LRESULT f(WPARAM, LPARAM) 꼴이 아니면 잡음",
      len(hits("R-T3-MFC-ON-MESSAGE", "class C { afx_msg void OnMy(); };\nBEGIN_MESSAGE_MAP(C, CWnd)\n ON_MESSAGE(WM_USER, &C::OnMy)\nEND_MESSAGE_MAP()")) == 1)

# ---------------------------------------------------------------- 5. 리스크와 컴파일 검증 sLLM 규칙
check("리스크: 규칙 자동 낮음, sLLM 중간, 수동 높음, T0 설정",
      V.rule_risk(rule("R-T1-REGISTER-REMOVE")) == "낮음" and V.rule_risk(rule("R-T3-STD17-FUNC-LLM")) == "중간"
      and V.rule_risk(rule("R-T3-STD17-FUNC-M")) == "높음" and V.rule_risk(rule("R-T0-CRT-SECURE")) == "설정")
check("함수 어댑터의 sLLM 규칙은 --compat-llm 3 이고 컴파일 검사를 할 수 있을 때만, 아니면 수동 규칙이 맡음",
      not on("R-T3-STD17-FUNC-LLM", {"compat": 3}, to_cpp="c++17", scope="all")[0]
      and on("R-T3-STD17-FUNC-M", {"compat": 3}, to_cpp="c++17", scope="all")[0]
      and on("R-T3-STD17-FUNC-LLM", {"compat": 3, "cl_ok": True}, to_cpp="c++17", scope="all")[0]
      and not on("R-T3-STD17-FUNC-M", {"compat": 3, "cl_ok": True}, to_cpp="c++17", scope="all")[0]
      and not on("R-T3-STD17-FUNC-LLM", {"compat": 2, "cl_ok": True}, to_cpp="c++17", scope="all")[0])
h1 = hits("R-T3-CRT-SECURE-REST", "void f(){ unsigned char b[8]; _mbscat(b, (const unsigned char*)\"x\"); }")
h2 = hits("R-T3-CRT-SECURE-REST", "void f(){ unsigned char b[8]; _mbscat(b, (const unsigned char*)\"x\"); }", extra={"cl_ok": True})
check("보안 CRT 의 넓힌 이름: 컴파일러가 없으면 보류, 있으면 sLLM 에 보냄(재컴파일로 확인)",
      h1 and h1[0][2].startswith("보류") and h2 and h2[0][2] == "")

# ---------------------------------------------------------------- 6. 끝에서 끝까지(build, warn, x64, c++17)
SRC = '''#include <stdio.h>
#include <vector>
#include <time.h>
class CW { public: afx_msg UINT OnNcHitTest(CPoint p); afx_msg void OnTimer(UINT nID); afx_msg void OnMy(); };
BEGIN_MESSAGE_MAP(CW, CWnd)
    ON_MESSAGE(WM_USER, &CW::OnMy)
END_MESSAGE_MAP()
UINT CW::OnNcHitTest(CPoint p) { return 0; }
void CW::OnTimer(UINT nID) { }
void Fm(std::vector<int>& v, char* p) throw(int)
{
    register int i = 0;
    int m = std::max(1, 2);
    long t = time(NULL);
    printf("%d", v.size());
    DWORD d = (DWORD)p;
}
'''
pkg = os.path.join(work, "PKG162")
V.write_bytes(os.path.join(pkg, "Src", "A.cpp"), SRC.replace("\n", "\r\n").encode("cp949"))


GATE_OFF = os.path.join(work, "server_gate_off.json")          # (0.17.2) 이 시험은 sLLM 주소 없이 --compat-llm 3 으로 돈다: 연결 확인을 끈 서버 설정
with open(GATE_OFF, "w", encoding="utf-8") as f:
    json.dump({"limits": {"llm_gate": False}}, f)


def run(scope, *extra):
    """한 범위로 돌리고 결과를 읽는다"""
    outb = os.path.join(work, "runs_" + scope)
    code, text = cli("run", "--package", pkg, "--from-vs", "2008", "--to-vs", "2022", "--to-cpp", "c++17", "--platform", "x64",
                     "--no-compile", "--scope", scope, "--server-config", GATE_OFF, *extra, out=outb)
    runs = sorted(os.path.join(b, d) for b, ds, _f in os.walk(outb) for d in ds if re.match(r"^\d{8}_\d{6}", d))
    base = runs[-1] if runs else ""

    def rd(*p):
        f = os.path.join(base, "out", *p)
        if not os.path.isfile(f):
            return ""
        return V.read_bytes(f).decode("cp949") if p[0] == "changed" else open(f, encoding="utf-8").read()
    return code, text, rd, base


cb, tb, rb, bb = run("build")
cw, tw, rw, bw = run("warn")
ab, aw = rb("changed", "Src", "A.cpp"), rw("changed", "Src", "A.cpp")
check("기본(build): MFC 시그니처(1단계)는 고치고 register·throw(int)(4단계)는 그대로",
      "LRESULT CW::OnNcHitTest" in ab and "OnTimer(UINT_PTR nID)" in ab and "register int" in ab and "throw(int)" in ab)
check("warn: register 와 throw(int) 도 지움", "register" not in aw and "throw(int)" not in aw and "LRESULT CW::OnNcHitTest" in aw)
mb = rb("manual_review.md")
check("수동 검토: 표준 헤더(1단계), ON_MESSAGE, time_t 를 build 에서 올리고, printf·size_t(4단계)는 warn 에서",
      all(x in mb for x in ("R-T3-STD-HEADER-BREAK", "R-T3-MFC-ON-MESSAGE", "R-T3-TIME-T-TRUNC", "R-T3-PTR-TRUNC-VAR"))
      and "R-T3-PRINTF-SIZE" not in mb and "R-T3-PRINTF-SIZE" in rw("manual_review.md"))
rep = rb("report.md")
check("보고서: 리스크별 집계와 컴파일 검사 유무, --compat-llm 3(기본)",
      "리스크별 집계" in rep and "컴파일 검사: 없음" in rep and "--compat-llm 3" in rep)
con = sqlite3.connect(os.path.join(bb, "state.db"))
opt = json.loads(open(os.path.join(bb, "run.json"), encoding="utf-8").read())["opts"]
con.close()
check("실행 옵션에 --compat-llm 3 이 남음(재처리가 이어받음)", opt.get("compat_llm") == 3)

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
