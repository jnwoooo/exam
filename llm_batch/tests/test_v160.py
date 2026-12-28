"""0.16.0: VS 연도·C++ 언어 표준별 규칙 정책 전수조사(문서 67)의 반영. 문서 68.
사용: python test_v160.py <vupdate.py 가 있는 폴더> <작업 폴더>
sLLM 과 컴파일 검사는 쓰지 않는다(--no-llm, --no-compile). Windows 컴파일러 찾기는 가짜 폴더로 흉내 낸다."""
import argparse, os, re, shutil, subprocess, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))


def cli(*args, out=None):
    """vupdate.py 를 따로 띄운다. 결과 폴더의 바탕은 시험 전용 환경변수로 준다"""
    en = dict(os.environ)
    en.pop("VUPDATE_LLM_ENDPOINT", None)
    if out:
        en["VUPDATE_TEST_OUT"] = out
    p = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "--console-encoding", "utf-8"] + list(args),
                       capture_output=True, env=en, cwd=work)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def make_pkg(name, files):
    pkg = os.path.join(work, name)
    for rel, text in files:
        V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))
    return pkg


def env(**kw):
    base = {"from_vs": "2008", "to_vs": "2022", "scope": "all"}   # (0.16.1) 0.16.0 의 기본(fix)과 같은 범위
    base.update(kw)
    return V.build_env(argparse.Namespace(**base))


def err(**kw):
    try:
        env(**kw)
        return ""
    except V.UserInputError as e:
        return str(e)


def rule(rid):
    return next(r for r in V.RULES if r["id"] == rid)


def hits(rid, code, e=None, name="t.cpp"):
    d = V.make_doc(name, code.encode("utf-8"))
    return V.rule_hits(rule(rid), d, e or env())


# ---------------------------------------------------------------- 1. 버전 표와 입력 검사
e26 = env(to_vs="2026")
check("VS2026: 툴셋 v145, _MSC_VER 1950 부터, 환경 요약에 'MSVC 14.51 이상으로 본다'",
      e26["to_toolset"] == "v145" and V.VERSION_MAP[2026]["msc_ver"] == 1950
      and any("MSVC 14.51 이상" in x for x in V.env_summary_lines(e26)))
check("VS2022 이하 대상의 환경 요약은 0.15 와 같다(주의 줄 없음)", not any(x.startswith("주의") for x in V.env_summary_lines(env())))
check("언어 표준: 대상 VS 가 지원하지 않으면 입력 오류(2015+c++17, 2017+c++20, 2022+c++23, 원본 2015+c++17)",
      "VS2017 15.3 부터" in err(to_vs="2015", to_cpp="c++17") and "VS2019 16.11 부터" in err(to_vs="2017", to_cpp="c++20")
      and "MSVC 14.52 부터" in err(to_vs="2022", to_cpp="c++23") and "원본 VS 2015" in err(from_vs="2015", from_cpp="c++17", to_cpp="c++17"))
check("언어 표준: 지원하면 받음(2022+c++23preview, 2026+c++23, 2017+c++17, 2015+c++latest)",
      not err(to_cpp="c++23preview") and not err(to_vs="2026", to_cpp="c++23") and not err(to_vs="2017", to_cpp="c++17")
      and not err(to_vs="2015", to_cpp="c++latest"))
check("원본 표준이 대상보다 높으면 0.15 와 같은 오류를 먼저 낸다", "보다 낮습니다" in err(from_vs="2017", from_cpp="c++20", to_cpp="c++17"))
NEW223 = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 3)   # (0.22.3) c++latest 를 c++23 기준으로 처리하는가
check("c++23preview 와 c++23 은 같은 순위, c++latest 는 그보다 위(0.22.3 부터 c++23 과 같음)",
      V.std_rank("c++23preview") == V.std_rank("c++23")
      and (V.std_rank("c++latest") == V.std_rank("c++23") if NEW223 else V.std_rank("c++23") < V.std_rank("c++latest")) and V.std_rank("c++20") < V.std_rank("c++23"))
check("준수 모드: c++latest 는 대상 VS2019 부터만 켜고, c++20·c++23preview 는 켠다",
      env(to_vs="2017", to_cpp="c++latest")["conformance"] == "off" and env(to_vs="2019", to_cpp="c++latest")["conformance"] == "on"
      and env(to_cpp="c++20")["conformance"] == "on" and env(to_cpp="c++23preview")["conformance"] == "on")
w7 = env(to_vs="2026", to_os="Windows 7")
check("VS2026 + 대상 OS Windows 7: 지원하지 않는 조합이라고 환경 요약에 적는다(입력 오류는 아님)",
      any("Windows 7, 8, 8.1" in x for x in V.env_summary_lines(w7)) and not any("Windows 7, 8, 8.1" in x for x in V.env_summary_lines(env(to_vs="2026", to_os="Windows 11"))))

# ---------------------------------------------------------------- 2. 규칙 조건의 새 키(removed, until, below_std)
on = lambda rid, **kw: V.rule_state(rule(rid), env(**kw))
check("hash_map: VS2026 대상이면 설정 규칙은 꺼지고(이유) 고치는 규칙이 방침과 무관하게 켜짐, VS2022 는 0.15 와 같음",
      not on("R-T0-HASH-MAP", to_vs="2026", scope="build")[0] and "통하지 않음" in on("R-T0-HASH-MAP", to_vs="2026", scope="build")[1]
      and on("R-T3-HASH-MAP", to_vs="2026", scope="build")[0] and on("R-T3-HASH-MAP", from_vs="2022", to_vs="2026")[0]
      and on("R-T0-HASH-MAP", scope="build")[0] and not on("R-T3-HASH-MAP", scope="build")[0]
      and not on("R-T3-HASH-MAP", from_vs="2015", to_vs="2022")[0])
check("tr1: C++14 대상은 경고 설정(VS2017 부터), C++17 이면 치환, VS2026 이면 언어 표준과 무관하게 치환과 탐지",
      on("R-T0-TR1-DEPR")[0] and not on("R-T0-TR1-DEPR", to_cpp="c++17")[0] and not on("R-T0-TR1-DEPR", to_vs="2015")[0]
      and not on("R-T1-TR1-NAMESPACE")[0] and on("R-T1-TR1-NAMESPACE", to_cpp="c++17")[0] and on("R-T1-TR1-NAMESPACE", to_vs="2026")[0]
      and on("R-T3-TR1-BARE", to_vs="2026")[0] and not on("R-T0-TR1-DEPR", to_vs="2026")[0])
check("removed 만 있는 규칙: 대상이 그 앞이면 '아직 있음', 그 뒤면 켜짐",
      not on("R-T3-EXP-FILESYSTEM-REMOVED")[0] and "아직 있음" in on("R-T3-EXP-FILESYSTEM-REMOVED")[1]
      and on("R-T3-EXP-FILESYSTEM-REMOVED", from_vs="2019", to_vs="2026")[0] and not on("R-T0-EXP-FILESYSTEM", from_vs="2017", to_vs="2026")[0])
check("C++20 규칙은 대상 c++20 이상에서만, 원본이 이미 c++20 이면 꺼짐",
      on("R-T3-STD20-REMOVED", to_cpp="c++20")[0] and not on("R-T3-STD20-REMOVED", to_cpp="c++17")[0]
      and not on("R-T3-STD20-REMOVED", from_vs="2019", from_cpp="c++20", to_cpp="c++20")[0]
      and on("R-T3-KEYWORD-NAME-CXX20", to_vs="2026", to_cpp="c++23")[0])
check("규칙 조건의 글: removed, until, below_std 를 보인다",
      "VS2026 에서 제거" in V.rule_when_text(rule("R-T1-TR1-NAMESPACE")) and "VS2026 앞까지" in V.rule_when_text(rule("R-T0-HASH-MAP"))
      and "표준<c++17" in V.rule_when_text(rule("R-T0-TR1-DEPR")))
bad = os.path.join(work, "bad_rules.json")
V.write_bytes(bad, b'[{"id": "X-1", "tier": "T0", "title": "t", "pattern": "x", "when": {"until": 2024}}]')
try:
    V.load_rules(bad)
    msg = ""
except V.UserInputError as e:
    msg = str(e)
V.write_bytes(bad, b'[{"id": "X-1", "tier": "T0", "title": "t", "pattern": "x", "when": {"below_std": "c++99"}}]')
try:
    V.load_rules(bad)
    msg2 = ""
except V.UserInputError as e:
    msg2 = str(e)
check("외부 규칙 파일: until/removed 는 VS 제품 연도, below_std 는 언어 표준이어야 함", "when.until" in msg and "when.below_std" in msg2)

# ---------------------------------------------------------------- 3. _MSC_VER 분기 계산
T = V._pp_tokens
check("#if 식 계산: 세 값 논리(모르는 매크로는 None), 16진수, 함수꼴 매크로, 삼항",
      V._pp_eval(T("defined(_MSC_VER) && (_MSC_VER >= 1600 || FOO)"), 1500) is None
      and V._pp_eval(T("defined(_MSC_VER) && (_MSC_VER >= 1600 || FOO)"), 1600) == 1
      and V._pp_eval(T("_MSC_VER < 0x5DC"), 1500) == 0 and V._pp_eval(T("_MSC_VER < 0x700"), 1500) == 1 and V._pp_eval(T("FOO(1, (2)) || _MSC_VER > 1400"), 1500) == 1
      and V._pp_eval(T("_MSC_VER >= 1900 ? 1 : 0"), 1930) == 1 and V._pp_eval(T("!FOO && _MSC_VER < 1300"), 1500) == 0)
try:
    V._pp_tokens("_MSC_VER >= 1600 @")
    bad_tok = False
except ValueError:
    bad_tok = True
check("#if 식 계산: 읽지 못하는 글자는 ValueError", bad_tok)
h1 = hits("R-T3-MSC-VER-BRANCH", "#if _MSC_VER >= 1600\nint a;\n#endif\n#if _MSC_VER > 1925\nint b;\n#endif\n#if _MSC_VER >= 1600 @\n#endif\n",
          env(from_vs="2019", to_vs="2026"))
check("_MSC_VER 분기: 결과가 같으면 잡지 않고, 원본 판의 업데이트에 따라 다르면 잡고, 읽지 못하면 잡음(VS2026 은 '1950 이상')",
      len(h1) == 2 and "업데이트에 따라 다름" in h1[0]["detail"] and "1950 이상" in h1[0]["detail"] and "계산하지 못함" in h1[1]["detail"])
h2 = hits("R-T3-MSC-VER-BRANCH", "#if _MSC_VER >= 1600\nint a;\n#elif FOO\n#endif\n#if defined(_MSC_VER) && _MSC_VER < 1900\n#define snprintf _snprintf\n#endif\n")
check("_MSC_VER 분기: VS2008 -> VS2022 의 '>= 1600' 은 거짓 -> 참, 도구가 넣는 가드는 잡지 않음",
      len(h2) == 1 and "원본 VS2008(_MSC_VER 1500) 거짓 -> 대상 VS2022(_MSC_VER 1930~1944) 참" in h2[0]["detail"])

# ---------------------------------------------------------------- 4. 그 밖의 탐지(규칙 시험 예 말고 경계)
check("WINVER: (0.16.16) 대상 OS 를 모르면 값을 추정해 넣지 않고 보류(후보: VS2026 은 Windows 10 값, VS2022 이하는 Windows 7 값)",
      "after" not in hits("R-T2-WINVER-OLD", "#define WINVER 0x0400\n", env(to_vs="2026"))[0]
      and "0x0A00" in hits("R-T2-WINVER-OLD", "#define WINVER 0x0400\n", env(to_vs="2026"))[0]["hold"]
      and "0x0601" in hits("R-T2-WINVER-OLD", "#define WINVER 0x0400\n")[0]["hold"])
check("3문자 조합: 문자 상수와 본문도 잡고, 주석 가운데의 것은 잡지 않음",
      len(hits("R-T3-TRIGRAPH", "char c = '??-'; // a ??( b\nint x ??( 1 ??);\n")) == 3)
check("표준 헤더: .c 와 헤더 파일은 보지 않고, 같은 헤더는 파일에 한 곳만",
      not hits("R-T3-STD-HEADER-NEED", "void f() { std::sort(a, b); }", name="t.c")
      and len(hits("R-T3-STD-HEADER-NEED", "void f() { std::sort(a, b); std::find(a, b, 1); std::count(a, b, 1); }")) == 1
      and len(hits("R-T3-STD-HEADER-NEED", "void f() { std::sort(a, b); std::ostringstream s; }")) == 2)
check("키워드 이름: 다른 전처리 줄(#ifdef nullptr)과 반환식은 잡지 않음",
      not hits("R-T3-KEYWORD-NAME-2010", "#ifdef nullptr\n#endif\nint* f() { return nullptr; }\n"))

# ---------------------------------------------------------------- 5. 프로젝트 점검: x86 의 /arch:SSE2
VCPROJ = '''<?xml version="1.0" encoding="ks_c_5601-1987"?>
<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="App">
 <Configurations>
  <Configuration Name="Release|Win32" ConfigurationType="1" CharacterSet="2">
   <Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/>
  </Configuration>
  <Configuration Name="Fast|Win32" ConfigurationType="1" CharacterSet="2">
   <Tool Name="VCCLCompilerTool" RuntimeLibrary="2" EnableEnhancedInstructionSet="2"/>
  </Configuration>
  <Configuration Name="Release|x64" ConfigurationType="1" CharacterSet="2">
   <Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/>
  </Configuration>
 </Configurations>
 <Files><File RelativePath=".\\a.cpp"/></Files>
</VisualStudioProject>
'''
proj = {"App/App.vcproj": V.parse_vcproj(VCPROJ)}
sse = lambda e: [x for x in V.project_checks(proj, e) if "SSE2" in x["item"]]
s1 = sse(env())
check("SSE2: 원본 VS2010 이하 -> VS2012 이상의 x86 구성 중 명령 집합을 정하지 않은 것만, 환경값이 없거나 x64 대상이면 내지 않음",
      len(s1) == 1 and s1[0]["configs"] == ["Release|Win32"] and not sse(None) and not sse(env(from_vs="2012"))
      and not sse(env(platform="x64")))

# ---------------------------------------------------------------- 6. 컴파일러 찾기: 대상 VS 의 폴더를 먼저(가짜 Windows 폴더)
pf, pf86 = os.path.join(work, "pf"), os.path.join(work, "pf86")
for ver, msvc in (("2022", "14.44.35207"), ("18", "14.51.36014")):
    V.write_bytes(os.path.join(pf, "Microsoft Visual Studio", ver, "Professional", "VC", "Tools", "MSVC", msvc, "bin", "Hostx64", "x64", "cl.exe"), b"")
old_platform, old_env, old_which = sys.platform, dict(os.environ), V.shutil.which
try:
    V.shutil.which = lambda *a, **k: None                  # 가짜 Windows 에서 shutil.which 는 쓸 수 없다(PATH 의 cl 은 없는 것으로)
    sys.platform = "win32"
    os.environ["ProgramFiles"], os.environ["ProgramFiles(x86)"] = pf, pf86
    t26, t22, t0 = V.find_tools(to_vs=2026), V.find_tools(to_vs=2022), V.find_tools()
    V._TOOLS_WANT["to_vs"] = 2026
    thint = V.find_tools("", "")
finally:
    sys.platform = old_platform
    V.shutil.which = old_which
    os.environ.clear()
    os.environ.update(old_env)
    V._TOOLS_WANT["to_vs"] = None
sp = lambda t: t["cl_modern"].split(os.sep)
check("컴파일러 찾기: 대상 VS2026 이면 18 폴더, 2022 면 2022 폴더, 주지 않으면 0.15 처럼 2022, 준비 단계의 힌트(인자 2개 호출)도 따름",
      "18" in sp(t26) and "2022" in sp(t22) and "2022" in sp(t0) and "18" in sp(thint))

# ---------------------------------------------------------------- 7. 끝에서 끝까지: VS2008 -> VS2026, VS2008 -> VS2022
MAIN = r'''#include "stdafx.h"
#include <hash_map>
#include <experimental/filesystem>
#pragma comment(linker, "/manifestdependency:\"type='win32' name='Microsoft.VC90.CRT' version='9.0.21022.8' processorArchitecture='x86' publicKeyToken='1fc8b3b9a1e18e3b'\"")
#if _MSC_VER == 1500
#pragma comment(lib, "zlib_vc90.lib")
#else
#error unsupported compiler
#endif
#if !defined(_MSC_VER) || _MSC_VER < 1600
typedef int my_old_t;
#endif
std::tr1::shared_ptr<int> g_p;
stdext::hash_map<int, int> g_m;
const char* g_q = "What??!";
int nullptr_count = 0;
int Sum(std::vector<int>& v) { std::sort(v.begin(), v.end()); return std::accumulate(v.begin(), v.end(), 0); }
class Obj { public: ~Obj() { if (m_bad) throw 1; } bool m_bad; };
'''
pkg = make_pkg("PKG160", (("Src/stdafx.h", "#pragma once\n#include <vector>\n#include <algorithm>\n"), ("Src/Main.cpp", MAIN),
                          ("Proj/App.vcproj", VCPROJ.replace(".\\a.cpp", "..\\Src\\Main.cpp"))))


def run(tag, *extra):
    outb = os.path.join(work, "runs_" + tag)
    extra = extra if "--scope" in extra else extra + ("--scope", "all")   # (0.16.1) 0.16.0 의 기본(fix)과 같은 범위
    code, text = cli("run", "--package", pkg, "--from-vs", "2008", "--no-llm", "--no-compile", *extra, out=outb)
    runs = sorted(os.path.join(b, d) for b, ds, _f in os.walk(outb) for d in ds if re.match(r"^\d{8}_\d{6}", d))
    base = runs[-1] if runs else ""

    def rd(*p):
        f = os.path.join(base, "out", *p)
        return V.read_bytes(f).decode("cp949") if p[0] == "changed" and os.path.isfile(f) else (open(f, encoding="utf-8").read() if os.path.isfile(f) else "")
    return code, text, rd


c26, t26, rd26 = run("26", "--to-vs", "2026")
man26, set26, main26, rep26 = rd26("manual_review.md"), rd26("project_settings.md"), rd26("changed", "Src", "Main.cpp"), rd26("report.md")
check("VS2026: 실행이 끝남(입력 오류 없음)", c26 in (0, 1, 4) and "입력 오류" not in t26)
check("VS2026: std::tr1:: 는 std:: 로 치환, hash_map 과 experimental/filesystem 은 설정이 아니라 수동 검토",
      "std::shared_ptr<int> g_p;" in main26 and "std::tr1" not in main26 and "R-T3-HASH-MAP" in man26
      and "R-T3-EXP-FILESYSTEM-REMOVED" in man26 and "_SILENCE_STDEXT_HASH_DEPRECATION_WARNINGS" not in set26
      and "_SILENCE_TR1_NAMESPACE_DEPRECATION_WARNING" not in set26)
check("VS2026: _MSC_VER 분기(== 1500), VC90 매니페스트, 3문자 조합, 소멸자 throw, <numeric> 이 수동 검토에 오름",
      all(k in man26 for k in ("R-T3-MSC-VER-BRANCH", "R-T3-VC-CRT-ASSEMBLY", "R-T3-TRIGRAPH", "R-T3-DTOR-THROW", "R-T3-STD-HEADER-NEED", "<numeric>")))
check("VS2026: include 로 닿는 패키지 헤더(stdafx.h)의 <algorithm> 은 있는 것으로 보고, 도구 꼴의 가드와 nullptr_count 는 잡지 않음",
      "<algorithm> 를 include 하지 않음" not in man26 and "<numeric> 를 include 하지 않음" in man26 and "_MSC_VER < 1600" not in man26 and "R-T3-KEYWORD-NAME-2010" not in man26)
check("VS2026: 보고서의 환경에 VS2026 의 전제가, 프로젝트 점검에 SSE2 가 적힘",
      "MSVC 14.51 이상으로 본다" in rep26 and "/arch:SSE2" in set26)
c22, t22, rd22 = run("22", "--to-vs", "2022", "--scope", "build")
man22, set22, main22 = rd22("manual_review.md"), rd22("project_settings.md"), rd22("changed", "Src", "Main.cpp")
check("VS2022(suppress): hash_map, tr1, experimental/filesystem 은 0.15 처럼 설정으로, tr1 은 치환하지 않음",
      c22 in (0, 1, 4) and "_SILENCE_STDEXT_HASH_DEPRECATION_WARNINGS" in set22 and "_SILENCE_TR1_NAMESPACE_DEPRECATION_WARNING" in set22
      and "_SILENCE_EXPERIMENTAL_FILESYSTEM_DEPRECATION_WARNING" in set22 and "std::shared_ptr<int> g_p;" not in main22
      and "R-T3-EXP-FILESYSTEM-REMOVED" not in man22 and "R-T3-MSC-VER-BRANCH" in man22)
code, text = cli("rules", "--from-vs", "2008", "--to-vs", "2015", "--to-cpp", "c++17")
check("rules 명령: 지원하지 않는 언어 표준은 입력 오류(종료 코드 3)", code == 3 and "VS2017 15.3" in text)
code, text = cli("rules", "--coverage")
check("변경 항목 표: 2026 과 '모든 판' 줄이 있고 규칙 ID 가 모두 실제 규칙", code == 0 and "MSVC 14.51" in text and "| 모든 판 |" in text
      and "R-T3-STDEXT-ARR-ITERS-REMOVED" in text)

ok = sum(1 for _n, c in checks if c)
for n, c in checks:
    print("[%s] %s" % ("통과" if c else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
