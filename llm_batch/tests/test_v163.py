"""0.16.3: 프로젝트 점검 확장(없어진 옵션, MSB8012, 빌드 이벤트의 $(Input…), .rules, Windows 8.1 SDK, 옛 재배포 파일)과
대상 MSVC 판(--to-msvc, 컴파일러의 판 줄). 문서 74.
사용: python test_v163.py <vupdate.py 가 있는 폴더> <작업 폴더>"""
import argparse, os, shutil, subprocess, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def cli(*args):
    """vupdate.py 를 따로 띄운다"""
    en = dict(os.environ)
    en.pop("VUPDATE_LLM_ENDPOINT", None)                       # 실제 sLLM 주소는 쓰지 않는다
    p = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "--console-encoding", "utf-8"] + list(args),
                       capture_output=True, env=en, cwd=work)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def env(**kw):
    """build_env 로 환경값을 만든다(기본 2008 -> 2026)"""
    base = {"from_vs": "2008", "to_vs": "2026"}
    base.update(kw)
    return V.build_env(argparse.Namespace(**base))


def err(**kw):
    """build_env 의 입력 오류 글(없으면 "")"""
    try:
        env(**kw)
        return ""
    except V.UserInputError as e:
        return str(e)


def state(rid, e):
    """규칙이 켜지는가"""
    return V.rule_state(next(r for r in V.RULES if r["id"] == rid), dict(e, compat=3))


check("판 0.16.3 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 3))
# ---------------------------------------------------------------- 1. 대상 MSVC 판
e50, e51 = env(to_msvc="14.50"), env(to_msvc="14.51")
check("--to-msvc 14.50: tr1·hash_map 등이 아직 있어 제거 경로는 꺼지고 설정 안내가 켜짐(14.51 은 반대). hash_map 의 코드 처리는 VS2022 와 같이 2단계(--scope all)",
      not state("R-T3-HASH-MAP", e50)[0] and state("R-T3-HASH-MAP", dict(e50, scope="all"))[0] and state("R-T0-HASH-MAP", e50)[0]
      and not state("R-T1-TR1-NAMESPACE", dict(e50, cpp_standard="c++14"))[0]
      and state("R-T3-HASH-MAP", e51)[0] and not state("R-T0-HASH-MAP", e51)[0]
      and "14.51 에서 제거" in state("R-T3-EXP-FILESYSTEM-REMOVED", e50)[1])
check("--to-msvc 14.50: 제거 규칙의 단계도 1로 올리지 않음",
      V.rule_level(next(r for r in V.RULES if r["id"] == "R-T3-HASH-MAP"), e50) == 2)
check("--to-msvc: c++23 은 14.52 부터, c++23preview 는 VS2022 의 14.43 부터(그 앞이면 입력 오류)",
      "14.52" in err(to_msvc="14.51", to_cpp="c++23") and err(to_msvc="14.52", to_cpp="c++23") == ""
      and "14.43" in err(to_vs="2022", to_msvc="14.40", to_cpp="c++23preview"))
check("--to-msvc: 값의 꼴과 대상 VS 의 범위를 검사", "올바르지 않습니다" in err(to_msvc="15.0") and "14.50~14.59" in err(to_msvc="14.44"))
e36 = V.build_env(argparse.Namespace(from_vs="2008", to_vs="2022", to_cpp="c++17", to_msvc="14.36"))
check("--to-msvc 14.36(VS2022 17.6): STL4043(17.8 부터) 설정 안내가 꺼짐",
      not state("R-T0-STDEXT-ARR-ITERS", e36)[0] and "17.8" in state("R-T0-STDEXT-ARR-ITERS", e36)[1])
check("--to-msvc 를 주지 않으면 VS2026 은 14.51 이상으로 보고 그렇다고 알림",
      any("14.51 이상으로 본다" in n and "--to-msvc" in n for n in env()["notes"]))
code, text = cli("rules", "--from-vs", "2008", "--to-vs", "2026", "--to-msvc", "14.50")
check("rules --to-msvc 14.50: 제거 규칙이 꺼진 이유를 보여 줌", code == 0 and "14.51 에서 제거" in text)


class _Ctx:
    """detect_msvc 가 쓰는 것만 가진 실행 맥락"""
    def __init__(self, **kw):
        self.tools, self.env = {"cl_in_path": "cl"}, env(**kw)


keep = V.cl_banner
try:
    V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.50.35717 for x64\n"
    c = _Ctx()
    got = V.detect_msvc(c)
    check("컴파일러의 판 줄(19.50)을 읽어 대상 MSVC 14.50 으로 둠(제거 규칙이 꺼짐)",
          got == 50 and c.env["msvc"] == 50 and c.env["msvc_src"] == "컴파일러" and not state("R-T3-HASH-MAP", c.env)[0])
    c2 = _Ctx(to_cpp="c++23")
    try:
        V.detect_msvc(c2)
        bad = ""
    except V.UserInputError as e:
        bad = str(e)
    check("컴파일러가 14.50 인데 --to-cpp c++23 이면 입력 오류", "14.52" in bad)
    V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"
    c3 = _Ctx()
    check("대상 VS 의 판이 아닌 컴파일러(VS2022 의 19.44 로 VS2026 대상)는 판으로 쓰지 않음", V.detect_msvc(c3) is None and c3.env["msvc"] is None)
finally:
    V.cl_banner = keep

# ---------------------------------------------------------------- 2. 프로젝트 점검
VC = '''<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="MyProj">
<ToolFiles><ToolFile RelativePath=".\\asm.rules"/></ToolFiles>
<Configurations><Configuration Name="Debug|Win32" CharacterSet="1">
<Tool Name="VCCLCompilerTool" MinimalRebuild="true" AdditionalOptions="/YX /Op /G6 /GZ"/>
<Tool Name="VCLinkerTool" OutputFile="$(OutDir)\\Other.exe" AdditionalOptions="/OPT:NOWIN98"/>
<Tool Name="VCPostBuildEventTool" CommandLine="copy $(InputPath) $(InputName).bak"/>
</Configuration></Configurations><Files/></VisualStudioProject>'''
pr = V.parse_vcproj(VC)
items = [x["item"] for x in V.project_checks({"P/MyProj.vcproj": pr}, V.build_env(argparse.Namespace(from_vs="2008", to_vs="2022")))]
check("프로젝트 점검: /Gm, 추가 옵션의 /YX·/Op·/G6·/GZ, 링커 /OPT:NOWIN98",
      "최소 다시 빌드(/Gm)" in items and all(any(k in i for i in items) for k in ("/YX", "/Op", "/G5, /G6", "/GZ", "/OPT:NOWIN98")))
check("프로젝트 점검: 출력 파일 이름이 프로젝트 이름과 다름(MSB8012), 빌드 이벤트의 $(InputName)·$(InputPath), 사용자 빌드 규칙(.rules)",
      any("출력 파일 이름(Other)" in i for i in items) and any("$(InputName), $(InputPath)" in i for i in items)
      and any("asm.rules" in i for i in items))
VCX = '''<Project><PropertyGroup Condition="'$(Configuration)|$(Platform)'=='Release|Win32'"><WindowsTargetPlatformVersion>8.1</WindowsTargetPlatformVersion>
<PlatformToolset>v140</PlatformToolset></PropertyGroup>
<ItemDefinitionGroup Condition="'$(Configuration)|$(Platform)'=='Release|Win32'"><ClCompile><MinimalRebuild>true</MinimalRebuild></ClCompile>
<Link><OutputFile>$(OutDir)$(ProjectName).exe</OutputFile></Link></ItemDefinitionGroup></Project>'''
px = V.parse_vcxproj(VCX)
items2 = [x["item"] for x in V.project_checks({"P/B.vcxproj": px}, V.build_env(argparse.Namespace(from_vs="2015", to_vs="2022")))]
check("프로젝트 점검(.vcxproj): Windows 8.1 SDK(VS2022), /Gm. $(ProjectName) 을 쓴 출력 이름은 문제 아님",
      any("Windows 8.1 SDK" in i for i in items2) and "최소 다시 빌드(/Gm)" in items2 and not any("출력 파일 이름" in i for i in items2))
os.makedirs(os.path.join(work, "R", "setup"))
open(os.path.join(work, "R", "setup", "inst.iss"), "w").write('Source: "vcredist_x86.exe"; Filename: "msvcr90.dll"\n')
rr = [x["item"] for x in V.redist_checks(os.path.join(work, "R"), ["setup/inst.iss", "bin/msvcr90.dll", "bin/mfc90u.dll", "bin/app.exe"])]
check("옛 재배포 파일(msvcr90.dll, mfc90u.dll)과 그것을 부르는 설치 스크립트를 찾음",
      "옛 재배포 파일(bin/msvcr90.dll, VS2008 런타임)" in rr and "옛 재배포 파일(bin/mfc90u.dll, VS2008 런타임)" in rr and any("inst.iss" in i for i in rr) and len(rr) == 3)
rows = {r[2]: r for r in V.coverage_rows(V.RULES)}
check("커버리지 표: .vcxproj 변환, /Gm, 구 플랫폼, UCRT 배포가 '프로젝트 점검'으로 바뀜",
      rows["프로젝트 형식이 .vcxproj 로 바뀜"][3] == "프로젝트 점검" and rows["/Gm 등 옵션 사용 중단"][3] == "프로젝트 점검"
      and rows["CRT 가 범용 CRT 로 분리"][3] == "프로젝트 점검" and rows["64비트 호스트 도구 기본, 구 플랫폼 지원 종료"][3] == "프로젝트 점검")
check("사용 예 표와 옵션: --to-msvc", "--to-msvc" in V.usage_text(md=True) and "to-msvc" in [k for k, _a in V._run_actions()])

for name, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok in checks if ok)))
sys.exit(0 if all(ok for _n, ok in checks) else 1)
