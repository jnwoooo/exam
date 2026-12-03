"""성능 점검용 큰 VS2008 꼴 합성 패키지. 사용: python tools/perf_mkbig.py <폴더> <프로젝트 수> <프로젝트당 .cpp 수>"""
import os, sys
root, NP, NF = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])

def w(rel, text):
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(text.replace("\n", "\r\n").encode("cp949"))

def vcproj(name, files):
    items = "\n".join('\t\t<File RelativePath=".\\%s"></File>' % f.replace("/", "\\") for f in files)
    cfg = ('\t\t<Configuration Name="%s|Win32" OutputDirectory="$(SolutionDir)$(ConfigurationName)" ConfigurationType="1" CharacterSet="2" UseOfMFC="2">\n'
           '\t\t\t<Tool Name="VCCLCompilerTool" AdditionalIncludeDirectories=".\\Inc;..\\Common" PreprocessorDefinitions="WIN32;%s" RuntimeLibrary="3"/>\n'
           '\t\t\t<Tool Name="VCLinkerTool" AdditionalDependencies="vendor.lib" AdditionalLibraryDirectories="..\\lib"/>\n\t\t</Configuration>')
    return ('<?xml version="1.0" encoding="Windows-1252"?>\n<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="%s">\n'
            '\t<Configurations>\n%s\n%s\n\t</Configurations>\n\t<Files>\n%s\n\t</Files>\n</VisualStudioProject>\n'
            % (name, cfg % ("Debug", "_DEBUG"), cfg % ("Release", "NDEBUG"), items))

sln = ["Microsoft Visual Studio Solution File, Format Version 10.00", "# Visual Studio 2008"]
w("Common/Shared.h", "#pragma once\n#include <windows.h>\nint SharedCalc(int a);\nvoid WriteLog(const char* p);\n"
  "typedef struct _HDR { char szCode[4]; char szLen[6]; char cType; } HDR;\n")
for p in range(NP):
    pn = "App%02d" % p
    files = []
    for h in range(max(1, NF // 4)):
        hn = "Inc/H%02d_%03d.h" % (p, h)
        files.append(hn)
        w("%s/%s" % (pn, hn),
          "#pragma once\n#include \"Shared.h\"\n#include <hash_map>\n#include <iterator>\n"
          "class CWin%02d_%03d : public CWnd\n{\npublic:\n    afx_msg UINT OnNcHitTest(CPoint pt);\n    afx_msg void OnTimer(UINT nIDEvent);\n"
          "    afx_msg void OnActivateApp(BOOL bActive, HTASK hTask);\n    DECLARE_MESSAGE_MAP()\n};\n"
          "struct It%02d_%03d : public std::iterator<std::forward_iterator_tag, int>\n{\n    int* p;\n    int& operator*() const { return *p; }\n};\n"
          "int Func%02d_%03d(char* pOut, int n);\nextern stdext::hash_map<int, int> g_map%02d_%03d;\n" % (p, h, p, h, p, h, p, h))
    for f in range(NF):
        hidx = f % max(1, NF // 4)
        cn = "Src/M%02d_%03d.cpp" % (p, f)
        files.append(cn)
        body = ["#include \"stdafx.h\"", "#include \"H%02d_%03d.h\"" % (p, hidx), "#include <stdio.h>", "#include <string.h>", "#include <stdlib.h>",
                "#include <memory>", "#include <map>", ""]
        if f % 4 == 0:
            body += ["stdext::hash_map<int, int> g_map%02d_%03d;" % (p, hidx),
                     "UINT CWin%02d_%03d::OnNcHitTest(CPoint pt) { return HTCLIENT; }" % (p, hidx),
                     "void CWin%02d_%03d::OnTimer(UINT nIDEvent) { CWnd::OnTimer(nIDEvent); }" % (p, hidx),
                     "void CWin%02d_%03d::OnActivateApp(BOOL bActive, HTASK hTask) { }" % (p, hidx),
                     "int Func%02d_%03d(char* pOut, int n) { strcpy(pOut, \"KEY\"); return n; }" % (p, hidx), ""]
        for k in range(12):
            body += ["static int Work%d_%d(int v, char* pName)" % (f, k), "{",
                     "    char szBuf[64];", "    char szTmp[32];", "    std::auto_ptr<int> ap(new int(v));",
                     "    sprintf(szBuf, \"%%d-%%s\", v, pName);", "    strcpy(szTmp, \"ABC\");", "    strcat(szBuf, szTmp);",
                     "    itoa(v, szTmp, 10);", "    for (int i = 0; i < 3; i++) { v += i; }",
                     "    int k = stricmp(szBuf, szTmp);", "    memcpy(szBuf + 4, \"000100\", 6);", "    szBuf[10] = 'A';",
                     "    WriteLog(szBuf);", "    k += Func%02d_%03d(szBuf, v);" % (p, hidx), "    return k + SharedCalc(v);", "}", ""]
        body += ["int Entry%02d_%03d()" % (p, f), "{", "    char name[16];", "    strcpy(name, \"x\");", "    int s = 0;"]
        body += ["    s += Work%d_%d(%d, name);" % (f, k, k) for k in range(12)]
        body += ["    return s;", "}", ""]
        w("%s/%s" % (pn, cn), "\n".join(body))
    w("%s/Src/stdafx.h" % pn, "#pragma once\n#include <afxwin.h>\n")
    w("%s/%s.vcproj" % (pn, pn), vcproj(pn, files))
    sln.append('Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "%s", "%s\\%s.vcproj", "{%08d-1111-1111-1111-111111111111}"\nEndProject' % (pn, pn, pn, p))
w("Big.sln", "\n".join(sln) + "\n")
print("파일:", sum(len(fs) for _, _, fs in os.walk(root)))
