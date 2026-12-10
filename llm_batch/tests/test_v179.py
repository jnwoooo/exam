"""0.17.9: 선언 누락·선언별 처리와 구조 분석 보고서의 최종 상태를 시험한다(2026-12-10 리뷰 A, D). 문서 106.
사용: python test_v179.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 선언이 아닌 문장(return pBuff;, delete pBuff;)이 많아도 함수 안의 실제 선언을 끝까지 모두 찾는다(개수로 끊지 않음)
  A. 같은 이름의 선언을 모두 찾아 선언마다 따로 분석한다(한 선언의 타입·크기로 다른 블록을 분석하지 않음)
  A. 선언을 정하지 못한 접근만 보류하고, 정한 접근은 선언별로 처리한다
  D. struct_scan.md 를 끝(S9)에 최종 반영 상태로 다시 쓴다: 선언 인식, 집계, 계획했지만 반영되지 않은 변환은 '반영 안 됨'
모델은 쓰지 않는다. 실제 cl 로는 확인하지 않는다.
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
RETS = """    if (k == 0) return pBuff;\n    if (k == 1) return pBuff;\n    if (k == 2) return pBuff;\n    if (k == 3) return pBuff;\n    if (k == 4) return pBuff;\n    if (k == 5) return pBuff;\n    if (k == 6) return pBuff;\n    if (k == 7) return pBuff;\n    if (k == 8) return pBuff;\n    if (k == 9) return pBuff;\n    if (k == 10) return pBuff;\n    if (k == 11) return pBuff;\n    if (k == 12) return pBuff;\n    if (k == 13) return pBuff;\n    if (k == 14) return pBuff;\n    if (k == 15) return pBuff;\n    if (k == 16) return pBuff;\n    if (k == 17) return pBuff;\n    if (k == 18) return pBuff;\n    if (k == 19) return pBuff;\n    if (k == 20) return pBuff;\n    if (k == 21) return pBuff;\n    if (k == 22) return pBuff;\n    if (k == 23) return pBuff;\n    if (k == 24) return pBuff;\n    if (k == 25) return pBuff;\n    if (k == 26) return pBuff;\n    if (k == 27) return pBuff;\n    if (k == 28) return pBuff;\n    if (k == 29) return pBuff;\n    if (k == 30) return pBuff;\n    if (k == 31) return pBuff;\n    if (k == 32) return pBuff;\n    if (k == 33) return pBuff;\n    if (k == 34) return pBuff;\n    if (k == 35) return pBuff;\n    if (k == 36) return pBuff;\n    if (k == 37) return pBuff;\n    if (k == 38) return pBuff;\n    if (k == 39) return pBuff;\n    if (k == 40) return pBuff;\n    if (k == 41) return pBuff;\n    if (k == 42) return pBuff;\n    if (k == 43) return pBuff;\n    if (k == 44) return pBuff;"""
PROC = """#include "Msg.h"

char* ParseMany(int k, char* name, char* qty)
{
    char* pBuff = name;
%s
    if (k == 100)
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
    return name;
}

int ParseDecl(char* name, char* qty)
{
    char buf[sizeof(MSG_HDR)];
    ReadMsg(buf, sizeof(buf));
    memcpy(name, buf + 4, 10);
    memcpy(qty, buf + 14, 6);
    return 0;
}

int BuildList(char* pOut)
{
    char szLot[4][11];
    char szItem[4][11];
    int  i, nPos = 0;
    memset(szLot, ' ', sizeof(szLot));
    memset(szItem, ' ', sizeof(szItem));
    for (i = 0; i < 4; i++)
    {
        memcpy(pOut + nPos, szLot[i], 10);
        nPos += 10;
        memcpy(pOut + nPos, szItem[i], 10);
        nPos += 10;
    }
    return nPos;
}
""" % RETS
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "Msg.h"), MSG_H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-BUF", "type": "buffer_fields"}, {"id": "REQ-REC", "type": "record_group"}]}
NXT = ["ParseMany", "ParseDecl", "BuildList", ""]
fb = lambda s, name: func(s, name, NXT[NXT.index(name) + 1])
L0 = PROC.split("\n")
dline = lambda txt, nth=0: [i + 1 for i, l in enumerate(L0) if txt in l][nth]

ra = run("a", pkg, request=REQ)
sa = changed(ra, "Src/Proc.cpp")
many = sa.split("char* ParseMany(", 1)[-1].split("int ParseDecl(", 1)[0] if "char* ParseMany(" in sa else ""   # char* 를 돌려주는 함수
check("A. return pBuff; 45곳 뒤의 블록 선언 2개까지 선언 3개를 모두 찾음(선언 인식)",
      "- 선언 인식: %d줄 `char* pBuff = name`; %d줄 `char pBuff[sizeof(MSG_HDR)]`; %d줄 `char pBuff[64]`"
      % (dline("char* pBuff = name;"), dline("char pBuff[sizeof(MSG_HDR)];"), dline("char pBuff[64];")) in ra["scan"])
check("A. sizeof(MSG_HDR) 로 선언한 블록의 접근만 offsetof 로 바꿈(다른 선언의 타입·크기를 섞지 않음)",
      many.count("offsetof(MSG_HDR, szName)") == 1 and "memcpy(name, pBuff + 30, 10);" in many and "memcpy(qty, pBuff + 40, 6);" in many)
check("A. 선언별 처리 결과를 보고서에 적음",
      "선언별 (%d줄 선언): 숫자 위치를 offsetof" % dline("char pBuff[sizeof(MSG_HDR)];") in ra["scan"]
      and "선언별 (%d줄 선언): 바꾸지 않음" % dline("char pBuff[64];") in ra["scan"])
check("D. struct_scan.md 는 최종 반영 상태로 다시 씀(상태 줄, 집계)",
      "- 상태: 최종 반영 상태(S9" in ra["scan"] and "- 집계: 반영 2 / 반영 안 됨 0 / 정상 유지" in ra["scan"])
check("D. 묶음 결과도 최종 반영 상태로 적음", "바꿈(반영됨: 수정" in ra["scan"])

# ---------------------------------------------------------------- D. 계획했지만 반영되지 않은 변환
ctxp = V._make_ctx(V._selftest_ns(os.path.join(work, "p"), pkg, "", from_vs="2010", no_compile=True, compat_llm=1, no_llm=True,
                                  request=os.path.join(work, "a_req.json")))
try:
    V.run_pipeline(ctxp, ["S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7"])
    e1 = ctxp.store.q("SELECT id FROM edits WHERE origin='request' AND ref='REQ-BUF' AND after LIKE '%szName%' ORDER BY start")
    g1 = [g for c in ctxp.store.get_meta("contracts", []) if c.get("type") == "record_group" for g in (c.get("sx") or {}).get("groups") or []]
    ids = [x["id"] for x in e1[-2:]]                         # ParseDecl 의 szName 접근: 위치 식과 길이 식 수정 둘 다
    if g1:
        ids.append(g1[0]["edit_ids"][-1])
    for i in ids:
        ctxp.store.x("UPDATE edits SET status='rejected', note='시험: 검증에서 빠짐' WHERE id=?", (i,))
    ctxp.store.commit()
    V.run_pipeline(ctxp, ["S8", "S9"])
    runp = ctxp.run_dir
finally:
    ctxp.store.close()
    V._SINK.close()
scan_p = open(os.path.join(runp, "out", "struct_scan.md"), encoding="utf-8").read()
check("D. 빠진 변환은 성공으로 세지 않고 '변환 후보였으나 반영 안 됨(사유)' 으로 적음",
      "변환 후보였으나 반영 안 됨(rejected: 시험: 검증에서 빠짐)" in scan_p and "반영 안 됨 1" in scan_p)
check("D. 수정 일부가 빠진 묶음은 '바꿈 후보였으나 반영 안 됨' 으로 적음", "바꿈 후보였으나 반영 안 됨(수정" in scan_p)

check("판 0.17.9 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 9))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("통과  " if ok else "실패  ") + n)
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
