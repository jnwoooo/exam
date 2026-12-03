"""0.16.1: 빌드 영향 단계(1~5)와 처리 범위(--scope build|warn|all|suppress), 사용 중단 목록 전수조사(문서 69)의 반영. 문서 70, 71.
사용: python test_v161.py <vupdate.py 가 있는 폴더> <작업 폴더>
sLLM 과 컴파일 검사는 쓰지 않는다(--no-llm, --no-compile). 헤더 전처리(안 B)는 작은 글로 흉내 낸다."""
import argparse, os, re, shutil, sqlite3, subprocess, sys, json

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
    """vupdate.py 를 따로 띄운다. 결과 폴더의 바탕은 시험 전용 환경변수로 준다"""
    en = dict(os.environ)
    en.pop("VUPDATE_LLM_ENDPOINT", None)                       # 실제 sLLM 주소는 쓰지 않는다
    if out:
        en["VUPDATE_TEST_OUT"] = out                           # 결과 폴더의 바탕
    p = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "--console-encoding", "utf-8"] + list(args),
                       capture_output=True, env=en, cwd=work)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def make_pkg(name, files):
    """cp949·CRLF 로 시험 패키지를 만든다"""
    pkg = os.path.join(work, name)
    for rel, text in files:
        V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))
    return pkg


def env(**kw):
    """build_env 로 실행 환경을 만든다(기본: 2008 -> 2022, --scope 는 주지 않음)"""
    base = {"from_vs": "2008", "to_vs": "2022"}
    base.update(kw)
    return V.build_env(argparse.Namespace(**base))


def err(**kw):
    """build_env 의 입력 오류 글(없으면 "")"""
    try:
        env(**kw)
        return ""
    except V.UserInputError as e:
        return str(e)


def rule(rid):
    """규칙 ID 로 규칙을 찾는다"""
    return next(r for r in V.RULES if r["id"] == rid)


def on(rid, compat=2, **kw):
    """규칙이 켜지는가(compat 은 --compat-llm 값)"""
    e = env(**kw)
    e["compat"] = compat                                       # 실행 때 ctx.env 에 넣는 값과 같다
    return V.rule_state(rule(rid), e)


def hits(rid, code, compat=3, name="t.cpp", **kw):
    """규칙의 탐지 결과: (잡힌 글, 바꿀 글, 보류 사유)"""
    e = env(**dict({"scope": "all"}, **kw))
    e["compat"] = compat
    d = V.make_doc(name, code.encode("utf-8"))
    return [(d.text[h["start"]:h["end"]], h.get("after"), h.get("hold", "")) for h in V.rule_hits(rule(rid), d, e)]


# ---------------------------------------------------------------- 1. 단계와 범위
check("처리 범위는 build, warn, all, suppress 이고 기본은 build", list(V.SCOPES) == ["suppress", "build", "warn", "all"]
      and env()["scope"] == "build" and env(scope="warn")["scope"] == "warn")
check("범위가 다루는 단계: build·suppress 1~3, warn 1~4, all 1~5",
      V.SCOPES["build"] == 3 and V.SCOPES["suppress"] == 3 and V.SCOPES["warn"] == 4 and V.SCOPES["all"] == 5)
check("단계의 이름: 1 빌드 실패(코드), 2 빌드 실패(설정), 3 실행·동작, 4 경고, 5 권고, 0 환경",
      all(k in V.LEVEL_NAMES[i] for i, k in ((0, "환경"), (1, "빌드 실패(코드)"), (2, "빌드 실패(설정)"), (3, "실행"), (4, "경고"), (5, "권고"))))
check("--scope 의 값이 틀리면 입력 오류", "--scope" in err(scope="fix") and "--scope" in err(scope="xx"))
check("--deprecated 는 없앴다: 내부 키로 줘도 입력 오류(--scope 로 안내)", "--scope" in err(deprecated="fix"))
code, text = cli("run", "--package", work, "--deprecated", "fix", "--no-llm", "--no-compile")
check("--deprecated 는 없앴다: 명령줄에 주면 --scope 를 알리는 입력 오류(종료 코드 3, 별칭 없음)", code == 3 and "--scope" in text)
code, text = cli("rules", "--deprecated", "fix")
check("--deprecated 는 rules 명령에서도 입력 오류", code == 3 and "--scope" in text)
check("숨긴 --deprecated 는 옵션 목록·도움말에 없음", "deprecated" not in [k for k, _a in V._run_actions()] and "--deprecated" not in cli("run", "--help")[1])
check("단계 판정: 보안 CRT 설정·변환·POSIX 치환은 4단계, gets·_MSC_VER 분기는 1단계, C++20 제거는 2단계, 표준 헤더 권고는 5단계, DB 는 환경",
      V.rule_level(rule("R-T0-CRT-SECURE")) == 4 and V.rule_level(rule("R-T2-CRT-SECURE-LOCAL")) == 4
      and V.rule_level(rule("R-T1-CRT-NONSTDC-EXT")) == 4 and V.rule_level(rule("R-T3-GETS-REMOVED")) == 1
      and V.rule_level(rule("R-T3-MSC-VER-BRANCH")) == 1 and V.rule_level(rule("R-T0-STD20-REMOVED")) == 2
      and V.rule_level(rule("R-T3-STD-HEADER-NEED")) == 5 and V.rule_level(rule("R-T3-DB-DAO")) == 0)
check("모든 규칙의 단계가 0~5", all(V.rule_level(r) in range(6) for r in V.RULES))
check("설정 안내(T0)는 범위와 무관하게 켜짐(4단계 설정 안내를 늘 낸다)",
      all(on("R-T0-CRT-SECURE", scope=s)[0] and on("R-T0-CRT-NONSTDC", scope=s)[0] for s in V.SCOPES))
check("4단계 코드 처리(보안 CRT 변환, POSIX 치환)는 warn 이상에서만 켜지고, 꺼질 때 이유에 범위가 나옴",
      not on("R-T2-CRT-SECURE-LOCAL", scope="build")[0] and not on("R-T2-CRT-SECURE-LOCAL", scope="suppress")[0]
      and on("R-T2-CRT-SECURE-LOCAL", scope="warn")[0] and on("R-T2-CRT-SECURE-LOCAL", scope="all")[0]
      and "처리 범위" in on("R-T2-CRT-SECURE-LOCAL", scope="build")[1] and "--scope warn" in on("R-T2-CRT-SECURE-LOCAL", scope="build")[1]
      and not on("R-T1-CRT-NONSTDC-EXT", scope="build")[0] and on("R-T1-CRT-NONSTDC-EXT", scope="warn")[0])
check("1·3단계는 모든 범위에서, 5단계는 all 에서만 켜짐",
      all(on("R-T3-GETS-REMOVED", scope=s)[0] for s in V.SCOPES)
      and not on("R-T3-STD-HEADER-NEED", scope="warn")[0] and on("R-T3-STD-HEADER-NEED", scope="all")[0])
check("compat_max: 남은 보안 CRT 호출 목록(R-T3-CRT-SECURE-W)은 --compat-llm 2 이하에서만(3 이면 sLLM 규칙이 맡는다)",
      on("R-T3-CRT-SECURE-W", compat=2, scope="warn")[0] and not on("R-T3-CRT-SECURE-W", compat=3, scope="warn")[0]
      and on("R-T3-CRT-SECURE-REST", compat=3, scope="warn")[0] and not on("R-T3-CRT-SECURE-REST", compat=3, scope="build")[0])
twins = [r for r in V.RULES if r.get("twin_of")]
check("설정 항목의 코드 처리 짝 11개(0.16.2: register, 동적 예외 지정은 규칙이 지워 짝이 없다): 이름은 R-T3-…-FIX, 단계는 원래 설정 규칙과 같고, 켜지는 범위는 그 단계를 따른다",
      len(twins) == 11 and all(r["id"].endswith("-FIX") and r["tier"] == "T3" and V.rule_level(r) == V.rule_level(rule(r["twin_of"]))
                                for r in twins)
      and all(not V.rule_state(r, dict(env(scope="build", to_vs="2026", to_cpp="c++latest"), compat=2))[0] for r in twins))
uf = os.path.join(work, "rules_bad.json")
with open(uf, "w", encoding="utf-8") as f:
    json.dump({"rules": [{"id": "U-1", "tier": "T3", "category": "x", "title": "t", "pattern": "abc", "when": {"deprecated": "fix"}}]}, f)
uf2 = os.path.join(work, "rules_bad2.json")
with open(uf2, "w", encoding="utf-8") as f:
    json.dump({"rules": [{"id": "U-2", "tier": "T3", "category": "x", "title": "t", "pattern": "abc", "level": 9}]}, f)


def load_err(p):
    """사용자 규칙 파일의 입력 오류 글"""
    try:
        V.load_rules(p)
        return ""
    except V.UserInputError as e:
        return str(e)
    except Exception as e:                                     # 다른 예외도 거절로 본다
        return "예외: %s" % e


check("사용자 규칙: when.deprecated 와 0~5 밖의 level 은 거절", load_err(uf) != "" and load_err(uf2) != "")

# ---------------------------------------------------------------- 2. 사용 중단 목록과 새 탐지
check("보안 CRT 설정 규칙의 탐지가 넓어짐(0.16.0 의 41개 + 새 127개 + TCHAR 60개), 변환 판정 목록은 0.16.0 그대로(41개)",
      len(V._SCRT_OLD.split("|")) == 41 and len(V._SCRT_NEW.split("|")) == 127 and len(V._SCRT_TCHAR.split("|")) == 60
      and len(hits("R-T0-CRT-SECURE", "void f(){ char b[4]; _mbscat(b, \"x\"); _tcscpy(b, \"x\"); }")) == 2)
h = hits("R-T3-CRT-SECURE-REST", "void f(){ char b[8]; _mbscat(b, \"x\"); }")
check("새로 더한 보안 CRT 이름은 sLLM 에 보내지 않고 사유를 달아 보류", len(h) == 1 and h[0][2].startswith("보류(자동 변환·sLLM 대상 밖)"))
check("POSIX 82개를 더해 99개, 설정 정의 _CRT_NONSTDC_NO_DEPRECATE",
      len(V._NONSTDC_NEW.split("|")) == 82 and "_CRT_NONSTDC_NO_DEPRECATE" in rule("R-T0-CRT-NONSTDC").get("defines", []))
c1 = "#include <io.h>\nint f(){ int h = open(\"a\", 0); obj.open(1); p->open(2); return chmod(\"a\",0); }\n"
check("POSIX 조건부 치환: 선언하는 CRT 헤더가 include 되면 호출만 밑줄 이름으로(멤버 호출은 그대로)",
      hits("R-T1-CRT-NONSTDC-EXT", c1) == [("open", "_open", ""), ("chmod", "_chmod", "")] and hits("R-T3-CRT-NONSTDC-HOLD", c1) == [])
c2 = "int f(){ return chmod(\"a\",0); }\n"
check("POSIX 조건부 치환: CRT 헤더를 include 하지 않으면 바꾸지 않고 보류로", hits("R-T1-CRT-NONSTDC-EXT", c2) == []
      and [x[0] for x in hits("R-T3-CRT-NONSTDC-HOLD", c2)] == ["chmod"])
c3 = "#include <io.h>\nint chmod(const char* p, int m);\nint f(){ return chmod(\"a\",0); }\n"
check("POSIX 조건부 치환: 패키지가 같은 이름을 선언하면 바꾸지 않고 보류(선언 자리는 잡지 않음)",
      hits("R-T1-CRT-NONSTDC-EXT", c3) == [] and len(hits("R-T3-CRT-NONSTDC-HOLD", c3)) == 1)
c4 = "#include <wchar.h>\nvoid f(){ wchar_t b[8]; swprintf(b, L\"%d\", 1); swprintf(b, 8, L\"%d\", 1); wcstok(b, L\" \"); }\n"
check("옛 꼴 swprintf(개수 인자 없음)만 잡고, 표준 꼴은 잡지 않음. 인자 둘의 wcstok 은 수동 검토",
      [x[0] for x in hits("R-T0-SWPRINTF-OLD", c4)] == ["swprintf("] and [x[0] for x in hits("R-T3-WCSTOK-OLD", c4)] == ["wcstok("])
check("Winsock 사용 중단 51개, 설정 정의 _WINSOCK_DEPRECATED_NO_WARNINGS",
      len(V._WINSOCK_DEP.split("|")) == 51 and "_WINSOCK_DEPRECATED_NO_WARNINGS" in rule("R-T0-WINSOCK-DEPR").get("defines", []))
check("C++20 에서 없앤 기능: 설정 규칙(_HAS_FEATURES_REMOVED_IN_CXX20=1, 2단계)과 코드 규칙이 c++20 에서 켜짐",
      "_HAS_FEATURES_REMOVED_IN_CXX20=1" in rule("R-T0-STD20-REMOVED").get("defines", [])
      and on("R-T0-STD20-REMOVED", to_cpp="c++20", scope="build")[0] and on("R-T3-STD20-REMOVED", to_cpp="c++20", scope="all")[0]
      and not on("R-T3-STD20-REMOVED", to_cpp="c++20", scope="warn")[0])
FIX = '''#pragma once
__declspec(deprecated("This function or variable may be unsafe. Consider using foo_s instead. To disable deprecation, use _CRT_SECURE_NO_WARNINGS."))
char* __cdecl foo(char* a);
__declspec(deprecated("The POSIX name for this item is deprecated. Instead, use the ISO C and C++ conformant name: _bar."))
int __cdecl bar(int);
[[deprecated("warning STL4999: x is deprecated")]] int baz;
__declspec(deprecated("This function or variable has been superceded by newer library or operating system functionality."))
unsigned __cdecl qux(void);
__declspec(deprecated("use inet_pton() instead or define _WINSOCK_DEPRECATED_NO_WARNINGS"))
int __stdcall wsold(const char*);
'''
pd = V.parse_deprecations(FIX)
check("헤더 전처리 결과 읽기(안 B): 계열별로 이름을 모음", list(pd["secure"]) == ["foo"] and list(pd["posix"]) == ["bar"]
      and list(pd["stl"]) == ["baz"] and list(pd["obsolete"]) == ["qux"] and list(pd["winsock"]) == ["wsold"])
e2 = dict(env(scope="build"), settings_flags=["/D_CRT_SECURE_NO_WARNINGS", "/wd5033"])
fl = V.cl_flags_for(e2, {}, work)
check("컴파일 검사의 옵션에 이번 실행이 안내한 설정(정의, 옵션)을 더함", "/D_CRT_SECURE_NO_WARNINGS" in fl and "/wd5033" in fl)
check("설정 규칙에 컴파일 검사용 정의·옵션이 있음(register /wd5033, 동적 예외 /wd5040, 문자열 /Zc:strictStrings-)",
      "/wd5033" in rule("R-T0-REGISTER").get("cl_opts", []) and "/wd5040" in rule("R-T0-DYN-EXCEPT").get("cl_opts", [])
      and "/Zc:strictStrings-" in rule("R-T0-STRICT-STRINGS").get("cl_opts", []))

# ---------------------------------------------------------------- 3. 실행(build / warn / all / suppress)
SRC = '''#include <stdio.h>
#define VER "1.0"
#include <string.h>
#include <io.h>
void Fm(const char* src)
{
    char buf[32];
    strcpy(buf, "abc");
    printf("%s"VER, src);
    int h = open("a.txt", 0);
    _mbscat((unsigned char*)buf, (const unsigned char*)"x");
#if _MSC_VER == 1500
    int v = 1;
#endif
}
'''
pkg = make_pkg("PKG161", (("Src/A.cpp", SRC),))


def run(scope, *extra):
    """한 범위로 돌리고 결과 파일을 읽는 함수를 돌려준다"""
    outb = os.path.join(work, "runs_" + scope)
    code, text = cli("run", "--package", pkg, "--from-vs", "2008", "--to-vs", "2022", "--no-llm", "--no-compile", "--compat-llm", "2",
                     "--scope", scope, *extra, out=outb)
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
ca, ta, ra, ba = run("all")
cs, ts, rs, bs = run("suppress")
check("네 범위 모두 실행이 끝남(입력 오류 없음)", all(c in (0, 1, 4) for c in (cb, cw, ca, cs)) and not any("입력 오류" in t for t in (tb, tw, ta, ts)))
check("build: 경고(4단계)만 나는 코드는 고치지 않음(strcpy, open 그대로), 1단계(_MSC_VER 분기)는 수동 검토",
      "strcpy_s" not in rb("changed", "Src", "A.cpp") and "_open(" not in rb("changed", "Src", "A.cpp")
      and "R-T3-MSC-VER-BRANCH" in rb("manual_review.md"))
check("build: 경고를 끄는 설정 안내는 늘 냄(_CRT_SECURE_NO_WARNINGS, _CRT_NONSTDC_NO_DEPRECATE)",
      "_CRT_SECURE_NO_WARNINGS" in rb("project_settings.md") and "_CRT_NONSTDC_NO_DEPRECATE" in rb("project_settings.md"))
aw = rw("changed", "Src", "A.cpp")
check("warn: 지역 배열의 strcpy 를 보안 함수로, io.h 를 include 한 open 을 _open 으로",
      "strcpy_s(buf, sizeof(buf), \"abc\");" in aw and "_open(\"a.txt\", 0)" in aw)
wl = [l for l in rw("manual_review.md").splitlines() if "R-T3-CRT-SECURE-W" in l]   # 남은 보안 CRT 호출 목록의 줄
check("warn: 바꾸지 못한 새 이름(_mbscat)은 남은 보안 CRT 호출 목록에, 2단계가 바꾼 strcpy 는 목록에 없음(1곳, 11줄)",
      len(wl) == 1 and "1곳" in wl[0] and "첫 위치 11줄" in wl[0])
check("warn 과 all: 설정 안내도 같음", "_CRT_SECURE_NO_WARNINGS" in rw("project_settings.md") and "_CRT_SECURE_NO_WARNINGS" in ra("project_settings.md"))
check("all: warn 과 같은 코드 수정(이 패키지에는 5단계 항목이 없음)", ra("changed", "Src", "A.cpp") == aw)
patch = rs("diff", "all.patch")                              # 안내 모드의 제안
check("suppress: 고친 코드 사본(out/changed)에 파일이 없고, diff 에는 build 범위의 제안(1단계 리터럴 공백)만 있음",
      bs != "" and not any(fs for _r, _d, fs in os.walk(os.path.join(bs, "out", "changed")))
      and '"%s" VER' in patch.replace("\r", "") and "strcpy_s" not in patch and "_open(" not in patch)
check("build 의 고친 사본은 suppress 의 제안과 같은 수정(1단계 리터럴 공백)을 담음", '"%s" VER' in rb("changed", "Src", "A.cpp"))
check("suppress: 보고서·빌드 안내에 안내 모드와 all.patch 가 나옴",
      "안내 모드(--scope suppress)" in rs("report.md") and "all.patch" in rs("build_guide.md"))
check("보고서: 처리 범위 줄과 빌드 영향 단계별 집계 표",
      "처리 범위(--scope): build" in rb("report.md") and "빌드 영향 단계별 집계" in rb("report.md")
      and "처리 범위(--scope): warn" in rw("report.md"))
con = sqlite3.connect(os.path.join(bb, "state.db"))
row = con.execute("SELECT value FROM meta WHERE key='settings_flags'").fetchone()
con.close()
check("설정 안내의 정의가 컴파일 검사 옵션으로 남음(재처리도 쓴다)", row is not None and "/D_CRT_SECURE_NO_WARNINGS" in json.loads(row[0]))
check("Windows 가 아니면 헤더 전처리(안 B)를 건너뜀(결과 파일 없음)", not os.path.isfile(os.path.join(bb, "out", "deprecation_scan.md")))

# ---------------------------------------------------------------- 4. 명령과 문서
code, text = cli("rules", "--from-vs", "2008", "--to-vs", "2022")
check("rules: 단계 칸이 나오고 기본 범위(build)에서 보안 CRT 변환은 꺼짐", code == 0 and "4단계" in text and "환경" in text)
code, text = cli("rules", "--coverage")
check("rules --coverage: 단계 칸과 설명 줄", code == 0 and "단계" in text and len(V.coverage_rows(V.RULES)[0]) == 7)
code, text = cli("rules", "--scope", "warn", "--from-vs", "2008", "--to-vs", "2022")
check("rules --scope warn 을 받음", code == 0)
ps = V.read_bytes(os.path.join(vdir, "Invoke-VersionUpdate.ps1")) if os.path.isfile(os.path.join(vdir, "Invoke-VersionUpdate.ps1")) else b""
check("Invoke-VersionUpdate.ps1: -Scope(suppress, build, warn, all)를 --scope 로 넘기고 -Deprecated 는 없음. BOM, CRLF 그대로",
      ps.startswith(b"\xef\xbb\xbf") and b"[string]$Scope" in ps and b"'suppress', 'build', 'warn', 'all'" in ps
      and b'"--scope", $Scope' in ps and b"Deprecated" not in ps and ps.count(b"\n") == ps.count(b"\r\n"))
u = V.usage_text(md=True)
check("사용 예 표: --deprecated 가 없고 --scope warn/all/suppress 예가 있음",
      "--deprecated" not in u and "--scope warn" in u and "--scope all" in u and "--scope suppress" in u)

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
