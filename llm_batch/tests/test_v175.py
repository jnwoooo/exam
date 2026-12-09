"""0.17.5: 2026-12-09 재요청 결과 리뷰(해결 가능 5건)를 시험한다. 문서 102.
사용: python test_v175.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. sizeof(배열[첨자]) 와 sizeof(변수.필드[첨자]) 를 계산해 커서·길이에 쓴다(배열 한 칸 크기)
  B. sLLM 참고 자료의 선언 줄이 그 변수의 줄이다(앞 줄의 다른 선언이 아니다). 줄에 그 이름이 없으면 넣지 않는다
  C. 보고 지시("미처리 사유를 기재해 달라", "필요한 문맥을 요청할 것")는 변환을 막지 않는다. 수정 금지·보고만은 지금처럼 보류
  D. 새로 선언하고 쓰지 않는 변수(기본 타입·포인터·구조체)를 넣은 sLLM 수정을 기각한다(클래스 객체는 보지 않는다)
  E. 구조 변환 보류는 수동 검토 목록의 따로 된 절에 나온다(같은 이름 버퍼 보류 포함). 재처리 목록에 빠진 까닭을 적는다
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

int ParseCell(char* a, char* b)
{
    char ab[sizeof(GRID)];
    char ac[4][10];
    GRID stG;
    int nPos = 0;
    ReadMsg(ab, sizeof(ab));
    nPos += sizeof(ac[0]);
    nPos += sizeof(ac[1]);
    memcpy(a, ab + nPos, sizeof(ac[2]));
    memcpy(b, ab + 30, sizeof(stG.sz[3]));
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

int ParseReq(int n, char* name, char* qty)
{
    char resBuff[64];
    char reqBuff[sizeof(MSG_HDR)];
    int nPos = 0;
    ReadMsg(reqBuff, sizeof(reqBuff));
    memcpy(name, reqBuff + 4, 10);
    memcpy(qty, reqBuff + 14, 6);
    nPos = GetStart(n);
    memcpy(name, reqBuff + nPos, 10);
    memcpy(resBuff, name, 10);
    return 0;
}
"""
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "Msg.h"), MSG_H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]}
NXT = ["ParseHold", "ParseDecl", "ParseCell", "ParseTwo", "ParseReq", ""]
fb = lambda s, name: func(s, name, NXT[NXT.index(name) + 1])

# ---------------------------------------------------------------- C. 보고 지시
ra = run("a", pkg, request=dict(REQ, common=["처리하지 못한 대상은 미처리 사유를 기재해 달라", "임의로 판단하지 말고 필요한 문맥을 요청할 것"]))
sa = changed(ra, "Src/Proc.cpp")
check("C. 보고 지시를 읽음(읽지 못한 조건으로 보류하지 않음)", "보고 지시:" in ra["report"] and "읽지 못함" not in ra["report"])
check("C. 보고 지시가 있어도 근거가 있는 ParseDecl 은 바꿈", "offsetof(MSG_HDR, szName)" in fb(sa, "ParseDecl"))
rc = run("c", pkg, request=dict(REQ, common=["배열을 직접 수정하지 말고 결과만 보고한다"]))
check("C. 수정 금지·보고만은 지금처럼 보류(바꾸지 않음)", not changed(rc, "Src/Proc.cpp") and "읽지 못함" in rc["report"])

# ---------------------------------------------------------------- A. 배열 한 칸
cell_rows = [l for l in ra["scan"].splitlines() if "ParseCell" in l or "GRID.sz[" in l or "`sz[" in l]
check("A. sizeof(ac[2])·커서 nPos(sizeof(ac[0])+sizeof(ac[1]))를 계산해 위치 20·길이 10 = GRID.sz[2] 로 확정",
      "nPos" in fb(PROC, "ParseCell") and re.search(r"\| 2[89] \| 읽기 \| 20 \| 10 \|", ra["scan"]) is not None)
check("A. sizeof(stG.sz[3]) 를 10 으로 계산해 위치 30·길이 10 을 GRID.sz[3] 로 바꿈",
      "offsetof(GRID, sz[3])" in fb(sa, "ParseCell"))
V._code_names, _old = (lambda ctx: set()), V._code_names
V._code_names = _old

# ---------------------------------------------------------------- D. 쓰지 않는 새 변수
UND = getattr(V, "_unused_new_decl", lambda code, n: None)   # 0.17.4 이하에는 없다
check("D. 선언만 하고 쓰지 않는 기본 타입·포인터·구조체 변수를 찾음",
      UND("    int nTmp = 0;\n    strcpy(a, b);", "nTmp") and UND("    MSG_HDR *pH = (MSG_HDR*)buf;", "pH"))
check("D. 쓰는 변수, 클래스 객체(CSingleLock), for 머리의 변수는 기각하지 않음",
      UND("    char szBuf[10];\n    strcpy_s(szBuf, 10, b);", "szBuf") is False
      and UND("    CSingleLock lock(&m_cs, TRUE);", "lock") is False
      and UND("    for (int i = 0; i < 3; i++) x[i] = 0;", "i") is False)
check("D. 설정 limits.unused_decl_check 기본 켬", V.DEFAULT_SERVER["limits"].get("unused_decl_check") is True)

# ---------------------------------------------------------------- E. 수동 검토·재처리 목록
def outf(r, name):
    p = os.path.join(r["run"], "out", name)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""
mr = outf(ra, "manual_review.md")
sec = mr.split("## 보류: 구조 변환의 근거나 조건이 부족해", 1)[-1].split("\n## ", 1)[0] if "## 보류: 구조 변환의 근거나 조건이 부족해" in mr else ""
check("E. 관계 근거 없음 보류(ParseHold)가 구조 변환 보류 절에 나옴(안전성 보류 절이 아님)",
      "ParseHold" in sec and "요청문에 구조체 이름(MSG_HDR)을 적거나" in sec and "## 보류: 안전성을 증명하지 못해" not in mr)
V176 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 6)   # 0.17.6 부터는 선언별로 나눠 처리한다(근거 없는 쪽만 남는다)
check("E. 같은 이름 버퍼(ParseTwo pBuff)의 남은 접근도 수동 검토 목록에 나옴",
      ("ParseTwo" in sec and "보류(같은 이름의 다른 버퍼)" in sec) if not V176 else ("pBuff(44줄 선언)" in mr and "ParseTwo" in mr))
check("E. 같은 이름 버퍼의 선언 줄이 실제 선언 줄(37, 44)",
      ("따로 2번 선언됨(줄 37, 44)" in sec) if not V176 else ("선언별 (37줄 선언)" in ra["scan"] and "선언별 (44줄 선언)" in ra["scan"]))
check("E. 재처리 목록에 구조 변환 보류가 빠진 까닭과 볼 곳을 적음", "구조 변환 보류" in outf(ra, "retry_list.md") and "manual_review.md" in outf(ra, "retry_list.md"))

# ---------------------------------------------------------------- B. 참고 자료의 선언 줄
m = Mock(an(), lambda u: "NO_CHANGE")
try:
    rl = run("l", pkg, mock=m, request=REQ)
finally:
    m.close()
cur = [u for u in m.users if "reqBuff + nPos" in u and "앞선 계산(참고, 고치지 않음)" in u]
ref = cur[0].split("앞선 계산(참고, 고치지 않음):", 1)[1].split(". 고치는 방법", 1)[0] if cur else ""
check("B. reqBuff 의 참고 자료에 reqBuff 선언 줄(char reqBuff[sizeof(MSG_HDR)];)이 들어감", "char reqBuff[sizeof(MSG_HDR)];" in ref)
check("B. 앞 줄의 다른 선언(resBuff)은 참고 자료에 들어가지 않음", bool(ref) and "resBuff" not in ref and "nPos = GetStart(n);" in ref)

check("판 0.17.5 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 5))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("통과  " if ok else "실패  ") + n)
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
