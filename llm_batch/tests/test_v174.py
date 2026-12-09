"""0.17.4: 2026-12-09 배열 -> 구조체 문제점 리뷰(실행 결과 수정 0건, sLLM 호출 2배·반영 0건)를 시험한다. 문서 101.
사용: python test_v174.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. "근거가 부족하면 임의로 구조체를 만들지 말라" 류는 도구의 기본 규칙과 같다: 근거가 확인된 대상은 바꾸고 부족한 대상만 보류
  B. "새 구조체를 만들지 않는다" 류는 새 정의를 만드는 변환(병렬 배열 묶음)만 막는다. 캐스팅 금지 조건을 읽는다
  C. 보류 사유가 성과 표의 보류 목록에 사유와 푸는 방법으로 나온다(후보 이름만이 아니다)
  D. 관계 근거가 없어 보류한 버퍼의 남은 자리는 sLLM 에 보내지 않는다
  E. sLLM 지침: 고치는 방법(기존 겹쳐 보기 → offsetof)을 정해 주고, 관계로 정한 구조체만 주며, 앞선 계산(커서)을 참고로 준다
  F. 배열 한 칸의 크기: 구조체 배열·2차원 char 배열의 칸을 펼쳐 item[2].필드 위치를 구하고 offsetof 로 바꾼다
  G. 같은 이름의 버퍼: 블록마다 따로 선언한 pBuff 는 하나로 분석하지 않고 보류한다. 블록 안 선언 하나뿐이면 그 선언을 쓴다
  H. 보고서: sLLM 에 맡긴 접근의 결과(반영 / NO_CHANGE / 기각 / 보류)와 보류 사유별 수
모델은 이 파일 안의 모의 서버다. 실제 sLLM·cl 로는 확인하지 않는다.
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

int ParseHold(const char* pBuf, char* name, char* qty)
{
    memcpy(name, pBuf + 4, 10);
    memcpy(qty, pBuf + 14, 6);
    return 20;
}

int ParseDecl(char* name, char* qty)
{
    char buf[sizeof(MSG_HDR)];
    ReadMsg(buf, sizeof(buf));
    memcpy(name, buf + 4, 10);
    memcpy(qty, buf + 14, 6);
    return 0;
}

int ParseList(char* cd, char* amt)
{
    char lb[sizeof(LIST_MSG)];
    ReadMsg(lb, sizeof(lb));
    memcpy(cd, lb + 22, 4);
    memcpy(amt, lb + 26, 6);
    return 0;
}

int ParseGrid(char* a, char* b)
{
    char gb[sizeof(GRID)];
    ReadMsg(gb, sizeof(gb));
    memcpy(a, gb + 20, 10);
    memcpy(b, gb + 30, 10);
    return 0;
}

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

int ParseInner(int k, char* name, char* qty)
{
    if (k)
    {
        char rb[sizeof(MSG_HDR)];
        ReadMsg(rb, sizeof(rb));
        memcpy(name, rb + 4, 10);
        memcpy(qty, rb + 14, 6);
    }
    return 0;
}

int ParseCur(int n, char* name, char* qty)
{
    char cb[sizeof(MSG_HDR)];
    int nPos = 0;
    ReadMsg(cb, sizeof(cb));
    memcpy(name, cb + 4, 10);
    memcpy(qty, cb + 14, 6);
    nPos = GetStart(n);
    nPos += 4;
    memcpy(name, cb + nPos, 10);
    return 0;
}

int ParseHoldCur(const char* hb, int n, char* name, char* qty)
{
    int nOff = GetStart(n);
    memcpy(name, hb + 4, 10);
    memcpy(qty, hb + 14, 6);
    memcpy(name, hb + nOff, 10);
    return 0;
}

int BuildList(char* pOut)
{
    char szLot[MAX_ITEM][11];
    char szItem[MAX_ITEM][11];
    int  i, nPos = 0;
    memset(szLot, ' ', sizeof(szLot));
    memset(szItem, ' ', sizeof(szItem));
    for (i = 0; i < MAX_ITEM; i++)
    {
        szLot[i][0] = 'L';
        szItem[i][0] = 'I';
    }
    for (i = 0; i < MAX_ITEM; i++)
    {
        memcpy(pOut + nPos, szLot[i], 10);
        nPos += 10;
        memcpy(pOut + nPos, szItem[i], 10);
        nPos += 10;
    }
    return nPos;
}
"""
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "Msg.h"), MSG_H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-BUF", "type": "buffer_fields"}, {"id": "REQ-REC", "type": "record_group"}]}
NXT = ["ParseHold", "ParseDecl", "ParseList", "ParseGrid", "ParseTwo", "ParseInner", "ParseCur", "ParseHoldCur", "BuildList", ""]
fb = lambda s, name: func(s, name, NXT[NXT.index(name) + 1])

# ---------------------------------------------------------------- A. 근거 원칙 조건
ra = run("a", pkg, request=dict(REQ, common=["근거가 부족하면 임의로 구조체를 만들지 말라"]))
sa = changed(ra, "Src/Proc.cpp")
check("A. 근거 원칙 조건을 읽음(읽지 못한 조건으로 보류하지 않음)",
      "근거가 확인된 대상만 바꾸고 부족한 대상은 보류(도구의 기본 규칙과 같음)" in ra["report"] and "읽지 못함" not in ra["report"])
check("A. 근거(선언 sizeof)가 있는 ParseDecl 은 바꿈", "offsetof(MSG_HDR, szName)" in fb(sa, "ParseDecl"))
check("A. 근거가 없는 ParseHold 는 보류(그대로)", "memcpy(name, pBuf + 4, 10);" in fb(sa or PROC, "ParseHold") and "offsetof" not in fb(sa, "ParseHold"))
check("A. 병렬 배열 묶음(이전에 처리하던 것)도 막지 않음", "struct BuildListRec" in sa)

# ---------------------------------------------------------------- B. 새 구조체 금지·캐스팅 금지
rb = run("b", pkg, request=dict(REQ, common=["새 구조체를 만들지 않는다"]))
sb = changed(rb, "Src/Proc.cpp")
check("B. 새 구조체 금지: 병렬 배열 묶음은 새 정의를 만들어 보류, 전문 버퍼(기존 정의)는 바꿈",
      "struct BuildListRec" not in sb and "offsetof(MSG_HDR, szName)" in fb(sb, "ParseDecl")
      and "구조체 정의를 새로 만들지 않음" in rb["report"])
class _C: pass
_c = _C(); _c.request = {"common": ["임의로 캐스팅하지 않고 확실하지 않으면 바꾸지 말고 주석은 그대로 둔다"]}
V._code_names, _old = (lambda ctx: set()), V._code_names
cb_ = V._req_conditions(_c)
V._code_names = _old
check("B. '말고'로 이은 절도 나눠 읽고, 캐스팅 금지·근거 원칙·주석을 모두 읽음",
      not cb_["unknown"] and cb_["no_cast"] and cb_["evidence"] and cb_["comment"])

# ---------------------------------------------------------------- C. 보류 사유
sec = ra["report"].split("### 배열 → 구조체 성과 구분", 1)[-1]
check("C. 성과 표의 보류 목록에 사유와 푸는 방법(구조체 이름을 적거나 struct 로 지정)이 나옴",
      "ParseHold() 버퍼 pBuf: 보류(관계 근거 없음)" in sec and "요청문에 구조체 이름(MSG_HDR)을 적거나" in sec and "보류 사유별 수:" in sec)

# ---------------------------------------------------------------- F. 배열 한 칸
check("F. 구조체 배열 필드의 칸(item[2].szCd)을 offsetof 로 바꿈",
      "offsetof(LIST_MSG, item[2].szCd)" in fb(sa, "ParseList") and "offsetof(LIST_MSG, item[2].szAmt)" in fb(sa, "ParseList"))
check("F. 2차원 char 배열의 칸(sz[2], sz[3])을 offsetof 로 바꿈",
      "offsetof(GRID, sz[2])" in fb(sa, "ParseGrid") and "offsetof(GRID, sz[3])" in fb(sa, "ParseGrid"))
check("F. 칸을 쓴 offsetof 를 분석기가 다시 읽음(경로에 [k])",
      (V._SX_OFFSETOF_RX.search("x + offsetof(LIST_MSG, item[2].szCd)") or re.match("", "")).group(2 if V._SX_OFFSETOF_RX.search("x + offsetof(LIST_MSG, item[2].szCd)") else 0) == "item[2].szCd")

# ---------------------------------------------------------------- G. 같은 이름 버퍼
V176 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 6)   # 0.17.6 부터는 선언별로 나눠 처리한다
check("G. 블록마다 따로 선언한 pBuff 는 하나로 섞어 분석하지 않음(0.17.4~0.17.5 보류, 0.17.6 부터 선언별)",
      ("offsetof" not in fb(sa, "ParseTwo") and "보류(같은 이름의 다른 버퍼): pBuff 가 이 함수에서 따로 2번 선언됨" in ra["report"]) if not V176 else
      (fb(sa, "ParseTwo").count("offsetof(MSG_HDR, szName)") == 1 and "memcpy(name, pBuff + 30, 10);" in fb(sa, "ParseTwo")))
check("G. 블록 안 선언이 하나뿐인 rb 는 그 선언(sizeof)으로 근거를 찾아 바꿈",
      "offsetof(MSG_HDR, szName)" in fb(sa, "ParseInner"))

# ---------------------------------------------------------------- D, E, H. sLLM
m = Mock(an(), lambda u: "NO_CHANGE")
try:
    rl = run("l", pkg, mock=m, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]})
finally:
    m.close()
edit_us = [u for u in m.users if "[요청 원문]" not in u and "[후보]" not in u]
check("D. 보류한 버퍼(hb)의 위치 모름 자리는 sLLM 에 보내지 않음(sLLM 대상 이슈 없음)",
      not [i for i in rl["issues"] if i["line"] == 86 and i["rule_id"] == "REQ-BUF" and "sLLM" in (i["title"] or "")]
      and "보류한 버퍼라" in rl["report"])
cur = [u for u in edit_us if "cb + nPos" in u]
g = cur[0] if cur else ""
check("E. 관계 근거가 있는 버퍼(cb)의 위치 모름 자리는 sLLM 에 보냄", bool(cur))
check("E. 고치는 방법: 겹쳐 보기 → offsetof 를 정해 주고 모든 방법을 막지 않음",
      "② 없으면 숫자 위치를" in g and "offsetof(구조체, 필드)" in g and "그 줄은 고치지 않는다(새 포인터나 캐스팅을 추가하지 않는다)" not in g)
check("E. 관계로 정한 구조체(MSG_HDR)만 줌(위치만 맞는 다른 구조체를 섞지 않음)",
      "MSG_HDR(크기 20)" in g and "LIST_MSG(크기" not in g and "GRID(크기" not in g)
check("E. 앞선 계산(커서를 정하고 올린 문장)을 참고로 줌",
      "앞선 계산(참고, 고치지 않음)" in g and "nPos += 4;" in g and "nPos = GetStart(n);" in g)
sec_l = rl["report"].split("### 배열 → 구조체 성과 구분", 1)[-1]
check("H. 보고서에 sLLM 에 맡긴 접근의 결과(맡김 / 반영 / NO_CHANGE / 기각 / 보류)",
      "sLLM 에 맡긴 접근의 결과(요청마다):" in sec_l and "| 요청 | 맡김 | 반영 | 고치지 않음(NO_CHANGE) | 기각 | 보류 |" in sec_l
      and re.search(r"\| REQ-BUF \| (\d+) \| 0 \| \1 \|", sec_l) is not None)

check("판 0.17.4 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 4))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("통과  " if ok else "실패  ") + n)
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
