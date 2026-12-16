"""0.20.4: 기계적 수정 신뢰도와 CRT 수동 검토 감소(문서 132).
사용: python test_v204.py <vupdate.py 가 있는 폴더> <작업 폴더>

  M1 활성 구성의 IncludePath·StructMemberAlignment 를 모아 cl 옵션(/I 차례, /Zp)에 반영. 명시 옵션 > 프로젝트 > 속성 시트
  M2 분할 재계획: 확보한 추가 정의·근거와 탐색 이력을 자식 작업에 승계(조각에 나오는 이름의 것만, 이미 참고에 든 것은 빼고)
  M3 최종 조건 검사가 수정을 빼 본문이 바뀌면 바뀐 파일만 다시 검증하고 통과 여부·최종 상태·이슈 상태를 갱신
  M4 최종 본문에서 일반 수동 검토 이슈를 원래 규칙으로 다시 탐지(사유 소멸 -> 수정됨, 잔류·변경은 메모). 바뀌지 않은 줄은 판정하지 않음
  C1 리터럴을 NUL 까지 복사한 memcpy 는 바이트 쓰기로 보지 않음(용량·NUL 근거·바이트 관찰을 따로). 길이 불일치·버퍼 읽기는 보수적
  C2 strcat: 앞선 확정 쓰기의 길이를 이어받아 '기존 + 추가 + NUL' 로 판정. 분기·반복·다른 쓰임은 보류
  C3 buf + n, &buf[n]: 기준 배열 용량 - 오프셋. 변수 오프셋·범위 밖은 보류
  C* 기계적 변경(_scrt_site)·받는 쪽 검사(_scrt_judge/_scrt_llm_proof)·근거(_scrt_evidence)가 같은 계산
  S1 받은 블록을 기각한 경우('수정 블록 N개를 받았으나 기각함')와 처음부터 받지 못한 경우('수정 블록을 받지 못함')를 나눔
  S2 선언·구현 대조의 선언 출처는 주석을 뺀 실제 선언 시작 줄(접근 지정자·std:: 의 '::' 에서 자르지 않음)
  S3 [참고]는 읽기 전용, [코드 조각] 안의 같은 줄은 고칠 수 있다고 안내(구현 머리가 조각 안이면 줄 번호를 붙임)
sLLM·cl 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계 일부만 돌린 뒤에도 스냅샷을 읽는다
import json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []                                                     # (이름, 통과)


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


# ---------------------------------------------------------------- M1 정렬·IncludePath
CL = {"calls": []}                                              # 모의 컴파일러가 받은 (소스, 옵션)


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """cl 의 따옴표 include 찾기를 흉내 낸다(적은 파일의 폴더 -> /I 차례). 못 찾으면 C1083"""
    CL["calls"].append((src_abs, list(flags)))                  # 받은 옵션을 그대로 남긴다
    inc = [f[2:] for f in flags if f.startswith("/I")]          # /I 폴더 차례
    diags = []
    text = open(src_abs, encoding="utf-8", errors="replace").read()
    for no, line in enumerate(text.split("\n"), 1):             # 소스의 include 만 본다(헤더 안은 보지 않음)
        m = re.match(r'\s*#\s*include\s*"([^"]+)"', line)
        if m and not any(os.path.isfile(os.path.join(d, m.group(1))) for d in [os.path.dirname(src_abs)] + inc):
            diags.append({"file": src_abs, "line": no, "kind": "fatal error", "code": "C1083",
                          "msg": "포함 파일을 열 수 없습니다. '%s'" % m.group(1)})
    return True, diags, "\n".join("%s(%d): %s %s: %s" % (d["file"], d["line"], d["kind"], d["code"], d["msg"]) for d in diags)


V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "sdk_math_h": "fake", "mfc_afxwin_h": "", "vs_root": "fake", "vsdevcmd": "fake",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")   # 컴파일러 점검은 통과로
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}             # 빌드 환경 변수 없음
V.run_cl_syntax = fake_cl                                         # 컴파일 검사를 모의로


def make_pkg(name, files):
    """패키지 폴더를 만든다(UTF-8, CRLF)"""
    root = os.path.join(work, name)
    for rel, text in files:
        V.write_bytes(os.path.join(root, *rel.split("/")), text.replace("\n", "\r\n").encode("utf-8"))
    return root


def run_all(tag, pkg, **over):
    """전체 단계를 돌리고 (실행 폴더, 프로젝트 기록, 검증 기록)을 돌려준다"""
    CL["calls"].clear()
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, "", no_llm=True, **over))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        projects = ctx.store.get_meta("projects", {}) or {}
        ver = {r["path"]: (r["result"], r["detail"] or "") for r in ctx.store.q("SELECT path, result, detail FROM verifications WHERE level='L3'")}
    finally:
        ctx.store.close()
        V._SINK.close()
    return ctx.run_dir, projects, ver


def flags_of(name):
    """소스 이름으로 모의 컴파일러가 받은 마지막 옵션"""
    got = [f for s, f in CL["calls"] if os.path.basename(s) == name]
    return got[-1] if got else []


SRC = 'void F%s()\n{\n    char buf[8];\n    strcpy(buf, "x");\n}\n'
SLN = '''Microsoft Visual Studio Solution File, Format Version 11.00
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "Tool", "Tool\\Tool.vcxproj", "{22222222-2222-2222-2222-222222222222}"
EndProject
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "App", "App\\App.vcproj", "{11111111-1111-1111-1111-111111111111}"
EndProject
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "Def", "Def\\Def.vcxproj", "{33333333-3333-3333-3333-333333333333}"
EndProject
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "Mix", "Mix\\Mix.vcproj", "{44444444-4444-4444-4444-444444444444}"
EndProject
Project("{8BC9CEB8-8B4A-11D0-8D11-00A0C91BC942}") = "Sh", "Sh\\Sh.vcproj", "{55555555-5555-5555-5555-555555555555}"
EndProject
'''
VCXPROJ = '''<?xml version="1.0" encoding="utf-8"?>
<Project DefaultTargets="Build" ToolsVersion="4.0" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
<ItemGroup Label="ProjectConfigurations"><ProjectConfiguration Include="Release|Win32"><Configuration>Release</Configuration><Platform>Win32</Platform></ProjectConfiguration></ItemGroup>
<ImportGroup Label="PropertySheets"><Import Project="$(UserRootDir)\\Microsoft.Cpp.$(Platform).user.props" /><Import Project="..\\Props\\Pk.props" /></ImportGroup>
<PropertyGroup Condition="'$(Configuration)|$(Platform)'=='Release|Win32'"><IncludePath>$(ProjectDir)Vc;$(IncludePath);$(VC_IncludePath)</IncludePath></PropertyGroup>
<ItemDefinitionGroup Condition="'$(Configuration)|$(Platform)'=='Release|Win32'"><ClCompile><PreprocessorDefinitions>WIN32</PreprocessorDefinitions></ClCompile></ItemDefinitionGroup>
<ItemGroup><ClCompile Include="T.cpp" /></ItemGroup>
</Project>
'''
PROPS = '''<?xml version="1.0" encoding="utf-8"?>
<Project ToolsVersion="4.0" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
<PropertyGroup><IncludePath>$(MSBuildThisFileDirectory)..\\SheetInc;$(IncludePath)</IncludePath></PropertyGroup>
<ItemDefinitionGroup><ClCompile><StructMemberAlignment>4Bytes</StructMemberAlignment></ClCompile></ItemDefinitionGroup>
</Project>
'''
DEFX = VCXPROJ.replace("<PreprocessorDefinitions>WIN32</PreprocessorDefinitions>",
                       "<StructMemberAlignment>Default</StructMemberAlignment>").replace("$(ProjectDir)Vc;$(IncludePath);", "$(ProjectDir)Vc;").replace("T.cpp", "D.cpp")
VCP = '''<?xml version="1.0" encoding="utf-8"?>
<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="%s">
<Configurations>
<Configuration Name="Release|Win32" CharacterSet="2"%s>
<Tool Name="VCCLCompilerTool"%s/>
</Configuration>
</Configurations>
<Files><File RelativePath=".\\%s"></File></Files>
</VisualStudioProject>
'''
VSP = '''<?xml version="1.0" encoding="utf-8"?>
<VisualStudioPropertySheet ProjectType="Visual C++" Version="8.00" Name="%s">
<Tool Name="VCCLCompilerTool" StructMemberAlignment="%s"/>
</VisualStudioPropertySheet>
'''
pkg = make_pkg("M1", (
    ("All.sln", SLN), ("Tool/Tool.vcxproj", VCXPROJ), ("Props/Pk.props", PROPS),
    ("Tool/Vc/VcOnly.h", "#pragma once\n"), ("SheetInc/SheetOnly.h", "#pragma once\n"),
    ("Tool/T.cpp", '#include <string.h>\n#include "VcOnly.h"\n#include "SheetOnly.h"\n' + SRC % "1"),
    ("Def/Def.vcxproj", DEFX), ("Def/Vc/VcOnly.h", "#pragma once\n"),
    ("Def/D.cpp", '#include <string.h>\n#include "VcOnly.h"\n' + SRC % "2"),
    ("App/App.vcproj", VCP % ("App", "", ' StructMemberAlignment="1" AdditionalOptions="/Zp2 /bigobj"', "A.cpp")),
    ("App/A.cpp", '#include <string.h>\n' + SRC % "3"),
    ("Mix/Mix.vcproj", VCP % ("Mix", ' InheritedPropertySheets="..\\Props\\P1.vsprops;..\\Props\\P8.vsprops"', "", "M.cpp")),
    ("Props/P1.vsprops", VSP % ("P1", "1")), ("Props/P8.vsprops", VSP % ("P8", "4")),
    ("Mix/M.cpp", '#include <string.h>\n' + SRC % "4"),
    ("Sh/Sh.vcproj", VCP % ("Sh", ' InheritedPropertySheets="..\\Props\\P4.vsprops"', "", "S.cpp")),
    ("Props/P4.vsprops", VSP % ("P4", "3")),
    ("Sh/S.cpp", '#include <string.h>\n' + SRC % "5"),
))
run_dir, projects, ver = run_all("m1", pkg, compat_llm=2)
ft, fd, fa, fm, fs = flags_of("T.cpp"), flags_of("D.cpp"), flags_of("A.cpp"), flags_of("M.cpp"), flags_of("S.cpp")
print("  T.cpp:", [f for f in ft if f.startswith(("/I", "/Zp"))])
print("  D/A/M/S /Zp:", [[f for f in x if f.startswith("/Zp")] for x in (fd, fa, fm, fs)])
inc_t = [os.path.relpath(f[2:], os.path.join(run_dir)) for f in ft if f.startswith("/I")]
vc = next((i for i, f in enumerate(ft) if f.startswith("/I") and f.replace("\\", "/").endswith("Tool/Vc")), -1)
sh = next((i for i, f in enumerate(ft) if f.startswith("/I") and f.replace("\\", "/").endswith("SheetInc")), -1)
cfg_t = projects.get("Tool/Tool.vcxproj", {}).get("configs", [{}])[0]
check("M1-1 .vcxproj 의 IncludePath 폴더(Tool/Vc)를 구성에 모으고 /I 로 넣음", "Tool/Vc" in (cfg_t.get("ip_rel") or []) and vc >= 0)
check("M1-2 IncludePath 의 $(IncludePath) 로 이은 속성 시트의 폴더(SheetInc)가 그 뒤에 들어감", sh > vc >= 0)
check("M1-3 시스템 폴더 매크로($(VC_IncludePath))는 풀지 못한 폴더로 적지 않음",
      not any("VC_IncludePath" in str(x) for x in (projects.get("Tool/Tool.vcxproj", {}).get("configs", [{}])[0].get("inc_skip") or [])))
check("M1-4 IncludePath 폴더의 헤더를 찾아 컴파일 검사가 통과(T.cpp)", ver.get("Tool/T.cpp", ("",))[0].startswith("통과"))
check("M1-5 속성 시트의 StructMemberAlignment(4Bytes)가 /Zp4 로 반영", "/Zp4" in ft)
check("M1-6 프로젝트가 Default 를 직접 골라 시트 값을 덮음(/Zp 없음)", fd and not any(f.startswith("/Zp") for f in fd))
check("M1-7 $(IncludePath) 없이 적은 프로젝트 IncludePath 는 시트 값을 덮음(D.cpp 에 SheetInc 없음)",
      fd and not any(f.replace("\\", "/").endswith("SheetInc") for f in fd))
check("M1-8 추가 옵션의 /Zp2 가 프로젝트 StructMemberAlignment(1)보다 앞섬", fa and [f for f in fa if f.startswith("/Zp")] == ["/Zp2"])
check("M1-9 가져오는 시트끼리 값이 다르면 정하지 않음(/Zp 없음, 메모)",
      fm and not any(f.startswith("/Zp") for f in fm)
      and any("다름" in n for n in projects.get("Mix/Mix.vcproj", {}).get("configs", [{}])[0].get("zp_notes") or []))
check("M1-10 .vsprops 의 StructMemberAlignment=3 은 /Zp4", "/Zp4" in fs)
check("M1-11 IncludePath 가 없는 구성은 IncludePath 폴더가 비어 예전 /I 차례 그대로",
      projects.get("Sh/Sh.vcproj", {}).get("configs", [{}])[0].get("ip_rel") == [])

# ---------------------------------------------------------------- 모의 sLLM(M2 부터)
STATE = {"ans": []}                                             # [(대상 줄에 든 글, 답)]


class Srv(BaseHTTPRequestHandler):
    """모의 sLLM: 수정 물음에는 대상 줄의 글로 고른 답, 그 밖은 NO_CHANGE"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        else:
            tg = user.split("[수정 대상 줄]", 1)[-1].split("\n\n", 1)[0]
            outs = [a for key, a in STATE["ans"] if key in tg]
            out = "\n".join(outs) if outs else "NO_CHANGE"
        STATE.setdefault("seen", []).append(user)
        data = json.dumps({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        data = json.dumps({"data": [{"id": "mock"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), Srv)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
sp = os.path.join(work, "server.json")
with open(sp, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": False}}, fh)
VCP1 = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
        '<Configuration Name="Release|Win32" CharacterSet="2"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
        '<Files><File RelativePath="..\\Src\\a.cpp"/></Files></VisualStudioProject>')


def open_ctx(tag, pkg, upto, **kw):
    """upto 단계까지 돌린 문맥을 돌려준다(부르는 쪽이 닫는다)"""
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, to_cpp="c++17", server_config=sp, **kw))
    V.run_pipeline(ctx, [s for s, _n in V.STAGES][:upto])
    return ctx


def close_ctx(ctx):
    """문맥을 닫는다"""
    ctx.store.close()
    V._SINK.close()


# ---------------------------------------------------------------- M2 분할 재계획의 근거 승계
p2 = os.path.join(work, "p2")
SRC2 = ('#include <stdlib.h>\n#define ALPHA_K 1\n#define BETA_K 2\nvoid F(int n)\n{\n    char szA[16];\n    itoa(n + ALPHA_K, szA, 10);\n'
        '    n++;\n    n++;\n    char szB[16];\n    itoa(n + BETA_K, szB, 10);\n}\n')
V.write_bytes(os.path.join(p2, "Src", "a.cpp"), SRC2.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(p2, "Proj", "P.vcproj"), VCP1.encode("cp949"))
ctx = open_ctx("m2", p2, 6, scope="warn")
try:
    ctx.system_prompt = V._load_prompt("system.txt", V.SYSTEM_PROMPT)   # S6 가 정하는 프롬프트
    ctx.user_template = V._load_prompt("user.txt", V.USER_TEMPLATE)
    tasks = V.plan_tasks(ctx)
    t = next((x for x in tasks if len(x["issue_ids"]) >= 2), None)
    check("M2-0 두 대상 줄(ALPHA_K, BETA_K)이 한 작업으로 묶임(시험 전제)", t is not None)
    ax = (getattr(ctx, "_aux", None) or {}).get("Src/a.cpp") or {}
    check("C*-3 sLLM 단계의 판정 재료(aux)에 원문이 있어 리터럴 길이·기존 길이를 읽음(근거와 받는 검사가 같은 계산)",
          ax.get("text1") is not None and len(ax["text1"]) == len(ax.get("struct1") or ""))
    if t is not None:
        add = getattr(V, "_extra_add", None)
        segs = [("// [정의 요청] ALPHA_K\n#define ALPHA_K_DEF_LONG 11", ["ALPHA_K"]), ("// [정의 요청] BETA_K\n#define BETA_K_DEF_LONG 22", ["BETA_K"]),
                ("// [근거 찾기] 부르는 곳\nF(3); // 호출", ["F"])]
        for txt, names in segs:
            if add:
                add(t, txt, names, "정의 요청")
            else:
                t["extra"] = (t["extra"] + "\n" + txt).strip()  # 옛 판: 구획 기록이 없다
        t["ctx_rounds"], t["ev_rounds"], t["ev_none"], t["rej_ev"] = 2, 1, ["GammaZ"], True
        res = V._replan(ctx, t, {}, "시험: 분할", split=True)
        kids = res[0] if res else []
        print("  자식:", [(k["la"], k["lb"], k.get("extra", "")[:80].replace("\n", " / ")) for k in kids])
        ka = next((k for k in kids if "ALPHA_K" in k["view"] and "BETA_K" not in k["view"]), None)
        kb = next((k for k in kids if "BETA_K" in k["view"] and "ALPHA_K" not in k["view"]), None)
        check("M2-1 대상 줄을 나눠 자식 작업 2개", len(kids) == 2 and ka is not None and kb is not None)
        check("M2-2 ALPHA 조각은 ALPHA_K 의 정의만 이어받음(BETA_K 정의는 옮기지 않음)",
              ka is not None and "ALPHA_K_DEF_LONG" in ka.get("extra", "") and "BETA_K_DEF_LONG" not in ka.get("extra", ""))
        check("M2-3 BETA 조각은 BETA_K 의 정의만 이어받음", kb is not None and "BETA_K_DEF_LONG" in kb.get("extra", "") and "ALPHA_K_DEF_LONG" not in kb.get("extra", ""))
        check("M2-4 이 함수의 부르는 곳 근거는 두 조각 모두에", all("F(3); // 호출" in (k.get("extra") or "") for k in kids))
        check("M2-5 탐색 이력(정의 요청 2회, 근거 찾기 1회, 찾아본 이름, 기각 근거)을 이어받음",
              kids and all(k.get("ctx_rounds") == 2 and k.get("ev_rounds") == 1 and k.get("ev_none") == ["GammaZ"] and k.get("rej_ev") for k in kids))
        check("M2-6 자식의 물음에 이어받은 근거가 [추가 정의]로 들어감",
              ka is not None and "[추가 정의]" in V._task_prompt(ctx, ka) and "ALPHA_K_DEF_LONG" in V._task_prompt(ctx, ka))
        t2 = dict(t)
        t2["extra_segs"] = [{"text": "// [정의 요청] szA\nchar szA[16];", "names": ["szA"], "src": "정의 요청"}]   # 새 조각에 이미 있는 선언
        t2["extra"] = t2["extra_segs"][0]["text"]
        nt = dict(ka) if ka else {}
        if hasattr(V, "_inherit_task") and nt:
            nt.pop("extra_inherit", None)
            V._inherit_task(ctx, t2, nt, whole=False)
        check("M2-7 새 조각의 코드에 이미 든 선언은 다시 넣지 않음", nt and "char szA[16];" not in (nt.get("extra") or ""))
finally:
    close_ctx(ctx)

# ---------------------------------------------------------------- M3 최종 조건 검사 뒤 다시 검증
CL3 = {"calls": []}                                             # (파일, 섞인 상태였는가)


def fake_cl3(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """szA 만 고치고 szB 는 옛 꼴로 남은 '섞인' 본문이면 C2065 를 낸다(빼고 난 뒤의 깨짐을 흉내)"""
    text = open(src_abs, encoding="cp949", errors="replace").read()
    mixed = "_itoa(n, szA" in text and "    itoa(n, szB" in text
    CL3["calls"].append((os.path.basename(src_abs), mixed))
    diags = []
    if mixed:
        no = text.split("\n").index(next(x for x in text.split("\n") if "_itoa(n, szA" in x)) + 1
        diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'MIXED': 선언되지 않은 식별자입니다."})
    return True, diags, ""


V.run_cl_syntax = fake_cl3
p3 = os.path.join(work, "p3")
V.write_bytes(os.path.join(p3, "Src", "a.cpp"),
              "#include <stdlib.h>\nvoid F(int n)\n{\n    char szA[16];\n    itoa(n, szA, 10);\n    char szB[16];\n    itoa(n, szB, 10);\n}\n"
              .replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(p3, "Proj", "P.vcproj"), VCP1.encode("cp949"))
orig_f3, orig_v3, orig_c3 = V._req_cond_final, V._req_violation, V._req_conditions


def fake_viol(cond, before, after, sx):
    """요청 수정은 모두 조건 위반으로 본다(아래에서 szB 줄의 수정만 요청 수정으로 바꾼다)"""
    return "시험: szB 수정은 조건 위반"


def fake_f3(ctx):
    """최종 편집 검토 직전에 szB 줄(뒤쪽)의 수정만 요청 수정으로 바꿔 둔다(조건 검사의 대상이 되게)"""
    ctx.store.x("UPDATE edits SET origin='request' WHERE id=(SELECT id FROM edits WHERE path='Src/a.cpp' ORDER BY start DESC LIMIT 1)")
    return orig_f3(ctx)


rp3 = os.path.join(work, "m3_req.json")                         # 공통 조건만 있는 요청 파일
with open(rp3, "w", encoding="utf-8") as fh:
    json.dump({"features": [], "common": ["캐스팅을 추가하지 말 것"]}, fh, ensure_ascii=False)
V._req_cond_final, V._req_violation = fake_f3, fake_viol
V._req_conditions = lambda ctx: dict(orig_c3(ctx), no_cast=True)   # 조건이 켜진 것으로
try:
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "m3"), p3, url, to_cpp="c++17", server_config=sp, compat_llm=2, scope="warn", request=rp3))
    V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    st = ctx.store
    eds = st.q("SELECT id, after, status, note FROM edits WHERE path='Src/a.cpp'")
    iss = st.q("SELECT line, status, note FROM issues WHERE path='Src/a.cpp' AND source='rule' AND tier!='T0'")
    fst = st.one("SELECT status FROM files WHERE path='Src/a.cpp'")
    l3 = st.q("SELECT result, detail FROM verifications WHERE path='Src/a.cpp' AND level='L3'")
    merged = open(ctx.p("work", "merged", "Src", "a.cpp"), encoding="cp949").read() if os.path.exists(ctx.p("work", "merged", "Src", "a.cpp")) else ""
    fin = (st.get_meta("s8_recheck", {}) or {}).get("final") or {}
    close_ctx(ctx)
finally:
    V._req_cond_final, V._req_violation, V._req_conditions = orig_f3, orig_v3, orig_c3
print("  수정:", [(e["status"], (e["note"] or "")[:40]) for e in eds])
print("  이슈:", [(i["line"], i["status"], (i["note"] or "")[:40]) for i in iss], "파일:", fst, "L3:", [tuple(x) for x in l3], "cl:", CL3["calls"])
check("M3-0 szB 수정을 요청 조건 위반으로 뺌(시험 전제)", any((e["note"] or "").startswith("요청 조건 위반으로 뺌") for e in eds))
check("M3-1 뺀 수정에 연결된 이슈는 '수정됨' 으로 남지 않음(수동 검토)", iss and all(i["status"] != "fixed" for i in iss if i["line"] == 7))
check("M3-2 빼고 난 본문을 다시 컴파일 검사함(섞인 본문을 검사)", any(m for _f, m in CL3["calls"]))
check("M3-3 다시 검증이 섞인 본문의 새 오류를 잡아 남은 수정도 빼 원본으로(통과로 남지 않음)",
      "_itoa" not in merged and not any(r["result"].startswith("통과") for r in l3))
check("M3-4 파일의 최종 상태를 갱신(변경됨으로 남지 않음)", fst in ("수동검토", "변경없음"))
check("M3-5 다시 검증한 파일·차례를 기록(s8_recheck.final)", fin.get("files") == ["Src/a.cpp"] and fin.get("dropped", 0) >= 1)

# ---------------------------------------------------------------- M4 수동 검토의 원래 규칙 재탐지
p4 = os.path.join(work, "p4")
SRC4 = ("#include <windows.h>\nvoid F()\n{\n    OSVERSIONINFO o;\n    GetVersionEx(&o);\n    DWORD v = GetVersion();\n    DWORD w = GetVersion();\n}\n")
V.write_bytes(os.path.join(p4, "Src", "a.cpp"), SRC4.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(p4, "Proj", "P.vcproj"), VCP1.encode("cp949"))
ctx = open_ctx("m4", p4, 9, compat_llm=2)
try:
    st = ctx.store
    man0 = {r["line"]: r for r in st.q("SELECT id, line, status, note FROM issues WHERE path='Src/a.cpp' AND source='rule' AND status='manual' AND tier!='T0'")}
    check("M4-0 GetVersion 세 줄이 수동 검토(시험 전제)", {5, 6, 7} <= set(man0))
    d = V.get_doc(ctx, "Src/a.cpp")
    for ln, new in ((5, "    IsWindows8OrGreater();"), (6, "    DWORD v =  GetVersion();")):   # 다른 수정이 그 줄을 바꾼 것으로 둔다
        a, b = d.line_span(ln)
        st.x("INSERT INTO edits(path,base,start,end,before,after,origin,ref,issue_ids,review,status,note) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
             ("Src/a.cpp", "snapshot", a, b, d.text[a:b], new, "request", "REQ-T", "", 1, "verified", "시험: 다른 수정"))
    st.x("UPDATE files SET status='부분수정' WHERE path='Src/a.cpp'")
    st.commit()
    V._issue_final_recheck(ctx)
    man1 = {r["line"]: r for r in st.q("SELECT id, line, status, note FROM issues WHERE path='Src/a.cpp' AND source='rule' AND tier!='T0' AND line IN (5,6,7)")}
    print("  재탐지:", {k: (v["status"], (v["note"] or "")[-60:]) for k, v in man1.items()})
    check("M4-1 바뀐 줄에서 원래 규칙이 더 이상 걸리지 않으면 사유 소멸(수정됨, 근거 메모)",
          man1.get(5) and man1[5]["status"] == "fixed" and (man1[5]["note"] or "").startswith("최종 결과 재탐지: 원래 규칙"))
    check("M4-2 바뀌었지만 원래 규칙이 같은 꼴로 걸리면 잔류(수동 검토 그대로, 원래 사유 앞에 유지)",
          man1.get(6) and man1[6]["status"] == "manual" and "최종 결과 재탐지: 잔류" in (man1[6]["note"] or "")
          and (man1[6]["note"] or "").startswith((man0[6]["note"] or "")[:20]))
    check("M4-3 바뀌지 않은 줄은 판정하지 않음(메모 그대로)", man1.get(7) and man1[7]["status"] == "manual" and man1[7]["note"] == man0[7]["note"])
    check("M4-4 재탐지 집계를 남김", (st.get_meta("final_rule_recheck", {}) or {}).get("gone") == 1)
    st.x("UPDATE edits SET after=? WHERE after=?", ("    DWORD v = GetVersionExA(&o);", "    DWORD v =  GetVersion();"))   # 바뀐 꼴로 다시 걸리게
    st.x("UPDATE issues SET note=? WHERE id=?", (man0[6]["note"], man0[6]["id"]))
    st.commit()
    V._issue_final_recheck(ctx)
    n6 = st.one("SELECT note FROM issues WHERE id=?", (man0[6]["id"],)) or ""
    check("M4-5 바뀐 꼴로 다시 걸리면 변경(새 꼴을 메모에)", "최종 결과 재탐지: 변경" in n6 and "GetVersionExA" in n6)
finally:
    close_ctx(ctx)

# ---------------------------------------------------------------- C1~C3 보안 CRT 판정
pc = os.path.join(work, "pc")
SRCC = """#include <string.h>
void F1(int s)
{
    char a1[16];
    memcpy(a1, "abc", 4);
    strcpy(a1, "hello");
    char a2[16];
    memcpy(a2, "abc", 3);
    strcpy(a2, "hello");
    char a3[16];
    strcpy(a3, "hello");
    send(s, a3, sizeof(a3), 0);
}
void F2(int x)
{
    char b1[16];
    strcpy(b1, "abc");
    strcat(b1, "defg");
    char b2[8];
    strcpy(b2, "abcd");
    strcat(b2, "efgh");
    char b3[16];
    strcpy(b3, "");
    for (x = 0; x < 3; x++)
    {
        strcat(b3, "ab");
    }
    char b4[16];
    strcpy(b4, "a");
    Touch(b4);
    strcat(b4, "b");
    char b5[16] = "xy";
    strcat(b5, "z");
}
void F3(int n)
{
    char h1[16];
    strcpy(h1 + 4, "abc");
    char h2[16];
    strcpy(&h2[10], "abcdef");
    char h3[16];
    strcpy(h3 + n, "x");
}
"""
V.write_bytes(os.path.join(pc, "Src", "a.cpp"), SRCC.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pc, "Proj", "P.vcproj"), VCP1.encode("cp949"))
ctx = open_ctx("c", pc, 5, compat_llm=2, scope="warn")
try:
    st = ctx.store
    d = V.get_doc(ctx, "Src/a.cpp")
    lines = d.text.split("\n")
    eds = {d.line_of(e["start"]): e["after"] for e in st.q("SELECT start, after FROM edits WHERE path='Src/a.cpp' AND origin='rule' AND after LIKE '%_s(%'")}
    holds = {r["line"]: r["note"] for r in st.q("SELECT line, note FROM issues WHERE path='Src/a.cpp' AND status='manual'")}
    ln = lambda frag: next(i for i, x in enumerate(lines, 1) if frag in x)
    print("  규칙 변환:", {k: v for k, v in sorted(eds.items())})
    aux = {"ctx": ctx, "struct1": d.struct, "blocks1": d.get_blocks(), "text1": d.text}

    def judge(frag):
        """그 줄의 호출을 받는 쪽 검사와 같은 판정으로 본다"""
        p0 = d.line_starts[ln(frag) - 1]
        m = re.compile(r"(strcpy|strcat)\s*\(").search(d.struct, p0)
        cl = V._paren_close(d.struct, m.end() - 1)
        parts = V._split_top(d.struct, m.end(), cl)
        return V._scrt_judge(ctx, "Src/a.cpp", aux, d.inits or (), m.start(), m.group(1), d.text[parts[0][0]:parts[0][1]].strip(),
                             [d.text[x:y] for x, y in parts[1:]])
    w1, f1 = judge('strcpy(a1, "hello")')
    check("C1-1 memcpy(a1, \"abc\", 4)(리터럴 + NUL) 뒤의 strcpy 는 기계적으로 바꿈", "strcpy_s(a1, sizeof(a1)" in (eds.get(ln('strcpy(a1, "hello")')) or ""))
    check("C1-2 받는 쪽 검사도 같은 판정(받음)이고 NUL 근거를 따로 남김", w1 == "" and any("memcpy(a1" in x for x in f1.get("nul_ev") or []))
    w2, f2 = judge('strcpy(a2, "hello")')
    check("C1-3 NUL 을 빼고 복사한 memcpy(a2, \"abc\", 3)는 바이트 쓰기(보류, 용량 16 은 확정으로 남김)",
          ln('strcpy(a2, "hello")') not in eds and w2 and f2.get("cap") == 16 and "memcpy" in (f2.get("obs") or ""))
    w3, f3 = judge('strcpy(a3, "hello")')
    check("C1-4 버퍼 전체를 밖으로 보내는 send(a3, sizeof(a3))는 계속 보수적(보류)", ln('strcpy(a3, "hello")') not in eds and w3 and "send" in (f3.get("obs") or ""))
    wb1, fb1 = judge('strcat(b1, "defg")')
    check("C2-1 strcpy(b1, \"abc\") 다음 strcat(b1, \"defg\"): 3 + 4 + NUL <= 16 이라 기계적으로 바꿈",
          "strcat_s(b1, sizeof(b1)" in (eds.get(ln('strcat(b1, "defg")')) or ""))
    check("C2-2 받는 쪽 검사도 받고 기존 길이 근거를 남김", wb1 == "" and "기존 길이 최대 3바이트" in (fb1.get("cur") or "") and fb1.get("mx") == 7)
    wb2, _fb2 = judge('strcat(b2, "efgh")')
    check("C2-3 4 + 4 + NUL > 8 이면 바꾸지 않음(원래 코드 넘침 의심)", ln('strcat(b2, "efgh")') not in eds and "넘침" in wb2)
    wb3, fb3 = judge('strcat(b3, "ab")')
    check("C2-4 반복 안의 strcat 은 기존 길이를 확정하지 못해 보류", ln('strcat(b3, "ab")') not in eds and wb3 and "다른 블록" in (fb3.get("cur_why") or ""))
    wb4, fb4 = judge('strcat(b4, "b")')
    check("C2-5 사이에 다른 함수에 넘긴 버퍼는 보류", ln('strcat(b4, "b")') not in eds and wb4 and "다른 곳에 쓰인다" in (fb4.get("cur_why") or ""))
    wb5, fb5 = judge('strcat(b5, "z")')
    check("C2-6 선언의 리터럴 초기화(\"xy\")도 기존 길이로 이어받음", wb5 == "" and "strcat_s(b5, sizeof(b5)" in (eds.get(ln('strcat(b5, "z")')) or ""))
    wh1, fh1 = judge('strcpy(h1 + 4, "abc")')
    check("C3-1 strcpy(h1 + 4, ...): 남은 12바이트로 바꾸고 크기 인자는 sizeof(h1) - 4",
          wh1 == "" and fh1.get("size") == 12 and "strcpy_s(h1 + 4, sizeof(h1) - 4" in (eds.get(ln('strcpy(h1 + 4, "abc")')) or ""))
    wh2, _fh2 = judge('strcpy(&h2[10], "abcdef")')
    check("C3-2 &h2[10] 의 남은 6바이트에 6 + NUL 은 들어가지 않음(바꾸지 않음)", wh2 and ln('strcpy(&h2[10], "abcdef")') not in eds)
    wh3, _fh3 = judge('strcpy(h3 + n, "x")')
    check("C3-3 변수 오프셋(h3 + n)은 보류", wh3 and "변수 오프셋" in wh3 and ln('strcpy(h3 + n, "x")') not in eds)
    ev = V._scrt_evidence(ctx, "Src/a.cpp", aux, d.inits or (), d.text, d.line_starts,
                          [(ln('strcat(b1, "defg")'), {"id": 1, "rule_id": "R-T3-CRT-SECURE-REST"}),
                           (ln('strcpy(h1 + 4, "abc")'), {"id": 2, "rule_id": "R-T3-CRT-SECURE-REST"}),
                           (ln('strcpy(a2, "hello")'), {"id": 3, "rule_id": "R-T3-CRT-SECURE-REST"})], {})
    print("  근거:", [x[:150] for x in ev])
    check("C*-1 [근거]가 같은 계산을 보여 줌(기존 길이, 오프셋, 바이트 관찰과 확정 용량)",
          any("목적지 기존 기존 길이" in x or "목적지 기존 길이 최대" in x or "기존 길이 최대 3바이트" in x for x in ev)
          and any("오프셋: h1 의 4바이트 뒤" in x and "바꿀 수 있다(크기 인자는 sizeof(h1) - 4)" in x for x in ev)
          and any("바이트 관찰: memcpy" in x for x in ev))
    proof_ok = lambda got: (lambda r: r)(V._scrt_llm_proof(ctx, {"path": "Src/a.cpp", "plan": {"big": d.inits or ()}}, aux,
                                                         {"start": d.line_starts[ln('strcpy(h1 + 4, "abc")') - 1] + 4}, None,
                                                         "strcpy_s", 0, ["h1 + 4", got, '"abc"'], ["h1 + 4", got, '"abc"'], "h1 + 4", None))
    check("C*-2 sLLM 수용 검사: 오프셋 목적지의 크기 인자 sizeof(h1) - 4·_countof(h1)-4 는 받고 sizeof(h1) 은 기각",
          proof_ok("sizeof(h1) - 4") == "" and proof_ok("_countof(h1)-4") == "" and proof_ok("sizeof(h1)"))
finally:
    close_ctx(ctx)

# ---------------------------------------------------------------- S1~S3 보완
ps = os.path.join(work, "ps")
HDR = "#pragma once\n#include <string>\nclass CFoo\n{\npublic:\n    // 설명 주석: 이름을 바꾼다\n    void Bar(std::string s, int n);\n};\n"
SRCS = ('#include <stdlib.h>\n#include "Foo.h"\nvoid CFoo::Bar(std::string s, int n)\n{\n    char szA[16];\n    itoa(n, szA, 10);\n}\n'
        + "\n" * 30 + 'void G(int n)\n{\n    char szB[16];\n    itoa(n, szB, 10);\n}\n')
V.write_bytes(os.path.join(ps, "Src", "Foo.h"), HDR.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(ps, "Src", "a.cpp"), SRCS.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(ps, "Proj", "P.vcproj"), VCP1.encode("cp949"))
STATE["ans"] = [("szA, 10", "이 줄은 고치지 않는 것이 좋겠습니다"),
                ("szB, 10", "<<<<<<< SEARCH\n    _itoa(n, szB, 10);\n=======\n    _itoa_s(n, szB, 5, 10);\n>>>>>>> REPLACE")]
ctx = open_ctx("s", ps, 10, scope="warn")
try:
    st = ctx.store
    notes = {r["line"]: r["note"] or "" for r in st.q("SELECT line, note FROM issues WHERE path='Src/a.cpp' AND rule_id='R-T3-CRT-SECURE-REST'")}
    tnotes = " | ".join(r["note"] or "" for r in st.q("SELECT note FROM tasks"))
    print("  메모:", {k: v[:90] for k, v in notes.items()})
    print("  작업:", tnotes[:300])
    check("S1-1 블록 없는 응답은 '수정 블록을 받지 못함'(형식 오류)으로", "수정 블록을 받지 못함" in notes.get(6, "") + tnotes)
    check("S1-2 받은 블록을 기각한 경우는 '수정 블록 N개를 받았으나 기각함' 으로 적고 '받지 못함' 과 섞지 않음",
          "수정 블록 1개를 받았으나 기각함" in tnotes and "받지 못함" not in tnotes.split(" | ")[-1])
    d0 = V.get_doc(ctx, "Src/a.cpp")
    f_ = next(dict(f) for f in d0.funcs if f["name"].endswith("CFoo::Bar"))
    pair = V._decl_impl_pair(ctx, d0, f_)
    print("  대조:", pair.replace("\n", " / ")[:300])
    check("S2-1 선언 출처는 주석 줄(6)이 아니라 실제 선언 줄(7)", "// 선언 Src/Foo.h:7:" in pair)
    check("S2-2 선언 글에 앞 주석이 섞이지 않고 std:: 에서 잘리지 않음", "설명 주석" not in pair and "void Bar(std::string s, int n)" in pair)
    view = d0.text[d0.line_starts[2]:d0.line_starts[7]]
    mk = V._pair_mark(pair, view, "Src/a.cpp") if hasattr(V, "_pair_mark") else pair
    check("S3-1 구현 머리가 조각 안이면 '코드 조각 안 N번째 줄에도 있다(고칠 수 있다)', 선언은 '조각 밖, 읽기 전용'",
          "코드 조각 안 1번째 줄에도 있다(그 줄은 고칠 수 있다" in mk and "(조각 밖, 읽기 전용)" in mk)
    prompts = " ".join(STATE.get("seen") or [])
    check("S3-2 물음의 [참고: 선언] 안내가 읽기 전용 범위와 조각 안의 편집 가능 범위를 나눔",
          "여기 [참고]의 글은 읽기 전용이다" in prompts and "그 조각 안의 줄은 고칠 수 있다" in prompts)
finally:
    close_ctx(ctx)

# ---------------------------------------------------------------- 결과
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("  [통과] " if ok else "  [실패] ") + n)
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
