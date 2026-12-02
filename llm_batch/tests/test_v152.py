"""0.15.2: 결함·일관성 고침과 결정한 정책(문서 62).
  형식·리터럴(%.d, 주석, 역슬래시 이음, 문자열 상수, #define 문자열), 2단계 규칙의 같은 판정(추적), 보안 CRT 정책(--deprecated),
  막힌 헤더의 원인, 프로젝트 자체 헤더 폴더 자동 추가(/showIncludes), 추정 구성, 백업 의존성 읽기 전용, 결과 단계
사용: python test_v152.py <vupdate.py 가 있는 폴더> <작업 폴더>
모의 컴파일러를 쓴다(실제 cl 이 아니다). 옛 시험 보조(vtest_shim)를 쓰지 않는다(새 기본값 그대로)."""
import os, re, shutil, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))


CL = {"calls": []}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """따옴표 include 를 cl 처럼 찾는다(적은 파일의 폴더, include 한 파일들의 폴더, /I). /showIncludes 면 고른 헤더를 적는다"""
    inc = [f[2:] for f in flags if f.startswith("/I")]
    CL["calls"].append((src_abs, list(flags)))
    diags, notes = [], []

    def walk(path, chain, depth):
        if depth > 8:
            return False
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            return False
        for no, line in enumerate(text.split("\n"), 1):
            m = re.match(r'\s*#\s*include\s*"([^"]+)"', line)
            if not m:
                continue
            name = m.group(1).replace("\\", "/")
            dirs = [os.path.dirname(path)] + [os.path.dirname(p) for p in reversed(chain)] + inc
            hit = next((os.path.join(d, name) for d in dirs if os.path.isfile(os.path.join(d, name))), None)
            if hit is None:
                diags.append({"file": path, "line": no, "kind": "fatal error", "code": "C1083",
                              "msg": "포함 파일을 열 수 없습니다. '%s': No such file or directory" % m.group(1)})
                return True
            notes.append("Note: including file: %s%s" % (" " * (depth + 1), os.path.normpath(hit)))
            if walk(hit, chain + [path], depth + 1):
                return True
        return False

    walk(src_abs, [], 0)
    raw = "\n".join("%s(%d): %s %s: %s" % (d["file"], d["line"], d["kind"], d["code"], d["msg"]) for d in diags)
    if "/showIncludes" in flags:
        raw = "\n".join(notes) + "\n" + raw
    return True, diags, raw


V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "sdk_math_h": "fake", "mfc_afxwin_h": "", "vs_root": "fake", "vsdevcmd": "fake",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl


def make_pkg(name, files):
    root = os.path.join(work, name)
    for rel, text in files:
        V.write_bytes(os.path.join(root, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))
    return root


def run(tag, pkg, **over):
    CL["calls"].clear()
    base = dict(no_llm=True)
    base.update(over)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, "", **base))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"run": ctx.run_dir, "files": {r["path"]: (r["kind"], r["status"], r["note"] or "") for r in st.q("SELECT path, kind, status, note FROM files")},
               "edits": [dict(r) for r in st.q("SELECT path, origin, ref, before, after, status FROM edits ORDER BY path, start")],
               "issues": [dict(r) for r in st.q("SELECT path, line, rule_id, status, note FROM issues ORDER BY path, line")],
               "auto": st.get_meta("inc_auto", {}) or {}, "unres": st.get_meta("inc_unresolved", []) or [],
               "guess": st.get_meta("compile_guess", {}) or {}, "calls": list(CL["calls"])}
    finally:
        ctx.store.close()
        V._SINK.close()
    p = os.path.join(res["run"], "out", "report.md")
    res["report"] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    p = os.path.join(res["run"], "out", "backup_excluded.md")
    res["bk"] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return res


def changed(res, rel):
    p = os.path.join(res["run"], "out", "changed", *rel.split("/"))
    return open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else ""


# ---------------------------------------------------------------- 1. 형식·리터럴
N = lambda *a: V._scrt_need("sprintf", list(a), "cp949")
check("%.d 는 정밀도 0(읽지 못함이 아니다), %.s 는 0자", N('"%.d|%.s"', "n", "s")[1] == 12)
check("인자의 주석을 지우고 읽음(주석 안의 따옴표를 글로 세지 않음)", N('"%d" /* "xxxxxxxxxx" */', "1")[1] == 1)
check("줄 끝 역슬래시로 이은 리터럴", V._scrt_need("strcpy", ['"abc\\\n"'], "cp949")[1] == 3)
check("%s 에 문자열 상수: 그 길이", N('"%s-%s"', '"ABCD"', '"xy"')[1] == 7)

# ---------------------------------------------------------------- 2. 2단계 규칙의 같은 판정, #define 문자열, 보안 CRT 정책
SRC2 = r'''#include <string.h>
#include <stdio.h>
#define APP_NAME "MESAPP"
#define VER "1.0"
#define VER2 "1.0.10"
struct REC { char szName[16]; int n; };
static char g_buf[32];
void A(void)
{
    strcpy(g_buf, "abc");
}
void B(struct REC* p)
{
    strcpy(p->szName, "abc");
}
void C(void)
{
    char sz[32];
    sprintf(sz, "%s %s", APP_NAME, VER2);
    puts(sz);
}
'''
pk2 = make_pkg("P2", (("Src/A.cpp", SRC2),))
r3 = run("lv3", pk2, compat_llm=2, no_compile=True)
c3 = changed(r3, "Src/A.cpp")
check("2단계 규칙: 파일의 static 배열을 받는 쪽 검사와 같은 판정으로 바꿈(sLLM 없이)", "strcpy_s(g_buf, sizeof(g_buf), \"abc\");" in c3)
check("2단계 규칙: --fix-level 3(기본)이면 필드 목적지를 따라가 증명해 바꿈", "strcpy_s(p->szName, sizeof(p->szName), \"abc\");" in c3)
check("#define 문자열 상수의 길이로 증명(MESAPP 6자 + VER2 6자)", "sprintf_s(sz, sizeof(sz), \"%s %s\", APP_NAME, VER2);" in c3)
check("보고서: 따라가 증명해 규칙으로 바꾼 호출과 필요한 단계", "따라가 증명해 규칙으로 바꾼 호출: member 1(위험도 중간, 필요한 단계 --fix-level 3)" in r3["report"])
r1 = run("lv1", pk2, compat_llm=2, no_compile=True, fix_level="1")
c1 = changed(r1, "Src/A.cpp")
check("--fix-level 1 이면 필드는 따라가지 않아 그대로(static 배열은 추적 없이도 증명)",
      "strcpy(p->szName, \"abc\");" in c1 and "strcpy_s(g_buf, sizeof(g_buf), \"abc\");" in c1)
rs = run("sup", pk2, compat_llm=2, no_compile=True, deprecated="suppress")
check("보안 CRT 정책: --deprecated suppress 면 2단계여도 보안 함수로 바꾸지 않고 경고만 끔",
      "_s(" not in changed(rs, "Src/A.cpp") and "바꾸지 않고 경고만 끈다" in rs["report"]
      and not any(i["rule_id"] == "R-T2-CRT-SECURE-LOCAL" for i in rs["issues"]))
check("보고서: 보안 CRT 정책 한 줄", "보안 CRT 정책(0.16.1)" in r3["report"] and "(지금 --scope all: 바꾼다)" in r3["report"])
check("보고서: 결과 단계 표(적용, 설정으로 해결, 호출 전 판정, 보낸 뒤 미수정, 대기, 수동, 비고 그룹/위치, 작업/호출)",
      "| 처리 단계 | 적용 | 설정으로 해결 | 호출 전 판정 | 보낸 뒤 미수정 | 대기 | 수동 | 비고 그룹/위치 | 작업/호출 |" in r3["report"])
src_m = SRC2.replace('#define VER2 "1.0.10"', '#define VER2 "1.0.10"\n#ifdef X\n#define APP_NAME GetName()\n#endif')
pk2b = make_pkg("P2B", (("Src/A.cpp", src_m),))
rb = run("macro", pk2b, compat_llm=2, no_compile=True)
check("리터럴이 아닌 정의가 하나라도 있는 매크로는 길이를 정하지 않음(보류)", "sprintf(sz, \"%s %s\", APP_NAME, VER2);" in changed(rb, "Src/A.cpp") or not changed(rb, "Src/A.cpp"))

# ---------------------------------------------------------------- 3. 프로젝트 자체 헤더 폴더, 막힌 헤더, 추정 구성
VCX = '''<?xml version="1.0" encoding="utf-8"?>
<Project DefaultTargets="Build" ToolsVersion="12.0" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
<ItemGroup Label="ProjectConfigurations"><ProjectConfiguration Include="Release|Win32"><Configuration>Release</Configuration><Platform>Win32</Platform></ProjectConfiguration></ItemGroup>
<PropertyGroup Condition="'$(Configuration)|$(Platform)'=='Release|Win32'" Label="Configuration"><PlatformToolset>v120</PlatformToolset><CharacterSet>MultiByte</CharacterSet></PropertyGroup>
<ItemDefinitionGroup Condition="'$(Configuration)|$(Platform)'=='Release|Win32'"><ClCompile><PreprocessorDefinitions>WIN32</PreprocessorDefinitions></ClCompile></ItemDefinitionGroup>
<ItemGroup>%s</ItemGroup>
</Project>
'''
MAIN = '#include <string.h>\n#include "Util.h"\n#include "Shared.h"\nvoid F()\n{\n    char buf[8];\n    strcpy(buf, "x");\n}\n'
pk3 = make_pkg("P3", (
    ("App/App.vcxproj", VCX % '<ClCompile Include="Src\\Main.cpp" />'),
    ("App/Src/Main.cpp", MAIN),
    ("App/Inc/Util.h", "#pragma once\n#define UTIL 1\n"),             # App 폴더 아래의 프로젝트 자체 헤더(프로젝트의 /I 에 없음)
    ("Plc/Plc.vcxproj", VCX % '<ClCompile Include="P.cpp" /><ClInclude Include="Inc\\Util.h" />'),
    ("Plc/P.cpp", '#include "Inc/Util.h"\nint P() { return 0; }\n'),
    ("Plc/Inc/Util.h", "#pragma once\n#define PLC_UTIL 2\n"),          # 같은 이름의 PLC 헤더: App 에 쓰지 않는다
    ("Lib1/Shared.h", "#pragma once\n"), ("Lib2/Shared.h", "#pragma once\n"),   # 프로젝트 밖에 같은 이름 둘: 정하지 못함
    ("Loose/Extra.cpp", '#include <string.h>\nvoid E()\n{\n    char b[8];\n    strcpy(b, "y");\n}\n'),
))
r4 = run("inc", pk3, compat_llm=2)
app_auto = r4["auto"].get("App/App.vcxproj") or []
check("자체 헤더: App 의 Util.h 는 App 폴더 아래의 하나만 근거로 App 의 /I 에 App/Inc 를 더함(PLC 의 같은 이름은 쓰지 않음)",
      [x["dir"] for x in app_auto] == ["App/Inc"] and app_auto[0]["evidence"] == "프로젝트 폴더 아래" and not r4["auto"].get("Plc/Plc.vcxproj"))
flags_main = [f for src, f in r4["calls"] if src.replace("\\", "/").endswith("App/Src/Main.cpp")]
check("자체 헤더: 원본과 수정본의 컴파일에 같은 /I(끝)와 /showIncludes 를 줌",
      len(flags_main) >= 2 and all(any(x.startswith("/I") and x.replace("\\", "/").endswith("App/Inc") for x in fl) and "/showIncludes" in fl for fl in flags_main)
      and all([x for x in fl if x.startswith("/I")][-1].replace("\\", "/").endswith("App/Inc") for fl in flags_main))
check("자체 헤더: 후보가 프로젝트 밖에 둘인 Shared.h 는 더하지 않고 후보와 까닭을 보고",
      any(u["header"] == "Shared.h" and len(u["cands"]) == 2 for u in r4["unres"]) and "자동으로 더하지 않은 include" in r4["report"])
check("자체 헤더: 보고서에 더한 폴더·근거·실제로 고른 헤더(/showIncludes)",
      "| App/App.vcxproj | App/Inc | Util.h | App/Inc/Util.h | 프로젝트 폴더 아래 |" in r4["report"] and "Inc/Util.h" in r4["report"].split("실제로 고른 헤더")[-1])
check("막힌 헤더: 정상 후보가 둘이면 '정상 후보 2곳'과 include 위치, 프로젝트를 적음",
      "정상 후보 2곳(Lib1/Shared.h, Lib2/Shared.h)" in r4["report"] and "include 위치: App/Src/Main.cpp:3" in r4["report"])
check("추정 구성: 프로젝트에 실리지 않은 Loose/Extra.cpp 는 추정 구성으로 적음",
      "Loose/Extra.cpp" in r4["guess"] and "추정해 컴파일 검사했다(추정 구성" in r4["report"])

# ---------------------------------------------------------------- 4. 백업 의존성: 읽기 전용, 경로로 본 것, 백업만 있으면 백업 탓
pk5 = make_pkg("P5", (
    ("Src/Main.cpp", '#include <string.h>\n#include "../Inc_bak/Shared.h"\nvoid F()\n{\n    char b[8];\n    strcpy(b, "x");\n}\n'),
    ("Inc_bak/Shared.h", '#pragma once\n#include <string.h>\ninline void S() { char t[8]; strcpy(t, "y"); }\n'),
    ("Inc_bak/Unused.h", "#pragma once\n"),
    ("Old_bak/Gone.h", "#pragma once\n"),
    ("Src/Use.cpp", '#include "Gone.h"\nint G() { return 0; }\n'),
))
r5 = run("bk", pk5, compat_llm=2)
sh = r5["files"].get("Inc_bak/Shared.h", ("", "", ""))
check("백업 의존성: 경로로 include 한 백업 이름의 헤더는 읽기 전용 의존성(스냅샷에 있고 고치지 않음)",
      sh[0] == "source" and sh[1] == "범위제외" and sh[2].startswith("의존성(읽기 전용)") and not any(e["path"] == "Inc_bak/Shared.h" for e in r5["edits"])
      and "백업이 아닌 소스가 이 경로로 include 함" in r5["bk"] and "읽기 전용 의존성으로 둔 파일" in r5["bk"])
check("백업 의존성: 쓰지 않는 백업은 빼고, 고칠 파일은 그대로 고침",
      r5["files"].get("Inc_bak/Unused.h", ("",))[0] == "backup" and "strcpy_s(b, sizeof(b), \"x\");" in changed(r5, "Src/Main.cpp"))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
