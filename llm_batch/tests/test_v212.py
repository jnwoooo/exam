"""0.21.2: sLLM 근거 전달·응답 처리 개선 4건(문서 137).
사용: python test_v212.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A (항목 1) 수정 블록이 모두 기각된 답의 HOLD 를 대상별로 보존한다. 다시 묻는 물음은 기각된 대상만 고치게 하고, 보류 대상은 그대로 둔다
  B (항목 2) C2039 가 '선언이 없는 멤버의 클래스 밖 정의' 에서 나면 클래스 선언·쓰는 곳·본문을 확인해 로컬 삭제 후보(빈 정의)와 수동 검토로 나눈다
  C (항목 3) C2084 의 헤더 인라인 본문과 .cpp 본문이 같으면 정책(limits.dup_inline_def)에 따라 .cpp 의 정의를 지운다. 다르거나 불확실하면 수동 검토
  D (항목 4) 구현 머리를 기존 클래스 선언에 맞춘 수정은 인터페이스 변경으로 막지 않는다(단일·정확 일치 검사)
sLLM·cl 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계가 끝난 뒤에도 결과 폴더를 읽는다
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


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


def vcp(*srcs):
    """소스 목록을 싣는 .vcproj 글"""
    return ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
            '<Configuration Name="Release|Win32" CharacterSet="2"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
            '<Files>%s</Files></VisualStudioProject>' % "".join('<File RelativePath="..\\%s"/>' % x.replace("/", "\\") for x in srcs))


STATE = {"answer": None, "analyze": None, "seen": []}


class Srv(BaseHTTPRequestHandler):
    """모의 sLLM: 요청문 분석에는 STATE['analyze'], 수정 물음에는 STATE['answer'](차례, 물음 글)의 답"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        elif "[요청 원문]" in user:
            out = STATE["analyze"](user) if STATE["analyze"] else "{}"
        elif "[후보]" in user:
            out = '{"keep": [1]}'
        else:
            STATE["seen"].append(user)
            out = STATE["answer"](len(STATE["seen"]), user) if STATE["answer"] else "NO_CHANGE"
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
sp_manual = os.path.join(work, "server_manual.json")            # 중복 정의를 늘 수동 검토로 두는 정책
with open(sp_manual, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": False, "dup_inline_def": "manual"}}, fh)


def full(tag, files, answer=None, analyze=None, cl=None, **kw):
    """파일 묶음으로 패키지를 만들어 끝까지 돌린 결과: 이슈, 수정 기록, 바뀐 파일, 물음, 문서. cl 을 주면 모의 컴파일러로 건다"""
    pkg = os.path.join(work, tag + "_pkg")
    for rel, text in files.items():
        put(pkg, rel, text)
    V.write_bytes(os.path.join(pkg, "Proj", "P.vcproj"), vcp(*[r for r in files if r.lower().endswith((".cpp", ".c"))]).encode("cp949"))
    STATE.update(answer=answer, analyze=analyze, seen=[])
    base = dict(to_cpp="c++17", server_config=sp, compat_llm=3, platform="x64")
    if answer is None:
        base["no_llm"] = True
    if cl is not None:
        base.update(scope="all", no_compile=False)
    base.update(kw)
    keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
    if cl is not None:
        V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                        "cl_in_path": "", "vs_path_given": vs_path}
        V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
        V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
        V.run_cl_syntax = cl
        V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"
    res = {}
    try:
        ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, **base))
        try:
            V.run_pipeline(ctx, [s for s, _n in V.STAGES])
            st = ctx.store
            res["issues"] = [dict(r) for r in st.q("SELECT id, path, line, rule_id, status, detail, note FROM issues ORDER BY path, line, id")]
            res["edits"] = [dict(r) for r in st.q("SELECT id, path, origin, status, note FROM edits ORDER BY id")]
            res["run"] = ctx.run_dir
        finally:
            ctx.store.close()
            V._SINK.close()
    finally:
        V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    res["changed"] = {}
    for rel in files:
        p = os.path.join(res["run"], "out", "changed", *rel.split("/"))
        res["changed"][rel] = open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else files[rel]
    res["prompts"] = list(STATE["seen"])
    for name in ("impact.md", "build_errors.md"):
        p = os.path.join(res["run"], "out", name)
        res[name] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return res


def st_of(res, rule):
    """규칙 rule 의 이슈: {(파일, 줄): (상태, 메모)}"""
    return {(i["path"], i["line"]): (i["status"], i["note"] or "") for i in res["issues"] if rule in i["rule_id"]}


def blk(a, b):
    """수정 블록 하나"""
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE\n" % (a, b)


def lines_cl(table):
    """모의 cl 을 만든다. table(파일의 끝 경로, 줄 글 목록) -> [(줄 번호, 코드, 메시지)]"""
    def run(tools, src_abs, cwd, flags, timeout, arch="x86"):
        ls = open(src_abs, encoding="cp949").read().replace("\r\n", "\n").split("\n")
        return True, [{"file": src_abs, "line": k, "kind": "error", "code": c, "msg": m} for k, c, m in table(src_abs.replace("\\", "/"), ls)], ""
    return run


# ================================================================ A. 항목 1: 기각된 답의 HOLD 를 대상별로 보존
H_V = "#pragma once\n#include <windows.h>\n#define KEY_LEN 16\nstruct Ctx { HWND h; LONG old; char key[KEY_LEN]; };\n"
S_V = ('#include "../Inc/v.h"\nvoid Hook(Ctx* c, HWND hWnd)\n{\n    int x = 1;\n    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);\n    x = x + 1;\n'
       "    SetWindowLong(hWnd, GWL_WNDPROC, (LONG)c->old);\n}\n")
FV = {"Inc/v.h": H_V, "Src/v.cpp": S_V}
B1 = blk("    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);", "    SetWindowLongPtr(hWnd, GWLP_USERDATA, (LONG_PTR)c);")
B2 = blk("    SetWindowLong(hWnd, GWL_WNDPROC, (LONG)c->old);", "    SetWindowLongPtr(hWnd, GWLP_WNDPROC, (LONG_PTR)c->old);")
BAD_SEARCH = blk("    SetWindowLong(hWnd, GWL_USERDATA, (LONG) c);", "    SetWindowLongPtr(hWnd, GWLP_USERDATA, (LONG_PTR)c);")          # SEARCH 가 원문과 다름
BAD_SCOPE = blk("    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);\n    x = x + 1;",
                "    SetWindowLongPtr(hWnd, GWLP_USERDATA, (LONG_PTR)c);\n    x = x + 2;")                                            # 관계없는 줄을 바꿈
HOLD7 = "HOLD: [범위밖] 7번째 줄: c->old(LONG)의 형식을 헤더에서 LONG_PTR 로 바꿔야 한다"
HOLDG = "HOLD: [범위밖] 헤더의 구조체 필드 형식을 바꿔야 한다"            # 대상 줄을 가리지 못하는 사유
W5, W7 = ("Src/v.cpp", 5), ("Src/v.cpp", 7)

ra = full("a1", FV, answer=lambda n, u: (BAD_SCOPE + HOLD7) if n == 1 else (B1 if n == 2 else HOLD7))
w = st_of(ra, "WINDOWLONG")
print("  A1:", len(ra["prompts"]), {k[1]: (v[0], v[1][:60]) for k, v in w.items()})
check("A1. 블록이 기각되고 HOLD 가 함께 온 답: 다시 물어 받은 블록으로 5줄은 고치고, 7줄은 처음 답의 HOLD 사유로 보류(다시 묻는 호출이 늘지 않음: 물음 2번)",
      len(ra["prompts"]) == 2 and w[W5][0] == "fixed" and w[W7][0] == "manual"
      and w[W7][1].startswith("보류(작업 범위 밖 수정 필요, 모델 판단)") and "c->old(LONG)의 형식을 헤더에서" in w[W7][1])
p2 = ra["prompts"][1] if len(ra["prompts"]) > 1 else ""
tg2 = p2.split("[수정 대상 줄]")[1].split("[참고")[0] if "[수정 대상 줄]" in p2 else ""
check("A2. 다시 묻는 물음: 기각 사유 뒤에 '앞 답의 HOLD 는 7번째 줄의 것으로 적어 두었다 … 받지 않은 수정 블록만 고쳐 다시 쓴다'",
      "[이전 응답이 기각된 이유]" in p2 and "앞 답의 HOLD(" in p2 and "7번째 줄의 것으로 적어 두었다" in p2 and "받지 않은 수정 블록만" in p2)
check("A3. 다시 묻는 물음의 [수정 대상 줄]: 보류해 둔 7번째 줄에만 '다시 답하지 않아도 된다' 표시(5번째 줄에는 없음)",
      re.search(r"- 7번째 줄 \[R-T3-WINDOWLONG\][^\n]*\n  \(앞 답의 HOLD 로 보류해 둠: 이 줄은 다시 답하지 않아도 된다\)", tg2) is not None
      and tg2.count("앞 답의 HOLD 로 보류해 둠") == 1 and "앞 답의 HOLD 로 보류해 둠" not in ra["prompts"][0])

ra = full("a4", FV, answer=lambda n, u: (BAD_SEARCH + HOLD7) if n == 1 else (B1 if n == 2 else HOLD7))
w = st_of(ra, "WINDOWLONG")
check("A4. 기각된 블록의 범위를 모를 때(SEARCH 불일치)도 줄을 짚은 HOLD 는 그 대상의 보류로 남음",
      len(ra["prompts"]) == 2 and w[W5][0] == "fixed" and w[W7][0] == "manual" and "c->old(LONG)의 형식을 헤더에서" in w[W7][1])

ra = full("a5", FV, answer=lambda n, u: BAD_SCOPE + HOLD7)
w = st_of(ra, "WINDOWLONG")
print("  A5:", {k[1]: (v[0], v[1][:70]) for k, v in w.items()})
check("A5. 끝내 블록이 기각돼도 HOLD 대상(7줄)에는 블록의 기각 사유가 아니라 HOLD 사유가 적힘. 기각된 대상(5줄)만 '수정 블록 기각'",
      w[W5][0] == "manual" and "수정 블록 기각" in w[W5][1] and "관계없는 줄을 바꿨다" in w[W5][1]
      and w[W7][0] == "manual" and w[W7][1].startswith("보류(작업 범위 밖 수정 필요, 모델 판단)") and "관계없는 줄" not in w[W7][1])

ra = full("a6", FV, answer=lambda n, u: (BAD_SCOPE + HOLDG) if n == 1 else (B1 if n == 2 else HOLDG))
w = st_of(ra, "WINDOWLONG")
check("A6. 대상을 가리지 못한 HOLD: 기각된 블록의 범위를 알면 블록이 덮지 않은 대상(7줄)의 사유로 보존",
      len(ra["prompts"]) == 2 and w[W5][0] == "fixed" and w[W7][0] == "manual" and "헤더의 구조체 필드 형식을 바꿔야 한다" in w[W7][1])
ra = full("a7", FV, answer=lambda n, u: (BAD_SEARCH + HOLDG) if n == 1 else (B1 if n == 2 else HOLDG))
w = st_of(ra, "WINDOWLONG")
check("A7. 대상을 가리지 못한 HOLD 에 블록의 범위도 모르면: 다음 답에 이어 써서 블록이 고치지 않은 대상의 사유가 됨('답에 없음'으로 다시 묻지 않음)",
      len(ra["prompts"]) == 2 and w[W5][0] == "fixed" and w[W7][0] == "manual" and "헤더의 구조체 필드 형식을 바꿔야 한다" in w[W7][1]
      and not any("수정도 사유도 없었다" in p for p in ra["prompts"]))
ra = full("a8", FV, answer=lambda n, u: (BAD_SCOPE + HOLD7) if n == 1 else (B1 + B2))
w = st_of(ra, "WINDOWLONG")
check("A8. 다시 물은 답이 보류해 둔 대상까지 고치면 보류를 풀고 둘 다 고침", w[W5][0] == "fixed" and w[W7][0] == "fixed"
      and "SetWindowLongPtr(hWnd, GWLP_WNDPROC" in ra["changed"]["Src/v.cpp"])

# ================================================================ B. 항목 2: C2039(선언이 없는 멤버의 정의)
H_G = "#pragma once\nclass CFoo\n{\npublic:\n    void Run();\n    int m_n;\n};\n"
S_G = ('#include "../Inc/g.h"\nvoid CFoo::Run()\n{\n    m_n = 1;\n}\n\nvoid CFoo::OldStub()\n{\n}\n\nint CFoo::Calc(int v)\n{\n    return v * 2 + m_n;\n}\n\n'
       "void CFoo::Used()\n{\n}\n\nBOOL CFoo::Ret0()\n{\n    return FALSE;   // 쓰지 않음\n}\n\n#ifdef OLD_API\nvoid CFoo::Cond()\n{\n}\n#endif\n")
U_G = '#include "../Inc/g.h"\nvoid Go(CFoo* p)\n{\n    p->Run();\n    p->Used();\n    p->Missing();\n}\n'
FG = {"Inc/g.h": H_G, "Src/g.cpp": S_G, "Src/u.cpp": U_G}


def tab_g(path, ls):
    """C2039: CFoo 에 선언이 없는 정의 줄(OldStub, Calc, Used, Ret0, Cond)과 쓰는 줄(p->Used, p->Missing)"""
    out = []
    for k, l in enumerate(ls, 1):
        m = re.match(r"\w+ CFoo::(OldStub|Calc|Used|Ret0|Cond)\(", l)
        m = m or re.search(r"p->(Used|Missing)\(\)", l)
        if m:
            out.append((k, "C2039", "'%s': 'CFoo'의 멤버가 아닙니다." % m.group(1)))
    return out


DEL1 = blk("void CFoo::OldStub()\n{\n}\n", "")
DEL2 = blk("BOOL CFoo::Ret0()\n{\n    return FALSE;   // 쓰지 않음\n}", "")
HOLD_H = "HOLD: [범위밖] 헤더에 선언을 더해야 한다"


def ans_del(n, u):
    """로컬 삭제 후보의 정의를 지우는 블록. 그 밖의 물음은 보류"""
    tg = u.split("[수정 대상 줄]")[1].split("[참고")[0] if "[수정 대상 줄]" in u else ""
    return ((DEL1 if "OldStub" in tg else "") + (DEL2 if "Ret0" in tg else "")) or HOLD_H


rb = full("b1", FG, answer=ans_del, cl=lines_cl(tab_g))
g = st_of(rb, "BUILD-ERR")
print("  B:", {k: (v[0], v[1][:50]) for k, v in g.items()})
q0 = next((p for p in rb["prompts"] if "CFoo::OldStub" in p), "")
tg0 = q0.split("[수정 대상 줄]")[1].split("[참고")[0] if q0 else ""
check("B1. 미선언·미사용 빈 정의(OldStub, return FALSE 뿐인 Ret0)는 로컬 삭제 후보: sLLM 물음의 안내가 '헤더가 빠졌으면 HOLD' 가 아니라 도구가 확인한 사실과 '이 정의 전체를 지운다'",
      "[도구 확인: 로컬 삭제 후보]" in tg0 and "클래스 CFoo(Inc/g.h:2)에 OldStub 의 선언이 없다" in tg0 and "패키지에서 이 이름을 쓰는 곳이 없다" in tg0
      and "본문이 비어 있다" in tg0 and "이 정의 전체(머리부터 닫는 중괄호까지, 원본 7~9줄)를 지운다" in tg0 and "원본 20~23줄" in tg0
      and "헤더에 선언을 더하지 않는다" in tg0)
check("B2. 그 정의만 지운 블록은 받고, 재컴파일로 그 자리의 오류가 사라졌음을 확인해 '고침'",
      g[("Src/g.cpp", 7)][0] == "fixed" and g[("Src/g.cpp", 20)][0] == "fixed" and "C2039 로컬 삭제 후보" in g[("Src/g.cpp", 7)][1]
      and "재컴파일 확인" in g[("Src/g.cpp", 7)][1] and "CFoo::OldStub" not in rb["changed"]["Src/g.cpp"] and "CFoo::Ret0" not in rb["changed"]["Src/g.cpp"]
      and "int CFoo::Calc(int v)" in rb["changed"]["Src/g.cpp"] and "void CFoo::Used()" in rb["changed"]["Src/g.cpp"])
check("B3. 본문이 있는 정의(Calc)는 sLLM 에 보내지 않고 수동 검토: 확인한 사실과 '헤더 선언 누락으로 단정하지 않는다'",
      g[("Src/g.cpp", 11)][0] == "manual" and g[("Src/g.cpp", 11)][1].startswith("선언이 없는 멤버 정의(C2039): Src/g.cpp:11~14 의 CFoo::Calc")
      and "본문이 비어 있지 않다" in g[("Src/g.cpp", 11)][1] and "헤더 선언 누락으로 단정하지 않는다" in g[("Src/g.cpp", 11)][1]
      and not any("CFoo::Calc" in p.split("[수정 대상 줄]")[1].split("[참고")[0] for p in rb["prompts"] if "[수정 대상 줄]" in p))
check("B4. 패키지에서 쓰는 곳이 있는 빈 정의(Used)는 수동 검토(쓰는 곳 Src/u.cpp:5 를 적음). 조건부 컴파일 구간 안의 빈 정의(Cond)도 수동 검토",
      g[("Src/g.cpp", 16)][0] == "manual" and "패키지에서 이름 Used 가 1곳에 더 나온다(Src/u.cpp:5)" in g[("Src/g.cpp", 16)][1]
      and g[("Src/g.cpp", 26)][0] == "manual" and "조건부 컴파일 구간 안의 정의다(#ifdef OLD_API)" in g[("Src/g.cpp", 26)][1])
check("B5. 정의가 아닌 줄의 C2039(p->Missing())는 예전대로 sLLM 에 보냄(모델이 보류하면 그 사유로 수동 검토)",
      g[("Src/u.cpp", 6)][0] == "manual" and "헤더에 선언을 더해야 한다" in g[("Src/u.cpp", 6)][1] and any("p->Missing()" in p for p in rb["prompts"]))
check("B6. build_errors.md: 로컬 삭제 후보와 수동 검토가 처리 칸에 따로 적힘",
      "sLLM 에 보냄(R-T3-BUILD-ERR). 로컬 삭제 후보: 선언이 없는 멤버 정의(C2039): Src/g.cpp:7~9 의 CFoo::OldStub" in rb["build_errors.md"]
      and "보류(선언이 없는 멤버 정의, 수동 검토)" in rb["build_errors.md"])
check("B7. 지운 수정의 메모와 영향도 기록: 도구가 확인한 빈 정의의 삭제(영향받는 곳 없음)",
      any("선언도 쓰는 곳도 없는 빈 멤버 정의를 지움(C2039 로컬 삭제 후보" in (e["note"] or "") for e in rb["edits"])
      and "받음(선언·쓰는 곳이 없는 빈 정의를 지움: 로컬 삭제 후보)" in rb["impact.md"])

BAD_STUB = blk("void CFoo::OldStub()\n{\n}", "static void OldStub()\n{\n}")
rb = full("b8", FG, answer=lambda n, u: BAD_STUB if "CFoo::OldStub" in u.split("[수정 대상 줄]")[-1].split("[참고")[0] else HOLD_H, cl=lines_cl(tab_g))
g = st_of(rb, "BUILD-ERR")
check("B8. 로컬 삭제 후보를 지우지 않고 고쳐 쓴 블록(클래스 한정자를 뗌)은 받지 않음: 원래 코드로 두고 수동 검토, 메모에 로컬 삭제 후보임을 남김",
      g[("Src/g.cpp", 7)][0] == "manual" and "그 정의 전체(원본 7~9줄, 머리부터 닫는 중괄호까지)만 지운다" in g[("Src/g.cpp", 7)][1]
      and "void CFoo::OldStub()" in rb["changed"]["Src/g.cpp"] and "static void OldStub()" not in rb["changed"]["Src/g.cpp"]
      and "로컬 삭제 후보" in g[("Src/g.cpp", 20)][1])
rb = full("b9", FG, answer=lambda n, u: HOLD_H, cl=lines_cl(tab_g))
g = st_of(rb, "BUILD-ERR")
check("B9. 모델이 로컬 삭제 후보를 '헤더 선언 누락'으로 보류해도, 수동 검토 메모에 도구가 확인한 사실(선언 없음·쓰는 곳 없음·빈 본문)이 남음",
      g[("Src/g.cpp", 7)][0] == "manual" and "헤더에 선언을 더해야 한다" in g[("Src/g.cpp", 7)][1]
      and "도구 확인: 선언이 없는 멤버 정의(C2039): Src/g.cpp:7~9 의 CFoo::OldStub" in g[("Src/g.cpp", 7)][1] and "로컬 삭제 후보" in g[("Src/g.cpp", 7)][1])

# ================================================================ C. 항목 3: C2084(헤더 인라인 정의 + .cpp 정의)
H_F = ("#pragma once\n#include <string.h>\nclass CDup\n{\npublic:\n    int Same() const { return m_n + 1; }   // 헤더 주석\n"
       "    int Diff() { return m_n; }\n    CDup() : m_n(0) { m_s[0] = 0; }\n#ifdef USE_INL\n    int Cond() { return 3; }\n#endif\n    int Mac() { return LIMIT; }\n"
       "    int m_n;\n    char m_s[8];\n};\n")
S_F = ('#include "../Inc/f.h"\n#define LIMIT 5\n// Same: 값을 돌려준다\nint CDup::Same() const\n{\n    return m_n + 1;      /* 구현 주석 */\n}\n\n'
       "int CDup::Diff()\n{\n    return m_n * 2;\n}\n\nCDup::CDup() : m_n(0)\n{\n    m_s[0] = 0;\n}\n\nint CDup::Cond()\n{\n    return 3;\n}\n\n"
       "int CDup::Mac()\n{\n    return LIMIT;\n}\n\nint Other(CDup* p)\n{\n    return p->Same();\n}\n")
FF = {"Inc/f.h": H_F, "Src/f.cpp": S_F}
SIGS = {"Same": "int CDup::Same(void) const", "Diff": "int CDup::Diff(void)", "CDup": "CDup::CDup(void)", "Cond": "int CDup::Cond(void)", "Mac": "int CDup::Mac(void)"}


def tab_f(path, ls):
    """C2084: .cpp 에 남아 있는 CDup 의 정의마다"""
    if not path.endswith("Src/f.cpp"):
        return []
    return [(k, "C2084", "'%s' 함수에 이미 본문이 있습니다." % SIGS[nm]) for k, l in enumerate(ls, 1) for nm in SIGS
            if l.startswith(("int CDup::%s(" % nm, "CDup::%s(" % nm))]


rc = full("c1", FF, answer=lambda n, u: "NO_CHANGE", cl=lines_cl(tab_f))
f = st_of(rc, "BUILD-ERR")
cf = rc["changed"]["Src/f.cpp"]
print("  C:", {k[1]: (v[0], v[1][:50]) for k, v in f.items()}, len(rc["prompts"]))
check("C1. 헤더 인라인 본문과 .cpp 본문이 같으면(주석·공백 제외) .cpp 의 정의를 지움: 일반 함수(Same), 초기화 목록까지 같은 생성자. sLLM 에 묻지 않음",
      "int CDup::Same() const" not in cf and "CDup::CDup() : m_n(0)" not in cf and f[("Src/f.cpp", 4)][0] == "fixed" and f[("Src/f.cpp", 14)][0] == "fixed"
      and not rc["prompts"] and "int Same() const { return m_n + 1; }" in rc["changed"]["Inc/f.h"] and "int Other(CDup* p)" in cf)
check("C2. 지운 것은 규칙 수정으로 기록되고(사유: 헤더 줄·지운 줄·정책), 재컴파일로 확인한 메모가 이슈에 남음",
      any(e["origin"] == "rule" and "같은 함수 중복 정의(C2084): 헤더 Inc/f.h:6 의 인라인 정의와 본문이 같아" in (e["note"] or "")
          and "Src/f.cpp:4~7 의 정의 CDup::Same 를 지움" in (e["note"] or "") and "limits.dup_inline_def=remove" in (e["note"] or "") for e in rc["edits"])
      and "재컴파일 확인: 이 자리에 같은 오류가 없음" in f[("Src/f.cpp", 4)][1])
check("C3. 본문이 다르면(Diff) 지우지 않고 수동 검토('본문이 다르다')", "int CDup::Diff()" in cf and f[("Src/f.cpp", 9)][0] == "manual"
      and "본문이 다르다" in f[("Src/f.cpp", 9)][1] and "자동으로 고치지 않음" in f[("Src/f.cpp", 9)][1])
check("C4. 본문이 같아도 비교가 불확실하면 수동 검토: 조건부 컴파일 구간 안의 인라인 정의(Cond), 본문의 이름을 .cpp 가 #define 하는 경우(Mac)",
      "int CDup::Cond()" in cf and "조건부 컴파일 구간 안의 정의다(#ifdef USE_INL)" in f[("Src/f.cpp", 19)][1] and f[("Src/f.cpp", 19)][0] == "manual"
      and "int CDup::Mac()" in cf and "본문의 이름(LIMIT)을 이 .cpp 가 #define·#undef 한다" in f[("Src/f.cpp", 24)][1] and f[("Src/f.cpp", 24)][0] == "manual")
check("C5. build_errors.md 의 처리 칸: '기계적 제거(같은 함수 중복 정의, 본문 같음)' 과 '보류(같은 함수 중복 정의, 수동 검토)'",
      "기계적 제거(같은 함수 중복 정의, 본문 같음)" in rc["build_errors.md"] and "보류(같은 함수 중복 정의, 수동 검토)" in rc["build_errors.md"])
rc = full("c6", FF, answer=lambda n, u: "NO_CHANGE", cl=lines_cl(tab_f), server_config=sp_manual)
f = st_of(rc, "BUILD-ERR")
check("C6. 정책 limits.dup_inline_def=manual: 본문이 같아도 지우지 않고 수동 검토('본문도 같다 … 정책이 manual 이라 지우지 않았다')",
      "int CDup::Same() const" in rc["changed"]["Src/f.cpp"] and f[("Src/f.cpp", 4)][0] == "manual"
      and "본문도 같다(주석·공백 제외). 정책이 manual 이라 지우지 않았다" in f[("Src/f.cpp", 4)][1] and not any(e["origin"] == "rule" for e in rc["edits"]))

# ================================================================ D. 항목 4: 구현 머리를 기존 선언에 맞춘 수정
H_M = ("#pragma once\nclass CMgr\n{\npublic:\n    int Load(const char* p, int n);\n    int Save(const char* p);\n    int Save(const char* p, int n);\n"
       "    int Get() const;\n    int Inl() { return 1; }\n    int m_n;\n};\n")
S_M = ('#include "../Inc/m.h"\nint CMgr::Load(char* p)\n{\n    m_n = 1;\n    return m_n;\n}\nint CMgr::Save(const char* p)\n{\n    return 0;\n}\n'
       "int CMgr::Save(const char* p, int n)\n{\n    return n;\n}\n")
U_M = '#include "../Inc/m.h"\nint Use(CMgr* m)\n{\n    return m->Load("a", 1) + m->Save("b");\n}\n'
D_1 = "#pragma once\nclass CTwo { public: int F(int a); };\n"            # 같은 이름의 클래스 정의가 두 곳
D_2 = "#pragma once\nclass CTwo { public: int F(int a); };\n"
FM = {"Inc/m.h": H_M, "Inc/t1.h": D_1, "Inc/t2.h": D_2, "Src/m.cpp": S_M, "Src/u.cpp": U_M}
FIX_M = blk("int CMgr::Load(char* p)", "int CMgr::Load(const char* p, int n)")


def tab_m(path, ls):
    """C2511: 구현의 시그니처가 클래스 선언과 다른 줄"""
    return [(k, "C2511", "'int CMgr::Load(char *)': 오버로드된 멤버 함수가 'CMgr'에 없습니다.") for k, l in enumerate(ls, 1)
            if path.endswith("Src/m.cpp") and l == "int CMgr::Load(char* p)"]


rd = full("d1", FM, answer=lambda n, u: FIX_M, cl=lines_cl(tab_m))
b = st_of(rd, "BUILD-ERR")
print("  D1:", b, len(rd["prompts"]))
check("D1. 컴파일 오류(C2511)를 구현 머리를 클래스 선언에 맞춰 고친 수정: 받고, 선언·부르는 곳으로 전파하지 않음(전에는 전파 작업이 실패해 수정을 뺐다)",
      b[("Src/m.cpp", 2)][0] == "fixed" and len(rd["prompts"]) == 1 and "int CMgr::Load(const char* p, int n)" in rd["changed"]["Src/m.cpp"]
      and "int Load(const char* p, int n);" in rd["changed"]["Inc/m.h"] and 'm->Load("a", 1)' in rd["changed"]["Src/u.cpp"])
check("D2. 영향도 기록과 수정 메모: '구현을 기존 선언 Inc/m.h:5 에 맞춤 … 인터페이스 변경이 아님: 전파 없음'",
      "받음(구현을 기존 선언 Inc/m.h:5 에 맞춤. 선언은 그대로라 인터페이스 변경이 아님: 전파 없음)" in rd["impact.md"]
      and "영향 전파 실패" not in rd["impact.md"]
      and any("구현 머리를 기존 선언에 맞춤(CMgr::Load -> 선언 Inc/m.h:5)" in (e["note"] or "") for e in rd["edits"]))


def an_keep(u):
    """요청문 분석: 선언 유지(keep) 의도"""
    return json.dumps({"intents": [{"type": "modify", "instruction": "CMgr::Load 의 구현을 헤더의 선언에 맞춘다. 헤더의 선언은 바꾸지 않는다",
                                    "names": ["Load"], "words": [], "construct": "any", "files": [], "iface": "keep"}]}, ensure_ascii=False)


ASK = ["CMgr::Load 의 구현이 헤더 선언과 다르다. 헤더는 그대로 두고 구현을 선언에 맞춰 줘"]
in_snip = lambda u, s: s in u.split("[코드 조각]")[-1]
rd = full("d3", FM, answer=lambda n, u: FIX_M if in_snip(u, "int CMgr::Load(char* p)") else "NO_CHANGE: 이미 선언과 같다", analyze=an_keep, ask=ASK, compat_llm=1)
a = st_of(rd, "ASK-1")
check("D3. 선언 유지 요청(keep)에서 구현 머리를 선언에 맞춘 블록은 '선언을 바꿨다'로 기각하지 않고 받음",
      a[("Src/m.cpp", 2)][0] == "fixed" and "int CMgr::Load(const char* p, int n)" in rd["changed"]["Src/m.cpp"]
      and not any("이 요청은 기존 선언(헤더)을 유지하는 요청이다(요청 분석 keep)" in p for p in rd["prompts"]))
WRONG = blk("int CMgr::Load(char* p)", "int CMgr::Load(const char* p, long n)")
rd = full("d4", FM, answer=lambda n, u: WRONG if in_snip(u, "int CMgr::Load(char* p)") else "NO_CHANGE: 이미 선언과 같다", analyze=an_keep, ask=ASK, compat_llm=1)
a = st_of(rd, "ASK-1")
check("D4. 고친 머리가 선언과 정확히 같지 않으면(int -> long) 전과 같이 기각하고, 무엇이 다른지 다시 묻는 물음에 적음",
      a[("Src/m.cpp", 2)][0] == "manual" and "int CMgr::Load(char* p)" in rd["changed"]["Src/m.cpp"]
      and any("이 요청은 기존 선언(헤더)을 유지하는 요청이다(요청 분석 keep)" in p and "고친 머리가 기존 선언과 정확히 같지 않다(" in p for p in rd["prompts"]))

# ---- 단일·정확 일치 검사(함수 단위 회귀)
pkg_m = os.path.join(work, "d1_pkg")
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "d5"), pkg_m, url, to_cpp="c++17", server_config=sp, no_llm=True, platform="x64"))
try:
    V.run_pipeline(ctx, [s for s, _n in V.STAGES][:2])
    om = getattr(V, "_out_of_line_impl_matches_decl", None) or (lambda *a, **k: {"match": None, "why": "함수 없음"})
    r_ok = om(ctx, "Src/m.cpp", "CMgr::Load", "int CMgr::Load(const char* p, int n)\n{", "int CMgr::Load(char* p)\n{")
    r_nm = om(ctx, "Src/m.cpp", "CMgr::Load", "int CMgr::Load(const char* buf, int cnt)\n{\n    return Load(buf, 0);", "int CMgr::Load(char* p)\n{")
    r_ret = om(ctx, "Src/m.cpp", "CMgr::Load", "long CMgr::Load(const char* p, int n)\n{", "int CMgr::Load(char* p)\n{")
    r_par = om(ctx, "Src/m.cpp", "CMgr::Load", "int CMgr::Load(const char* p, long n)\n{", "int CMgr::Load(char* p)\n{")
    r_cst = om(ctx, "Src/m.cpp", "CMgr::Get", "int CMgr::Get()\n{", "int CMgr::Get(int x)\n{")
    r_cok = om(ctx, "Src/m.cpp", "CMgr::Get", "int CMgr::Get() const\n{", "int CMgr::Get(int x)\n{")
    r_ovl = om(ctx, "Src/m.cpp", "CMgr::Save", "int CMgr::Save(const char* p, int n)\n{", "int CMgr::Save(const char* p)\n{")
    r_dup = om(ctx, "Src/m.cpp", "CMgr::Save", "int CMgr::Save(const char* p)\n{", "int CMgr::Save(char* q, long z)\n{")
    r_inl = om(ctx, "Src/m.cpp", "CMgr::Inl", "int CMgr::Inl()\n{", "int CMgr::Inl(int x)\n{")
    r_two = om(ctx, "Src/m.cpp", "CTwo::F", "int CTwo::F(int a)\n{", "int CTwo::F(long a)\n{")
    r_free = om(ctx, "Src/u.cpp", "Use", "int Use(CMgr* m, int k)\n{", "int Use(CMgr* m)\n{")
    r_ren = om(ctx, "Src/m.cpp", "CMgr::Load", "int CMgr::Load2(const char* p, int n)\n{", "int CMgr::Load(char* p)\n{")
finally:
    ctx.store.close()
    V._SINK.close()
print("  D5:", {k: (v.get("match"), (v.get("why") or "")[:50]) for k, v in (("ok", r_ok), ("ret", r_ret), ("par", r_par), ("cst", r_cst), ("ovl", r_ovl),
                                                                        ("dup", r_dup), ("inl", r_inl), ("two", r_two), ("free", r_free))})
check("D5. 정확 일치: 반환형·인자 형식·const 가 선언과 모두 같을 때만 일치(인자 이름이 달라도, 본문이 따라와도 일치). 선언 위치를 돌려줌",
      r_ok["match"] is True and (r_ok["decl_rel"], r_ok["decl_line"]) == ("Inc/m.h", 5) and r_nm["match"] is True and r_cok["match"] is True)
check("D6. 정확하지 않으면 일치가 아님: 반환형이 다름, 인자 형식이 다름, const 가 빠짐, 이름을 바꿈",
      r_ret["match"] is False and "반환형" in r_ret["why"] and r_par["match"] is False and r_cst["match"] is False and r_ren["match"] is False)
check("D7. 단일 일치가 아니면 일치가 아님: 고치기 전의 머리가 다른 오버로드의 정의였다(오버로드를 옮김), 같은 시그니처의 정의가 이미 있다(중복), "
      "선언에 본문이 있다(인라인), 클래스 정의가 두 곳이다, 클래스 밖 정의가 아니다",
      r_ovl["match"] is False and "다른 선언" in r_ovl["why"] and r_dup["match"] is False and "이미 있다" in r_dup["why"]
      and r_inl["match"] is False and "본문이 있다" in r_inl["why"] and r_two["match"] is False and "2곳" in r_two["why"] and r_free["match"] is False)

check("판 0.21.2 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 21, 2))
srv.shutdown()
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("  [%s] %s" % ("통과" if ok else "실패", n))
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
