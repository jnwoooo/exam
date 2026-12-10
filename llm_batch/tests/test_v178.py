"""0.17.8: 문자열 안전 판단(서식의 폭과 정밀도, 0 으로 지우기의 순서)을 시험한다. 문서 105.
사용: python test_v178.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. printf 류의 %Ns 의 N 은 최소 출력 폭이라 문자열을 끝까지 읽는다(읽는 상한 아님). 상한은 정밀도 %.Ns, %.*s 뿐이다
  B. scanf 류의 %Ns 의 N 은 읽어 쓸 최대 글자 수(N+1 바이트)다
  C. 읽기 뒤에 있는 0 으로 지우기는 앞선 읽기의 칸 안 NUL 근거가 아니다. 읽기 앞에 있으면 근거다
  D. 조건(if) 안의 NUL 쓰기는 늘 실행된다고 볼 수 없어 근거로 쓰지 않는다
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



H = """#ifndef FMT_H
#define FMT_H
#include <string.h>
#include <stdio.h>
#define MAX_ROW 4
#endif
"""
PROC = """#include "Fmt.h"

int FmtWidth(const char* pSrc, char* pOut)
{
    char szA[MAX_ROW][4];
    char szB[MAX_ROW][3];
    int  i, n = 0;
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szA[i], pSrc + i * 7, 4);
        memcpy(szB[i], pSrc + i * 7 + 4, 3);
    }
    for (i = 0; i < MAX_ROW; i++)
        n += sprintf(pOut + n, "%4s%3.3s", szA[i], szB[i]);
    return n;
}

int FmtPrec(const char* pSrc, char* pOut)
{
    char szP[MAX_ROW][4];
    char szQ[MAX_ROW][3];
    int  i, n = 0;
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szP[i], pSrc + i * 7, 4);
        memcpy(szQ[i], pSrc + i * 7 + 4, 3);
    }
    for (i = 0; i < MAX_ROW; i++)
        n += sprintf(pOut + n, "%10.4s%.*s", szP[i], 3, szQ[i]);
    return n;
}

int FmtStar(const char* pSrc, char* pOut, int w)
{
    char szS[MAX_ROW][4];
    char szT[MAX_ROW][3];
    int  i, n = 0;
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szS[i], pSrc + i * 7, 4);
        memcpy(szT[i], pSrc + i * 7 + 4, 3);
    }
    for (i = 0; i < MAX_ROW; i++)
        n += sprintf(pOut + n, "%*s%.3s", w, szS[i], szT[i]);
    return n;
}

int ScanW(const char* pSrc)
{
    char szU[MAX_ROW][4];
    char szV[MAX_ROW][9];
    int  i;
    for (i = 0; i < MAX_ROW; i++)
    {
        sscanf(pSrc + i * 20, "%3s %8s", szU[i], szV[i]);
    }
    return (int)strlen(szU[0]) + (int)strlen(szV[0]);
}

int ScanOver(const char* pSrc)
{
    char szW[MAX_ROW][4];
    char szX[MAX_ROW][9];
    int  i;
    for (i = 0; i < MAX_ROW; i++)
    {
        sscanf(pSrc + i * 20, "%4s %8s", szW[i], szX[i]);
    }
    return 0;
}

int ZeroLate(const char* pSrc)
{
    char szC[MAX_ROW][8];
    char szD[MAX_ROW][2];
    int  i, n = 0;
    for (i = 0; i < MAX_ROW; i++)
        n += (int)strlen(szC[i]) + szD[i][0];
    memset(szC, 0, sizeof(szC));
    memset(szD, 0, sizeof(szD));
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szC[i], pSrc + i * 7, 5);
        memcpy(szD[i], pSrc + i * 7 + 5, 2);
    }
    return n;
}

int ZeroEarly(const char* pSrc)
{
    char szE[MAX_ROW][8];
    char szF[MAX_ROW][2];
    int  i, n = 0;
    memset(szE, 0, sizeof(szE));
    memset(szF, 0, sizeof(szF));
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szE[i], pSrc + i * 7, 5);
        memcpy(szF[i], pSrc + i * 7 + 5, 2);
    }
    for (i = 0; i < MAX_ROW; i++)
        n += (int)strlen(szE[i]) + szF[i][0];
    return n;
}

int NulCond(const char* pSrc, int bOk)
{
    char szG[MAX_ROW][8];
    char szH[MAX_ROW][2];
    int  i, n = 0;
    for (i = 0; i < MAX_ROW; i++)
    {
        if (bOk)
            strcpy(szG[i], "ABC");
        szH[i][0] = pSrc[i];
    }
    for (i = 0; i < MAX_ROW; i++)
        n += (int)strlen(szG[i]) + szH[i][0];
    return n;
}

int NulAlways(const char* pSrc)
{
    char szJ[MAX_ROW][8];
    char szK[MAX_ROW][2];
    int  i, n = 0;
    for (i = 0; i < MAX_ROW; i++)
    {
        strcpy(szJ[i], "ABC");
        szK[i][0] = pSrc[i];
    }
    for (i = 0; i < MAX_ROW; i++)
        n += (int)strlen(szJ[i]) + szK[i][0];
    return n;
}
"""
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "Fmt.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-REC", "type": "record_group"}]}
ra = run("a", pkg, request=REQ)
sa = changed(ra, "Src/Proc.cpp")
txt = ra["report"] + ra["manual"]
conv = getattr(V, "_sx_fmt_convs")("%4s|%.4s|%10.4s|%.*s|%*s")
check("A. 서식 해석: %4s 는 폭 4·정밀도 없음, %.4s 는 정밀도 4, %10.4s 는 폭 10·정밀도 4, '*' 는 인자 자리",
      conv == [("s", 4, None), ("s", None, 4), ("s", 10, 4), ("*", None, None), ("s", None, "*"), ("*", None, None), ("s", "*", None)])
check("A. sprintf 의 %4s 로 NUL 없는 4바이트 칸을 읽으면 끝까지 읽으므로 묶음 보류",
      "struct FmtWidthRec" not in sa and "szA[i] 은 한 칸 4바이트인데 sprintf(인자 3)(%4s: 폭은 최소 출력 폭이라 읽는 상한이 아님) 이(가) 문자열 끝(NUL)까지 길이 제한 없이 읽음" in txt)
check("A. 정밀도로 칸 안까지만 읽으면(%10.4s, %.*s 에 3) 막지 않음", "struct FmtPrecRec" in sa)
check("A. %*s(폭을 인자로)도 읽는 상한이 아니므로 보류", "struct FmtStarRec" not in sa)
check("B. sscanf 의 %3s 는 4바이트 칸에 4바이트(NUL 포함)를 써서 칸 안: 바꿈", "struct ScanWRec" in sa)
check("B. sscanf 의 %4s 는 4바이트 칸에 5바이트를 써서 보류", "struct ScanOverRec" not in sa and "sscanf(인자 3)(%4s) 이(가) 5바이트를 씀" in txt)
check("C. 읽기 뒤의 0 으로 지우기는 앞선 strlen 의 근거가 아님: 보류",
      "struct ZeroLateRec" not in sa and "0 으로 지우기·NUL 쓰기가 읽기 뒤에 있거나 조건 안에 있음" in txt)
check("C. 읽기 앞의 0 으로 지우기 + 칸보다 짧은 쓰기는 근거: 바꿈", "struct ZeroEarlyRec" in sa)
check("D. if 안의 strcpy 는 늘 실행된다고 볼 수 없어 근거가 아님: 보류", "struct NulCondRec" not in sa)
check("D. 조건 없는 strcpy 뒤의 strlen 은 바꿈", "struct NulAlwaysRec" in sa)

check("판 0.17.8 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 8))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("통과  " if ok else "실패  ") + n)
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
