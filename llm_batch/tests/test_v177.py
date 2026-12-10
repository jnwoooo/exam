"""0.17.7: 2026-12-10 날짜 처리 회귀 리뷰(병렬 배열 묶음)를 시험한다. 문서 104.
사용: python test_v177.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 한 칸(19바이트)을 넘겨받은 함수를 따라가(GetData -> charToDate) 문자열 끝까지 최대 25바이트를 읽는 것을 찾아 묶음을 보류한다
  B. 한 칸 안에서만 쓰는 묶음(첫 1바이트 검사, 정확히 한 칸 복사, NUL 을 쓰고 읽음)은 막지 않는다
  C. 한 칸보다 긴 고정 길이 복사(사용자 함수 안 memcpy 25), 포인터 보관(전역에 담음)은 보류한다
  D. 사후 검토가 지적한 요청 수정: 코드로 위험이 확인되면 그 묶음의 수정(선언·초기화·사용처)을 함께 빼고, 확인되지 않으면 두고 의견만 남긴다
  E. record_group 의 최종 계약 검사: 병합·검증 뒤 묶음의 수정이 전부 남았는지, 같은 레코드·필드를 칸 안에서 쓰는지 본다(절대 위치는 견주지 않는다)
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



DATE_H = """#ifndef DATE_H
#define DATE_H
#include <string.h>
#define MAX_ROW 4
char* g_keep;
int charToDate(const char* pSrc, char* pOut);
const char* GetData(const char* pVal, int nKind);
int IsYes(const char* p);
int CopyCode(char* pDst, const char* pSrc);
int CopyLong(char* pDst, const char* pSrc);
void Keep(char* p);
int Lv1(char* pDst, const char* p);
#endif
"""
UTIL = """#include "Date.h"

int charToDate(const char* pSrc, char* pOut)
{
    char szTmp[26];
    strncpy(szTmp, pSrc, 25);
    szTmp[25] = 0;
    memcpy(pOut, szTmp, 8);
    return 0;
}

const char* GetData(const char* pVal, int nKind)
{
    char szOut[9];
    if (nKind == 5)
        charToDate(pVal, szOut);
    return pVal;
}

int IsYes(const char* p)
{
    return p[0] == 'Y';
}

int CopyCode(char* pDst, const char* pSrc)
{
    memcpy(pDst, pSrc, 5);
    return 5;
}

int CopyLong(char* pDst, const char* pSrc)
{
    memcpy(pDst, pSrc, 25);
    return 25;
}

void Keep(char* p)
{
    g_keep = p;
}

int Lv5(char* pDst, const char* p)
{
    memcpy(pDst, p, 25);
    return 0;
}

int Lv4(char* pDst, const char* p)
{
    return Lv5(pDst, p);
}

int Lv3(char* pDst, const char* p)
{
    return Lv4(pDst, p);
}

int Lv2(char* pDst, const char* p)
{
    return Lv3(pDst, p);
}

int Lv1(char* pDst, const char* p)
{
    return Lv2(pDst, p);
}
"""
PROC = """#include "Date.h"

int BuildDate(const char* pSrc, char* pOut)
{
    char szDate[MAX_ROW][19];
    char szName[MAX_ROW][11];
    int  i;
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szDate[i], pSrc + i * 30, 19);
        memcpy(szName[i], pSrc + i * 30 + 19, 11);
    }
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(pOut + i * 8, GetData(szDate[i], 5), 8);
        memcpy(pOut + 40 + i * 11, szName[i], 11);
    }
    return 0;
}

int BuildSafe(const char* pSrc, char* pOut)
{
    char szFlag[MAX_ROW][2];
    char szCode[MAX_ROW][5];
    char szNm[MAX_ROW][12];
    int  i, n = 0;
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szFlag[i], pSrc + i * 7, 2);
        memcpy(szCode[i], pSrc + i * 7 + 2, 5);
        strcpy(szNm[i], "NAME");
    }
    for (i = 0; i < MAX_ROW; i++)
    {
        if (IsYes(szFlag[i]))
            n += CopyCode(pOut + i * 5, szCode[i]);
        if (szFlag[i][0] == 'N')
            n += (int)strlen(szNm[i]);
    }
    return n;
}

int BuildLong(const char* pSrc, char* pOut)
{
    char szA[MAX_ROW][20];
    char szB[MAX_ROW][6];
    int  i;
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szA[i], pSrc + i * 26, 20);
        memcpy(szB[i], pSrc + i * 26 + 20, 6);
    }
    for (i = 0; i < MAX_ROW; i++)
    {
        CopyLong(pOut + i * 25, szA[i]);
        memcpy(pOut + 100 + i * 6, szB[i], 6);
    }
    return 0;
}

int BuildChain(const char* pSrc, char* pOut)
{
    char szE[MAX_ROW][20];
    char szF[MAX_ROW][6];
    int  i;
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szE[i], pSrc + i * 26, 20);
        memcpy(szF[i], pSrc + i * 26 + 20, 6);
    }
    for (i = 0; i < MAX_ROW; i++)
    {
        Lv1(pOut + i * 25, szE[i]);
        memcpy(pOut + 100 + i * 6, szF[i], 6);
    }
    return 0;
}

int BuildKeep(const char* pSrc)
{
    char szK[MAX_ROW][8];
    char szV[MAX_ROW][4];
    int  i;
    for (i = 0; i < MAX_ROW; i++)
    {
        memcpy(szK[i], pSrc + i * 12, 8);
        memcpy(szV[i], pSrc + i * 12 + 8, 4);
        Keep(szK[i]);
    }
    return 0;
}
"""
pkg = os.path.join(work, "PKG")
V.write_bytes(os.path.join(pkg, "Src", "Date.h"), DATE_H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Util.cpp"), UTIL.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-REC", "type": "record_group"}]}
NXT = ["BuildDate", "BuildSafe", "BuildLong", "BuildChain", "BuildKeep", ""]
fb = lambda s, name: func(s, name, NXT[NXT.index(name) + 1])

ra = run("a", pkg, request=REQ)
sa = changed(ra, "Src/Proc.cpp")
check("A. 19바이트 칸 -> GetData -> charToDate 의 strncpy(최대 25바이트, 문자열 끝까지)를 따라가 묶음을 보류(바꾸지 않음)",
      "struct BuildDateRec" not in sa and "szDate[MAX_ROW][19]" in (fb(sa, "BuildDate") or fb(PROC, "BuildDate")))
check("A. 보류 사유에 경로와 크기를 적음",
      "GetData(인자 1) > GetData: charToDate(인자 1) > charToDate: strncpy(인자 2)" in ra["report"] + ra["manual"] and "한 칸 19바이트" in ra["report"] + ra["manual"]
      and "최대 25바이트" in ra["report"] + ra["manual"])
check("B. 한 칸 안에서만 쓰는 묶음(IsYes 첫 1바이트, CopyCode 5바이트, strcpy 뒤 strlen)은 바꿈",
      "struct BuildSafeRec" in sa and "stRec[i].szFlag" in fb(sa, "BuildSafe"))
check("C. 사용자 함수 안에서 한 칸(20)보다 긴 25바이트를 복사하면 보류", "struct BuildLongRec" not in sa and "CopyLong(인자 2) > CopyLong: memcpy(인자 2)" in ra["report"] + ra["manual"])
check("C. 포인터를 전역에 담으면(보관) 보류", "struct BuildKeepRec" not in sa and "포인터를 보관함" in ra["report"] + ra["manual"])

check("A. 따라가는 깊이(4)를 넘는 호출은 추적하지 못한 것으로 두고 막지 않음(BuildChain 은 바꿈)", "struct BuildChainRec" in sa)

# ---------------------------------------------------------------- E. 최종 계약 검사
def verif(r):
    import sqlite3
    db = os.path.join(r["run"], "state.db")
    con = sqlite3.connect(db)
    try:
        return [tuple(x) for x in con.execute("SELECT path, level, result, detail FROM verifications WHERE path LIKE '(요청 %'")]
    finally:
        con.close()
va = [x for x in verif(ra) if x[0] == "(요청 REQ-REC)"]
check("E. record_group 도 최종 계약 검사(E4)를 함: 묶음 수정 유지와 레코드·필드 접근이 칸 안임을 적음",
      bool(va) and va[0][2] == "통과" and "BuildSafe() 묶음(szFlag, szCode, szNm): 수정" in va[0][3] and "레코드·필드 접근이 칸 안" in va[0][3])

ctxp = V._make_ctx(V._selftest_ns(os.path.join(work, "p"), pkg, "", from_vs="2010", no_compile=True, compat_llm=1, no_llm=True,
                                  request=os.path.join(work, "a_req.json")))
try:
    V.run_pipeline(ctxp, ["S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7"])
    grp = ([g for c in ctxp.store.get_meta("contracts", []) if c.get("type") == "record_group" for g in (c.get("sx") or {}).get("groups") or []
            if g["func"] == "BuildSafe"] or [{"edit_ids": [0]}])[0]   # 0.17.6 이하에는 묶음 정보가 없다
    ctxp.store.x("UPDATE edits SET status='rejected', note='시험: 병합에서 빠짐' WHERE id=?", (grp["edit_ids"][-1],))
    ctxp.store.commit()
    V.run_pipeline(ctxp, ["S8", "S9"])
    live = [ctxp.store.one("SELECT status FROM edits WHERE id=?", (i,)) for i in grp["edit_ids"]]
    vp = [tuple(x) for x in ctxp.store.q("SELECT result, detail FROM verifications WHERE path='(요청 REQ-REC)'")]
    runp = ctxp.run_dir
finally:
    ctxp.store.close()
    V._SINK.close()
sp = open(os.path.join(runp, "out", "changed", "Src", "Proc.cpp"), "rb").read().decode("cp949").replace("\r\n", "\n") \
    if os.path.isfile(os.path.join(runp, "out", "changed", "Src", "Proc.cpp")) else ""
check("E. 묶음 수정 일부가 빠지면(깨진 결과) 묶음째 빼고(선언·사용처 모두 원래대로) 불합격으로 적음",
      all(x == "rejected" for x in live) and "struct BuildSafeRec" not in sp and "szFlag[MAX_ROW][2]" in (fb(sp, "BuildSafe") or "szFlag[MAX_ROW][2]")
      and vp and vp[-1][0] == "불합격" and "묶음째 뺌" in vp[-1][1])

# ---------------------------------------------------------------- D. 사후 검토가 지적한 요청 수정
def review_all(user):
    """수정 뒤 재검토 요청이면 모든 항목을 ERROR 로 지적한다"""
    ns_ = sorted({int(x) for x in re.findall(r"(?m)^R(\d+) \(", user)})
    return "\n".join("R%d: ERROR 날짜 문자열이 다음 필드까지 읽을 수 있음" % k for k in ns_) if ns_ else "NO_CHANGE"
m = Mock(an(), review_all)
try:
    rd = run("d", pkg, mock=m, request=REQ, post_check="true")
finally:
    m.close()
sd = changed(rd, "Src/Proc.cpp")
check("D. 코드로 위험이 확인된 묶음(BuildChain: 깊이 5 의 memcpy 25 > 20)은 선언·사용처 수정을 함께 반영에서 뺌",
      "struct BuildChainRec" not in sd and "szE[MAX_ROW][20]" in fb(sd or PROC, "BuildChain") and "stRec" not in fb(sd or PROC, "BuildChain")
      and any(e["status"] == "rejected" and "BuildChain" not in (e["after"] or "") for e in rd["edits"] if e["ref"] == "REQ-REC"))
check("D. 뺀 사유에 코드 근거와 sLLM 의견을 함께 적음",
      any("병렬 배열 묶음(szE, szF)을 반영에서 뺌. 코드로 확인한 위험" in (i["note"] or "") and "Lv5: memcpy(인자 2)" in (i["note"] or "")
          and "sLLM 재검토 의견" in (i["note"] or "") for i in rd["issues"]))
check("D. 코드로 확인되지 않은 지적(BuildSafe)은 수정을 두고 의견만 남김(모든 지적을 기각하지 않음)",
      "struct BuildSafeRec" in sd and any("코드로는 확인되지 않음" in (i["note"] or "") for i in rd["issues"]))

check("판 0.17.7 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 7))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print(("통과  " if ok else "실패  ") + n)
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
