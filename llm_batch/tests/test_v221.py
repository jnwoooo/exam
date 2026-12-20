"""0.22.1: 운영 적합성 평가(문서 140)에서 나온 '운영 전에 고칠 것' 6건(문서 141).
사용: python test_v221.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A (발견 1) 규칙 대상 줄을 지우기만 한 답: 규칙 ID(R-T3-GETS-REMOVED)의 글자 때문에 받던 것을 받지 않는다
  B (발견 2) gets 계열을 고친 블록은 지침의 꼴 gets_s(이름, _countof(이름)) 만 받는다(fgets·scanf·틀린 크기·다른 배열의 크기는 기각)
  C (발견 3) 요청문 대상에 sLLM 이 고치지 않고 답하면(NO_CHANGE: 까닭, 답에 그 대상이 없음) 건너뜀이 아니라 수동 검토
  D (발견 4) 이름이 백업 같아 고치지 않았지만 프로젝트가 참조하는 소스: 요약의 할 일과 종료 코드 1
  E (발견 5) '적용했지만 확인할 수정'이 있으면 종료 코드 1(0 은 사람이 확인할 것이 없을 때만)
  F (발견 6) 실행 중 sLLM 호출 실패(HTTP 500, 형식이 아닌 응답, 연결 끊김)로 남은 대상: 종료 코드 4, 요약의 갈래와 할 일, 재처리
sLLM 은 흉내 낸다. 컴파일러는 쓰지 않는다(Linux). 실제 gemma4·cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계가 끝난 뒤에도 결과 폴더를 읽는다
import json, os, shutil, socket, sys, threading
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
    """소스 목록을 싣는 .vcproj 글(프로젝트 파일은 Proj 폴더에 둔다)"""
    return ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
            '<Configuration Name="Release|Win32" CharacterSet="2"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
            '<Files>%s</Files></VisualStudioProject>' % "".join('<File RelativePath="..\\%s"/>' % x.replace("/", "\\") for x in srcs))


STATE = {"answer": None, "analyze": None, "seen": [], "fail": None, "fail_if": None, "calls": 0}


class Srv(BaseHTTPRequestHandler):
    """모의 sLLM. 요청문 분석에는 STATE['analyze'], 수정 물음에는 STATE['answer'](차례, 물음 글)의 답.
    STATE['fail'] 이 있으면 수정 물음(STATE['fail_if'] 가 있으면 그 글이 든 물음만)에 서버 장애를 흉내 낸다: 500, 'badjson', 'drop'"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        elif "[요청 원문]" in user:
            if STATE["fail"] and STATE["fail_if"] == "[요청 원문]":
                return self.broken(STATE["fail"])
            out = STATE["analyze"](user) if STATE["analyze"] else "{}"
        elif "[후보]" in user:
            out = '{"keep": [1]}'
        elif "[새로 쓰인 이름]" in user:                         # 받은 수정에 새 이름이 있을 때의 include 보완 물음: 수정 물음으로 세지 않는다
            out = "NONE"
        else:
            STATE["calls"] += 1
            if STATE["fail"] and STATE["fail_if"] != "[요청 원문]" and (not STATE["fail_if"] or STATE["fail_if"] in user):
                return self.broken(STATE["fail"])
            STATE["seen"].append(user)
            out = STATE["answer"](len(STATE["seen"]), user) if STATE["answer"] else "NO_CHANGE"
        data = json.dumps({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def broken(self, how):
        """서버 장애: HTTP 500 / JSON 이 아닌 본문 / 응답 없이 연결을 끊음"""
        if how == "drop":
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.close_connection = True
            return
        data = b"<html>upstream error</html>"
        self.send_response(500 if how == 500 else 200)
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


def read(run, name):
    """실행 폴더 out 의 문서 하나(없으면 빈 글)"""
    p = os.path.join(run, "out", name)
    return open(p, encoding="utf-8-sig").read() if os.path.isfile(p) else ""


def collect(ctx, files, code):
    """끝난 실행의 결과 묶음: 종료 코드, 이슈, 수정 기록, 바뀐 파일, 문서"""
    st = ctx.store
    res = {"code": code, "run": ctx.run_dir,
           "issues": [dict(r) for r in st.q("SELECT id, path, line, rule_id, source, status, title, note FROM issues ORDER BY path, line, id")],
           "edits": [dict(r) for r in st.q("SELECT id, path, origin, status, review, after, note FROM edits ORDER BY id")],
           "files": {r["path"]: (r["status"], r["note"] or "") for r in st.q("SELECT path, status, note FROM files")}}
    res["changed"], res["made"] = {}, {}
    for rel in files:
        p = os.path.join(ctx.run_dir, "out", "changed", *rel.split("/"))
        res["made"][rel] = os.path.isfile(p)
        res["changed"][rel] = open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else files[rel]
    for name in ("summary.md", "report.md", "manual_review.md", "unchanged_list.md", "retry_list.md", "backup_excluded.md"):
        res[name] = read(ctx.run_dir, name)
    res["log"] = open(os.path.join(ctx.run_dir, "logs", "run.log"), encoding="utf-8").read()
    return res


def full(tag, files, answer=None, analyze=None, proj=None, fail=None, fail_if=None, **kw):
    """파일 묶음으로 패키지를 만들어 끝까지 돌린 결과. proj 를 주면 그 소스 목록의 .vcproj 를 넣는다"""
    pkg = os.path.join(work, tag + "_pkg")
    for rel, text in files.items():
        put(pkg, rel, text)
    if proj is not None:
        V.write_bytes(os.path.join(pkg, "Proj", "P.vcproj"), vcp(*proj).encode("cp949"))
    STATE.update(answer=answer, analyze=analyze, seen=[], fail=fail, fail_if=fail_if, calls=0)
    base = dict(to_cpp="c++17", server_config=sp, compat_llm=3, platform="x64", scope="build", no_compile=True, max_parallel=1)
    if answer is None and fail is None:
        base["no_llm"] = True
    base.update(kw)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, **base))
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        res = collect(ctx, files, code)
    finally:
        ctx.store.close()
        V._SINK.close()
    res["prompts"], res["calls"], res["pkg"] = list(STATE["seen"]), STATE["calls"], pkg
    return res


def st_of(res, rule):
    """규칙 rule 의 이슈: {(파일, 줄): (상태, 메모)}"""
    return {(i["path"], i["line"]): (i["status"], i["note"] or "") for i in res["issues"] if rule in (i["rule_id"] or "")}


def blk(a, b):
    """수정 블록 하나"""
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (a, b)


def todo_of(summary):
    """요약의 '지금 할 일' 구획의 글"""
    return summary.split("## 지금 할 일(위에서부터)")[-1].split("\n## ")[0] if "## 지금 할 일" in summary else ""


NEW = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 1)
print("version", V.VERSION)

GETS = """#include <stdio.h>
#include <string.h>

void ReadLine()
{
    char szLine[80];
    char szMsg[256];
    gets(szLine);
    printf("%s", szLine);
}
"""
G = ("Src/a.cpp", 8)

# ================================================================ A. 대상 줄을 지우기만 한 답(발견 1)
keep_gets = getattr(V, "_gets_form_check", None)
V._gets_form_check = lambda ctx, t, e: []                        # 범위 검사(_scope_check)만 보려고 gets 꼴 검사를 잠시 끈다
try:
    ra = full("a1", {"Src/a.cpp": GETS}, answer=lambda n, u: blk("    gets(szLine);", "    // removed"))
    g = st_of(ra, "GETS")[G]
    print("  A1:", ra["code"], g, len(ra["prompts"]))
    check("A1. gets 호출을 주석으로 지우기만 한 답: 받지 않고 다시 묻고, 끝내 수동 검토(원래 줄 그대로). 전에는 규칙 ID 의 REMOVE 가 삭제 허용 낱말에 걸려 받았다",
          g[0] == "manual" and "gets(szLine);" in ra["changed"]["Src/a.cpp"] and not ra["made"]["Src/a.cpp"] and len(ra["prompts"]) >= 2
          and any("대상 줄의 코드를 지우기만 했다" in p for p in ra["prompts"][1:]))
    ra = full("a2", {"Src/a.cpp": GETS}, answer=lambda n, u: blk("    gets(szLine);\n", ""))
    g = st_of(ra, "GETS")[G]
    print("  A2:", ra["code"], g, len(ra["prompts"]))
    check("A2. gets 줄을 빈 글로 바꾼 답(REPLACE 가 빔): 받지 않음", g[0] == "manual" and "gets(szLine);" in ra["changed"]["Src/a.cpp"] and not ra["made"]["Src/a.cpp"])
finally:
    if keep_gets is None:
        del V._gets_form_check
    else:
        V._gets_form_check = keep_gets
check("A3. 삭제 허용을 보는 글에 규칙 ID·제목이 들지 않음(본문에 삭제 낱말이 없는 gets 규칙: 걸리지 않음 / 본문에 '지우고'가 있는 규칙: 걸림)",
      NEW and not V._DEL_OK_RE.search(V._del_ok_text(
          {"plan": {"members": [(8, {"rule_id": "R-T3-GETS-REMOVED", "title": "제목", "detail": ""})],
                    "guidance": ["- [R-T3-GETS-REMOVED] 제목: gets_s 로 바꾼다."]}}, [{"rule_id": "R-T3-GETS-REMOVED", "title": "제목", "detail": ""}]))
      and V._DEL_OK_RE.search(V._del_ok_text(
          {"plan": {"members": [(8, {"rule_id": "R-X", "title": "제목", "detail": ""})], "guidance": ["- [R-X] 제목: 상속을 지우고 고친다."]}},
          [{"rule_id": "R-X", "title": "제목", "detail": ""}])))
check("A4. 덮이지 않은 다른 대상의 지침은 삭제 허용으로 보지 않고, 덮인 컴파일 오류의 안내(지운다)는 봄",
      NEW and not V._DEL_OK_RE.search(V._del_ok_text(
          {"plan": {"members": [(8, {"rule_id": "R-A", "title": "가", "detail": ""}), (9, {"rule_id": "R-B", "title": "나", "detail": ""})],
                    "guidance": ["- [R-A] 가: 새 꼴로 바꾼다.", "- [R-B] 나: 이 줄을 지운다."]}}, [{"rule_id": "R-A", "title": "가", "detail": ""}]))
      and V._DEL_OK_RE.search(V._del_ok_text(
          {"plan": {"members": [(8, {"rule_id": "R-T3-BUILD-ERR", "title": "오류", "detail": "C2039: 빈 정의를 지운다"})], "guidance": ["- [R-T3-BUILD-ERR] 오류: 그 오류만 고친다."]}},
          [{"rule_id": "R-T3-BUILD-ERR", "title": "오류", "detail": "C2039: 빈 정의를 지운다"}])))
ra = full("a5", {"Src/a.cpp": GETS}, answer=lambda n, u: blk("    gets(szLine);", "    // removed"))
g = st_of(ra, "GETS")[G]
print("  A5:", ra["code"], g)
check("A5. (검사를 모두 켠 상태) 지우기만 한 답은 받지 않고 수동 검토, 종료 코드 1",
      g[0] == "manual" and "gets(szLine);" in ra["changed"]["Src/a.cpp"] and ra["code"] == 1)

# ================================================================ B. gets 계열의 받는 꼴(발견 2)


def gets_run(tag, repl, src=GETS, search="    gets(szLine);"):
    """gets 줄을 repl 로 바꾸는 답을 늘 주는 실행"""
    r = full(tag, {"Src/a.cpp": src}, answer=lambda n, u: blk(search, repl))
    key = [k for k in st_of(r, "GETS")][0]
    return r, st_of(r, "GETS")[key]


for tag, repl, why in (("b1", "    fgets(szLine, 4096, stdin);", "fgets(버퍼보다 큰 크기)"),
                       ("b2", "    gets_s(szLine, 4096);", "gets_s 에 버퍼보다 큰 숫자"),
                       ("b3", '    scanf("%s", szLine);', "scanf 로 바꿈"),
                       ("b4", "    gets_s(szLine, sizeof(szMsg));", "다른 배열의 크기")):
    rb, g = gets_run(tag, repl)
    print("  %s:" % tag.upper(), rb["code"], g[0], g[1][:90], len(rb["prompts"]))
    check("%s. %s: 받지 않고 수동 검토(원래 줄 그대로, 결과 파일 없음). 전에는 구문과 위치만 보고 받았다" % (tag.upper(), why),
          g[0] == "manual" and "gets(szLine);" in rb["changed"]["Src/a.cpp"] and not rb["made"]["Src/a.cpp"] and rb["code"] == 1)
check("B4-1. 다시 묻는 물음에 받는 꼴(gets_s(이름, _countof(이름)))과 걸린 까닭을 적음",
      any("gets 계열을 고친 꼴을 받을 수 없다" in p and "크기 인자는 _countof(szLine) 여야 한다(쓴 값: sizeof(szMsg))" in p for p in rb["prompts"][1:]))
rb, g = gets_run("b5", "    gets_s(szLine, _countof(szLine));")
print("  B5:", rb["code"], g[0], len(rb["prompts"]))
check("B5. 지침의 꼴 gets_s(szLine, _countof(szLine)): 받음(고침, 물음 1회)",
      g[0] == "fixed" and "gets_s(szLine, _countof(szLine));" in rb["changed"]["Src/a.cpp"] and len(rb["prompts"]) == 1)
rb, g = gets_run("b6", "    gets_s(szLine, sizeof(szLine));")
check("B6. gets_s(szLine, sizeof(szLine)): char 배열이라 값이 같아 받음", g[0] == "fixed" and "gets_s(szLine, sizeof(szLine));" in rb["changed"]["Src/a.cpp"])
PTR = "#include <stdio.h>\n\nvoid ReadTo(char* pOut)\n{\n    gets(pOut);\n}\n"
rb, g = gets_run("b7", "    gets_s(pOut, 256);", src=PTR, search="    gets(pOut);")
print("  B7:", rb["code"], g[0], g[1][:90])
check("B7. 포인터 인자에 gets_s(pOut, 256): 버퍼 크기의 근거가 없어 받지 않음", g[0] == "manual" and "gets(pOut);" in rb["changed"]["Src/a.cpp"])
ARRP = "#include <stdio.h>\n\nvoid ReadTo(char buf[80])\n{\n    gets(buf);\n}\n"
rb, g = gets_run("b8", "    gets_s(buf, sizeof(buf));", src=ARRP, search="    gets(buf);")
print("  B8:", rb["code"], g[0], g[1][:90])
check("B8. 배열로 적은 함수 인자(char buf[80])의 sizeof: 포인터의 크기라 받지 않음", g[0] == "manual" and "gets(buf);" in rb["changed"]["Src/a.cpp"])
WIDE = "#include <stdio.h>\n#include <wchar.h>\n\nvoid ReadW()\n{\n    wchar_t wsz[64];\n    _getws(wsz);\n}\n"
rb, g = gets_run("b9", "    _getws_s(wsz, sizeof(wsz));", src=WIDE, search="    _getws(wsz);")
check("B9. _getws_s(wsz, sizeof(wsz)): 넓은 글자는 크기가 글자 수라 sizeof 를 받지 않음", g[0] == "manual" and "_getws(wsz);" in rb["changed"]["Src/a.cpp"])
rb, g = gets_run("b10", "    _getws_s(wsz, _countof(wsz));", src=WIDE, search="    _getws(wsz);")
check("B10. _getws_s(wsz, _countof(wsz)): 받음", g[0] == "fixed" and "_getws_s(wsz, _countof(wsz));" in rb["changed"]["Src/a.cpp"])
EXPR = GETS.replace("    gets(szLine);", "    if (gets(szLine) == NULL)\n        return;")
rb, g = gets_run("b11", "    if (gets_s(szLine, _countof(szLine)) == NULL)", src=EXPR, search="    if (gets(szLine) == NULL)")
check("B11. 반환값을 쓰는 자리(if (gets(…) == NULL))도 같은 꼴이면 받음(gets_s 의 반환 타입은 gets 와 같다)",
      g[0] == "fixed" and "if (gets_s(szLine, _countof(szLine)) == NULL)" in rb["changed"]["Src/a.cpp"])
rb = full("b12", {"Src/a.cpp": GETS}, answer=lambda n, u: blk("    gets(szLine);", "    fgets(szLine, 4096, stdin);" if n == 1 else "    gets_s(szLine, _countof(szLine));"))
g = st_of(rb, "GETS")[G]
check("B12. 첫 답이 틀린 꼴(fgets)이면 까닭을 붙여 다시 묻고, 다음 답이 지침의 꼴이면 받음(물음 2회)",
      g[0] == "fixed" and len(rb["prompts"]) == 2 and "gets_s(szLine, _countof(szLine));" in rb["changed"]["Src/a.cpp"]
      and "fgets·scanf 같은 다른 함수로 바꾸지 않는다" in rb["prompts"][1])
FLD = "#include <stdio.h>\n\nstruct REC { char name[32]; };\n\nvoid ReadRec(REC* r)\n{\n    gets(r->name);\n}\n"
rb, g = gets_run("b13", "    gets_s(r->name, sizeof(r->name));", src=FLD, search="    gets(r->name);")
check("B13. 구조체 필드(r->name): 대상이 이름 하나가 아니라 받지 않음(보류 쪽)", g[0] == "manual" and "gets(r->name);" in rb["changed"]["Src/a.cpp"])
rb = full("b14", {"Src/a.cpp": GETS}, answer=lambda n, u: "HOLD: [근거부족] szLine 에 들어올 줄의 길이를 알 수 없다")
g = st_of(rb, "GETS")[G]
check("B14. 모델이 HOLD 로 답하면 전과 같이 보류(수동 검토)", g[0] == "manual" and "gets(szLine);" in rb["changed"]["Src/a.cpp"])

CALLER = """#include <stdio.h>

int ReadTo(char* pszBuf)
{
    gets(pszBuf);
    return 0;
}

int Main2()
{
    char szLine[128];
    ReadTo(szLine);
    return 0;
}
"""
rb, g = gets_run("b15", "    gets_s(pszBuf, 128);", src=CALLER, search="    gets(pszBuf);")
e_ = [e for e in rb["edits"] if "gets_s(pszBuf, 128)" in (e["after"] or "")]
print("  B15:", rb["code"], g[0], [(e["status"], (e["note"] or "")[:60]) for e in e_])
check("B15. 함수 인자(포인터)에 숫자 크기: 물음에 실린 부르는 곳 근거(char szLine[128])의 크기 이하면 전과 같이 받고 확인 메모를 붙임",
      g[0] == "fixed" and "인자 pszBuf <- szLine : 선언 char szLine[128]" in rb["prompts"][0] and len(e_) == 1 and e_[0]["review"] == 1
      and "부르는 곳 근거" in (e_[0]["note"] or ""))
rb, g = gets_run("b16", "    gets_s(pszBuf, 256);", src=CALLER, search="    gets(pszBuf);")
print("  B16:", rb["code"], g[0], g[1][:120])
check("B16. 같은 자리에 부르는 곳의 버퍼(128)보다 큰 숫자(256): 받지 않음",
      g[0] == "manual" and "gets(pszBuf);" in rb["changed"]["Src/a.cpp"]
      and any("크기 인자(256)가 부르는 곳이 넘긴 버퍼의 크기(128)보다 크다" in p for p in rb["prompts"][1:]))
EV = ("// 이 함수(ReadTo)를 부르는 곳 Src/a.cpp:12: ReadTo(szLine);\n//   인자 pszBuf <- szLine : 선언 char szLine[128]\n"
      "// 이 함수(CMgr::ReadTo)를 부르는 곳 Src/b.cpp:20: m.ReadTo(szB);\n//   인자 pszBuf <- szB : 선언 char szB[MAXB] : 배열 크기 [MAXB] = 64 (MAXB = 64 (a.h:3))\n"
      "// 이 함수(Other)를 부르는 곳 Src/c.cpp:5: Other(tiny);\n//   인자 pszBuf <- tiny : 선언 char tiny[8]\n")
check("B16-1. 부르는 곳 근거 읽기: 그 함수의 줄만(같은 이름의 인자를 가진 다른 함수는 빼고) 가장 작은 버퍼 크기, 매크로 차원은 계산된 값",
      NEW and V._caller_buf_min(EV, "pszBuf", "ReadTo") == 64 and V._caller_buf_min(EV, "pszBuf", "Other") == 8
      and V._caller_buf_min(EV, "pOther", "ReadTo") is None and V._caller_buf_min(EV, "pszBuf", "") is None
      and V._head_fn_name("int CMgr::ReadTo(char* pszBuf, int n)") == "ReadTo" and V._head_fn_name("static int ReadTo(char* pszBuf)") == "ReadTo")
check("B16-2. 크기를 알 수 없는 부르는 곳이 하나라도 있으면 근거로 쓰지 않음(선언 없음, 넘긴 식이 버퍼의 중간, 2차원 배열)",
      NEW and V._caller_buf_min(EV + "// 이 함수(ReadTo)를 부르는 곳 Src/d.cpp:3: ReadTo(q);\n//   인자 pszBuf <- q : 선언을 찾지 못함\n", "pszBuf", "ReadTo") is None
      and V._caller_buf_min("// 이 함수(F)를 부르는 곳 a.cpp:1: F(buf + 4);\n//   인자 p <- buf + 4 : 선언 char buf[128]\n", "p", "F") is None
      and V._caller_buf_min("// 이 함수(F)를 부르는 곳 a.cpp:1: F(g);\n//   인자 p <- g : 선언 char g[4][32]\n", "p", "F") is None)
# 사람의 재처리 코멘트가 붙은 작업은 꼴을 따지지 않는다(사람이 방법을 정했다)
rb = full("b17", {"Src/a.cpp": GETS}, answer=lambda n, u: "잘 모르겠습니다.")
lst = os.path.join(rb["run"], "out", "retry_list.md")
txt = open(lst, encoding="utf-8").read().replace("- 다시: \n", "- 다시: 예\n").replace("- 코멘트: \n", "- 코멘트: fgets 로 바꾸고 크기는 sizeof(szLine) 을 쓴다\n")
open(lst, "w", encoding="utf-8").write(txt)
STATE.update(answer=lambda n, u: blk("    gets(szLine);", "    fgets(szLine, sizeof(szLine), stdin);"), seen=[], fail=None, fail_if=None, calls=0)
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "b17"), None, url, max_parallel=1, retry=rb["run"], server_config=sp))
try:
    code_r = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    rr = collect(ctx, {"Src/a.cpp": GETS}, code_r)
finally:
    ctx.store.close()
    V._SINK.close()
g = st_of(rr, "GETS")[G]
print("  B17:", code_r, g[0], len(STATE["seen"]))
check("B17. 재처리에서 사람이 코멘트로 방법(fgets)을 적어 다시 물은 작업: 그 꼴을 받음(코멘트가 물음에 실림)",
      g[0] == "fixed" and "fgets(szLine, sizeof(szLine), stdin);" in rr["changed"]["Src/a.cpp"]
      and any("[재처리: 사람의 코멘트] fgets 로 바꾸고" in p for p in STATE["seen"]))
sp_off = os.path.join(work, "server_getsoff.json")
with open(sp_off, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": False, "gets_form": False}}, fh)
rb = full("b18", {"Src/a.cpp": GETS}, answer=lambda n, u: blk("    gets(szLine);", "    fgets(szLine, sizeof(szLine), stdin);"), server_config=sp_off)
g = st_of(rb, "GETS")[G]
check("B18. 설정 limits.gets_form=false 면 꼴 검사를 하지 않음(0.22.0 까지의 동작: fgets 를 받음)",
      NEW and g[0] == "fixed" and "fgets(szLine, sizeof(szLine), stdin);" in rb["changed"]["Src/a.cpp"] and V.DEFAULT_SERVER["limits"].get("gets_form") is True)

# 버퍼보다 큰 크기를 준 새 호출(증명되는 넘침): gets 꼴 검사를 끈 실행에서도, 사람이 방법을 정한 작업에서도 받지 않는다
MAC = GETS.replace("    char szLine[80];", "    char szLine[LINE_LEN];").replace("#include <string.h>", "#include <string.h>\n#define LINE_LEN 80")
for tag, repl, ok, why in (("s1", "    fgets(szLine, 4096, stdin);", False, "버퍼(80)보다 큰 숫자 4096"),
                           ("s2", "    fgets(szLine, sizeof(szMsg), stdin);", False, "더 큰 다른 배열(256)의 sizeof"),
                           ("s3", "    fgets(szLine, 80, stdin);", True, "버퍼와 같은 숫자 80"),
                           ("s4", "    fgets(szLine, sizeof(szLine), stdin);", True, "그 버퍼의 sizeof")):
    rb = full(tag, {"Src/a.cpp": GETS}, answer=lambda n, u: blk("    gets(szLine);", repl), server_config=sp_off)
    g = st_of(rb, "GETS")[G]
    print("  %s:" % tag.upper(), rb["code"], g[0], g[1][:110])
    check("%s. (gets 꼴 검사를 끈 실행) fgets 에 %s: %s" % (tag.upper(), why, "받음" if ok else "받지 않음(버퍼보다 큰 크기)"),
          NEW and ((g[0] == "fixed" and repl.strip() in rb["changed"]["Src/a.cpp"]) if ok else
                   (g[0] == "manual" and "gets(szLine);" in rb["changed"]["Src/a.cpp"] and "버퍼보다 큰 크기를 준 호출을 받을 수 없다" in g[1])))
rb = full("s5", {"Src/a.cpp": MAC}, answer=lambda n, u: blk("    gets(szLine);", "    fgets(szLine, 4096, stdin);"), server_config=sp_off)
g = st_of(rb, "GETS")
g = g[list(g)[0]]
check("S5. 버퍼의 차원이 매크로(LINE_LEN = 80)여도 값을 계산해 4096 을 받지 않음",
      NEW and g[0] == "manual" and "크기 인자(4096)가 버퍼 szLine 의 선언 크기(80)보다 크다" in g[1])
rb = full("s6", {"Src/a.cpp": PTR}, answer=lambda n, u: blk("    gets(pOut);", "    fgets(pOut, 4096, stdin);"), server_config=sp_off)
g = st_of(rb, "GETS")
g = g[list(g)[0]]
check("S6. 버퍼가 포인터 인자면 크기를 판정하지 못하므로 이 검사는 막지 않음(전과 같이 받고 '확인할 수정'으로 남김. gets 꼴 검사를 켠 기본 실행에서는 B7 처럼 받지 않는다)",
      NEW and g[0] == "fixed" and rb["code"] == 1 and "| 적용했지만 확인할 수정 | 1건 |" in rb["summary.md"])

# ================================================================ C. 요청문 대상에서 sLLM 이 고치지 않은 곳(발견 3)
ASKSRC = """#include <stdio.h>

void WriteLog(const char* p);

void Run(const char* p)
{
    WriteLog(p);
}

void Stop(const char* p)
{
    WriteLog(p);
}
"""
ASK = ["WriteLog 를 부르기 전에 NULL 검사를 넣어 줘"]


def an_call(u):
    """요청문 분석: WriteLog 호출을 고치는 의도"""
    return json.dumps({"intents": [{"type": "modify", "instruction": "WriteLog 를 부르기 전에 p 가 NULL 이면 돌아간다",
                                    "names": ["WriteLog"], "words": [], "construct": "call", "files": [], "iface": "keep"}]}, ensure_ascii=False)


rc = full("c1", {"Src/a.cpp": ASKSRC}, answer=lambda n, u: "NO_CHANGE: 이미 안전한 코드입니다.", analyze=an_call, ask=ASK, compat_llm=1)
a = st_of(rc, "ASK-1")
print("  C1:", rc["code"], a)
check("C1. 요청 대상 전부에 'NO_CHANGE: 까닭'으로 답함: 건너뜀이 아니라 수동 검토, 종료 코드 1(전에는 0 이고 요약에 '할 일 없음')",
      len(a) == 2 and all(v[0] == "manual" and "sLLM 이 고치지 않음(NO_CHANGE. 모델의 까닭: 이미 안전한 코드입니다.)" in v[1] for v in a.values()) and rc["code"] == 1)
check("C2. 요약의 갈래 표와 할 일, 수동 검토 목록, 미수정 목록에 그 곳이 나옴",
      "sLLM 이 고치지 않음(NO_CHANGE·답에 없음)" in rc["summary.md"] and "보류·수동 검토 2곳" in todo_of(rc["summary.md"])
      and rc["manual_review.md"].count("요청이 이 줄에 이미 이뤄져 있는지를 도구가 확인하지 못했다") == 2
      and rc["unchanged_list.md"].count("Src/a.cpp:") == 2)
FIX1 = blk("    WriteLog(p);\n}\n\nvoid Stop", "    if (p == NULL)\n        return;\n    WriteLog(p);\n}\n\nvoid Stop")
rc = full("c3", {"Src/a.cpp": ASKSRC}, answer=lambda n, u: FIX1 if n == 1 else "NO_CHANGE: Stop 은 호출하는 쪽이 검사한다", analyze=an_call, ask=ASK, compat_llm=1)
a = st_of(rc, "ASK-1")
print("  C3:", rc["code"], a, len(rc["prompts"]))
check("C3. 한 곳만 고치고 다른 대상은 고치지 않은 답: 고친 곳은 반영, 고치지 않은 대상은 건너뜀이 아니라 수동 검토",
      a[("Src/a.cpp", 7)][0] == "fixed" and a[("Src/a.cpp", 12)][0] == "manual" and "if (p == NULL)" in rc["changed"]["Src/a.cpp"] and rc["code"] == 1)
rc = full("c4", {"Src/a.cpp": ASKSRC}, answer=lambda n, u: "NO_CHANGE", analyze=an_call, ask=ASK, compat_llm=1)
a = st_of(rc, "ASK-1")
check("C4. 사유 없는 NO_CHANGE 두 번은 전과 같이 '요청 미충족'(수동 검토)", all(v[0] == "manual" and "요청 미충족" in v[1] for v in a.values()) and rc["code"] == 1)

# ================================================================ D. 이름이 백업 같지만 프로젝트가 참조하는 소스(발견 4)
LIT = '#include <stdio.h>\n#define VER "1"\n\nvoid Show()\n{\n    printf("a"VER);\n}\n'
BK = {"Src/Main.cpp": LIT, "Src/Main_old.cpp": LIT.replace("Show", "ShowOld"), "Src/Old/Legacy.cpp": LIT.replace("Show", "ShowLegacy")}
rd = full("d1", BK, proj=list(BK))
print("  D1:", rd["code"], {k: v[0] for k, v in rd["files"].items()})
check("D1. 프로젝트가 참조하는 백업 이름 소스(Main_old.cpp, Old/Legacy.cpp)는 전과 같이 고치지 않음(읽기 전용 의존성), Main.cpp 는 고침",
      rd["files"]["Src/Main_old.cpp"][0] == "범위제외" and rd["files"]["Src/Old/Legacy.cpp"][0] == "범위제외" and rd["made"]["Src/Main.cpp"]
      and '"a" VER' in rd["changed"]["Src/Main.cpp"] and not rd["made"]["Src/Main_old.cpp"] and not rd["made"]["Src/Old/Legacy.cpp"])
check("D2. 그 사실이 종료 코드 1 과 실행 로그에 나옴(전에는 종료 코드 0)",
      rd["code"] == 1 and "이름이 백업 같아 탐지·수정하지 않았지만 쓰이고 있는 파일 2개" in rd["log"])
check("D3. 요약의 '한눈에'와 '지금 할 일'에 파일 이름과 볼 문서가 나옴",
      "| 쓰이는데 고치지 않은 파일(백업 이름) | 2개" in rd["summary.md"] and "Src/Main_old.cpp, Src/Old/Legacy.cpp" in todo_of(rd["summary.md"])
      and "backup_excluded.md" in todo_of(rd["summary.md"]))
check("D4. 보고서의 옵션 줄이 '처리한 파일'이 아니라 '읽기 전용 의존성으로 둔 파일 2개'로 적힘",
      "읽기 전용 의존성으로 둔 파일 2개(컴파일과 분석에만 쓰고 탐지·수정하지 않음" in rd["report.md"] and "쓰이고 있어 처리한 파일" not in rd["report.md"])
BK2 = {"Src/Util.cpp": LIT, "Src/Util_old.cpp": LIT.replace("Show", "ShowOld")}
rd = full("d5", BK2, proj=["Src/Util.cpp"])
print("  D5:", rd["code"], {k: v[0] for k, v in rd["files"].items()})
check("D5. 쓰이지 않는 백업(프로젝트가 참조하지 않음)은 전과 같이 빼고, 그것 때문에 종료 코드가 바뀌지 않음(0)",
      rd["files"]["Src/Util_old.cpp"][0] == "백업제외" and rd["code"] == 0 and "쓰이는데 고치지 않은 파일" not in rd["summary.md"])

# ================================================================ E. 적용했지만 확인할 수정과 종료 코드(발견 5)
re_ = full("e1", {"Src/a.cpp": GETS}, answer=lambda n, u: blk("    gets(szLine);", "    gets_s(szLine, _countof(szLine));"))
print("  E1:", re_["code"], [(e["origin"], e["status"], e["review"]) for e in re_["edits"]])
check("E1. sLLM 수정을 받아 수동 검토는 없지만 '적용했지만 확인할 수정 1건'이 있음: 종료 코드 1(전에는 0)",
      re_["code"] == 1 and "| 적용했지만 확인할 수정 | 1건 |" in re_["summary.md"] and "적용했지만 사람이 확인할 수정 1건이 있어 확인 필요(종료 코드 1)" in re_["log"])
re_ = full("e2", {"Src/Main.cpp": LIT})
print("  E2:", re_["code"], [(e["origin"], e["status"], e["review"]) for e in re_["edits"]])
check("E2. 확인 표시가 없는 규칙 수정만 있고 수동 검토가 없음: 종료 코드 0(그대로)",
      re_["code"] == 0 and "| 적용했지만 확인할 수정 | 0건 |" in re_["summary.md"] and '"a" VER' in re_["changed"]["Src/Main.cpp"])
AUTO = "void Count()\n{\n    auto int n = 0;\n    n++;\n}\n"
re_ = full("e3", {"Src/a.cpp": AUTO})
print("  E3:", re_["code"], [(e["origin"], e["status"], e["review"]) for e in re_["edits"]])
check("E3. 확인 표시가 붙은 규칙 수정(auto 저장 클래스 삭제)이 있음: 종료 코드 1",
      re_["code"] == 1 and "int n = 0;" in re_["changed"]["Src/a.cpp"] and "auto int" not in re_["changed"]["Src/a.cpp"])
re_ = full("e4", {"Src/a.cpp": "int Add(int a, int b)\n{\n    return a + b;\n}\n"})
check("E4. 고칠 것이 없는 패키지: 종료 코드 0", re_["code"] == 0 and "- 없음" in todo_of(re_["summary.md"]))

# ================================================================ F. 실행 중 sLLM 호출 실패(발견 6)
OKB = blk("    gets(szLine);", "    gets_s(szLine, _countof(szLine));")
for tag, how, label in (("f1", 500, "HTTP 500"), ("f2", "badjson", "JSON 이 아닌 응답"), ("f3", "drop", "연결 끊김")):
    rf = full(tag, {"Src/a.cpp": GETS}, answer=lambda n, u: OKB, fail=how)
    g = st_of(rf, "GETS")[G]
    print("  %s:" % tag.upper(), rf["code"], g[0], g[1][:80], rf["calls"])
    check("%s. 수정 물음마다 %s: 그 대상은 수동 검토에 '호출 실패'로 남고 종료 코드 4(전에는 1 이라 일반 수동 검토와 구별되지 않았다)" % (tag.upper(), label),
          g[0] == "manual" and "호출 실패:" in g[1] and rf["code"] == 4 and rf["calls"] >= 2)
check("F4. 요약: 갈래가 '기각'이 아니라 'sLLM 호출 실패(답을 받지 못함)', 할 일에 서버 확인과 재처리, 실행 로그에 종료 코드 4 의 안내",
      "| sLLM 호출 실패(답을 받지 못함) | 1 |" in rf["summary.md"] and "sLLM 수정을 받았으나 기각" not in rf["summary.md"]
      and "sLLM 호출 실패로 답을 받지 못한 곳 1곳" in todo_of(rf["summary.md"]) and "sLLM 호출 실패 1곳(답을 받지 못함)" in rf["summary.md"]
      and "sLLM 호출 실패로 답을 받지 못한 이슈 1건이 남았습니다" in rf["log"] and "T-001" in rf["retry_list.md"])
TWO = {"Src/a.cpp": GETS, "Src/b.cpp": GETS.replace("ReadLine", "ReadOther").replace("szLine", "szOther")}
rf = full("f5", TWO, answer=lambda n, u: blk("    gets(szLine);", "    gets_s(szLine, _countof(szLine));"), fail=500, fail_if="szOther")
g = st_of(rf, "GETS")
print("  F5:", rf["code"], {k: v[0] for k, v in g.items()})
check("F5. 한 작업만 호출 실패하고 다른 작업은 고침: 고친 것은 반영하고 종료 코드 4(남은 것을 다시 보낼 수 있다)",
      g[("Src/a.cpp", 8)][0] == "fixed" and g[("Src/b.cpp", 8)][0] == "manual" and "호출 실패:" in g[("Src/b.cpp", 8)][1] and rf["code"] == 4
      and rf["made"]["Src/a.cpp"] and not rf["made"]["Src/b.cpp"])
# 재처리: 서버가 살아난 뒤 retry_list.md 의 주제에 '예'를 적고 --retry
lst = os.path.join(rf["run"], "out", "retry_list.md")
txt = open(lst, encoding="utf-8").read().replace("- 다시: \n", "- 다시: 예\n")   # 먼저 읽고 나서 쓴다
open(lst, "w", encoding="utf-8").write(txt)
STATE.update(answer=lambda n, u: blk("    gets(szOther);", "    gets_s(szOther, _countof(szOther));"), seen=[], fail=None, fail_if=None, calls=0)
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "f5"), None, url, max_parallel=1, retry=rf["run"], server_config=sp))
try:
    code2 = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    r2 = collect(ctx, TWO, code2)
finally:
    ctx.store.close()
    V._SINK.close()
g2 = st_of(r2, "GETS")
print("  F6:", code2, {k: v[0] for k, v in g2.items()})
check("F6. 서버가 살아난 뒤 재처리(--retry): 남은 대상을 다시 보내 고치고, 호출 실패가 없으므로 종료 코드는 4 가 아님(확인할 수정이 있어 1)",
      g2[("Src/b.cpp", 8)][0] == "fixed" and g2[("Src/a.cpp", 8)][0] == "fixed" and code2 == 1
      and "gets_s(szOther, _countof(szOther));" in r2["changed"]["Src/b.cpp"] and "sLLM 호출 실패" not in r2["summary.md"])
rf = full("f6b", {"Src/a.cpp": GETS}, answer=lambda n, u: OKB, fail=500)
lst = os.path.join(rf["run"], "out", "retry_list.md")
txt = open(lst, encoding="utf-8").read().replace("- 다시: \n", "- 다시: 확인함\n")
open(lst, "w", encoding="utf-8").write(txt)
STATE.update(answer=lambda n, u: OKB, seen=[], fail=None, fail_if=None, calls=0)
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "f6b"), None, url, max_parallel=1, retry=rf["run"], server_config=sp))
try:
    code_c = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    rc_ = collect(ctx, {"Src/a.cpp": GETS}, code_c)
finally:
    ctx.store.close()
    V._SINK.close()
print("  F6b:", rf["code"], code_c, st_of(rc_, "GETS")[G][0])
check("F6-1. 호출 실패로 남은 주제를 사람이 '확인함'으로 두면 다시 보낼 것으로 세지 않음: 종료 코드가 4 로 남지 않고 1(수동 검토)",
      rf["code"] == 4 and code_c == 1 and st_of(rc_, "GETS")[G][0] == "manual" and STATE["calls"] == 0
      and "sLLM 호출 실패로 답을 받지 못한 곳" not in todo_of(rc_["summary.md"]))
rf = full("f7", {"Src/a.cpp": ASKSRC}, answer=lambda n, u: "NO_CHANGE", analyze=an_call, ask=ASK, compat_llm=1, fail=500, fail_if="[요청 원문]")
a = [i for i in rf["issues"] if i["source"] == "request"]
print("  F7:", rf["code"], [(i["status"], i["title"], (i["note"] or "")[:60]) for i in a])
check("F7. 요청문의 의미 분석 호출이 실패(HTTP 500): 그 요청은 '분석하지 못함'으로 남고 종료 코드 4",
      len(a) == 1 and a[0]["status"] == "manual" and "의미 분석 호출 실패:" in a[0]["note"] and rf["code"] == 4)
# 재처리: 분석 호출이 실패했던 요청은 코멘트 없이 '예' 만 적어도 같은 요청문으로 다시 분석한다
lst = os.path.join(rf["run"], "out", "retry_list.md")
txt = open(lst, encoding="utf-8").read()
open(lst, "w", encoding="utf-8").write(txt.replace("- 다시: \n", "- 다시: 예\n"))
STATE.update(answer=lambda n, u: FIX1 if n == 1 else "NO_CHANGE: Stop 은 호출하는 쪽이 검사한다", analyze=an_call, seen=[], fail=None, fail_if=None, calls=0)
code3, r3 = None, {"changed": {"Src/a.cpp": ""}, "summary.md": "", "issues": []}
try:                                                            # 0.22.0 까지는 코멘트 없는 F5 를 고를 수 없어 입력 오류로 멈춘다(그 판에서는 이 항목이 실패로 적힌다)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "f7"), None, url, max_parallel=1, retry=rf["run"], server_config=sp))
    try:
        code3 = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        r3 = collect(ctx, {"Src/a.cpp": ASKSRC}, code3)
    finally:
        ctx.store.close()
        V._SINK.close()
except V.UserInputError as ex:
    print("  F9: 재처리를 시작하지 못함:", str(ex)[:120])
a3 = st_of(r3, "ASK-1")
print("  F9:", code3, a3)
check("F9. 그 요청을 코멘트 없이 재처리: 같은 요청문으로 다시 분석해 대상을 찾아 고치고, 종료 코드는 4 가 아님(1). 목록의 안내에도 적힘",
      "의미 분석 호출 실패'인 주제는 서버 문제였으므로 코멘트 없이" in txt and code3 == 1 and a3.get(("Src/a.cpp", 7), ("", ""))[0] == "fixed"
      and "if (p == NULL)" in r3["changed"]["Src/a.cpp"] and "sLLM 호출 실패" not in r3["summary.md"])
rf = full("f8", {"Src/a.cpp": GETS}, answer=lambda n, u: "잘 모르겠습니다.")
g = st_of(rf, "GETS")[G]
check("F8. 답은 받았으나 형식이 맞지 않음(호출 실패가 아님): 전과 같이 수동 검토이고 종료 코드 1",
      g[0] == "manual" and "호출 실패:" not in g[1] and rf["code"] == 1 and "sLLM 호출 실패" not in rf["summary.md"])

# ================================================================ 결과
srv.shutdown()
n_ok = sum(1 for _n, ok in checks if ok)
for name, ok in checks:
    print("%s %s" % ("통과" if ok else "실패", name))
print("합계: %d/%d 통과" % (n_ok, len(checks)))
sys.exit(0 if n_ok == len(checks) else 1)
