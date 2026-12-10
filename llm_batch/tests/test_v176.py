"""0.17.6: 같은 이름 버퍼를 선언별로 분석하고, 효과 없는 빌드 오류 수정을 되돌린다(설계안 5·7). 문서 103.
사용: python test_v176.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 블록마다 따로 선언한 같은 이름 버퍼(pBuff)를 접근마다 보이는 선언으로 나눠, 선언마다 분석·변환·보고한다
  B. 어느 선언인지 정하지 못한 접근(블록 밖에서 같은 이름의 전역을 씀)이 있으면 나누지 않고 지금처럼 보류한다
  C. 빌드 오류를 고친 수정이 효과가 없으면(같은 오류가 같은 자리에 남음) 되돌린다. limits.revert_ineffective=false 면 둔다
  D. 되돌리면 다른 오류가 다시 생기는 수정은 효과가 없어도 그대로 두고 사유를 적는다
컴파일러(cl)와 sLLM 은 흉내 낸다. 실제 Windows 의 cl, gemma4 로는 확인하지 않는다.
"""
import json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


class Mock:
    """모의 sLLM. analyze(요청 글) 는 분석 답, edit(요청 글) 은 수정 답을 돌려준다. 받은 요청 글을 모은다"""

    def __init__(self, analyze, edit):
        self.users = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, obj):
                b = json.dumps(obj).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                self._send({"data": [{"id": "mock"}]})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                user = body["messages"][-1]["content"]
                outer.users.append(user)
                if "[요청 원문]" in user:
                    out = analyze(user)
                elif "[후보]" in user:
                    out = '{"keep": [1]}'
                else:
                    out = edit(user)
                self._send({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()


def an(*intents):
    """분석 답(의도 목록)"""
    return lambda user: json.dumps({"intents": [dict({"instruction": "", "names": [], "words": [], "construct": "any", "files": []}, **i) for i in intents]},
                                   ensure_ascii=False)


def run(tag, pkg, mock=None, request=None, **over):
    """파이프라인 전체를 돌리고 결과를 모은다"""
    base = dict(from_vs="2010", no_compile=True, compat_llm=1)
    base.update(over)
    if mock is None:
        base["no_llm"] = True
    if request is not None:
        rp = os.path.join(work, tag + "_req.json")
        with open(rp, "w", encoding="utf-8") as f:
            json.dump(request, f, ensure_ascii=False)
        base["request"] = rp
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, mock.url if mock else "", **base))
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"code": code, "run": ctx.run_dir,
               "issues": [dict(r) for r in st.q("SELECT id, path, line, rule_id, status, title, note FROM issues ORDER BY id")],
               "edits": [dict(r) for r in st.q("SELECT id, path, origin, ref, status, before, after FROM edits ORDER BY id")]}
    finally:
        ctx.store.close()
        V._SINK.close()
    for name, rel in (("report", ("out", "report.md")), ("plan", ("out", "ask_plan.json")), ("scan", ("out", "struct_scan.md")),
                      ("manual", ("out", "manual_review.md")), ("trace", ("out", "ask_trace.md"))):
        p = os.path.join(res["run"], *rel)
        res[name] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return res


def changed(res, rel):
    """바뀐 파일의 글(없으면 빈 글)"""
    p = os.path.join(res["run"], "out", "changed", *rel.split("/"))
    return open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else ""


def func(src, name, nxt):
    """함수 하나의 본문 글"""
    if "int %s(" % name not in src:
        return ""
    return src.split("int %s(" % name, 1)[1].split("int %s(" % nxt, 1)[0] if nxt else src.split("int %s(" % name, 1)[1]



MSG_H = """#ifndef MSG_H
#define MSG_H
#include <string.h>
#include <stdio.h>
#pragma pack(push, 1)
typedef struct _MSG_HDR
{
    char szId[4];
    char szName[10];
    char szQty[6];
} MSG_HDR;
typedef struct _ITEM
{
    char szCd[4];
    char szAmt[6];
} ITEM;
typedef struct _LIST_MSG
{
    char szCnt[2];
    ITEM item[3];
    char szTail[4];
} LIST_MSG;
typedef struct _GRID
{
    char sz[4][10];
} GRID;
#pragma pack(pop)
#define MAX_ITEM 4
#endif
"""
PROC = """#include "Msg.h"

char pTmp[64];

int ParseTwo(int k, char* name, char* qty)
{
    if (k == 1)
    {
        char pBuff[sizeof(MSG_HDR)];
        ReadMsg(pBuff, sizeof(pBuff));
        memcpy(name, pBuff + 4, 10);
        memcpy(qty, pBuff + 14, 6);
    }
    else
    {
        char pBuff[64];
        ReadMsg(pBuff, sizeof(pBuff));
        memcpy(name, pBuff + 30, 10);
        memcpy(qty, pBuff + 40, 6);
    }
    return 0;
}

int ParseBoth(int k, char* name, char* qty)
{
    if (k == 1)
    {
        char pRec[sizeof(MSG_HDR)];
        ReadMsg(pRec, sizeof(pRec));
        memcpy(name, pRec + 4, 10);
        memcpy(qty, pRec + 14, 6);
    }
    else
    {
        char pRec[sizeof(MSG_HDR)];
        ReadMsg(pRec, sizeof(pRec));
        memcpy(qty, pRec + 14, 6);
        memcpy(name, pRec + 4, 10);
    }
    return 0;
}

int ParseMix(int k, char* name, char* qty)
{
    if (k == 1)
    {
        char pTmp[sizeof(MSG_HDR)];
        ReadMsg(pTmp, sizeof(pTmp));
        memcpy(name, pTmp + 4, 10);
        memcpy(qty, pTmp + 14, 6);
    }
    else
    {
        char pTmp[sizeof(MSG_HDR)];
        ReadMsg(pTmp, sizeof(pTmp));
        memcpy(name, pTmp + 4, 10);
    }
    memcpy(qty, pTmp + 14, 6);
    return 0;
}
"""
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "Msg.h"), MSG_H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]}
NXT = ["ParseTwo", "ParseBoth", "ParseMix", ""]
fb = lambda s, name: func(s, name, NXT[NXT.index(name) + 1])

ra = run("a", pkg, request=REQ)
sa = changed(ra, "Src/Proc.cpp")
two = fb(sa, "ParseTwo")
check("A. 같은 이름 pBuff: 근거(sizeof(MSG_HDR))가 있는 첫 선언의 접근만 offsetof 로 바꿈",
      two.count("offsetof(MSG_HDR, szName)") == 1 and two.count("offsetof(MSG_HDR, szQty)") == 1)
check("A. 같은 이름 pBuff: 다른 크기(64)로 선언한 두 번째 블록의 접근은 그대로",
      "memcpy(name, pBuff + 30, 10);" in two and "memcpy(qty, pBuff + 40, 6);" in two)
both = fb(sa, "ParseBoth")
check("A. 두 선언 모두 근거가 있으면 두 블록 모두 바꿈(블록마다 따로 분석)", both.count("offsetof(MSG_HDR, szName)") == 2 and both.count("offsetof(MSG_HDR, szQty)") == 2)
check("A. 구조 분석 보고서에 선언별 처리를 적음",
      "지역 배열(같은 이름, 선언별로 나눔)" in ra["scan"] and "선언별 (9줄 선언): 숫자 위치를 offsetof" in ra["scan"] and "선언별 (16줄 선언): 바꾸지 않음" in ra["scan"])
check("A. 남은 접근의 보고에 어느 선언인지 적음", "버퍼 pBuff(16줄 선언)" in ra["report"] and "보류(같은 이름의 다른 버퍼): pBuff" not in ra["report"])
mix = fb(sa, "ParseMix")
V179 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 9)   # 0.17.9 부터: 정하지 못한 접근만 보류하고 정한 접근은 선언별로 처리
check("B. 블록 밖에서 같은 이름의 전역을 쓰는 접근은 보류(0.17.6~0.17.8 은 이름 전체, 0.17.9 부터 그 접근만)",
      ("offsetof" not in mix and "보류(같은 이름의 다른 버퍼): pTmp" in ra["report"] and "어느 선언을 쓰는지 정하지 못한 접근이 있어" in ra["report"]) if not V179 else
      (mix.count("offsetof(MSG_HDR, szName)") == (2 if tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 0) else 1)   # 0.18.0: 둘째 블록도 관계 근거(sizeof)로 바꿈
       and "memcpy(qty, pTmp + 14, 6);\n    return 0;" in mix
       and "pTmp(선언을 정하지 못한 접근 1곳)" in ra["report"] and "이 접근들은 어느 선언을 쓰는지 정하지 못함" in ra["report"]))

# ---------------------------------------------------------------- C, D. 효과 없는 빌드 오류 수정
stat = {"mode": "one"}
lock = threading.Lock()
bpkg = os.path.join(work, "PKGB")
V.write_bytes(os.path.join(bpkg, "Src", "A.cpp"), b"int y = missing_symbol;\r\nint z = 0;\r\n")
VCP = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
       '<Configuration Name="Release|Win32" CharacterSet="1"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
       '<Files><File RelativePath="..\\Src\\A.cpp"/></Files></VisualStudioProject>')
V.write_bytes(os.path.join(bpkg, "Proj", "P.vcproj"), VCP.encode("cp949"))


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: missing_symbol 이 든 줄은 C2065. mode 가 two 면 원래 줄(괄호 없음)에서 C4999 도 낸다(수정이 그것만 없앤다)"""
    diags = []
    for no, line in enumerate(open(src_abs, encoding="cp949").read().split("\n"), 1):
        if "missing_symbol" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'missing_symbol': 선언되지 않은 식별자입니다."})
        if stat["mode"] == "two" and "= missing_symbol;" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C4999", "msg": "흉내 낸 두 번째 오류"})
    return True, diags, "\n".join("%s(%d): %s %s: %s" % (d["file"], d["line"], d["kind"], d["code"], d["msg"]) for d in diags)


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 효과 없는 고침(괄호만 씌운다)"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        code = body["messages"][-1]["content"].split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
        blocks = ["<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (l, l.replace("= missing_symbol;", "= (missing_symbol);"))
                  for l in code.split("\n") if "= missing_symbol;" in l]
        data = json.dumps({"choices": [{"message": {"content": "\n".join(blocks) or "NO_CHANGE"}}]}).encode()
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


srv = ThreadingHTTPServer(("127.0.0.1", 0), LLM)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"


def run_b(tag, limits=None):
    """흉내 낸 Windows 에서 끝까지 돌린다"""
    over = {"scope": "all", "to_cpp": "c++17"}
    if limits:
        sp = os.path.join(work, tag + "_server.json")
        with open(sp, "w", encoding="utf-8") as fh:
            json.dump({"limits": dict(limits, llm_gate=False)}, fh)
        over["server_config"] = sp
    ns = V._selftest_ns(os.path.join(work, tag), bpkg, url, **over)
    ctx = V._make_ctx(ns)
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        rows = [dict(r) for r in ctx.store.q("SELECT rule_id, line, status, note FROM issues WHERE path='Src/A.cpp'")]
        eds = [dict(r) for r in ctx.store.q("SELECT id, status, note FROM edits WHERE path='Src/A.cpp'")]
    finally:
        ctx.store.close()
        V._SINK.close()
    rd = lambda *p: open(os.path.join(ctx.run_dir, "out", *p), encoding="utf-8").read() if os.path.isfile(os.path.join(ctx.run_dir, "out", *p)) else ""
    chg = os.path.join(ctx.run_dir, "out", "changed", "Src", "A.cpp")
    return rows, eds, rd, (V.read_bytes(chg).decode("cp949") if os.path.isfile(chg) else "")


try:
    rows, eds, rd, txt = run_b("c1", {"llm_gate": False})
    be = rd("build_errors.md")
    check("C. 효과 없는 고침(괄호만)을 되돌림: 결과에 고친 글이 없고 수정 레코드는 기각(효과 없음)",
          "(missing_symbol)" not in txt and any(e["status"] == "rejected" and "효과 없음" in (e["note"] or "") for e in eds))
    check("C. 이슈는 수동 검토로 남고, 되돌렸다고 적음", any(r["rule_id"] == "R-T3-BUILD-ERR" and r["status"] == "manual"
                                                     and "같은 오류(C2065)" in (r["note"] or "") and "되돌림" in (r["note"] or "") for r in rows))
    check("C. build_errors.md 에 '효과 없어 되돌린 수정' 표", "## 효과 없어 되돌린 수정" in be)
    rows2, eds2, rd2, txt2 = run_b("c2", {"revert_ineffective": False})
    check("C. limits.revert_ineffective=false 면 되돌리지 않음(지금까지처럼 둠)",
          "(missing_symbol)" in txt2 and "효과 없어 되돌린 수정" not in rd2("build_errors.md"))
    stat["mode"] = "two"
    rows3, eds3, rd3, txt3 = run_b("d1", {"llm_gate": False})
    check("D. 되돌리면 다른 오류(C4999)가 다시 생기는 수정은 그대로 두고 사유를 적음",
          "(missing_symbol)" in txt3 and "## 효과가 없지만 그대로 둔 수정" in rd3("build_errors.md") and "새 오류(Src/A.cpp C4999)" in rd3("build_errors.md"))
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
    srv.shutdown()

check("판 0.17.6 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 6))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("통과  " if ok else "실패  ") + n)
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
