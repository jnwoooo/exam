"""VS2012·VS2013 꼴 시험 패키지. study08 의 소스에 .vcxproj, 두 프로젝트가 함께 쓰는 소스, 같은 내용의 사본, 백업 파일을 더한다.
사용: python mkpkg13.py <만들 폴더> <2012|2013> [b]     (b: 다른 패키지 꼴. 같은 파일 몇 개만 든 작은 패키지)"""
import os, sys
root, ver = sys.argv[1], int(sys.argv[2])
other = len(sys.argv) > 3 and sys.argv[3] == "b"
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "..", "study08", "mkpkg.py"), encoding="utf-8").read()
src = src.split("for rel, t in F.items():")[0]                # study08 의 파일 표만 가져온다
g = {"__name__": "mk08", "sys": sys, "os": os}
sys.argv = ["x", root]
exec(compile(src, "mkpkg.py", "exec"), g)
F08 = g["F"]
TOOLS = {2012: ("4.0", "v110", "11.00", "2012", ""), 2013: ("12.0", "v120", "12.00", "2013", "VisualStudioVersion = 12.0.40629.0\nMinimumVisualStudioVersion = 10.0.40219.1\n")}
tv, tset, fmt, year, vsv = TOOLS[ver]


def vcxproj(name, guid, srcs, hdrs, incs):
    cfg = lambda c: """  <PropertyGroup Condition="'$(Configuration)|$(Platform)'=='%s|Win32'" Label="Configuration">
    <ConfigurationType>Application</ConfigurationType>
    <UseDebugLibraries>%s</UseDebugLibraries>
    <PlatformToolset>%s</PlatformToolset>
    <CharacterSet>MultiByte</CharacterSet>
  </PropertyGroup>""" % (c, "true" if c == "Debug" else "false", tset)
    idg = lambda c: """  <ItemDefinitionGroup Condition="'$(Configuration)|$(Platform)'=='%s|Win32'">
    <ClCompile>
      <WarningLevel>Level3</WarningLevel>
      <PreprocessorDefinitions>WIN32;%s;_CONSOLE;%%(PreprocessorDefinitions)</PreprocessorDefinitions>
      <AdditionalIncludeDirectories>%s;%%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories>
      <RuntimeLibrary>%s</RuntimeLibrary>
      <SDLCheck>false</SDLCheck>
    </ClCompile>
    <Link>
      <SubSystem>Console</SubSystem>
    </Link>
  </ItemDefinitionGroup>""" % (c, "_DEBUG" if c == "Debug" else "NDEBUG", incs, "MultiThreadedDebugDLL" if c == "Debug" else "MultiThreadedDLL")
    it = lambda tag, fs: "  <ItemGroup>\n%s\n  </ItemGroup>" % "\n".join('    <%s Include="%s" />' % (tag, f.replace("/", "\\")) for f in fs)
    return """<?xml version="1.0" encoding="utf-8"?>
<Project DefaultTargets="Build" ToolsVersion="%s" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
  <ItemGroup Label="ProjectConfigurations">
    <ProjectConfiguration Include="Debug|Win32"><Configuration>Debug</Configuration><Platform>Win32</Platform></ProjectConfiguration>
    <ProjectConfiguration Include="Release|Win32"><Configuration>Release</Configuration><Platform>Win32</Platform></ProjectConfiguration>
  </ItemGroup>
  <PropertyGroup Label="Globals">
    <ProjectGuid>{%s}</ProjectGuid>
    <Keyword>Win32Proj</Keyword>
    <RootNamespace>%s</RootNamespace>
  </PropertyGroup>
  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.Default.props" />
%s
%s
  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.props" />
%s
%s
%s
%s
  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.targets" />
</Project>
""" % (tv, guid, name, cfg("Debug"), cfg("Release"), idg("Debug"), idg("Release"), it("ClCompile", srcs), it("ClInclude", hdrs))


def sln(projs):
    body = "".join('Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "%s", "%s", "{%s}"\nEndProject\n' % p for p in projs)
    return "\nMicrosoft Visual Studio Solution File, Format Version 12.00\n# Visual Studio %s\n%s%sGlobal\nEndGlobal\n" % (year, vsv, body)


F = {}
# 두 프로젝트가 함께 쓰는 소스(한 파일을 두 .vcxproj 가 ..\Shared 로 싣는다)
LOG_H = """#pragma once
void LogLine(const char* pMsg);
"""
LOG_C = """#include <stdio.h>
#include "Log.h"
void LogLine(const char* pMsg)
{
    char szOut[64];
    sprintf(szOut, "[SHARED] %s", pMsg);
    puts(szOut);
}
"""
# 같은 내용의 사본(두 프로젝트에 각각 복사해 둔 파일). 함수 이름이 같고 범위(프로젝트)가 다르다
CRC_C = """#include <string.h>
unsigned int Crc8(const char* p, int n)
{
    char szTmp[32];
    unsigned int c = 0;
    int i;
    strcpy(szTmp, "crc");
    for (i = 0; i < n; i++)
        c = (c * 31 + (unsigned char)p[i]) & 0xFF;
    return c + (unsigned int)strlen(szTmp);
}
"""
if not other:
    F.update({k: v for k, v in F08.items() if not k.endswith((".vcproj", ".sln"))})
    F["MesApp/Src/KeyUse.cpp"] = F["MesApp/Src/KeyUse.cpp"].replace('#include "Util.h"\n', '#include "Util.h"\n#include "Log.h"\n').replace(
        "    WriteLog(szKey);\n    return n;", "    WriteLog(szKey);\n    LogLine(szKey);\n    return n;")
    F["PlcApp/Src/PlcSend.cpp"] = F["PlcApp/Src/PlcSend.cpp"].replace('#include "PlcMsg.h"\n', '#include "PlcMsg.h"\n#include "Log.h"\n').replace(
        "    return PlcRaw(szBuf, 12);", "    LogLine(\"plc\");\n    return PlcRaw(szBuf, 12);")
    F["Shared/Log.h"], F["Shared/Log.cpp"] = LOG_H, LOG_C
    F["MesApp/Src/Crc.cpp"] = F["PlcApp/Src/Crc.cpp"] = CRC_C
    # 백업(이름으로 가려 빼야 하는 것). 안에 문제가 되는 글을 넣어, 처리되면 탐지가 생기게 한다
    BAD = "#include <string.h>\nvoid Old1(char* p) { strcpy(p, \"old\"); }\n"
    F["Backup/MesApp/MesApp.vcproj"] = F08["MesApp/MesApp.vcproj"]               # VS 변환 마법사가 남긴 옛 프로젝트와 소스
    F["Backup/MesApp/Src/MesSend.cpp"] = F08["MesApp/Src/MesSend.cpp"]
    F["UpgradeLog.htm"] = "<html><body>Upgrade</body></html>\n"
    F["MesApp/Src/MesSend.cpp.bak"] = F08["MesApp/Src/MesSend.cpp"]               # 이중 확장자
    F["MesApp/Src/Compat_old.cpp"] = F08["MesApp/Src/Compat.cpp"]                 # 약한 표시 + 같은 폴더에 Compat.cpp
    F["MesApp/Src/Copy of Key.cpp"] = F08["MesApp/Src/Key.cpp"]
    F["MesApp/Src/MesTable - Copy.cpp"] = F08["MesApp/Src/MesTable.cpp"]
    F["MesApp/Src/Calc1_20230115.cpp"] = F08["MesApp/Src/Calc1.cpp"]              # 날짜 + 같은 폴더에 Calc1.cpp
    F["MesApp/Src/KeyUse (2).cpp"] = F08["MesApp/Src/KeyUse.cpp"]
    F["MesApp/old/Calc2.cpp"] = F08["MesApp/Src/Calc2.cpp"]                       # old 폴더
    F["MesApp/Inc/Util.h.orig"] = F08["MesApp/Inc/Util.h"]
    # 백업처럼 보이지만 백업이 아닌 것(빼면 안 됨)
    F["MesApp/Src/Golden.cpp"] = "#include <string.h>\nint Golden(char* p) { strcpy(p, \"gold\"); return 4; }\n"   # 이름에 old 가 들어 있음
    F["PlcApp/Src/Parse_org.cpp"] = "#include <string.h>\nint ParseOrg(char* p) { strcpy(p, \"org\"); return 3; }\n"  # 약한 표시지만 Parse.cpp 가 없음
    F["PlcApp/Src/Conv.cpp"] = "int ConvNew(int v) { return v * 3; }\n"
    F["PlcApp/Src/Conv_old.cpp"] = "#include <string.h>\nint ConvOld(char* p) { strcpy(p, \"conv\"); return 4; }\n"  # 약한 표시 + Conv.cpp 있음, 그러나 .vcxproj 가 싣는다
    F["MesApp/Inc_bak/Legacy.h"] = "#pragma once\nint LegacyLen(const char* p);\n"                                      # 백업 폴더의 헤더지만 쓰이고, 밖에 같은 이름이 없음
    F["MesApp/Src/Legacy.cpp"] = "#include <string.h>\n#include \"../Inc_bak/Legacy.h\"\nint LegacyLen(const char* p) { char s[8]; strcpy(s, \"L\"); return (int)strlen(p) + (int)strlen(s); }\n"
    mes_src = ["Src/MesSend.cpp", "Src/MesTable.cpp", "Src/Calc1.cpp", "Src/Calc2.cpp", "Src/Key.cpp", "Src/KeyUse.cpp", "Src/Compat.cpp", "Src/Crc.cpp",
               "Src/Golden.cpp", "Src/Legacy.cpp", "..\\Shared\\Log.cpp"]
    F["MesApp/MesApp.vcxproj"] = vcxproj("MesApp", "11111111-1111-1111-1111-111111111111", mes_src, ["Inc/MesMsg.h", "Inc/Util.h", "..\\Shared\\Log.h"],
                                         ".\\Inc;..\\Shared")
    F["PlcApp/PlcApp.vcxproj"] = vcxproj("PlcApp", "22222222-2222-2222-2222-222222222222",
                                         ["Src/PlcSend.cpp", "Src/Key.cpp", "Src/Crc.cpp", "Src/Parse_org.cpp", "Src/Conv.cpp", "Src/Conv_old.cpp", "..\\Shared\\Log.cpp"],
                                         ["Inc/Util.h", "..\\Common\\PlcMsg.h", "..\\Shared\\Log.h"], ".\\Inc;..\\Common;..\\Shared")
    F["Mes%d.sln" % (ver % 100)] = sln([("MesApp", "MesApp\\MesApp.vcxproj", "11111111-1111-1111-1111-111111111111"),
                                         ("PlcApp", "PlcApp\\PlcApp.vcxproj", "22222222-2222-2222-2222-222222222222")])
else:                                                          # 다른 패키지: 같은 파일(내용까지 같음)을 몇 개 들고 있다
    F["Shared/Log.h"], F["Shared/Log.cpp"] = LOG_H, LOG_C
    F["Tool/Src/Crc.cpp"] = CRC_C
    F["Tool/Src/Compat.cpp"] = F08["MesApp/Src/Compat.cpp"]
    F["Tool/Src/Main.cpp"] = "#include \"Log.h\"\nunsigned int Crc8(const char* p, int n);\nint CompatRun(char* pOut);\nint ToolMain() { char b[64]; LogLine(\"tool\"); CompatRun(b); return (int)Crc8(b, 4); }\n"
    F["Tool/Tool.vcxproj"] = vcxproj("Tool", "33333333-3333-3333-3333-333333333333", ["Src/Crc.cpp", "Src/Compat.cpp", "Src/Main.cpp", "..\\Shared\\Log.cpp"],
                                     ["..\\Shared\\Log.h"], "..\\Shared")
    F["Tool%d.sln" % (ver % 100)] = sln([("Tool", "Tool\\Tool.vcxproj", "33333333-3333-3333-3333-333333333333")])
for rel, t in F.items():
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    data = t.replace("\r\n", "\n").replace("\n", "\r\n")
    open(p, "wb").write(data.encode("cp949"))
print("패키지:", root, len(F), "파일")
