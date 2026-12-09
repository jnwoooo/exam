"""0.17.0: 2026-12-08 리뷰(배열 -> 구조체 변환의 오류 6건)를 시험한다. 문서 95.
사용: python test_v170.py <vupdate.py 가 있는 폴더> <작업 폴더>

  1. 이미 구조체의 필드인 버퍼(A->C, A 는 B_REC*, C 는 char[2])를 배치가 맞는 무관한 구조체(X_TINY)에 연결하지 않는다
  2. 위치·길이만 맞는 구조체는 후보일 뿐이다. 선언·캐스팅·복사(필드 단위 포함) 관계나 명시적 지정(struct, 요청문의 구조체 이름, match: layout)이 있어야 바꾼다
  3. 공통 조건을 기계적 변환의 후보 선별에 적용한다(이름 제외, 주석, 읽지 못한 조건은 보류)
  4. 최종 재판정이 기계적 수정이 연결된 요청 이슈를 sLLM 변경분으로 판정해 미수정으로 바꾸지 않는다
  5. 요청문의 배열이 배열 요청이 지원하지 않는 선언이면 성공 경로로 정하지 않고, 이름을 지정한 요청을 전체로 넓히지 않는다
  6. 분석 프롬프트의 병렬 배열 예, 보고서의 성과 구분(구조체 배열화 / 기존 필드 접근 활용 / offsetof 치환 / 단순 문법 정리)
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
typedef struct _X_TINY
{
    char p;
    char q;
    char r[6];
} X_TINY;
#pragma pack(pop)
#define MAX_ITEM 4
int ReadMsg(char* p, int n);
void WriteLog(const char* s);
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

int ParseField(const char* pBuf, MSG_HDR* pOut)
{
    memcpy(pOut->szName, pBuf + 4, 10);
    memcpy(pOut->szQty, pBuf + 14, 6);
    return 0;
}

int ParseOver(const char* pBuf, char* name, char* qty)
{
    const MSG_HDR* ph = (const MSG_HDR*)pBuf;
    memcpy(name, pBuf + 4, 10);
    memcpy(qty, pBuf + 14, 6);
    return ph->szId[0];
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

int Log1(void)
{
    WriteLog("a");
    return 0;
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
for rel, text in (("Src/Msg.h", MSG_H), ("Src/Proc.cpp", PROC), ("Src/Tab.cpp", TAB)):
    V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))
REQ = {"features": [{"id": "REQ-BUF", "type": "buffer_fields"}, {"id": "REQ-REC", "type": "record_group"}]}

# ---------------------------------------------------------------- 1·2·6. 기본(관계 근거가 있어야 바꿈)
ra = run("a", pkg, request=REQ)
sa = changed(ra, "Src/Proc.cpp")
check("2. 관계 근거가 없는 버퍼(ParseHold)는 배치가 맞아도 바꾸지 않음",
      "memcpy(name, pBuf + 4, 10);" in func(sa or PROC, "ParseHold", "ParseDecl") and "offsetof" not in func(sa, "ParseHold", "ParseDecl"))
check("2. 바꾸지 않은 버퍼는 후보와 보류 사유를 수동 검토에 남김",
      any(i["status"] == "manual" and "ParseHold" in (i["title"] or "")
          and ("보류: 위치·길이가 맞는 구조체 후보 MSG_HDR" in (i["note"] or "")   # 0.17.0~0.17.3 표기
               or ("보류(관계 근거 없음)" in (i["note"] or "") and "구조체 MSG_HDR" in (i["note"] or "")))   # (0.17.4)
          for i in ra["issues"]))
check("2. 선언 관계(char buf[sizeof(MSG_HDR)])가 있으면 offsetof 로 바꿈",
      "offsetof(MSG_HDR, szName)" in func(sa, "ParseDecl", "ParseField"))
check("2. 필드 단위 복사(pOut->szId 등 같은 위치·크기)가 있으면 offsetof 로 바꿈",
      "offsetof(MSG_HDR, szName)" in func(sa, "ParseField", "ParseOver"))
check("2. 캐스팅 관계(겹쳐 보는 포인터 ph)는 그 포인터의 필드로 바꿈",
      "ph->szName" in func(sa, "ParseOver", "ParseMember") and "ph->szQty" in func(sa, "ParseOver", "ParseMember"))
check("1. 이미 구조체 B_REC 의 필드인 버퍼 A->C 는 무관한 X_TINY 에 연결하지 않고 그대로 둠",
      "memcpy(&c1, A->C + 1, 1);" in func(sa or PROC, "ParseMember", "BuildList") and "X_TINY" not in sa
      and "이미 구조체 B_REC 의 필드 C(2바이트)인 버퍼" in ra["scan"])
check("1. 그대로 둔 필드 버퍼는 수동 검토에 올리지 않음",
      not any("A->C" in (i["title"] or "") for i in ra["issues"] if i["status"] == "manual"))
rep = ra["report"]
sec = rep.split("### 배열 → 구조체 성과 구분", 1)[1] if "### 배열 → 구조체 성과 구분" in rep else ""
row_buf = next((l for l in sec.splitlines() if l.startswith("| REQ-BUF |")), "")
row_rec = next((l for l in sec.splitlines() if l.startswith("| REQ-REC |")), "")
cells = lambda l: [x.strip() for x in l.strip("|").split("|")]
check("6. 보고서에 성과 구분 절(구조체 배열화 / 기존 필드 접근 활용 / offsetof 치환 / 단순 문법 정리 / 보류)",
      "| 요청 | 대상 | 구조체 배열화 | 기존 필드 접근 활용 | offsetof 치환 | 단순 문법 정리 | 보조 | 보류(후보만) |" in sec)
check("6. 전문 버퍼: 기존 필드 접근 활용(ph) 과 offsetof 치환을 따로 세고, 보류 1",
      row_buf and cells(row_buf)[3].startswith("2") and int(cells(row_buf)[4]) >= 2 and cells(row_buf)[7] == "1" and cells(row_buf)[2] == "0")
check("6. 병렬 배열 묶음: 구조체 배열화로 셈",
      row_rec and int(re.match(r"\d+", cells(row_rec)[2]).group(0)) >= 1 and "struct BuildListRec" in sa)
check("6. 보류 대상이 보고서에 후보와 함께 나옴", "ParseHold() 버퍼 pBuf: 후보 MSG_HDR" in sec   # 0.17.0~0.17.3 표기
      or ("ParseHold() 버퍼 pBuf: 보류(관계 근거 없음)" in sec and "구조체 MSG_HDR" in sec))   # (0.17.4) 사유와 푸는 방법을 함께 적음
check("6. 분석 프롬프트: 지역 병렬 배열도 array_to_struct 이고 modify 로 중복해 나누지 않는다는 설명과 예",
      "지역 병렬 배열" in V.ANALYZE_USER and "modify 로 한 번 더 나누지 않는다" in V.ANALYZE_USER and '"type": "array_to_struct", "instruction": "BuildList' in V.ANALYZE_USER)

# ---------------------------------------------------------------- 2. 명시적 지정
rb = run("b", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "match": "layout"}]})
sb = changed(rb, "Src/Proc.cpp")
check("2. 요청의 match: layout(사람이 배치를 확인함)이면 배치만 맞아도 바꿈(ParseHold)",
      "offsetof(MSG_HDR, szName)" in func(sb, "ParseHold", "ParseDecl"))
check("1. match: layout 이어도 이미 구조체의 필드인 A->C 는 X_TINY 에 연결하지 않음",
      "X_TINY" not in sb and "memcpy(&c1, A->C + 1, 1);" in func(sb or PROC, "ParseMember", "BuildList"))
rc = run("c", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "struct": {"ParseHold": "MSG_HDR"}}]})
check("2. 요청의 struct 로 함수별 구조체를 지정하면 그 함수는 바꿈",
      "offsetof(MSG_HDR, szName)" in func(changed(rc, "Src/Proc.cpp"), "ParseHold", "ParseDecl"))
import argparse
try:
    bad = os.path.join(work, "bad_req.json")
    with open(bad, "w", encoding="utf-8") as f:
        json.dump({"features": [{"id": "X", "type": "buffer_fields", "match": "score"}]}, f)
    V._load_request_file(argparse.Namespace(request=bad))
    bad_ok = False
except V.UserInputError as e:
    bad_ok = "match 는 relation" in str(e)
except Exception:
    bad_ok = False
check("2. match 값은 relation 또는 layout 만(점수 같은 다른 값은 입력 오류)", bad_ok)

# ---------------------------------------------------------------- 3. 공통 조건
rd = run("d", pkg, request=dict(REQ, common=["ParseDecl 함수는 제외한다"]))
sd = changed(rd, "Src/Proc.cpp")
check("3. 이름 + 제외 조건: ParseDecl 은 바꾸지 않고 ParseField 는 바꿈",
      "offsetof" not in func(sd, "ParseDecl", "ParseField") and "offsetof(MSG_HDR, szName)" in func(sd, "ParseField", "ParseOver")
      and "요청 조건으로 제외(ParseDecl)" in rd["report"])
re_ = run("e", pkg, request=dict(REQ, common=["변수 이름은 헝가리안 표기를 따른다"]))
check("3. 읽지 못한 조건: 기계적 변환을 하지 않고(요청 수정 0건) 후보로 남김",
      not [e for e in re_["edits"] if e["origin"] == "request"]
      and any(("보류: 요청 조건(변수 이름은 헝가리안 표기를 따른다)" in (i["note"] or "")   # 0.17.0~0.17.3 표기
               or "보류(조건을 읽지 못함): 요청 조건의 절 '변수 이름은 헝가리안 표기를 따른다'" in (i["note"] or ""))   # (0.17.4)
              for i in re_["issues"] if i["status"] == "manual"))
check("3. 보고서에 조건과 읽은 뜻(읽지 못함)이 나옴",
      ("| 변수 이름은 헝가리안 표기를 따른다 | 기계적 변환에 적용할 뜻을 읽지 못함(그 요청의 기계적 변환은 보류) |" in re_["report"]   # 0.17.0~0.17.2 표기
       or "| 변수 이름은 헝가리안 표기를 따른다 | '변수 이름은 헝가리안 표기를 따른다': 읽지 못함 → 그 요청의 기계적 변환은 보류 |" in re_["report"]))   # (0.17.3) 절마다
rf = run("f", pkg, request=dict(REQ, common=["주석은 바꾸지 않는다"]))
check("3. 주석 조건은 읽어서 적용(주석을 건드리지 않는 변환은 그대로 함)",
      "offsetof(MSG_HDR, szName)" in func(changed(rf, "Src/Proc.cpp"), "ParseDecl", "ParseField")
      and ("| 주석은 바꾸지 않는다 | 주석을 바꾸는 수정은 뺀다 |" in rf["report"]
           or "| 주석은 바꾸지 않는다 | '주석은 바꾸지 않는다': 주석을 바꾸는 수정은 뺀다 |" in rf["report"]))   # (0.17.3) 절마다 적는다
_rc = getattr(V, "_req_conditions", None)                     # 옛 판에는 없다
cond = {"io": False, "keep_struct": False, "unknown": [1]} if _rc is None else _rc(type("C", (), {"request": {"common": ["송수신 경계의 바이트 버퍼는 필요하면 유지하고 내부 처리에서 구조체를 사용한다",
                                                                  "이미 구조체로 된 버퍼는 그대로 둔다"]}, "_code_names": set(), "store": None})())
check("3. 송수신 버퍼 유지, 이미 구조체인 것 유지 조건을 읽음", cond["io"] and cond["keep_struct"] and not cond["unknown"])


# ---------------------------------------------------------------- 4. 최종 재판정
def edit_log(user):
    """WriteLog("a"); 가 든 조각이면 줄 번호 인자를 더한다"""
    code = user.split("-----BEGIN CODE-----\n", 1)[1].split("\n-----END CODE-----")[0] if "-----BEGIN CODE-----" in user else ""
    line = next((l for l in code.split("\n") if 'WriteLog("a");' in l), None)
    if line is None:
        return "NO_CHANGE"
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (line, line.replace('WriteLog("a");', 'WriteLog("a" /* line */);'))


m = Mock(an({"type": "array_to_struct", "instruction": "전문 버퍼를 기존 MSG_HDR 구조체의 필드 접근으로 바꾼다", "names": ["MSG_HDR"]},
            {"type": "modify", "instruction": "WriteLog 호출에 줄 표시를 더한다", "names": ["WriteLog"]}), edit_log)
rg = run("g", pkg, mock=m, ask=["전문 버퍼를 기존 MSG_HDR 구조체의 필드 접근으로 바꾸고 WriteLog 호출에 줄 표시를 더해 줘"])
analysis_prompt = next((u for u in m.users if "[요청 원문]" in u), "")
m.close()
sg = changed(rg, "Src/Proc.cpp")
buf_iss = [i for i in rg["issues"] if str(i["rule_id"]).startswith("ASK-1-1-buf")]
check("4. (전제) 같은 파일에 sLLM 수정(WriteLog)과 요청의 기계적 수정(offsetof)이 함께 들어감",
      'WriteLog("a" /* line */);' in sg and "offsetof(MSG_HDR, szName)" in func(sg, "ParseHold", "ParseDecl"))
check("2. 요청문이 이름을 적은 구조체(MSG_HDR)는 명시적 지정으로 보고 ParseHold 도 바꿈",
      "offsetof(MSG_HDR, szName)" in func(sg, "ParseHold", "ParseDecl"))
check("4. 기계적 수정이 반영된 요청 이슈는 최종 재판정에서 수정됨 그대로(미수정으로 바꾸지 않음)",
      [i for i in buf_iss if i["status"] == "fixed"] and not [i for i in buf_iss if "바뀌지 않음(요청이 반영됐는지 확인)" in (i["note"] or "")])
check("6. 분석 요청에 병렬 배열 예가 실려 감", "modify 로 한 번 더 나누지 않는다" in analysis_prompt)

# ---------------------------------------------------------------- 5. 지원하지 않는 배열 선언
m = Mock(an({"type": "array_to_struct", "instruction": "g_val 배열을 구조체로 바꾼다", "names": ["g_val"]}), lambda u: "NO_CHANGE")
rh = run("h", pkg, mock=m, ask=["g_val 배열을 구조체로 바꿔 줘"])
m.close()
check("5. 매핑을 만들었어도 지원하지 않는 선언(크기를 정할 수 없음)이면 배열 요청의 성공 경로로 정하지 않음",
      "배열 요청으로 처리" not in rh["plan"] and "배열 요청이 지원하지 않는 선언" in rh["plan"] and "배열 크기를 정할 수 없음" in rh["plan"])
check("5. 특정 배열을 지정한 요청은 전체 구조 분석으로 넓히지 않음(-buf, -rec 요청이 생기지 않음)",
      "ASK-1-1-buf" not in rh["plan"] and "ASK-1-1-rec" not in rh["plan"] and not [e for e in rh["edits"] if e["origin"] == "request"])
check("5. 지정한 배열은 사유와 위치를 수동 검토에 남김",
      any(i["status"] == "manual" and "g_val" in (i["note"] or "") and "지원하지 않는 선언" in (i["note"] or "") for i in rh["issues"]))

check("판 0.17.0 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 17, 0))
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("%s  %s" % ("통과" if ok else "실패", n))
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
