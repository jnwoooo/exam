"""0.17.3: 2026-12-09 배열 -> 구조체 잔여 리뷰 가운데 오류로 판단한 5건을 시험한다. 문서 100.
사용: python test_v173.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. '이미 구조체' 조건은 선언 타입·필드를 확인한 버퍼만 뺀다(선언을 찾지 못한 바이트 버퍼는 빼지 않는다)
  B. 복합 조건을 절로 나눠 읽고, 읽지 못한 절이 있으면 그 요청의 기계적 변환을 보류한다
  C. 요청문 의도의 파일 범위를 구조 변환(전문 버퍼, 병렬 배열)에도 건다
  D. SQL 문을 조립하는 문자열 버퍼는 전문이 아니다(구조체 대응·sLLM 대상에서 뺀다)
  E. 요청 원문에 없는 이름(모델 추측)은 대상으로 삼지 않아, 지원하지 않는 배열 선언과 겹쳐도 전체 구조 분석으로 간다
  F. sLLM 에 주는 구조체 필드 목록을 글자 수로 자르지 않고 필드 단위로 줄이며, 줄였으면 줄였다고 적는다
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
typedef struct _B_REC
{
    char C[2];
    char D[4];
} B_REC;
#pragma pack(pop)
#define MAX_ITEM 4
#endif
"""
PROC = """#include "Msg.h"

int ParseRecv(char* name, char* qty)
{
    memcpy(name, m_szRecv + 4, 10);
    memcpy(qty, m_szRecv + 14, 6);
    return 0;
}

int ParseMember(B_REC* A, char* out)
{
    char c0, c1;
    memcpy(&c0, A->C + 0, 1);
    memcpy(&c1, A->C + 1, 1);
    out[0] = c0;
    out[1] = c1;
    return 2;
}

int MakeSql(char* szSql, const char* id)
{
    int n = 0;
    n += sprintf(szSql + n, "SELECT NAME, QTY FROM T_ITEM ");
    n += sprintf(szSql + n, "WHERE ID = '%s' ", id);
    memcpy(szSql + n, "ORDER BY NAME", 13);
    memcpy(szSql + n + 13, ";", 1);
    return n;
}
"""
OTHER = """#include "Msg.h"

int BuildOther(char* pOut)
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
TAB = """#define IDX_A 0
#define IDX_B 1
static int g_val[TAB_SIZE_UNKNOWN];

int UseTab(void)
{
    g_val[IDX_A] = 1;
    g_val[IDX_B] = 2;
    return g_val[IDX_A] + g_val[IDX_B];
}
"""
pkg = os.path.join(work, "PKG")
for rel, text in (("Src/Msg.h", MSG_H), ("Src/Proc.cpp", PROC), ("Src/Other.cpp", OTHER), ("Src/Tab.cpp", TAB)):
    V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-BUF", "type": "buffer_fields", "match": "layout"}, {"id": "REQ-REC", "type": "record_group"}]}

# ---------------------------------------------------------------- A. 이미 구조체 조건
ra = run("a", pkg, request=dict(REQ, common=["이미 구조체로 된 버퍼는 그대로 둔다"]))
sa = changed(ra, "Src/Proc.cpp")
check("A. 선언을 찾지 못한 바이트 버퍼(m_szRecv)는 '이미 구조체' 조건으로 빼지 않고 바꿈",
      "offsetof(MSG_HDR, szName)" in func(sa, "ParseRecv", "ParseMember"))
check("A. 보고서가 m_szRecv 를 '이미 구조체'로 뺐다고 적지 않음",
      not re.search(r"ParseRecv\(\) 버퍼 m_szRecv: 요청 조건: 이미 구조체", ra["report"]))
check("A. 선언 타입(B_REC*)과 필드(C)를 확인한 A->C 는 조건에 따라 뺌(구조체 이름과 필드를 적음)",
      "ParseMember() 버퍼 A->C: 요청 조건: 이미 구조체 B_REC 의 필드 C 인 버퍼는 바꾸지 않음" in ra["report"]
      and "memcpy(&c1, A->C + 1, 1);" in func(sa or PROC, "ParseMember", "MakeSql"))
check("A. 구조 분석표가 선언을 찾지 못한 버퍼와 타입을 확인한 필드를 나눠 적음",
      "`m_szRecv` (멤버로 보임(선언을 찾지 못함))" in ra["scan"] or "`A->C` (구조체 필드(B_REC, 선언 타입 확인))" in ra["scan"])

# ---------------------------------------------------------------- B. 복합 조건
rb = run("b", pkg, request=dict(REQ, common=["주석은 바꾸지 않고 수치해석용 배열은 제외한다"]))
check("B. 절 하나(수치해석용 배열은 제외)를 읽지 못하면 기계적 변환을 하지 않음",
      not [e for e in rb["edits"] if e["origin"] == "request"])
check("B. 보고서에 절마다 읽은 뜻과 읽지 못한 절이 나옴",
      "'주석은 바꾸지 않': 주석을 바꾸는 수정은 뺀다" in rb["report"] and "'수치해석용 배열은 제외한다': 읽지 못함" in rb["report"])
check("B. 수동 검토에 읽지 못한 절을 적어 보류",
      any("읽지 못한 절: 수치해석용 배열은 제외한다" in (i["note"] or "") for i in rb["issues"] if i["status"] == "manual"))
rb2 = run("b2", pkg, request=dict(REQ, common=["송수신 경계의 바이트 버퍼는 필요하면 유지하고 내부 처리에서 구조체를 사용한다"]))
check("B. 모든 절을 읽은 복합 조건(송수신 버퍼 유지 + 구조체 사용)은 변환을 막지 않음",
      [e for e in rb2["edits"] if e["origin"] == "request"] and "변환의 목적(구조체 사용)과 같음" in rb2["report"])

# ---------------------------------------------------------------- C. 파일 범위
m = Mock(an({"type": "array_to_struct", "instruction": "Proc.cpp 의 배열을 구조체로 바꾼다", "files": ["Proc.cpp"]}), lambda u: "NO_CHANGE")
rc = run("c", pkg, mock=m, ask=["Proc.cpp 의 배열을 구조체로 바꿔 줘"], compat_llm=1)
m.close()
check("C. 파일 범위(Proc.cpp) 밖의 Other.cpp 병렬 배열은 바꾸지 않음",
      not changed(rc, "Src/Other.cpp") and not [e for e in rc["edits"] if e["origin"] == "request" and e["path"] == "Src/Other.cpp"])
m = Mock(an({"type": "array_to_struct", "instruction": "Other.cpp 의 배열을 구조체로 바꾼다", "files": ["Other.cpp"]}), lambda u: "NO_CHANGE")
rc2 = run("c2", pkg, mock=m, ask=["Other.cpp 의 배열을 구조체로 바꿔 줘"], compat_llm=1)
m.close()
check("C. 파일 범위(Other.cpp) 안의 병렬 배열은 바꾸고 범위 밖(Proc.cpp)은 손대지 않음",
      "struct BuildOtherRec" in changed(rc2, "Src/Other.cpp") and not [e for e in rc2["edits"] if e["origin"] == "request" and e["path"] != "Src/Other.cpp"])
m = Mock(an({"type": "array_to_struct", "instruction": "Nope.cpp 의 배열을 구조체로 바꾼다", "files": ["Nope.cpp"]}), lambda u: "NO_CHANGE")
rc3 = run("c3", pkg, mock=m, ask=["Nope.cpp 의 배열을 구조체로 바꿔 줘"], compat_llm=1)
m.close()
check("C. 범위에 맞는 파일이 없으면 전체로 넓히지 않음(요청 수정 0건, 사유)",
      not [e for e in rc3["edits"] if e["origin"] == "request"] and "파일 범위 nope.cpp 에 맞는 파일이 없어" in rc3["plan"].lower())

# ---------------------------------------------------------------- D. SQL 버퍼
rd = run("d", pkg, request=REQ)
check("D. SQL 문을 조립하는 버퍼(szSql)는 구조체 대응·수동 검토 대상에서 빠짐",
      "MakeSql() 버퍼 szSql: SQL 문을 조립하는 버퍼(전문 아님" in rd["report"]
      and not [i for i in rd["issues"] if "szSql" in (i["title"] or "") and i["status"] == "manual"])
m = Mock(an({"type": "array_to_struct", "instruction": "전문 버퍼를 구조체 필드 접근으로 바꾼다"}), lambda u: "NO_CHANGE")
rd2 = run("d2", pkg, mock=m, ask=["전문 버퍼를 구조체 필드 접근으로 바꿔 줘"], compat_llm=3, no_compile=True)
sent = [u for u in m.users if "szSql" in u and "[요청 원문]" not in u]
m.close()
check("D. 요청문 실행에서 SQL 버퍼를 sLLM 에 보내지 않음", not sent)

# ---------------------------------------------------------------- E. 모델이 추측한 이름
m = Mock(an({"type": "array_to_struct", "instruction": "배열들을 구조체로 바꾼다", "names": ["g_val"]}), lambda u: "NO_CHANGE")
re_ = run("e", pkg, mock=m, ask=["배열들을 구조체로 바꿔 줘"], compat_llm=1)
m.close()
check("E. 원문에 없는 이름(g_val)은 대상으로 삼지 않고 전체 구조 분석으로 감",
      "원문에 없어(모델 추측) 대상으로 삼지 않음: g_val" in re_["report"] and "원문에 없어(모델 추측) 대상으로 삼지 않은 이름: g_val" in re_["trace"] and "ASK-1-1-rec" in re_["plan"] and "지원하지 않는 선언" not in re_["plan"])
m = Mock(an({"type": "array_to_struct", "instruction": "g_val 배열을 구조체로 바꾼다", "names": ["g_val"]}), lambda u: "NO_CHANGE")
re2 = run("e2", pkg, mock=m, ask=["g_val 배열을 구조체로 바꿔 줘"], compat_llm=1)
m.close()
check("E. 원문에 적은 이름(g_val)은 지금처럼 대상으로 보고, 지원하지 않는 선언이면 전체로 넓히지 않음",
      "지원하지 않는 선언" in re2["plan"] and "ASK-1-1-rec" not in re2["plan"])

# ---------------------------------------------------------------- F. sLLM 문맥의 필드 목록
bpkg = os.path.join(work, "BIGPKG")
V.write_bytes(os.path.join(bpkg, "Src", "Big.h"), ("typedef struct _BIG\r\n{\r\n%s\r\n} BIG;\r\n" % "\r\n".join("    char szField%02d[3];" % i for i in range(60))).encode())
bctx = V._make_ctx(V._selftest_ns(os.path.join(work, "big"), bpkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(bctx, ["S0", "S1"])
    guide = V._sx_llm_guidance(bctx, {"_llm_structs": ["BIG"]}, "", "Src/Big.h")
finally:
    bctx.store.close()
    V._SINK.close()
check("F. sLLM 문맥: 긴 필드 목록을 필드 중간에서 자르지 않고, 줄였으면 '필드 N개 더 있음'을 적음",
      bool(re.search(r"… \(필드 \d+개 더 있음: 목록에 없는 위치는 고치지 않는다\)", guide)) and re.search(r"szField(\d+)\[\d+\.\.\d+\) …", guide) is not None)

check("판 0.17.3 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 3))
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("%s  %s" % ("통과" if ok else "실패", n))
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
