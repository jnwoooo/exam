"""0.18.0: 관계 근거가 확인된 구조체로 확인된 접근만 바꾼다(2026-12-10 리뷰 B). 문서 107.
사용: python test_v180.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 배치가 다 맞지 않아도(필드 경계와 어긋나는 접근이 있어도) 관계 근거(선언 sizeof)가 있는 구조체 하나면 맞는 접근은 바꾸고 어긋나는 접근은 사유와 함께 둔다
  B. 필드의 시작에서 필드 안까지만 복사(spare 100 중 4바이트)는 주소만 offsetof 로 바꾸고 길이는 그대로 둔다
  C. 관계 근거가 없으면 위치가 비슷해도 연결하지 않는다
  D. 선언별로 나눈 버퍼는 그 선언이 보이는 자리의 근거만 쓴다(다른 블록의 같은 이름 버퍼의 복사를 근거로 쓰지 않음)
  E. 필드 단위 복사의 근거: 목적지 필드 경로에 배열 칸이 있어도(stL.item[1].szCd) 실제 타입·필드로 확인한다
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



H = """#ifndef REC_H
#define REC_H
#include <string.h>
#pragma pack(push, 1)
typedef struct _REC
{
    char szId[4];
    char szName[10];
    char szSpare[100];
} REC;
typedef struct _ITEM
{
    char szCd[4];
    char szAmt[6];
} ITEM;
typedef struct _LIST
{
    char szCnt[2];
    ITEM item[3];
} LIST;
#pragma pack(pop)
#endif
"""
PROC = """#include "Rec.h"

int PartRel(char* id, char* name, char* x, char* y)
{
    char buf[sizeof(REC)];
    ReadMsg(buf, sizeof(buf));
    memcpy(id, buf, 4);
    memcpy(name, buf + 4, 10);
    memcpy(x, buf + 14, 4);
    memcpy(y, buf + 20, 3);
    return 0;
}

int PartNoRel(const char* pBuf, char* id, char* name, char* x, char* y)
{
    memcpy(id, pBuf, 4);
    memcpy(name, pBuf + 4, 10);
    memcpy(x, pBuf + 14, 4);
    memcpy(y, pBuf + 20, 3);
    return 0;
}

int ScopeRel(int k, char* id, char* name)
{
    REC stRec;
    if (k)
    {
        char pB[64];
        ReadMsg(pB, sizeof(pB));
        memcpy(id, pB, 4);
        memcpy(name, pB + 4, 10);
    }
    else
    {
        char pB[sizeof(REC)];
        memcpy(pB, &stRec, sizeof(REC));
        memcpy(id, pB, 4);
        memcpy(name, pB + 4, 10);
    }
    return 0;
}

int FieldPath(const char* pBuf)
{
    LIST stL;
    memcpy(stL.item[1].szCd, pBuf + 12, 4);
    memcpy(stL.item[1].szAmt, pBuf + 16, 6);
    return 0;
}
"""
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "Rec.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]}
NXT = ["PartRel", "PartNoRel", "ScopeRel", "FieldPath", ""]
fb = lambda s, name: func(s, name, NXT[NXT.index(name) + 1])
ra = run("a", pkg, request=REQ)
sa = changed(ra, "Src/Proc.cpp")
pr = fb(sa, "PartRel")
check("A. 관계 근거(선언 sizeof(REC))가 있으면 어긋나는 접근이 있어도 맞는 접근(szName)은 바꿈",
      "memcpy(name, buf + offsetof(REC, szName), sizeof(((REC*)0)->szName));" in pr)
check("A. 필드 경계와 어긋나는 접근(위치 20, 길이 3)은 사유와 함께 그대로", "memcpy(y, buf + 20, 3);" in pr
      and re.search(r"\| \d+ \| 읽기 \| 20 \| 3 \|[^\n]*필드의 경계와 다름", ra["scan"]) is not None)
check("A. 관계 근거와 '배치가 모두 맞지는 않음' 을 보고서에 적음", "- 관계 근거: 선언: buf[sizeof(REC)] (배치가 모두 맞지는 않음" in ra["scan"])
check("B. spare 100 중 처음 4바이트 복사는 주소만 바꾸고 길이 4 는 그대로", "memcpy(x, buf + offsetof(REC, szSpare), 4);" in pr
      and "주소만 바꿈: 필드 szSpare(100바이트)의 처음 4바이트, 길이는 그대로" in ra["scan"])
check("C. 관계 근거가 없으면(인자 버퍼, 캐스팅·복사 없음) 연결하지 않음", "offsetof" not in fb(sa or PROC, "PartNoRel"))
sr = fb(sa, "ScopeRel")
check("D. 다른 블록(sizeof(REC) 선언 + 구조체 복사)의 근거로 64바이트 pB 를 바꾸지 않음",
      "memcpy(name, pB + 4, 10);\n    }\n    else" in sr)
check("D. 근거가 있는 블록의 pB 는 바꿈", sr.count("offsetof(REC, szName)") == 1)
check("E. 목적지 경로에 배열 칸이 있는 필드 단위 복사(stL.item[1].szCd/szAmt)를 근거로 바꿈",
      "offsetof(LIST, item[1].szCd)" in fb(sa, "FieldPath") and "offsetof(LIST, item[1].szAmt)" in fb(sa, "FieldPath"))
check("판 0.18.0 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 0))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("통과  " if ok else "실패  ") + n)
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
