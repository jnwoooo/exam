"""0.22.2: 컴파일 환경 점검이 설정 파일(config/include_dirs.json)에 적는 안내(문서 142).
사용: python test_v222.py <vupdate.py 가 있는 폴더> <작업 폴더>

  W [vupdate 선택] 의 문구: 묶음은 못 찾은 헤더마다 하나다. '쓸 폴더 한 줄만'(전체에서 한 줄로 읽혔다)을 '이 헤더에 쓸 폴더'(헤더마다 따로 고른다)로.
    후보가 1곳뿐이면 '맞는 폴더면'. 할 일 안내와 새 파일의 머리말도 같은 뜻으로
  O [vupdate 원본 설정]: 골라야 할 헤더나 패키지에 없는 헤더가 있는 프로젝트의 구역에, 프로젝트 파일에 적혀 있던 include 폴더를 적는다
    (적힌 수, 쓰는 것, 쓰지 못하는 것의 적힌 글과 까닭: 풀지 못한 매크로, 읽지 못한 속성 시트, 풀었지만 없는 폴더)
  K 그대로인 것: 고르는 방법과 종료 코드, 사용자가 켠 줄과 직접 적은 줄, 다시 실행해도 같은 글
cl 은 흉내 낸다(include 를 /I 로 찾아 못 찾으면 C1083 을 내는 모의 컴파일러). 실제 cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계 일부만 돌린 뒤에도 실행 폴더를 본다
import glob, io, json, os, re, shutil, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []                                                     # (이름, 통과)
NEW = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 2)   # 이 판의 기능이 있는가
FROM_VS = "2005"                                                # 원본 판(없어진 winable.h 를 바꾸는 규칙이 켜지는 판)


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(root, rel, text):
    """패키지 기준 경로에 CP949, CRLF 로 파일을 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as fh:
        fh.write(text.replace("\n", "\r\n").encode("cp949"))


def vcx(*srcs):
    """추가 포함 디렉터리가 없는 .vcxproj 글(소스만 싣는다)"""
    items = "".join('    <ClCompile Include="%s" />\n' % s.replace("/", "\\") for s in srcs)
    return ('<?xml version="1.0" encoding="utf-8"?>\n<Project DefaultTargets="Build" ToolsVersion="4.0" '
            'xmlns="http://schemas.microsoft.com/developer/msbuild/2003">\n'
            '  <ItemGroup Label="ProjectConfigurations">\n    <ProjectConfiguration Include="Release|Win32">\n'
            '      <Configuration>Release</Configuration>\n      <Platform>Win32</Platform>\n    </ProjectConfiguration>\n  </ItemGroup>\n'
            '  <PropertyGroup Condition="\'$(Configuration)|$(Platform)\'==\'Release|Win32\'" Label="Configuration">\n'
            '    <CharacterSet>MultiByte</CharacterSet>\n  </PropertyGroup>\n'
            '  <ItemDefinitionGroup Condition="\'$(Configuration)|$(Platform)\'==\'Release|Win32\'">\n    <ClCompile>\n'
            '      <PreprocessorDefinitions>WIN32;NDEBUG</PreprocessorDefinitions>\n    </ClCompile>\n  </ItemDefinitionGroup>\n'
            '  <ItemGroup>\n' + items + '  </ItemGroup>\n</Project>\n')


# ---------------------------------------------------------------- 모의 컴파일러
SYS = {"stdio.h", "string.h", "math.h", "windows.h", "winuser.h"}   # 컴파일러와 SDK 가 주는 헤더(파일 없이 찾은 것으로 친다)
CALLS = []                                                      # (소스, 옵션) 호출 기록


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: include 를 MSVC 의 순서로 찾는다(따옴표: 적은 파일의 폴더 -> 열린 파일들의 폴더 -> /I. <>: /I 다음 시스템 헤더).
    못 찾으면 그 자리에서 C1083 을 내고 멈춘다(치명적 오류). #ifdef·#if 0 으로 가린 줄은 보지 않는다. /showIncludes 면 연 파일을 적는다"""
    idirs = [f[2:] for f in flags if f.startswith("/I")]        # /I 폴더(차례대로)
    defs = {f[2:].split("=")[0] for f in flags if f.startswith("/D")}   # /D 로 정의한 이름
    show, out, diags, seen = "/showIncludes" in flags, [], [], set()
    CALLS.append((src_abs.replace("\\", "/"), tuple(flags)))

    def walk(path, stack):
        """파일 하나를 따라간다. 치명적 오류가 나면 False"""
        try:
            lines = io.open(path, encoding="cp949", errors="replace").read().split("\n")
        except OSError:
            return True
        skip = []                                               # 전처리 조건의 스택(True 면 가려진 구간)
        for no, ln in enumerate(lines, 1):
            s = ln.strip()
            m = re.match(r"#\s*(ifdef|ifndef|if|else|endif)\b\s*(.*)", s)
            if m:                                               # 조건 지시어
                kw, arg = m.group(1), m.group(2).strip()
                if kw == "ifdef":
                    skip.append(arg not in defs)
                elif kw == "ifndef":
                    skip.append(arg in defs)
                elif kw == "if":
                    skip.append(arg == "0")
                elif kw == "else" and skip:
                    skip[-1] = not skip[-1]
                elif kw == "endif" and skip:
                    skip.pop()
                continue
            if any(skip):                                       # 가려진 줄
                continue
            m = re.match(r'#\s*include\s*([<"])([^>"]+)[>"]', s)
            if not m:
                continue
            ang, hn = m.group(1) == "<", m.group(2)
            search = ([] if ang else [os.path.dirname(path)] + [os.path.dirname(x) for x in reversed(stack)]) + idirs
            hit = next((os.path.normpath(os.path.join(d, hn)) for d in search if os.path.isfile(os.path.join(d, hn))), None)
            if hit is None:
                if ang and hn.lower() in SYS:                   # 시스템 헤더
                    continue
                diags.append({"file": path, "line": no, "kind": "fatal error", "code": "C1083",
                              "msg": "포함 파일을 열 수 없습니다. '%s': No such file or directory" % hn})
                return False
            if show:
                out.append("Note: including file: %s%s" % (" " * len(stack), hit))
            if hit not in seen:
                seen.add(hit)
                if not walk(hit, stack + [path]):
                    return False
        return True

    walk(src_abs, [])
    return True, diags, "\n".join(out)


# ---------------------------------------------------------------- 시험 환경: 설정 폴더와 결과 폴더를 작업 폴더로
appdir = os.path.join(work, "appdir")                           # 도구 폴더를 흉내 낸 곳(config 를 여기서 찾는다)
shutil.copytree(os.path.join(vdir, "config"), os.path.join(appdir, "config"))
INC = os.path.join(appdir, "config", "include_dirs.json")       # 시험이 보는 설정 파일
if os.path.isfile(INC):
    os.remove(INC)
os.environ["VUPDATE_TEST_OUT"] = os.path.join(work, "runs")     # 실행 폴더의 바탕
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner, V.app_dir)
V.app_dir = lambda: appdir
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path, "sdk_path_given": sdk_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"


def last_run(pkg_name):
    """그 패키지의 가장 최근 실행 폴더"""
    ds = [d for d in glob.glob(os.path.join(work, "runs", pkg_name, "*")) if os.path.isdir(d)]
    return max(ds, key=os.path.getmtime) if ds else ""


def out_text(pkg_name, name):
    """가장 최근 실행의 out/<name> 글(없으면 빈 글)"""
    p = os.path.join(last_run(pkg_name), "out", name)
    return io.open(p, encoding="utf-8").read() if os.path.isfile(p) else ""


def run_main(*argv):
    """명령줄처럼 실행하고 종료 코드를 돌려준다"""
    del CALLS[:]
    return V.main(list(argv))


def vcx_inc(srcs, incs="", ip=""):
    """추가 포함 디렉터리(incs)와 IncludePath(ip)를 가진 .vcxproj"""
    t = vcx(*srcs)
    if incs:
        t = t.replace("<PreprocessorDefinitions>WIN32;NDEBUG</PreprocessorDefinitions>",
                      "<PreprocessorDefinitions>WIN32;NDEBUG</PreprocessorDefinitions>\n      <AdditionalIncludeDirectories>%s</AdditionalIncludeDirectories>" % incs)
    if ip:
        t = t.replace("<CharacterSet>MultiByte</CharacterSet>", "<CharacterSet>MultiByte</CharacterSet>\n    <IncludePath>%s</IncludePath>" % ip)
    return t


def vcp(srcs, incs="", sheets=""):
    """추가 포함 디렉터리(incs)와 속성 시트(sheets)를 가진 VS2008 의 .vcproj"""
    return ('<?xml version="1.0" encoding="ks_c_5601-1987"?>\n<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P">\n<Configurations>\n'
            '<Configuration Name="Release|Win32" CharacterSet="2"%s>\n<Tool Name="VCCLCompilerTool" AdditionalIncludeDirectories="%s" RuntimeLibrary="2"/>\n'
            '</Configuration>\n</Configurations>\n<Files>\n%s</Files>\n</VisualStudioProject>\n'
            % ((' InheritedPropertySheets="%s"' % sheets) if sheets else "", incs, "".join('<File RelativePath="%s"/>\n' % x.replace("/", "\\") for x in srcs)))


def inc_text():
    """설정 파일의 글(없으면 빈 글)"""
    return io.open(INC, encoding="utf-8-sig").read() if os.path.isfile(INC) else ""


def proj_block(text, pf):
    """설정 글에서 프로젝트 pf 의 목록 안에 있는 줄들"""
    k = text.find(json.dumps(pf) + ": [")
    if k < 0:
        return []
    return text[text.index("\n", k) + 1:text.index("\n    ]", k)].split("\n")


def cc(pkg, *more):
    """점검만 하는 명령의 종료 코드"""
    return run_main("compile-check", "--package", pkg, "--from-vs", "2008", "--to-vs", "2022", *more)


def edit(fn):
    """설정 파일을 사용자가 고친 것처럼 바꾼다"""
    t = fn(inc_text())
    with io.open(INC, "w", encoding="utf-8") as fh:
        fh.write(t)


def reset():
    """설정 파일을 지운다(다음 시험이 새로 만들게)"""
    for p in (INC, INC + ".bak"):
        if os.path.isfile(p):
            os.remove(p)


print("version", V.VERSION)
T = "[vupdate 원본 설정] "

# ================================================================ W. [vupdate 선택] 의 문구
p1 = os.path.join(work, "P1")
put(p1, "App/A.cpp", '#include "Common.h"\n#include "Types.h"\n#include "Net.h"\nint a;\n')
put(p1, "App/B.cpp", '#include "Common.h"\nint b;\n')
for d, h in (("IncA", "Common.h"), ("IncB", "Common.h"), ("IncA", "Types.h"), ("IncC", "Types.h"), ("NetX", "Net.h"), ("NetY", "Net.h")):
    put(p1, "%s/%s" % (d, h), "// %s/%s\n#define FROM_%s 1\n" % (d, h, d.upper()))
put(p1, "App/App.vcxproj", vcx("A.cpp", "B.cpp"))
c1 = cc(p1)
t1 = inc_text()
blk1 = proj_block(t1, "App/App.vcxproj")
sel = [x for x in blk1 if "[vupdate 선택]" in x]
print("  W1:", c1, len(sel))
for x in blk1:
    print("     ", x.strip()[:170])
check("W1. 못 찾은 헤더가 셋(후보가 각각 2곳)이면 [vupdate 선택] 묶음도 셋(헤더마다 하나). 종료 코드 5",
      c1 == 5 and len(sel) == 3 and [x.split("[vupdate 선택] ")[1].split(" ")[0] for x in sel] == ["Common.h", "Types.h", "Net.h"])
check("W2. 묶음의 문구가 '이 헤더에 쓸 폴더의 줄에서 맨 앞 // 를 지운다(헤더마다 따로 고른다)'이고, '한 줄만'이라는 말이 설정 파일 어디에도 없음",
      all("후보 2곳. 이 헤더에 쓸 폴더의 줄에서 맨 앞 // 를 지운다(헤더마다 따로 고른다)" in x for x in sel) and "한 줄만" not in t1)
md1, sm1 = out_text("P1", "compile_check.md"), out_text("P1", "summary.md")
todo = "`[vupdate 선택]` 3건: 건마다(못 찾은 헤더마다) 후보 가운데 그 헤더에 쓸 폴더를 골라 그 줄의 맨 앞 `//` 를 지운다"
check("W3. 할 일 안내(compile_check.md, summary.md)도 '건마다(못 찾은 헤더마다) … 골라'로 적고 '한 줄만'이 없음. 원본 설정 줄을 참고하라고 알림",
      todo in md1 and todo in sm1 and "한 줄만" not in md1 and "한 줄만" not in sm1 and "`[vupdate 원본 설정]` 줄" in md1)
check("W4. 새로 만든 설정 파일의 머리말에 묶음과 원본 설정의 뜻을 적음",
      "// 표시의 뜻: [vupdate 선택] 은 못 찾은 헤더마다 한 묶음이다. 묶음마다 그 헤더에 쓸 폴더를 고른다" in t1.split("{")[0]
      and "// 표시의 뜻: [vupdate 원본 설정] 은 프로젝트 파일에 적혀 있던 include 폴더다" in t1.split("{")[0])
# 고르는 방법은 그대로: 묶음마다 한 줄씩
edit(lambda t: t.replace('// "IncA",', '"IncA",', 1))
c2 = cc(p1)
t2 = inc_text()
blk2 = proj_block(t2, "App/App.vcxproj")
check("K1. 첫 묶음에서 IncA 를 켜면 같은 폴더에 있는 Types.h 의 묶음은 사라지고 Net.h 의 묶음만 남음(종료 코드 5). 켠 줄은 그대로",
      c2 == 5 and [x.split("[vupdate 선택] ")[1].split(" ")[0] for x in blk2 if "[vupdate 선택]" in x] == ["Net.h"]
      and blk2[0].strip().startswith('"IncA",'))
edit(lambda t: t.replace('// "NetX",', '"NetX",', 1).replace('// "NetY",', '"NetY",', 1))
c3 = cc(p1)
t3 = inc_text()
md3 = out_text("P1", "compile_check.md")
print("  K2:", c3)
check("K2. 한 묶음의 두 줄을 모두 켜도 통과(0)하고 위의 줄(NetX)이 쓰이며, 아래 줄(NetY)은 '쓰이지 않음'으로 알림. 켠 줄은 모두 3줄",
      c3 == 0 and "| App/App.vcxproj | NetX | 패키지 안 | 1개 |" in md3 and "| App/App.vcxproj | NetY | 패키지 안 | 쓰이지 않음 |" in md3
      and len([x for x in proj_block(t3, "App/App.vcxproj") if x.strip().startswith('"')]) == 3)
check("O1. 다 풀린 뒤에는 원본 설정 줄을 적지 않음(정할 것이 없는 프로젝트: '[vupdate 확인] 못 찾은 헤더 없음'만)",
      "[vupdate 원본 설정]" not in "\n".join(proj_block(t3, "App/App.vcxproj")) and "[vupdate 확인] 못 찾은 헤더 없음" in t3)
reset()

# ================================================================ O. [vupdate 원본 설정]
p3 = os.path.join(work, "P3")
put(p3, "App/A.cpp", '#include "Common.h"\n#include "Net.h"\nint a;\n')
put(p3, "Tool/T.cpp", '#include "t.h"\nint t;\n')
put(p3, "Tool/t.h", "// t.h\n")
for d, h in (("Shared/inc", "Common.h"), ("Lib/net", "Net.h")):
    put(p3, "%s/%s" % (d, h), "// %s/%s\n" % (d, h))
put(p3, "App/App.vcxproj", vcx_inc(["A.cpp"], incs="$(COMMON_ROOT)\\inc;$(NetDir)\\net;.\\;%(AdditionalIncludeDirectories)"))
put(p3, "Tool/Tool.vcxproj", vcx("T.cpp"))
c = cc(p3)
t = inc_text()
ba, bt = proj_block(t, "App/App.vcxproj"), proj_block(t, "Tool/Tool.vcxproj")
print("  O2:", c)
for x in ba + bt:
    print("     ", x.strip()[:200])
orig = [x.strip()[3:] for x in ba if "[vupdate 원본 설정]" in x]
check("O2. 원본 프로젝트의 include 폴더 수를 적음: '적힌 include 폴더 3개: 쓰는 것 1개, 쓰지 못하는 것 2개'(구성 이름과 함께, 묶음보다 앞에)",
      c == 5 and orig and orig[0].startswith(T + "프로젝트 파일(구성 Release|Win32)에 적힌 include 폴더 3개: 쓰는 것 1개, 쓰지 못하는 것 2개")
      and "쓰지 못하는 폴더에 있던 헤더가 아래의 못 찾은 헤더일 수 있다" in orig[0] and "[vupdate 원본 설정]" in ba[0])
check("O3. 쓰지 못하는 항목마다 적힌 글(원문)과 까닭을 적음",
      T + "쓰지 못함: [$(COMMON_ROOT)\\inc] 풀지 못한 매크로 $(COMMON_ROOT)" in orig and T + "쓰지 못함: [$(NetDir)\\net] 풀지 못한 매크로 $(NetDir)" in orig)
check("O4. 쓰는 항목은 적힌 글을 한 줄로 적음([.\\]). %(AdditionalIncludeDirectories) 는 세지 않음", T + "쓰는 것: [.\\]" in orig and len(orig) == 4)
check("O5. 후보가 1곳뿐이고 근거가 없는 묶음은 '후보 1곳(근거가 없어 자동으로 쓰지 않았다). 맞는 폴더면 그 줄의 맨 앞 // 를 지운다'",
      sum(1 for x in ba if "후보 1곳(근거가 없어 자동으로 쓰지 않았다). 맞는 폴더면 그 줄의 맨 앞 // 를 지운다" in x) == 2)
check("O6. 정할 것이 없는 프로젝트(Tool)의 구역에는 원본 설정 줄을 적지 않음", [x.strip() for x in bt] == ["// [vupdate 확인] 못 찾은 헤더 없음"])
check("O7. 원본 설정 줄이 있어도 설정 파일을 읽을 수 있음(역슬래시와 대괄호가 든 주석)",
      NEW and V.incdirs_read("P3", INC, strict=True)["error"] == "" and V.incdirs_read("P3", INC, strict=True)["section"] is True)
before = io.open(INC, "rb").read()
c = cc(p3)
check("K3. 고치지 않고 다시 실행하면 종료 코드 5 이고 설정 파일의 글이 한 바이트도 달라지지 않음(도구가 쓰는 줄은 늘 같은 글)", c == 5 and io.open(INC, "rb").read() == before)
edit(lambda t: t.replace('// "Shared/inc",', '"Shared/inc",', 1).replace('    "App/App.vcxproj": [\n', '    "App/App.vcxproj": [\n      "My/Own",   // 내가 적은 줄\n', 1))
c = cc(p3)
ba = proj_block(inc_text(), "App/App.vcxproj")
print("  K4:", c)
for x in ba:
    print("     ", x.strip()[:160])
check("K4. 사용자가 켠 줄과 직접 적은 줄은 그대로 두고, 원본 설정 줄은 겹쳐 쌓이지 않고 다시 씀(남은 묶음 Net.h 와 함께)",
      c == 5 and ba[0].strip() == '"My/Own",   // 내가 적은 줄' and any(x.strip().startswith('"Shared/inc",') for x in ba)
      and sum(1 for x in ba if "적힌 include 폴더 3개" in x) == 1 and sum(1 for x in ba if "[vupdate 선택] Net.h" in x) == 1
      and not any("[vupdate 선택] Common.h" in x for x in ba))
reset()

# ---- VS2008 의 .vcproj, 풀었지만 없는 폴더, 속성 시트
p4 = os.path.join(work, "P4")
put(p4, "App/A.cpp", '#include "Common.h"\nint a;\n')
put(p4, "Shared/inc/Util.h", "// Util.h\n")
put(p4, "X1/Common.h", "// X1\n")
put(p4, "X2/Common.h", "// X2\n")
put(p4, "props/common.vsprops", '<?xml version="1.0"?>\n<VisualStudioPropertySheet ProjectType="Visual C++" Version="8.00" Name="common">\n'
    '<Tool Name="VCCLCompilerTool" AdditionalIncludeDirectories="$(SHEET_ROOT)\\inc"/>\n</VisualStudioPropertySheet>\n')
with io.open(os.path.join(p4, "App", "App.vcproj"), "wb") as fh:
    fh.write(vcp(["A.cpp"], incs="..\\Shared\\inc;..\\NoSuch\\inc;D:\\Common\\Inc;&quot;$(SDK_DIR)\\include&quot;",
                 sheets="..\\props\\common.vsprops;..\\props\\missing.vsprops").replace("\n", "\r\n").encode("cp949"))
c = cc(p4)
t = inc_text()
ba = proj_block(t, "App/App.vcproj")
orig = [x.strip()[3:] for x in ba if "[vupdate 원본 설정]" in x]
print("  O8:", c)
for x in orig:
    print("     ", x[:230])
check("O8. .vcproj: 프로젝트 파일의 것 4개(쓰는 것 1, 쓰지 못하는 것 3)와 속성 시트에서 온 것 2개(쓰지 못하는 것 2)를 나눠 셈",
      c == 5 and orig and "적힌 include 폴더 4개: 쓰는 것 1개, 쓰지 못하는 것 3개. 속성 시트·IncludePath 에서 온 것 2개(쓰지 못하는 것 2개)" in orig[0])
check("O9. 풀었지만 없는 폴더를 까닭과 함께 적음: 패키지에 없는 폴더, 이 PC 에 없는 패키지 밖 폴더",
      T + "쓰지 못함: [..\\NoSuch\\inc] 풀었지만 그 폴더가 없다: NoSuch/inc(패키지에 없음)" in orig
      and T + "쓰지 못함: [D:\\Common\\Inc] 풀었지만 그 폴더가 없다: D:/Common/Inc(이 PC 에 없음)" in orig)
check("O10. 따옴표로 감싼 글은 따옴표 없이, 속성 시트에서 온 것은 표시를 붙여 적음(풀지 못한 매크로, 읽지 못한 시트)",
      T + "쓰지 못함: [$(SDK_DIR)\\include] 풀지 못한 매크로 $(SDK_DIR)" in orig
      and T + "쓰지 못함: [$(SHEET_ROOT)\\inc] 풀지 못한 매크로 $(SHEET_ROOT) (속성 시트)" in orig
      and any(x.startswith(T + "쓰지 못함: [") and "missing.vsprops] 속성 시트를 읽지 못함 (속성 시트)" in x for x in orig)
      and T + "쓰는 것: [..\\Shared\\inc]" in orig and '"' not in "".join(orig))
check("O11. 그런 줄이 있어도 설정 파일을 읽고, 후보를 켜면 통과함", NEW and V.incdirs_read("P4", INC, strict=True)["error"] == "")
edit(lambda t: t.replace('// "X1",', '"X1",', 1))
c = cc(p4)
check("O11-1. 후보(X1)를 켠 뒤 다시 실행: 통과(0), 원본 설정 줄은 사라짐", c == 0 and "[vupdate 원본 설정]" not in "\n".join(proj_block(inc_text(), "App/App.vcproj")))
reset()

# ---- include 폴더가 없는 프로젝트, IncludePath, 프로젝트가 여럿인 패키지
p5 = os.path.join(work, "P5")
put(p5, "A/a.cpp", '#include "Common.h"\nint a;\n')
put(p5, "B/b.cpp", '#include "Common.h"\nint b;\n')
put(p5, "X1/Common.h", "// X1\n")
put(p5, "X2/Common.h", "// X2\n")
put(p5, "A/A.vcxproj", vcx("a.cpp"))
put(p5, "B/B.vcxproj", vcx_inc(["b.cpp"], incs="$(LIB_HOME)\\inc", ip="$(VC_IncludePath);$(EXT_ROOT)\\sdk;$(IncludePath)"))
c = cc(p5)
t = inc_text()
ba, bb = proj_block(t, "A/A.vcxproj"), proj_block(t, "B/B.vcxproj")
oa, ob = [x.strip()[3:] for x in ba if "[vupdate 원본 설정]" in x], [x.strip()[3:] for x in bb if "[vupdate 원본 설정]" in x]
print("  O12:", c, oa, ob)
check("O12. include 폴더를 적지 않은 프로젝트는 '적힌 include 폴더 없음'으로 적음", c == 5 and oa == [T + "프로젝트 파일(구성 Release|Win32)에 적힌 include 폴더 없음"])
check("O13. 프로젝트마다 제 구역에 제 설정을 적음(B: 1개 가운데 쓰지 못하는 것 1개). IncludePath 의 풀지 못한 글도 표시를 붙여 적음",
      ob and "적힌 include 폴더 1개: 쓰는 것 0개, 쓰지 못하는 것 1개" in ob[0] and T + "쓰지 못함: [$(LIB_HOME)\\inc] 풀지 못한 매크로 $(LIB_HOME)" in ob
      and any("[$(EXT_ROOT)\\sdk] 풀지 못한 매크로 $(EXT_ROOT) (IncludePath)" in x for x in ob))
reset()

# ---- 패키지에 없는 헤더뿐인 프로젝트에도 적는다. 항목이 많으면 줄인다
p6 = os.path.join(work, "P6")
put(p6, "App/A.cpp", '#include "Vendor.h"\nint a;\n')
many = ";".join("$(M%02d)\\inc" % k for k in range(25)) + ";" + ";".join("..\\D%02d" % k for k in range(15))
for k in range(15):
    put(p6, "D%02d/keep.h" % k, "// keep\n")
put(p6, "App/App.vcxproj", vcx_inc(["A.cpp"], incs=many))
c = cc(p6)
ba = proj_block(inc_text(), "App/App.vcxproj")
orig = [x.strip()[3:] for x in ba if "[vupdate 원본 설정]" in x]
print("  O14:", c, len(orig))
check("O14. 패키지에 없는 헤더([vupdate 못 찾음])만 있는 프로젝트에도 원본 설정을 적음. 쓰지 못하는 것은 20개까지, 쓰는 것은 12개까지 적고 나머지는 수로",
      c == 5 and any("[vupdate 못 찾음] Vendor.h" in x for x in ba) and bool(orig) and "적힌 include 폴더 40개: 쓰는 것 15개, 쓰지 못하는 것 25개" in orig[0]
      and sum(1 for x in orig if x.startswith(T + "쓰지 못함: [$(M")) == 20 and T + "쓰지 못함: 외 5개(풀지 못한 것의 전체 목록은 preflight.md 의 '풀지 못한 include 폴더')" in orig
      and orig[-1].startswith(T + "쓰는 것: [..\\D00] ") and orig[-1].endswith(" 외 3개") and len(orig) == 23)
reset()
check("O15. 옛 실행의 저장소(구성에 inc_map 이 없음)에서는 원본 설정 줄을 적지 않음(오류 없이 빈 목록)",
      NEW and V._cc_orig_lines(None, {"name": "Release|Win32"}) == [] and V._cc_orig_lines(None, None) == [])

# ================================================================ 결과
V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner, V.app_dir = keep
n_ok = sum(1 for _n, ok in checks if ok)
for name, ok in checks:
    print("%s %s" % ("통과" if ok else "실패", name))
print("합계 %d, 통과 %d, 실패 %d" % (len(checks), n_ok, len(checks) - n_ok))
sys.exit(0 if n_ok == len(checks) else 1)
