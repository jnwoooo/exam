"""VS2008 꼴 시험 패키지(사례별). 사용: python mkpkg.py <만들 폴더>"""
import os, sys
root = sys.argv[1]
F = {}
F["Mes08.sln"] = """Microsoft Visual Studio Solution File, Format Version 10.00
# Visual Studio 2008
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "MesApp", "MesApp\\MesApp.vcproj", "{11111111-1111-1111-1111-111111111111}"
EndProject
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "PlcApp", "PlcApp\\PlcApp.vcproj", "{22222222-2222-2222-2222-222222222222}"
EndProject
Global
	GlobalSection(SolutionConfigurationPlatforms) = preSolution
		Debug|Win32 = Debug|Win32
		Release|Win32 = Release|Win32
	EndGlobalSection
EndGlobal
"""
def vcproj(name, guid, files, incs):
    items = "\n".join('\t\t<File RelativePath=".\\%s">\n\t\t</File>' % f.replace("/", "\\") for f in files)
    cfg = """\t\t<Configuration Name="%s|Win32" OutputDirectory="$(SolutionDir)$(ConfigurationName)" IntermediateDirectory="$(ConfigurationName)" ConfigurationType="1" CharacterSet="2">
\t\t\t<Tool Name="VCCLCompilerTool" Optimization="0" AdditionalIncludeDirectories="%s" PreprocessorDefinitions="WIN32;%s;_CONSOLE" RuntimeLibrary="3" UsePrecompiledHeader="0" WarningLevel="3" DebugInformationFormat="4"/>
\t\t\t<Tool Name="VCLinkerTool" GenerateDebugInformation="true" SubSystem="1" TargetMachine="1"/>
\t\t</Configuration>"""
    return """<?xml version="1.0" encoding="Windows-1252"?>
<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="%s" ProjectGUID="{%s}" RootNamespace="%s" Keyword="Win32Proj" TargetFrameworkVersion="196613">
\t<Platforms>
\t\t<Platform Name="Win32"/>
\t</Platforms>
\t<Configurations>
%s
%s
\t</Configurations>
\t<Files>
%s
\t</Files>
</VisualStudioProject>
""" % (name, guid, name, cfg % ("Debug", incs, "_DEBUG"), cfg % ("Release", incs, "NDEBUG"), items)

# ---------------------------------------------------------------- MES 프로젝트
F["MesApp/Inc/MesMsg.h"] = r"""#pragma once
/* MES 전문 헤더(25바이트) */
#pragma pack(push, 1)
typedef struct _MSG_HDR {
    char szCode[4];     /* 전문 코드 */
    char szLen[6];      /* 길이 */
    char cType;         /* 구분 */
    char szUser[8];     /* 사용자 */
    char szTime[6];     /* 시각 */
} MSG_HDR;
#pragma pack(pop)
#define POS_USER   11
#define LEN_USER   8
#define HDR_LEN    25
#define FILL_CHAR  0x20
"""
F["MesApp/Inc/Util.h"] = r"""#pragma once
#include <string.h>
int MakeKey(char* pOut);
void WriteLog(const char* pMsg);
void WriteLog(int nLevel, const char* pMsg);
inline void CopyName(char* pDst, const char* pSrc)
{
    strcpy(pDst, pSrc);
}
"""
# 사례 A: 전문 버퍼(숫자 위치, 매크로 위치, 페이로드, 지역 배열의 sizeof 위치, 커서로 읽기)
F["MesApp/Src/MesSend.cpp"] = r"""#include <stdio.h>
#include <string.h>
#include "MesMsg.h"
#include "Util.h"
int SendRaw(char* p, int n);

int BuildReq(const char* pUser, const char* pBody)
{
    char szBuf[256];
    char szPre[4];
    memset(szBuf, FILL_CHAR, sizeof(szBuf));
    memcpy(szBuf, "R001", 4);
    memcpy(szBuf + sizeof(szPre), "000100", 6);
    szBuf[10] = 'Q';
    memcpy(szBuf + POS_USER, pUser, LEN_USER);
    memcpy(szBuf + 19, "120000", 6);
    memcpy(szBuf + HDR_LEN, pBody, strlen(pBody));
    return SendRaw(szBuf, HDR_LEN + (int)strlen(pBody));
}

int ParseRes(const char* pBuf, char* pUser, char* pTime)
{
    int nPos = 0;
    char szCode[5];
    memcpy(szCode, pBuf + nPos, 4); szCode[4] = 0;
    nPos += 4;
    nPos += 6;
    if (pBuf[10] != 'A')
        return -1;
    nPos += 1;
    memcpy(pUser, pBuf + nPos, 8); pUser[8] = 0;
    nPos += 8;
    memcpy(pTime, pBuf + nPos, 6); pTime[6] = 0;
    return strcmp(szCode, "R001") == 0 ? 0 : -2;
}

#define NEXT_TYPE() (nPos += 1)
#define LEN_CODE 4
int ParseRes2(const char* pBuf, char* pUser, char* pTime)
{
    int nPos = 0;
    nPos += LEN_CODE;
    nPos += 6;
    NEXT_TYPE();
    memcpy(pUser, pBuf + nPos, 8); pUser[8] = 0;
    nPos += 8;
    memcpy(pTime, pBuf + nPos, 6); pTime[6] = 0;
    return memcmp(pBuf + 4, "000100", 6);
}
"""
# 사례 B, F: 지역 병렬 배열, 매크로로 채우기
F["MesApp/Src/MesTable.cpp"] = r"""#include <stdio.h>
#include <string.h>
#include "MesMsg.h"

int DumpLots(char* pOut)
{
    char szLot[3][10];
    int  nQty[3];
    char cGrade[3];
    int i;
    memset(szLot, FILL_CHAR, sizeof(szLot));
    for (i = 0; i < 3; i++) {
        sprintf(szLot[i], "LOT%03d", i);
        nQty[i] = (i + 1) * 10;
        cGrade[i] = 'A' + i;
    }
    pOut[0] = 0;
    for (i = 0; i < 3; i++) {
        char szLine[40];
        sprintf(szLine, "%s,%d,%c;", szLot[i], nQty[i], cGrade[i]);
        strcat(pOut, szLine);
    }
    return (int)strlen(pOut);
}
"""
# 사례 D: 같은 이름의 static 함수(파일마다 다른 뜻), 겹지정(오버로드) 함수
F["MesApp/Src/Calc1.cpp"] = r"""#include "Util.h"
static int Calc(int v)
{
    return v * 2;
}
int UseCalc1(int a)
{
    WriteLog("calc1");
    return Calc(a) + Calc(a + 1);
}
"""
F["MesApp/Src/Calc2.cpp"] = r"""#include "Util.h"
static int Calc(int v)
{
    return v + 100;
}
int UseCalc2(int a)
{
    WriteLog(2, "calc2");
    return Calc(a);
}
"""
# 사례 H: 다른 파일이 부르는 함수의 머리를 바꾸는 요청(사이드이펙트)
F["MesApp/Src/Key.cpp"] = r"""#include <stdio.h>
#include <string.h>
#include "Util.h"
int MakeKey(char* pOut)
{
    strcpy(pOut, "KEY-0001");
    return (int)strlen(pOut);
}
void WriteLog(const char* pMsg)
{
    printf("[LOG] %s\n", pMsg);
}
void WriteLog(int nLevel, const char* pMsg)
{
    printf("[LOG%d] %s\n", nLevel, pMsg);
}
"""
F["MesApp/Src/KeyUse.cpp"] = r"""#include <stdio.h>
#include "Util.h"
int KeyLen()
{
    char szKey[16];
    int n = MakeKey(szKey);
    WriteLog(szKey);
    return n;
}
int KeyName(char* pName)
{
    char szKey[16];
    MakeKey(szKey);
    CopyName(pName, szKey);
    return 0;
}
"""
# 사례 E: VS2008 -> 2022 호환(for 범위, 사용 중단 함수, POSIX 이름)
F["MesApp/Src/Compat.cpp"] = r"""#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int CompatRun(char* pOut)
{
    char szNum[16];
    char szTmp[32];
    for (int i = 0; i < 3; i++)
        ;
    itoa(42, szNum, 10);
    sprintf(szTmp, "N=%s", szNum);
    if (stricmp(szTmp, "n=42") == 0)
        strcpy(pOut, szTmp);
    else
        strcpy(pOut, "NG");
    return (int)strlen(pOut);
}
"""
F["MesApp/MesApp.vcproj"] = vcproj("MesApp", "11111111-1111-1111-1111-111111111111",
                                   ["Src/MesSend.cpp", "Src/MesTable.cpp", "Src/Calc1.cpp", "Src/Calc2.cpp", "Src/Key.cpp", "Src/KeyUse.cpp", "Src/Compat.cpp",
                                    "Inc/MesMsg.h", "Inc/Util.h"], ".\\Inc")
# ---------------------------------------------------------------- PLC 프로젝트: 같은 이름의 구조체(다른 배치)
F["Common/PlcMsg.h"] = r"""#pragma once
#pragma pack(push, 1)
typedef struct _MSG_HDR {
    char szCode[3];
    char szAddr[5];
    char szVal[4];
} MSG_HDR;
#pragma pack(pop)
"""
F["PlcApp/Src/PlcSend.cpp"] = r"""#include <string.h>
#include "PlcMsg.h"
int PlcRaw(char* p, int n);
int PlcWrite(const char* pAddr, const char* pVal)
{
    char szBuf[12];
    memcpy(szBuf, "W01", 3);
    memcpy(szBuf + 3, pAddr, 5);
    memcpy(szBuf + 8, pVal, 4);
    return PlcRaw(szBuf, 12);
}
"""
F["PlcApp/Inc/Util.h"] = r"""#pragma once
int MakeKey(char* pOut, int nKind);
void WriteLog(const char* pMsg);
"""
F["PlcApp/Src/Key.cpp"] = r"""#include <stdio.h>
#include "Util.h"
int MakeKey(char* pOut, int nKind)
{
    pOut[0] = 'P'; pOut[1] = (char)('0' + nKind); pOut[2] = 0;
    return 2;
}
void WriteLog(const char* pMsg)
{
    printf("[PLC] %s\n", pMsg);
}
int UsePlcKey()
{
    char szKey[8];
    int n = MakeKey(szKey, 2);
    WriteLog(szKey);
    return n;
}
"""
F["PlcApp/PlcApp.vcproj"] = vcproj("PlcApp", "22222222-2222-2222-2222-222222222222", ["Src/PlcSend.cpp", "Src/Key.cpp", "Inc/Util.h", "..\\Common\\PlcMsg.h"], ".\\Inc;..\\Common")
for rel, t in F.items():
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    data = t.replace("\r\n", "\n").replace("\n", "\r\n")
    open(p, "wb").write(data.encode("cp949"))
print("패키지:", root, len(F), "파일")
