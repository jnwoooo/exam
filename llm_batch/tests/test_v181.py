"""0.18.1: 반복 안의 접근을 배열 필드의 칸으로 바꾼다(2026-12-10 리뷰 C, D 의 반복 주소 검사). 문서 108.
사용: python test_v181.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 커서 반복(nPos += 20)으로 칸 70개(펼치기 상한 64 초과)의 배열을 읽는 접근을 offsetof(T, item[0].필드) + (i) * sizeof(칸) 으로 바꾼다
     (시작값·간격·횟수는 선언과 반복문에서 계산한다. 길이는 필드 크기와 같을 때만 sizeof 로, 칸 필드의 처음 일부면 주소만)
  B. 반복 변수 × 상수(sb + 2 + i * 20) 의 접근도 같은 식으로 바꾼다(반복 밖의 확정 접근과 함께)
  C. 증명하지 못하면 바꾸지 않고 사유를 적는다: 횟수가 배열을 넘음, continue 가 있음, 간격이 칸 크기와 다름, 요청이 cursor: replace 가 아님
  D. 바꾼 결과를 다시 읽어 반복 주소(시작 + 바퀴 × 간격)를 견준다(검사를 건너뛰지 않음): 바꾼 접근이 남아 있으면 검사를 통과한 것
  D. 보고서에 전문 버퍼 접근의 집계(변환 계획, 정상 유지, 불일치·보류, sLLM 에 맡김)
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



H = """#ifndef LST_H
#define LST_H
#include <string.h>
#pragma pack(push, 1)
typedef struct _ITEM
{
    char szCd[4];
    char szAmt[6];
    char szSpare[10];
} ITEM;
typedef struct _LISTMSG
{
    char szCnt[2];
    ITEM item[70];
} LISTMSG;
typedef struct _SMALL
{
    char szH[2];
    ITEM it[4];
} SMALL;
#pragma pack(pop)
#endif
"""
PROC = """#include "Lst.h"

int LoopCursor(char* pOut)
{
    char buf[sizeof(LISTMSG)];
    int  i, nPos = 2;
    ReadMsg(buf, sizeof(buf));
    for (i = 0; i < 70; i++)
    {
        memcpy(pOut, buf + nPos, 4);
        memcpy(pOut + 4, buf + nPos + 4, 6);
        memcpy(pOut + 10, buf + nPos + 10, 4);
        nPos += 20;
    }
    return 0;
}

int LoopIndex(char* pOut)
{
    char sb[sizeof(SMALL)];
    int  i;
    ReadMsg(sb, sizeof(sb));
    memcpy(pOut, sb, 2);
    for (i = 0; i < 4; i++)
    {
        memcpy(pOut + 2 + i * 10, sb + 2 + i * 20, 4);
        memcpy(pOut + 6 + i * 10, sb + 6 + i * 20, 6);
    }
    return 0;
}

int LoopOver(char* pOut)
{
    char ob[sizeof(LISTMSG)];
    int  i, nPos = 2;
    ReadMsg(ob, sizeof(ob));
    for (i = 0; i < 80; i++)
    {
        memcpy(pOut, ob + nPos, 4);
        memcpy(pOut + 4, ob + nPos + 4, 6);
        nPos += 20;
    }
    return 0;
}

int LoopCont(char* pOut, int k)
{
    char cb[sizeof(LISTMSG)];
    int  i, nPos = 2;
    ReadMsg(cb, sizeof(cb));
    for (i = 0; i < 70; i++)
    {
        if (k == i)
            continue;
        memcpy(pOut, cb + nPos, 4);
        memcpy(pOut + 4, cb + nPos + 4, 6);
        nPos += 20;
    }
    return 0;
}

int LoopStride(char* pOut)
{
    char tb[sizeof(LISTMSG)];
    int  i, nPos = 2;
    ReadMsg(tb, sizeof(tb));
    for (i = 0; i < 70; i++)
    {
        memcpy(pOut, tb + nPos, 4);
        memcpy(pOut + 4, tb + nPos + 4, 6);
        nPos += 18;
    }
    return 0;
}
"""
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "Lst.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
NXT = ["LoopCursor", "LoopIndex", "LoopOver", "LoopCont", "LoopStride", ""]
fb = lambda s, name: func(s, name, NXT[NXT.index(name) + 1])
ra = run("a", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace"}]})
sa = changed(ra, "Src/Proc.cpp")
lc = fb(sa, "LoopCursor")
check("A. 커서 반복: 칸 70개(펼치지 않은 배열)의 필드를 offsetof(T, item[0].필드) + (i) * sizeof(칸) 으로 바꿈",
      "memcpy(pOut, buf + offsetof(LISTMSG, item[0].szCd) + (i) * sizeof(((LISTMSG*)0)->item[0]), sizeof(((LISTMSG*)0)->item[0].szCd));" in lc
      and "memcpy(pOut + 4, buf + offsetof(LISTMSG, item[0].szAmt) + (i) * sizeof(((LISTMSG*)0)->item[0]), sizeof(((LISTMSG*)0)->item[0].szAmt));" in lc)
check("A. 칸 필드의 처음 일부(szSpare 10 중 4)는 주소만 바꾸고 길이 4 그대로",
      "memcpy(pOut + 10, buf + offsetof(LISTMSG, item[0].szSpare) + (i) * sizeof(((LISTMSG*)0)->item[0]), 4);" in lc)
check("A. 커서 증가문(nPos += 20)과 반복문은 그대로", "nPos += 20;" in lc and "for (i = 0; i < 70; i++)" in lc)
check("A. 보고서에 반복 주소(시작·간격)와 관계 근거를 적음",
      "반복 주소: item[0 + i] (시작 2 + i × 20)" in ra["scan"] and "- 관계 근거: 선언: buf[sizeof(LISTMSG)]" in ra["scan"])
li = fb(sa, "LoopIndex")
check("B. 반복 변수 × 상수(sb + 2 + i * 20)도 같은 식으로, 반복 밖의 확정 접근(szH)과 함께 바꿈",
      "sb + offsetof(SMALL, it[0].szCd) + (i) * sizeof(((SMALL*)0)->it[0])" in li and "sb + offsetof(SMALL, it[0].szAmt) + (i) * sizeof(((SMALL*)0)->it[0])" in li
      and "memcpy(pOut, sb, sizeof(((SMALL*)0)->szH));" in li)
check("C. 반복 횟수(80)가 배열(칸 70개)을 넘으면 바꾸지 않음",
      "offsetof" not in fb(sa or PROC, "LoopOver") and "반복 80번이 배열 item 의 칸 0부터 70개를 넘음" in ra["scan"])
check("C. 반복 몸에 continue 가 있으면 바꾸지 않음", "offsetof" not in fb(sa or PROC, "LoopCont") and "continue/break/goto/return" in ra["scan"])
check("C. 간격(18)이 칸 크기(20)와 다르면 바꾸지 않음", "offsetof" not in fb(sa or PROC, "LoopStride") and "간격 18바이트인 배열 필드가 없음" in ra["scan"])
rb = run("b", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]})
check("C. 요청이 cursor: replace 가 아니면(기본) 반복 주소는 바꾸지 않고 사유를 적음",
      "(i) * sizeof" not in changed(rb, "Src/Proc.cpp") and ("커서·반복 위치는 바꾸지 않는다(요청의 cursor: replace 로 바꿀 수 있음)" in rb["scan"] or "커서·반복 위치는 바꾸지 않는다(요청 파일의 cursor: replace" in rb["scan"]))   # (0.18.3) 안내 글이 바뀜
check("D. 바꾼 결과를 다시 읽어 반복 주소를 견준 검사를 통과(검사에 걸려 취소되지 않음)",
      "다시 읽은 접근" not in ra["scan"] + ra["report"] and "접근이 다름" not in ra["scan"] + ra["report"] and lc.count("(i) * sizeof") == 3)
V182 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 2)   # (0.18.2) 접근 집계는 최종 반영 상태로 센다(반영 / 반영 안 됨 / 정상 유지 / 불일치·보류 / sLLM)
sec = ra["report"].split("전문 버퍼 접근의 집계(%s" % ("최종 반영 상태" if V182 else "계획 단계"), 1)[-1][:800]
check("D. 보고서에 접근 집계(변환 계획 / 정상 유지 / 불일치·보류 / sLLM)를 요청마다 따로 적음(0.18.2 부터 최종 반영 상태)",
      ("| 요청 | 변환(계획) | 정상 유지 | 불일치·보류 | sLLM 에 맡김 |" in sec and re.search(r"\| REQ-BUF \| \d+ \| \d+ \| \d+ \| \d+ \|", sec) is not None) if not V182 else
      ("| 요청 | 반영 | 반영 안 됨 | 정상 유지 | 불일치·보류 | sLLM 에 맡김 |" in sec and re.search(r"\| REQ-BUF \| \d+ \| \d+ \| \d+ \| \d+ \| \d+ \|", sec) is not None))
check("판 0.18.1 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 1))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("통과  " if ok else "실패  ") + n)
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
