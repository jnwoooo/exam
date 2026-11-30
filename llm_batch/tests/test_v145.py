"""0.14.5: 공통 헤더를 찾지 못하던 원인(include 폴더 해석), 미수정 목록 전체, 보안 함수 보류 조건의 추적 옵션(문서 58).

사용: python test_v145.py <vupdate.py 가 있는 폴더> <작업 폴더>
주의: 실제 cl.exe 를 부르지 않는다. 모의 컴파일러가 cl 의 include 찾기 순서(적은 파일의 폴더 -> 그 파일을 include 한 파일들의
      폴더 -> /I 순서)로 헤더를 찾고, 못 찾으면 C1083(치명적 오류)을 낸다. 실제 cl 의 동작은 Windows PC 에서 따로 확인해야 한다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'
import os, re, shutil, sqlite3, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
import vtest_shim  # noqa: F401  (0.15.0) 옛 시험은 옛 기본값으로

shutil.rmtree(work, ignore_errors=True)
checks = []


def check(name, ok):
    checks.append((name, bool(ok)))


CL = {"calls": []}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """cl 의 따옴표 include 찾기: 적은 파일의 폴더, 그 파일을 include 한 파일들의 폴더(가까운 것부터), /I 순서"""
    inc = [f[2:] for f in flags if f.startswith("/I")]
    CL["calls"].append((src_abs, inc))
    diags = []

    def walk(path, chain, depth):
        if depth > 8:
            return
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            return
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
            if walk(hit, chain + [path], depth + 1):
                return True
        return False

    walk(src_abs, [], 0)
    return True, diags, "\n".join("%s(%d): %s %s: %s" % (d["file"], d["line"], d["kind"], d["code"], d["msg"]) for d in diags)


V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "sdk_math_h": "fake", "mfc_afxwin_h": "", "vs_root": "fake", "vsdevcmd": "fake",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl


def make_pkg(name, files):
    root = os.path.join(work, name)
    for rel, text in files:
        V.write_bytes(os.path.join(root, *rel.split("/")), text.replace("\n", "\r\n").encode("utf-8"))
    return root


def run(tag, pkg, **over):
    CL["calls"].clear()
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, "", no_llm=True, **over))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        ver = {r["path"]: (r["result"], r["detail"] or "") for r in ctx.store.q("SELECT path, result, detail FROM verifications WHERE level='L3'")}
        projects = ctx.store.get_meta("projects", {}) or {}
    finally:
        ctx.store.close()
        V._SINK.close()
    return {"run": ctx.run_dir, "ver": ver, "projects": projects}


def rd(res, *p):
    f = os.path.join(res["run"], "out", *p)
    return open(f, encoding="utf-8").read() if os.path.isfile(f) else ""


SRC = 'void F%s()\n{\n    char buf[8];\n    strcpy(buf, "x");\n}\n'
VCPROJ = '''<?xml version="1.0" encoding="utf-8"?>
<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="App">
<Configurations>
<Configuration Name="Release|Win32" InheritedPropertySheets="..\\Props\\Common.vsprops" CharacterSet="2">
<Tool Name="VCCLCompilerTool" AdditionalIncludeDirectories="&quot;..\\Common\\Inc&quot;;&quot;$(SolutionDir)Shared\\Inc&quot;" PreprocessorDefinitions="WIN32"/>
</Configuration>
<Configuration Name="Debug|Win32" CharacterSet="2">
<Tool Name="VCCLCompilerTool" AdditionalIncludeDirectories="..\\DbgInc"/>
</Configuration>
</Configurations>
<Files><File RelativePath=".\\Main.cpp"></File><File RelativePath=".\\Dbg.cpp"></File></Files>
</VisualStudioProject>
'''
VSPROPS = '''<?xml version="1.0" encoding="utf-8"?>
<VisualStudioPropertySheet ProjectType="Visual C++" Version="8.00" Name="Common">
<Tool Name="VCCLCompilerTool" AdditionalIncludeDirectories="&quot;$(LibRoot)\\Inc&quot;"/>
<UserMacro Name="LibRoot" Value="$(SolutionDir)Lib"/>
</VisualStudioPropertySheet>
'''
VCXPROJ = '''<?xml version="1.0" encoding="utf-8"?>
<Project DefaultTargets="Build" ToolsVersion="4.0" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
<ItemGroup Label="ProjectConfigurations"><ProjectConfiguration Include="Release|Win32"><Configuration>Release</Configuration><Platform>Win32</Platform></ProjectConfiguration></ItemGroup>
<ImportGroup Label="PropertySheets"><Import Project="$(UserRootDir)\\Microsoft.Cpp.$(Platform).user.props" /><Import Project="..\\Props\\Tool.props" /></ImportGroup>
<ItemDefinitionGroup Condition="'$(Configuration)|$(Platform)'=='Release|Win32'"><ClCompile><AdditionalIncludeDirectories>%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories></ClCompile></ItemDefinitionGroup>
<ItemGroup><ClCompile Include="T.cpp" /></ItemGroup>
</Project>
'''
PROPS = '''<?xml version="1.0" encoding="utf-8"?>
<Project ToolsVersion="4.0" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
<PropertyGroup Label="UserMacros"><ToolInc>$(MSBuildThisFileDirectory)..\\ToolInc</ToolInc></PropertyGroup>
<ItemDefinitionGroup><ClCompile><AdditionalIncludeDirectories>$(ToolInc);$(OracleHome)\\include;%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories></ClCompile></ItemDefinitionGroup>
</Project>
'''
SLN = '''Microsoft Visual Studio Solution File, Format Version 10.00
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "App", "App\\App.vcproj", "{11111111-1111-1111-1111-111111111111}"
EndProject
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "Tool", "Tool\\Tool.vcxproj", "{22222222-2222-2222-2222-222222222222}"
EndProject
'''
pkg1 = make_pkg("V145A", (
    ("Mes.sln", SLN), ("App/App.vcproj", VCPROJ), ("Props/Common.vsprops", VSPROPS), ("Tool/Tool.vcxproj", VCXPROJ), ("Props/Tool.props", PROPS),
    ("Common/Inc/Common.h", "#pragma once\n#include \"CommonSub.h\"\n"), ("Common/Inc/CommonSub.h", "#pragma once\n"),
    ("Shared/Inc/Sh.h", "#pragma once\n"), ("Lib/Inc/LibDef.h", "#pragma once\n"), ("DbgInc/DbgOnly.h", "#pragma once\n"),
    ("ToolInc/TI.h", "#pragma once\n"), ("Tool/Common.h", "#pragma once\n// 같은 이름의 다른 파일\n"),
    ("App/Main.cpp", '#include <string.h>\n#include "Common.h"\n#include "Sh.h"\n' + SRC % "1"),
    ("App/Lib.cpp", '#include <string.h>\n#include "LibDef.h"\n' + SRC % "2"),
    ("App/Dbg.cpp", '#include <string.h>\n#include "DbgOnly.h"\n' + SRC % "3"),
    ("Tool/T.cpp", '#include <string.h>\n#include "TI.h"\n' + SRC % "4"),
    ("App/Sub/Extra.cpp", '#include <string.h>\n#include "Common.h"\n' + SRC % "5"),
))
r1 = run("a", pkg1, compat_llm=2)
for k, v in sorted(r1["ver"].items()):
    print("  L3", k, v[0], v[1][:110])
app = r1["projects"].get("App/App.vcproj", {}).get("configs", [{}])[0]
print("  App inc_rel:", app.get("inc_rel"), "skip:", app.get("inc_skip"))


def passed(rel):
    v = r1["ver"].get(rel)
    return v and v[0].startswith("통과")


check("1 VS2008 .vcproj 의 &quot;..\\Common\\Inc&quot; 를 풀어 Common.h(와 그 안의 CommonSub.h)를 찾음", passed("App/Main.cpp"))
check("2 $(SolutionDir)Shared\\Inc 를 .sln 의 폴더(패키지 루트)로 풂(프로젝트 폴더 기준이 아님)", "Shared/Inc" in (app.get("inc_rel") or []))
check("3 속성 시트(.vsprops)의 사용자 매크로 $(LibRoot)=$(SolutionDir)Lib 를 풀어 LibDef.h 를 찾음", passed("App/Lib.cpp"))
check("4 Debug 구성에만 적힌 include 폴더(..\\DbgInc)도 뒤에 붙여 DbgOnly.h 를 찾음", passed("App/Dbg.cpp"))
check("3 .vcxproj 가 가져오는 .props 의 $(MSBuildThisFileDirectory)..\\ToolInc 를 풀어 TI.h 를 찾음", passed("Tool/T.cpp"))
check("5 어느 프로젝트에도 없는 App/Sub/Extra.cpp: 폴더가 가까운 App 의 설정으로 Common.h 를 찾음", passed("App/Sub/Extra.cpp"))
tool = r1["projects"].get("Tool/Tool.vcxproj", {}).get("configs", [{}])[0]
check("6 풀지 못한 매크로($(OracleHome))는 inc_skip 에 남고 project_settings 에 보임",
      any("OracleHome" in raw for raw, _w in tool.get("inc_skip") or []) and "풀지 못한 include 폴더" in rd(r1, "preflight.md") + rd(r1, "project_settings.md"))

# 같은 이름의 헤더가 있지만 include 폴더에 없는 경우: 안내에 같은 이름을 모두 보인다
pkg2 = make_pkg("V145B", (
    ("App/App.vcproj", VCPROJ.replace("&quot;..\\Common\\Inc&quot;;", "").replace(' InheritedPropertySheets="..\\Props\\Common.vsprops"', "")),
    ("Common/Inc/Common.h", "#pragma once\n"), ("Tool/Common.h", "#pragma once\n"),
    ("App/Main.cpp", '#include <string.h>\n#include "Common.h"\n' + SRC % "1"),
))
r2 = run("b", pkg2, compat_llm=2)
rep2 = rd(r2, "report.md")
check("6 막힌 헤더 안내: 같은 이름이 2곳 있음과 그 경로를 모두 보임",
      "정상 후보 2곳" in rep2 and "Common/Inc/Common.h" in rep2 and "Tool/Common.h" in rep2 and "include 위치: App/Main.cpp:2" in rep2)   # (0.15.2) 문구

# ---------------------------------------------------------------- 7. 미수정 목록 전체
lines = ["#include <string.h>", "void G()", "{"]
for k in range(35):                                             # 사유가 서로 다른 미수정 35가지(배열 크기와 길이가 다르다)
    n = 4 + k
    lines.append('    char b%d[%d]; strcpy(b%d, "%s");' % (k, n, k, "y" * (n + 3)))
lines.append("}")
pkg3 = make_pkg("V145C", (("Src/Many.cpp", "\n".join(lines) + "\n"),))
r3 = run("c", pkg3, compat_llm=3)
rep3 = rd(r3, "report.md")
ul = rd(r3, "unchanged_list.md")
m = re.search(r"미수정과 오류의 비고\(건수가 많은 것부터 (\d+)개 모두", rep3)
print("  보고서 비고 수:", m and m.group(1), " 목록 줄:", ul.count("\n| "))
check("7 보고서의 미수정 비고를 30개로 자르지 않음(35개 이상 모두)", m and int(m.group(1)) >= 35 and rep3.count("원래 코드가 넘침 의심") >= 35)
check("7 곳마다의 전체 목록 out/unchanged_list.md: 35곳 모두, 위치·사유·원래 줄",
      "모두 35곳" in ul and "Src/Many.cpp:" in ul and 'strcpy(b34, "' in ul and "넘침 의심" in ul)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
