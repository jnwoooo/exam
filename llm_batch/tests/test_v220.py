"""0.22.0: 컴파일 환경 점검(compile-check), include 폴더 설정 파일, 종료 코드 5(문서 138).
사용: python test_v220.py <vupdate.py 가 있는 폴더> <작업 폴더>

  R 설정 파일 읽기: // 주석, 줄 끝 쉼표(남음·빠짐), 역슬래시, 패키지 구역과 예전 꼴, 패키지 밖 절대 경로, 형식 오류의 줄 번호
  C 명령 compile-check: 후보 1곳은 쓰는 줄로, 여럿이면 주석 줄로, 패키지에 없으면 적을 자리. 종료 코드 5. 프로젝트 파일을 모두 키로
    <> 로 적은 패키지 헤더, 전처리 조건으로 가려진 include, 규칙이 고치는 include(없어진 헤더)
  E 다시 실행: 고치지 않으면 그대로 5(파일은 그대로). 사용자가 고른 뒤에는 0, 고른 줄은 그대로, 쓰이지 않는 폴더를 알림
  G run --compile-check true: 통과하지 못하면 S1 뒤에 멈춤(5). 통과하면 끝까지 가고 summary.md 에 결과. 옵션이 없으면 예전과 같음
  X 컴파일러를 쓸 수 없음(2), 프로젝트 파일 없음(1), --no-compile 과 같이 줌(3), 다른 패키지와 섞이지 않음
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
NEW = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 0)   # 이 판의 기능이 있는가
NEW222 = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 2)   # (0.22.2) 새 파일의 머리말이 표시의 뜻을 적는가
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


def inc_text():
    """설정 파일의 글(없으면 빈 글)"""
    return io.open(INC, encoding="utf-8-sig").read() if os.path.isfile(INC) else ""


try:
    # ---------------------------------------------------------------- R. 설정 파일 읽기
    rp = os.path.join(work, "r.json")
    ext_dir = os.path.join(work, "ext", "inc")                  # 패키지 밖 폴더(실제로 있다)
    os.makedirs(ext_dir)
    io.open(rp, "w", encoding="utf-8").write(
        '// 머리말 주석\n{\n  "_설명": "x",\n  "Old/Old.vcxproj": ["Common/Inc"],   // 예전 꼴\n'
        '  "PKG_A": {\n    "App/App.vcxproj": [\n      "App/Inc",   // 쓰는 줄\n      // "App/V1",   // [vupdate 후보]\n'
        '      "App\\\\Sub"\n      "%s",\n    ],\n    "App/App.vcxproj|Debug|Win32": ["DbgInc"]\n  },\n'
        '  "PKG_B": {"App/App.vcxproj": ["B/Only"]},\n}\n' % ext_dir.replace("\\", "/"))
    if NEW:
        r = V.incdirs_read("PKG_A", rp)
        check("R1. // 주석과 주석 처리된 후보 줄은 읽지 않고, 쓰는 줄만 읽음", r["rel"].get("app/app.vcxproj", [])[:1] == ["App/Inc"] and "App/V1" not in r["rel"]["app/app.vcxproj"])
        check("R2. 줄 끝 쉼표가 빠진 줄과 } ] 앞에 남은 쉼표를 받아들임(오류 없음)", r["error"] == "" and "App/Sub" in r["rel"]["app/app.vcxproj"])
        check("R3. 역슬래시로 적은 폴더를 / 로 읽음", "App/Sub" in r["rel"]["app/app.vcxproj"])
        check("R4. 패키지 밖 폴더(절대 경로)는 따로 담음", r["abs"].get("app/app.vcxproj") == [os.path.normpath(ext_dir)])
        check("R5. 예전 꼴(맨 바깥의 프로젝트 키)과 '프로젝트|구성' 키도 읽음", r["rel"].get("old/old.vcxproj") == ["Common/Inc"] and r["rel"].get("app/app.vcxproj|debug|win32") == ["DbgInc"])
        check("R6. 다른 패키지의 구역은 읽지 않음", "B/Only" not in r["rel"]["app/app.vcxproj"] and V.incdirs_read("PKG_B", rp)["rel"]["app/app.vcxproj"] == ["B/Only"])
        io.open(rp, "w", encoding="utf-8").write('{\n  "PKG_A": {\n    "App/App.vcxproj": [\n      "App/Inc" "x\n    ]\n  }\n}\n')
        r = V.incdirs_read("PKG_A", rp)
        check("R7. 형식 오류는 줄 번호와 함께 알림(쓰지 않음)", "번째 줄" in r["error"] and not r["rel"])
        try:
            V.incdirs_read("PKG_A", rp, strict=True)
            check("R8. 점검하는 실행은 형식 오류를 입력 오류로 던짐", False)
        except V.UserInputError as e:
            check("R8. 점검하는 실행은 형식 오류를 입력 오류로 던짐", "include_dirs.json" in str(e))
        fl = V.cl_flags_for({"cpp_standard": "c++14", "conformance": "off"}, {"includes": [], "defines": [], "charset": "2", "runtime": "2", "use_mfc": "0",
                                                                               "inc_auto": ["App/Inc"], "inc_user_abs": [ext_dir]}, "/p", roots=("/p", None), tu="a.cpp")
        check("R9. cl 옵션: 패키지 밖 폴더는 적은 그대로 /I 로, 패키지 안 폴더는 패키지 기준으로", ("/I" + ext_dir) in fl and ("/I" + os.path.normpath("/p/App/Inc")) in fl)
    else:
        for n in ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9"):
            check("%s. (0.22.0 의 기능)" % n, False)

    # ---------------------------------------------------------------- C. 명령 compile-check
    pa = os.path.join(work, "PKG_A")
    put(pa, "App/App.vcxproj", vcx("Src/a.cpp", "Src/b.cpp", "Src/d.cpp", "Src/e.cpp"))
    put(pa, "App/Src/a.cpp", '#include <stdio.h>\n#include "one.h"\n#include "dup.h"\nint fa() { return ONE + DUP; }\n')
    put(pa, "App/Src/b.cpp", '#include <pkgang.h>\n#include "ext.h"\nint fb() { return ANG + EXT; }\n')
    put(pa, "App/Src/d.cpp", '#include "one.h"\n#ifdef __unix\n#include "ux.h"\n#endif\nint fd() { return ONE; }\n')
    put(pa, "App/Src/e.cpp", '#include <winable.h>\nint fe() { return 0; }\n')
    put(pa, "App/Inc/one.h", '#ifndef ONE_H\n#define ONE_H\n#include "two.h"\n#define ONE 1\n#endif\n')
    put(pa, "App/Inc/two.h", "#define TWO 2\n")
    put(pa, "App/V1/dup.h", "#define DUP 1\n")
    put(pa, "App/V2/dup.h", "#define DUP 2\n")
    put(pa, "App/Unix/ux.h", "#define UX 1\n")
    put(pa, "App/Ang/pkgang.h", "#define ANG 1\n")
    put(pa, "Bpp/Bpp.vcxproj", vcx("Src/c.cpp"))
    put(pa, "Bpp/Src/c.cpp", '#include "bonly.h"\nint fc() { return BONLY; }\n')
    put(pa, "Bpp/Inc/bonly.h", "#define BONLY 1\n")
    io.open(os.path.join(ext_dir, "ext.h"), "w").write("#define EXT 1\n")   # ext.h 는 패키지 밖에만 있다
    proj_before = {p: open(os.path.join(pa, *p.split("/")), "rb").read() for p in ("App/App.vcxproj", "Bpp/Bpp.vcxproj")}
    try:
        code1 = run_main("compile-check", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022")
    except SystemExit as ex:                                    # 이전 판: 그런 명령이 없다
        code1 = "명령 없음(%s)" % ex.code
    t1, cc1, sm1 = inc_text(), out_text("PKG_A", "compile_check.md"), out_text("PKG_A", "summary.md")
    print("  1차 종료 코드:", code1)
    print("\n".join("    " + x for x in t1.split("\n")))
    check("C1. 골라야 할 것과 새로 적은 것이 있으면 종료 코드 5", code1 == 5 and getattr(V, "EXIT_SETUP", None) == 5)
    check("C2. 설정 파일을 만들고 패키지 이름 아래에 프로젝트 파일을 모두 키로 적음", '"PKG_A": {' in t1 and '"App/App.vcxproj": [' in t1 and '"Bpp/Bpp.vcxproj": [' in t1)
    check("C3. 후보 1곳(따옴표 include): 쓰는 줄로 적음([vupdate 자동])", re.search(r'^\s*"App/Inc",\s*// \[vupdate 자동\] one\.h', t1, re.M) is not None
          and re.search(r'^\s*"Bpp/Inc",\s*// \[vupdate 자동\] bonly\.h', t1, re.M) is not None)
    check("C4. <> 로 적은 패키지 헤더: 컴파일 오류로 찾아 쓰는 줄로 적음", re.search(r'^\s*"App/Ang",\s*// \[vupdate 자동\] pkgang\.h.*C1083', t1, re.M) is not None)
    check("C5. 후보 여럿: 후보를 모두 주석 줄로 적음([vupdate 선택], [vupdate 후보])", "[vupdate 선택] dup.h" in t1
          and re.search(r'^\s*// "App/V1",\s*// \[vupdate 후보\] App/V1/dup\.h', t1, re.M) is not None
          and re.search(r'^\s*// "App/V2",\s*// \[vupdate 후보\] App/V2/dup\.h', t1, re.M) is not None)
    check("C6. 패키지에 없는 헤더: 적을 자리와 예를 주석으로([vupdate 못 찾음]). 뒤에 가려져 있던 것을 이번에 찾음", "[vupdate 못 찾음] ext.h" in t1 and "[vupdate 예] ext.h" in t1)
    check("C7. 전처리 조건으로 가려진 include 의 폴더는 적지 않음(컴파일러가 열지 않았다)", "App/Unix" not in t1 and "App/Unix" in cc1)
    check("C8. 규칙이 고치는 include(없어진 winable.h)는 점검을 막지 않고 알리기만", "winable.h" not in t1 and "규칙이 고침" in cc1 and "R-T2-WINABLE-H" in cc1)
    check("C9. 설정 파일은 주석이 있어도 그대로 읽힘(쓰는 줄 셋)", NEW and V.incdirs_read("PKG_A")["rel"].get("app/app.vcxproj") == ["App/Inc", "App/Ang"]
          and V.incdirs_read("PKG_A")["rel"].get("bpp/bpp.vcxproj") == ["Bpp/Inc"])
    check("C10. 프로젝트 파일은 고치지 않음", all(open(os.path.join(pa, *p.split("/")), "rb").read() == b for p, b in proj_before.items()))
    check("C11. 결과 문서와 요약 보고서: 판정, 할 일, 프로젝트별 표", "설정 검토 후 재실행 필요" in cc1 and "종료 코드 5" in cc1 and "[vupdate 선택]" in cc1
          and "## 컴파일 환경 점검(compile-check)" in sm1 and "골라야 할 헤더 1건" in sm1 and "패키지에 없는 헤더 1건" in sm1)
    check("C12. 코드 오류는 보지 않고(이슈 없음) 코드도 고치지 않음(changed 없음)", bool(last_run("PKG_A")) and not os.path.isdir(os.path.join(last_run("PKG_A"), "out", "changed")))

    # ---------------------------------------------------------------- E. 다시 실행
    code2 = run_main("compile-check", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022") if NEW else "-"
    t2, cc2 = inc_text(), out_text("PKG_A", "compile_check.md")
    check("E1. 고치지 않고 다시 실행: 그대로 5, 설정 파일의 글은 한 글자도 바뀌지 않음", code2 == 5 and t2 == t1 and "그대로 둠" in cc2)
    check("E2. 적어 둔 폴더는 다시 적지 않음(새로 적은 폴더 0줄)", "새로 적은 폴더 0줄" in out_text("PKG_A", "summary.md"))
    # 사용자가 고른다: V1 후보의 // 를 지우고(쉼표 없이), 예 줄을 실제 폴더로 고치고, 쓰이지 않을 폴더 하나를 직접 적는다
    t_user = re.sub(r'(?m)^(\s*)// ("App/V1"),(\s*// \[vupdate 후보\][^\n]*)$', r'\1\2\3', t2)
    t_user = re.sub(r'(?m)^(\s*)// "D:/헤더가/있는/폴더",[^\n]*$', lambda m: m.group(1) + json.dumps(ext_dir.replace("\\", "/")) + "\n" + m.group(1) + '"App/Nowhere"   // 내가 적은 줄', t_user)
    io.open(INC, "w", encoding="utf-8-sig").write(t_user)
    code3 = run_main("compile-check", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022") if NEW else "-"
    t3, cc3, sm3 = inc_text(), out_text("PKG_A", "compile_check.md"), out_text("PKG_A", "summary.md")
    print("  3차 종료 코드:", code3)
    print("\n".join("    " + x for x in t3.split("\n")))
    check("E3. 고른 뒤 다시 실행: 통과(종료 코드 0)", code3 == 0 and "판정: **통과**" in cc3)
    check("E4. 사용자가 주석을 지운 줄과 직접 적은 줄은 글자 그대로 남음", '"App/V1"   // [vupdate 후보] App/V1/dup.h' in t3 and '"App/Nowhere"   // 내가 적은 줄' in t3
          and json.dumps(ext_dir.replace("\\", "/")) in t3 and re.search(r'^\s*"App/Inc",\s*// \[vupdate 자동\] one\.h', t3, re.M) is not None)
    b3 = t3[t3.index("{"):] if NEW222 and "{" in t3 else t3   # (0.22.2) 머리말의 '표시의 뜻' 줄은 빼고 본다
    check("E5. 풀린 것의 주석 줄(선택·후보·못 찾음·예)은 지워짐", "[vupdate 선택]" not in b3 and "App/V2" not in b3 and "[vupdate 못 찾음]" not in b3 and "[vupdate 예]" not in b3)
    check("E6. 재실행 결과: 적혀 있던 폴더가 쓰였는지 알림(쓰이지 않은 App/Nowhere)", re.search(r"\| App/App\.vcxproj \| App/Nowhere \| 패키지 안 \| 쓰이지 않음 \|", cc3) is not None
          and re.search(r"\| App/App\.vcxproj \| App/V1 \| 패키지 안 \| 1개 \|", cc3) is not None and "패키지 밖 | 1개" in cc3
          and "쓰이지 않은 것 1개" in sm3)
    check("E7. 패키지 밖 폴더는 컴파일 명령에 그대로 /I 로 들어감", any(("/I" + os.path.normpath(ext_dir)) in fl for src, fl in CALLS if src.endswith("Src/b.cpp")))
    check("E8. 쓰기 전의 설정은 .bak 으로 남김", os.path.isfile(INC + ".bak") and "[vupdate 선택]" in io.open(INC + ".bak", encoding="utf-8-sig").read())

    # 메모장으로 저장한 꼴(BOM, CRLF)에 지난 실행의 주석 줄이 남아 있는 경우: 그 줄만 지우고 줄끝과 BOM 은 그대로
    stale = t3.replace('      "App/Nowhere"   // 내가 적은 줄\n', '      "App/Nowhere"   // 내가 적은 줄\n      // [vupdate 선택] old.h (지난 실행의 줄)\n      // "App/Old",   // [vupdate 후보] App/Old/old.h: 지난 줄\n')
    with open(INC, "wb") as fh:
        fh.write(b"\xef\xbb\xbf" + stale.replace("\n", "\r\n").encode("utf-8"))
    code3b = run_main("compile-check", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022") if NEW else "-"
    raw3b = open(INC, "rb").read()
    check("E9. BOM·CRLF 로 저장한 파일: 지난 주석 줄만 지우고 줄끝과 BOM 을 지킴(내용은 고른 것 그대로, 종료 코드 0)", code3b == 0 and raw3b.startswith(b"\xef\xbb\xbf")
          and b"\r\n" in raw3b and b"\r\r" not in raw3b and raw3b.count(b"\n") == raw3b.count(b"\r\n") and "App/Old" not in inc_text()
          and inc_text().replace("\r\n", "\n") == t3 and stale != t3)

    # ---------------------------------------------------------------- G. run --compile-check true
    good = inc_text()                                           # 통과하는 설정
    io.open(INC, "w", encoding="utf-8-sig").write(t2)           # 아직 고르지 않은 설정으로 되돌린다
    try:
        code4 = run_main("run", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022", "--no-llm", "--compile-check", "true")
    except SystemExit as ex:
        code4 = "옵션 없음(%s)" % ex.code
    r4 = last_run("PKG_A")
    log4 = io.open(os.path.join(r4, "logs", "run.log"), encoding="utf-8").read() if r4 else ""
    check("G1. run: 통과하지 못하면 S1 뒤에 멈춤(종료 코드 5, S2 를 시작하지 않음)", code4 == 5 and "S1 인벤토리 완료" in log4 and "S2 탐지 시작" not in log4)
    check("G2. run: 멈춘 실행도 요약 보고서에 할 일을 적음", "점검을 통과하지 못해 코드 수정 단계를 시작하지 않았다" in out_text("PKG_A", "summary.md") and "[vupdate 선택]" in out_text("PKG_A", "summary.md"))
    io.open(INC, "w", encoding="utf-8-sig").write(good)         # 고른 설정
    code5 = run_main("run", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022", "--no-llm", "--compile-check", "true") if NEW else "-"
    r5 = last_run("PKG_A")
    log5 = io.open(os.path.join(r5, "logs", "run.log"), encoding="utf-8").read() if r5 else ""
    sm5 = out_text("PKG_A", "summary.md")
    check("G3. run: 통과하면 끝까지 진행(S9 까지)", code5 in (0, 1) and "S9 산출 완료" in log5)
    check("G4. run: 요약 보고서에 점검 결과(재실행 결과 안내)를 실음", "# 실행 요약" in sm5 and "## 컴파일 환경 점검(compile-check)" in sm5 and "**통과**" in sm5 and "`compile_check.md`" in sm5)
    check("G5. run: 통과한 뒤 설정 파일은 그대로", inc_text() == good)
    code6 = run_main("run", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022", "--no-llm")
    check("G6. 옵션이 없으면 점검하지 않음(예전과 같음: compile_check.md 없음, 설정 파일 그대로)", code6 in (0, 1) and out_text("PKG_A", "compile_check.md") == ""
          and inc_text() == good and "컴파일 환경 점검" not in out_text("PKG_A", "summary.md"))
    try:
        code7 = run_main("run", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022", "--no-llm", "--compile-check", "true", "--no-compile")
    except SystemExit as ex:
        code7 = "옵션 없음(%s)" % ex.code
    check("G7. --compile-check true 와 --no-compile 을 같이 주면 입력 오류(종료 코드 3)", code7 == 3)

    # ---------------------------------------------------------------- X. 그 밖의 경우
    pb = os.path.join(work, "PKG_B")                            # 프로젝트 경로가 같은 다른 패키지
    put(pb, "App/App.vcxproj", vcx("Src/a.cpp"))
    put(pb, "App/Src/a.cpp", '#include "dup.h"\nint fa() { return DUP; }\n')
    put(pb, "App/V1/dup.h", "#define DUP 1\n")
    put(pb, "App/V2/dup.h", "#define DUP 1\n")
    code8 = run_main("compile-check", "--package", pb, "--from-vs", FROM_VS, "--to-vs", "2022") if NEW else "-"
    t8 = inc_text()
    check("X1. 다른 패키지: 같은 프로젝트 경로라도 앞 패키지의 폴더를 쓰지 않음(골라야 함: 5)", code8 == 5
          and not any("V1" in f for src, fl in CALLS for f in fl if f.startswith("/I")))
    check("X2. 다른 패키지의 구역을 따로 만들고 앞 패키지의 구역은 그대로", '"PKG_B": {' in t8 and t8.count('"App/App.vcxproj": [') == 2 and good.split('"PKG_A": {')[1].split("  },")[0] in t8)
    check("X3. 후보의 내용이 모두 같으면 그 사실을 적음(자동으로 정하지는 않음)", "후보의 내용은 모두 같다" in t8)
    snap = inc_text()
    V.smoke_test_compiler = lambda ctx: (False, "컴파일러 없음")
    code9 = run_main("compile-check", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022") if NEW else "-"
    cc9 = out_text("PKG_A", "compile_check.md")
    check("X4. 컴파일러를 쓸 수 없으면 종료 코드 2, 위치를 주는 방법을 안내, 설정 파일은 건드리지 않음", code9 == 2 and "--vs-path" in cc9 and "--sdk-path" in cc9
          and "컴파일러를 쓸 수 없음" in cc9 and inc_text() == snap and len(CALLS) == 0)
    V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
    pn = os.path.join(work, "PKG_N")                            # 프로젝트 파일이 없는 패키지
    put(pn, "Src/a.cpp", '#include "x.h"\nint f() { return 0; }\n')
    code10 = run_main("compile-check", "--package", pn, "--from-vs", FROM_VS, "--to-vs", "2022") if NEW else "-"
    check("X5. 프로젝트 파일이 없으면 헤더 점검을 하지 않고 알림(종료 코드 1, 설정 파일 그대로)", code10 == 1 and "프로젝트 파일" in out_text("PKG_N", "compile_check.md")
          and inc_text() == snap and len(CALLS) == 0)
    pc = os.path.join(work, "PKG_C")                            # 못 찾는 헤더가 없는 패키지
    put(pc, "App/App.vcxproj", vcx("Src/a.cpp"))
    put(pc, "App/Src/a.cpp", '#include <stdio.h>\n#include "local.h"\nint f() { return LOCAL; }\n')
    put(pc, "App/Src/local.h", "#define LOCAL 1\n")
    code12 = run_main("compile-check", "--package", pc, "--from-vs", FROM_VS, "--to-vs", "2022") if NEW else "-"
    check("X8. 못 찾은 헤더가 없는 패키지: 통과(0)하고 설정 파일에 구역을 만들지 않음", code12 == 0 and inc_text() == snap and "판정: **통과**" in out_text("PKG_C", "compile_check.md"))
    ex_md = V.usage_text(md=True)
    hp = V.build_parser().format_help()
    check("X6. 사용 예와 도움말에 명령과 옵션이 있음", "`compile-check`" in ex_md and "`--compile-check`" in ex_md and "compile-check" in hp)
    io.open(INC, "w", encoding="utf-8-sig").write('{\n  "PKG_A": {\n    "App/App.vcxproj": [\n      "App/Inc" "x\n    ]\n  }\n}\n')
    code11 = run_main("compile-check", "--package", pa, "--from-vs", FROM_VS, "--to-vs", "2022") if NEW else "-"
    check("X7. 설정 파일의 형식이 깨졌으면 단계를 돌기 전에 입력 오류(종료 코드 3)로 멈추고 파일을 덮어쓰지 않음", code11 == 3 and '"App/Inc" "x' in inc_text())
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner, V.app_dir = keep
    os.environ.pop("VUPDATE_TEST_OUT", None)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("  [%s] %s" % ("통과" if ok else "실패", n))
print("합계 %d, 통과 %d, 실패 %d" % (len(checks), len(checks) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
