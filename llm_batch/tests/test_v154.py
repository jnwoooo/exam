"""0.15.4: 헤더 검색을 컴파일러의 규칙으로(번역 단위·구성별), /showIncludes 기록 분리, API 사용 조건, --charset 제거(문서 65).
사용: python test_v154.py <vupdate.py 가 있는 폴더> <작업 폴더>
모의 컴파일러를 쓴다(실제 cl 이 아니다). 모의 컴파일러는 MSVC 의 따옴표 include 검색 순서(적은 파일의 폴더 -> 열린 include 의 폴더 -> /I)를 따른다."""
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
    """따옴표 include 를 cl 처럼 찾는다. 못 찾으면 C1083. /showIncludes 면 깊이만큼 빈칸을 두고 고른 헤더를 적는다"""
    inc = [f[2:] for f in flags if f.startswith("/I")]
    CL["calls"].append((src_abs, list(flags)))
    diags, notes, done = [], [], set()

    def walk(path, chain, depth):
        if depth > 12:
            return False
        try:
            text = open(path, encoding="cp949", errors="replace").read()
        except OSError:
            return False
        for no, line in enumerate(text.split("\n"), 1):
            m = re.match(r'\s*#\s*include\s*"([^"]+)"', line)
            if not m:
                continue
            name = m.group(1).replace("\\", "/")
            dirs = [os.path.dirname(path)] + [os.path.dirname(p) for p in reversed(chain)] + inc
            hit = next((os.path.normpath(os.path.join(d, name)) for d in dirs if os.path.isfile(os.path.join(d, name))), None)
            if hit is None:
                diags.append({"file": path, "line": no, "kind": "fatal error", "code": "C1083",
                              "msg": "포함 파일을 열 수 없습니다. '%s': No such file or directory" % m.group(1)})
                return True
            notes.append("Note: including file: %s%s" % (" " * (depth + 1), hit))
            if hit in done:
                continue
            done.add(hit)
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
    base = dict(no_llm=True, compat_llm=2)
    base.update(over)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, "", **base))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"run": ctx.run_dir, "auto": st.get_meta("inc_auto", {}) or {}, "unres": st.get_meta("inc_unresolved", []) or [],
               "projects": st.get_meta("projects", {}) or {}, "seen": dict(getattr(ctx, "_inc_seen", {}) or {}),
               "ver": {r["path"]: r["result"] for r in st.q("SELECT path, result FROM verifications WHERE level='L3' ORDER BY id")},
               "calls": list(CL["calls"])}
    finally:
        ctx.store.close()
        V._SINK.close()
    p = os.path.join(res["run"], "out", "report.md")
    res["report"] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return res


def vcx(items, configs=(("Release", ""),)):
    """configs: (구성 이름, 그 구성의 AdditionalIncludeDirectories)"""
    pc = "".join('<ProjectConfiguration Include="%s|Win32"><Configuration>%s</Configuration><Platform>Win32</Platform></ProjectConfiguration>' % (c, c)
                 for c, _i in configs)
    pg = "".join('<PropertyGroup Condition="\'$(Configuration)|$(Platform)\'==\'%s|Win32\'" Label="Configuration"><PlatformToolset>v120</PlatformToolset>'
                 '<CharacterSet>MultiByte</CharacterSet></PropertyGroup>' % c for c, _i in configs)
    idg = "".join('<ItemDefinitionGroup Condition="\'$(Configuration)|$(Platform)\'==\'%s|Win32\'"><ClCompile><PreprocessorDefinitions>WIN32</PreprocessorDefinitions>'
                  '%s</ClCompile></ItemDefinitionGroup>' % (c, ("<AdditionalIncludeDirectories>%s;%%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories>" % i) if i else "")
                  for c, i in configs)
    return ('<?xml version="1.0" encoding="utf-8"?>\n<Project DefaultTargets="Build" ToolsVersion="12.0" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">\n'
            '<ItemGroup Label="ProjectConfigurations">%s</ItemGroup>\n%s\n%s\n<ItemGroup>%s</ItemGroup>\n</Project>\n' % (pc, pg, idg, items))


BODY = '#include <string.h>\nvoid F%s()\n{\n    char buf[8];\n    strcpy(buf, "x");\n}\n'


def flags_of(res, tail):
    return [f for src, f in res["calls"] if src.replace("\\", "/").endswith(tail)]


def has_I(fl, tail):
    return any(x.startswith("/I") and x.replace("\\", "/").rstrip("/").endswith(tail) for x in fl)


# ---------------------------------------------------------------- 1. MSVC 재현: ClInclude 로만 실린 공통 헤더(다른 폴더), /I 없음
pk1 = make_pkg("P1", (
    ("App/App.vcxproj", vcx('<ClCompile Include="Src\\Main.cpp" /><ClCompile Include="Src2\\Two.cpp" />'
                            '<ClInclude Include="..\\Common\\Inc\\Com.h" />')),
    ("App/Src/Main.cpp", '#include "Com.h"\n#include "Only.h"\n' + BODY % "1"),
    ("App/Src2/Two.cpp", BODY % "2"),
    ("App/Src2/Only.h", "#pragma once\n#define ONLY 1\n"),         # 다른 ClCompile 소스의 폴더: 컴파일러의 검색 경로가 아니다
    ("Common/Inc/Com.h", "#pragma once\n#define COM 1\n"),
))
r1 = run("msvc", pk1)
app = {x["header"]: x for x in r1["auto"].get("App/App.vcxproj") or []}
check("재현: ClInclude 로만 실린 공통 헤더 Com.h 의 폴더 Common/Inc 를 /I 로 더함(근거: 프로젝트 항목)",
      "Com.h" in app and app["Com.h"]["dir"] == "Common/Inc" and app["Com.h"]["evidence"] == "프로젝트 항목에 실린 헤더")
check("재현: 다른 ClCompile 소스의 폴더(Src2)는 검색 경로로 보지 않아 Only.h 를 찾도록 Src2 를 더함(프로젝트 폴더 아래)",
      "Only.h" in app and app["Only.h"]["dir"] == "App/Src2" and app["Only.h"]["evidence"] == "프로젝트 폴더 아래")
fm = flags_of(r1, "App/Src/Main.cpp")
check("재현: Main.cpp 의 원본·수정본 컴파일에 /I Common/Inc, /I App/Src2, /showIncludes",
      len(fm) >= 2 and all(has_I(f, "Common/Inc") and has_I(f, "App/Src2") and "/showIncludes" in f for f in fm))
check("재현: C1083 없이 컴파일 검사 통과", (r1["ver"].get("App/Src/Main.cpp") or "").startswith("통과"))
f2 = flags_of(r1, "App/Src2/Two.cpp")
check("번역 단위마다: Two.cpp 에는 더한 폴더를 주지 않음(그 번역 단위에 필요 없음)",
      f2 and not any(has_I(f, "Common/Inc") for f in f2) and not any("/showIncludes" in f for f in f2))
cfg = (r1["projects"]["App/App.vcxproj"]["configs"] or [{}])[0]
check("번역 단위마다: 구성의 inc_auto_tu 에 Main.cpp 만", list(cfg.get("inc_auto_tu", {})) == ["app/src/main.cpp"])
check("보고서: 프로젝트 설정 보완 제안(..\\Common\\Inc)", "`..\\Common\\Inc`" in r1["report"])

# ---------------------------------------------------------------- 2. A/B 프로젝트의 같은 이름 헤더: 프로젝트마다 따로
pk2 = make_pkg("P2", (
    ("A/A.vcxproj", vcx('<ClCompile Include="Src\\X.cpp" />')),
    ("A/Src/X.cpp", '#include "Cfg.h"\n' + BODY % "A"),
    ("A/Inc/Cfg.h", "#pragma once\n#define SIDE_A 1\n"),
    ("B/B.vcxproj", vcx('<ClCompile Include="Src\\Y.cpp" />')),
    ("B/Src/Y.cpp", '#include "Cfg.h"\n' + BODY % "B"),
    ("B/Inc/Cfg.h", "#pragma once\n#define SIDE_B 1\n"),
))
r2 = run("ab", pk2)
check("A/B: A 는 A/Inc, B 는 B/Inc 를 각자 더함",
      [x["dir"] for x in r2["auto"].get("A/A.vcxproj", [])] == ["A/Inc"] and [x["dir"] for x in r2["auto"].get("B/B.vcxproj", [])] == ["B/Inc"])
sa = [v["path"].replace("\\", "/") for k, v in r2["seen"].items() if k[0] == "A/A.vcxproj"]
sb = [v["path"].replace("\\", "/") for k, v in r2["seen"].items() if k[0] == "B/B.vcxproj"]
check("A/B: /showIncludes 기록이 (프로젝트, 구성, 번역 단위, 원본/수정본, include 글)마다 따로",
      sa and sb and all(p.endswith("A/Inc/Cfg.h") for p in sa) and all(p.endswith("B/Inc/Cfg.h") for p in sb)
      and {k[3] for k in r2["seen"]} == {"원본", "수정본"})
check("A/B: 보고서에 프로젝트마다 다른 헤더로 풀린 같은 include 글",
      "프로젝트마다 다른 헤더로 풀림" in r2["report"] and "A/A.vcxproj: A/Inc/Cfg.h; B/B.vcxproj: B/Inc/Cfg.h" in r2["report"])
check("A/B: 각 행의 원본·수정본 고른 헤더가 후보와 일치",
      "| A/A.vcxproj | A/Inc | Cfg.h | A/Inc/Cfg.h |" in r2["report"] and "| A/Inc/Cfg.h | A/Inc/Cfg.h | 일치 |" in r2["report"]
      and "| B/Inc/Cfg.h | B/Inc/Cfg.h | 일치 |" in r2["report"])

# ---------------------------------------------------------------- 3. Debug/Release 의 /I 가 다름
pk3 = make_pkg("P3", (
    ("D/D.vcxproj", vcx('<ClCompile Include="Src\\M.cpp" />', configs=(("Debug", "Inc"), ("Release", "")))),
    ("D/Src/M.cpp", '#include "U.h"\n' + BODY % "D"),
    ("D/Inc/U.h", "#pragma once\n"),
))
r3 = run("cfg", pk3)
d_auto = r3["auto"].get("D/D.vcxproj") or []
cfgs = {c["name"]: c for c in r3["projects"]["D/D.vcxproj"]["configs"]}
check("구성별: /I 에 Inc 가 없는 Release 에만 더함(Debug 는 이미 찾음)",
      len(d_auto) == 1 and d_auto[0]["configs"] == ["Release|Win32"] and not cfgs["Debug|Win32"]["inc_auto_tu"]
      and cfgs["Release|Win32"]["inc_auto_tu"] == {"d/src/m.cpp": ["D/Inc"]})
check("구성별: 설정 보완 제안은 Release 만", "- D/D.vcxproj [Release|Win32]: 추가 포함 디렉터리(AdditionalIncludeDirectories)에 `Inc`" in r3["report"])

# ---------------------------------------------------------------- 4. 헤더 안의 include(열린 include 의 폴더)
pk4 = make_pkg("P4", (
    ("P/P.vcxproj", vcx('<ClCompile Include="Src\\Main.cpp" />')),
    ("P/Src/Main.cpp", '#include "../Lib2/Base.h"\n#include "../Lib/Mid.h"\n' + BODY % "P"),
    ("P/Src/Deep.h", "#pragma once\n"),                           # Mid.h 가 찾음: 열린 include(번역 단위)의 폴더
    ("P/Lib/Mid.h", '#pragma once\n#include "Leaf.h"\n#include "Deep.h"\n#include "Near.h"\n'),
    ("P/Lib/Leaf.h", "#pragma once\n"),                           # 적은 파일의 폴더
    ("P/Lib2/Base.h", "#pragma once\n"),
    ("P/Lib2/Near.h", "#pragma once\n"),                          # 어느 경로에도 없음: 이미 쓰는 헤더(Base.h)와 같은 폴더
    ("P/Other/Near.h", "#pragma once\n"),                         # 프로젝트 폴더 아래의 같은 이름(등급이 낮다)
))
r4 = run("hh", pk4)
p_auto = r4["auto"].get("P/P.vcxproj") or []
check("헤더 안: 적은 파일의 폴더(Leaf.h)와 열린 include 의 폴더(Deep.h)로 찾는 것은 더하지 않음",
      not any(x["header"] in ("Leaf.h", "Deep.h") for x in p_auto))
check("헤더 안: Near.h 는 이미 쓰는 헤더와 같은 폴더(P/Lib2)가 가장 높은 근거라 그것 하나로 정함(P/Other 의 같은 이름은 아래 등급)",
      len(p_auto) == 1 and p_auto[0]["dir"] == "P/Lib2" and p_auto[0]["evidence"] == "이 번역 단위가 이미 쓰는 헤더와 같은 폴더"
      and p_auto[0]["chain"] == ["P/Src/Main.cpp", "P/Lib/Mid.h"])
check("헤더 안: 보고서의 include 경로(번역 단위 → 헤더:줄)", "P/Src/Main.cpp → P/Lib/Mid.h:4" in r4["report"])
check("헤더 안: 컴파일 검사 통과", (r4["ver"].get("P/Src/Main.cpp") or "").startswith("통과"))

# ---------------------------------------------------------------- 5. config/include_dirs.json 의 "프로젝트|구성" 키
cfgdir = os.path.join(work, "appdir")
shutil.copytree(os.path.join(vdir, "config"), os.path.join(cfgdir, "config"))
V.write_bytes(os.path.join(cfgdir, "config", "include_dirs.json"),
              b'{"_\xec\x84\xa4\xeb\xaa\x85": "x", "D/D.vcxproj|Release|Win32": ["D/Inc"]}')
orig_app = V.app_dir
V.app_dir = lambda: cfgdir
try:
    r5 = run("user", pk3)
finally:
    V.app_dir = orig_app
c5 = {c["name"]: c for c in r5["projects"]["D/D.vcxproj"]["configs"]}
check("include_dirs.json: \"프로젝트|구성\" 키는 그 구성에만(사용자 지정, 근거 찾기를 하지 않음)",
      c5["Release|Win32"]["inc_auto"] == ["D/Inc"] and c5["Debug|Win32"]["inc_auto"] == [] and not c5["Release|Win32"]["inc_auto_tu"]
      and any(x["evidence"] == "config/include_dirs.json" and x["configs"] == ["Release|Win32"] for x in r5["auto"].get("D/D.vcxproj", [])))

# ---------------------------------------------------------------- 6. /showIncludes 깊이로 부른 파일
class _C:
    pass


cx = _C()
cx._inc_heads = {("P", "R", "t.cpp"): [("x.h", "Inc/x.h")]}
V._inc_seen_note(cx, "Note: including file:  C:\\w\\A\\a.h\nNote: including file:   C:\\w\\Inc\\x.h\n참고: 포함 파일: C:\\w\\b.h\n", ("P", "R", "t.cpp", "원본"))
check("/showIncludes: 깊이(빈칸 수)로 부른 파일까지 남김", cx._inc_seen.get(("P", "R", "t.cpp", "원본", "x.h")) == {"path": "C:\\w\\Inc\\x.h", "via": ["a.h"]})

# ---------------------------------------------------------------- 7. API 사용 조건
xp = {"to_vs": 2022, "os": {"to": "Windows XP"}}
w10 = {"to_vs": 2022, "os": {"to": "Windows 10"}}
nos = {"to_vs": 2022, "os": {"to": ""}}
check("조건: inet_pton 은 Vista 이상. 대상 XP 면 쓸 수 없음, Windows 10 이면 됨, 모르면 막지 않고 확인 못함을 적음",
      V._api_cond("inet_pton", xp)[0] is False and V._api_cond("inet_pton", w10)[0] is True
      and V._api_cond("inet_pton", nos)[0] is True and "확인하지 못함" in V._api_cond("inet_pton", nos)[1])
b_xp, b_10 = V._api_spec_block("x = inet_addr(s);", "", xp), V._api_spec_block("x = inet_addr(s);", "", w10)
check("조건: 명세에 사용 조건(헤더, 링크)을 붙이고, 못 미치면 꼴 대신 '쓰지 않는다'",
      "[사용 조건] 헤더 <winsock2.h> 다음에 <ws2tcpip.h>. 링크 Ws2_32.lib. Windows Vista 이상" in b_10
      and "inet_pton: 이 대상에서 쓸 수 없다" in b_xp and "INT inet_pton(" not in b_xp)
e = {"before": "a = inet_addr(s);", "after": "inet_pton(AF_INET, s, &a);"}
check("조건: 받는 쪽은 대상이 못 미치는 함수의 새 호출을 받지 않음",
      V._api_arg_check({}, [e], xp) and "대상 환경에서 쓸 수 없다" in V._api_arg_check({}, [e], xp)[0] and V._api_arg_check({}, [e], w10) == [])
check("조건: VerifyVersionInfo 는 대상 VS 가 2013 미만이면 VersionHelpers 를 쓰지 않는다고 적음",
      "<VersionHelpers.h> 가 없다" in V._api_cond("VerifyVersionInfo", {"to_vs": 2012, "os": {}})[1]
      and "Windows 8.1 SDK(VS2013) 부터" in V._api_cond("VerifyVersionInfo", {"to_vs": 2022, "os": {}})[1])
check("조건: 보안 CRT 함수에도 헤더와 최소 VS", "헤더 <stdlib.h>. VS2005 이상" in V._api_cond("_itoa_s", w10)[1])

# ---------------------------------------------------------------- 8. --charset 제거
try:
    V.build_parser().parse_args(["run", "--package", "x", "--from-vs", "2008", "--to-vs", "2022", "--charset", "unicode"])
    rejected = False
except SystemExit:
    rejected = True
check("--charset 는 없는 옵션(받지 않음)", rejected)
env = V.build_env(V.build_parser().parse_args(["run", "--package", "x", "--from-vs", "2008", "--to-vs", "2022"]))
check("[환경]에 문자셋 줄이 없음(내부 값은 keep)", env["charset"] == "keep" and not any("문자셋" in x for x in V.env_summary_lines(env)))
fl = V.cl_flags_for(env, {"name": "R", "charset": "1", "includes": [], "defines": [], "runtime": "2", "use_mfc": ""}, "/tmp")
check("컴파일 검사는 프로젝트의 문자 집합을 그대로(유니코드 프로젝트면 /DUNICODE)", "/DUNICODE" in fl and "/D_UNICODE" in fl)

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
