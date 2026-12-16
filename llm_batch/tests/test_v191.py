"""0.19.1: 근거 부족(HOLD)·NO_CHANGE 처리(2026-12-15 요청, 문서 119).
사용: python test_v191.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. HOLD 를 받으면 도구가 코드에서 근거(이 함수를 부르는 곳에서 넘긴 버퍼의 선언 등)를 찾아 한 번 더 묻는다.
     그 뒤 고친 수정은 '근거 보강 후 수정' 으로 검토 목록에 오르고, 그래도 보류면 찾은 근거를 보류 메모에 남긴다.
     찾을 근거가 없으면 다시 묻지 않고 '더 찾은 근거 없음' 으로 보류한다. hold_evidence_rounds=0 이면 다시 묻지 않는다.
  B. NO_CHANGE 의 까닭이 근거 부족(크기를 알 수 없음 등)이면 '수정 불필요' 가 아니라 보류로 읽는다.
     까닭이 '이미 맞음' 이면 지금처럼 고치지 않음이고, 까닭을 메모에 적으며 '수정 실패' 로 적지 않는다.
  C. 프롬프트: 근거가 없을 때 NO_CHANGE 를 쓰라던 지시를 HOLD 로 바꿨다.
모델은 모의 서버만 쓴다. 실제 sLLM·cl 로는 확인하지 않는다.
"""
import json, os, re, shutil, sqlite3, sys, threading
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


def make_pkg(name, files):
    """CP949·CRLF 로 패키지를 만든다"""
    pkg = os.path.join(work, name)
    for rel, text in files:
        V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))
    return pkg


class Mock:
    """모의 sLLM: 사용자 글을 받아 ans(사용자 글) 의 답을 돌려준다. 받은 물음은 prompts 에 모은다"""

    def __init__(self, ans):
        self.prompts, self.ans, outer = [], ans, self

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
                user = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["messages"][-1]["content"]
                outer.prompts.append(user)
                try:
                    out = outer.ans(user)
                except Exception as e:
                    out = "NO_CHANGE"
                    print("모의 응답 오류:", e)
                self._send({"choices": [{"message": {"content": out}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        """서버를 닫는다"""
        self.srv.shutdown()


def run(tag, pkg, mock, llm=None, **over):
    """파이프라인을 끝까지 돌리고 결과(이슈, 수정, 보고서)를 모은다"""
    base = dict(from_vs="2008", no_compile=True, max_parallel=1, compat_llm=3)
    base.update(over)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, mock.url, **base))
    if llm:
        ctx.cfg["llm"].update(llm)
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"code": code, "run": ctx.run_dir,
               "issues": [dict(r) for r in st.q("SELECT path, line, rule_id, status, note FROM issues WHERE rule_id='R-T3-GETS-REMOVED' ORDER BY path, line")],
               "edits": [dict(r) for r in st.q("SELECT path, origin, before, after, status, review, note FROM edits WHERE origin='llm' ORDER BY path, start")],
               "ev": st.get_meta("hold_evidence", None) or {}}
    finally:
        ctx.store.close()
        V._SINK.close()
    for name, rel in (("report", ("out", "report.md")), ("manual_md", ("out", "manual_review.md"))):
        p = os.path.join(res["run"], *rel)
        res[name] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    return res


def code_of(user):
    """물음의 코드 조각"""
    m = re.search(r"-----BEGIN CODE-----\n(.*)\n-----END CODE-----", user, re.S)
    return m.group(1) if m else ""


def gets_line(user):
    """코드 조각에서 gets( 가 든 줄"""
    return next((l for l in code_of(user).split("\n") if "gets(" in l), None)


def fix_block(user, size):
    """gets(pszBuf) -> gets_s(pszBuf, size) 수정 블록"""
    ln = gets_line(user)
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (ln, ln.replace("gets(pszBuf)", "gets_s(pszBuf, %d)" % size))


# 부르는 곳이 있는 함수(ReadLine)와 없는 함수(ReadAlone)
SRC = """#include <stdio.h>

int ReadLine(char* pszBuf)
{
    gets(pszBuf);
    return 0;
}

int Main2()
{
    char szLine[128];
    ReadLine(szLine);
    return 0;
}
"""
SRC_ALONE = """#include <stdio.h>

int ReadAlone(char* pszBuf)
{
    gets(pszBuf);
    return 0;
}
"""
pkg = make_pkg("P", [("Src/a.cpp", SRC)])
pkg_alone = make_pkg("Q", [("Src/b.cpp", SRC_ALONE)])


# ---------------------------------------------------------------- A. 근거 찾기
def ans_hold_then_fix(user):
    """처음엔 HOLD, 근거 찾기로 부르는 곳의 szLine[128] 을 받으면 고친다"""
    if not gets_line(user):
        return "NO_CHANGE: 해당 없음"
    if "[근거 찾기" in user and "szLine[128]" in user:
        return fix_block(user, 128)
    return "HOLD: pszBuf 는 함수 인자라 버퍼 크기를 알 수 없음"


NEW210 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 21, 0)   # (0.21.0) 포인터 인자를 쓰는 대상 줄은 부르는 곳의 근거를 처음 물음에 준다


def ans_fix_when_seen(user):
    """(0.21.0) 물음에 부르는 곳의 szLine[128] 이 있으면 바로 고친다"""
    if not gets_line(user):
        return "NO_CHANGE: 해당 없음"
    return fix_block(user, 128) if "szLine[128]" in user else "HOLD: pszBuf 는 함수 인자라 버퍼 크기를 알 수 없음"


m = Mock(ans_fix_when_seen if NEW210 else ans_hold_then_fix)
ra = run("a", pkg, m)
m.close()
asked = [p for p in m.prompts if gets_line(p)]
e_ = [e for e in ra["edits"] if "gets_s(pszBuf, 128)" in (e["after"] or "")]
if NEW210:
    check("A1. 처음 물음의 참고에 부르는 곳(Main2)과 넘긴 버퍼의 선언(char szLine[128])이 있어 한 번에 고침(보류 뒤 다시 묻지 않아도 됨)",
          len(asked) == 1 and "부르는 곳 Src/a.cpp:12" in asked[0] and "인자 pszBuf <- szLine : 선언 char szLine[128]" in asked[0]
          and "[근거 찾기: 도구가 코드에서 찾은 근거]" not in asked[0])
    check("A2. 그 수정은 검토 대상이며, 부르는 곳 근거로 새 크기 값(128)을 썼다고 메모에 적힘",
          len(e_) == 1 and e_[0]["review"] == 1 and "부르는 곳 근거" in (e_[0]["note"] or "") and "128" in (e_[0]["note"] or ""))
    check("A3. 근거 찾기 통계: 보류가 없었으므로 다시 물은 작업 0", not ra["ev"].get("asked") and not ra["ev"].get("fixed"))
else:
    check("A1. HOLD 뒤 도구가 부르는 곳(Main2)에서 넘긴 버퍼의 선언(char szLine[128])을 찾아 한 번 더 물음",
          len(asked) == 2 and "[근거 찾기: 도구가 코드에서 찾은 근거]" in asked[1] and "부르는 곳 Src/a.cpp:12" in asked[1]
          and "인자 pszBuf <- szLine : 선언 char szLine[128]" in asked[1] and "근거 부족(HOLD)" in asked[1])
    check("A2. 그 뒤 받은 수정은 검토 대상이며 '근거 보강 후 수정' 으로 적힘(찾은 근거 요약 포함)",
          len(e_) == 1 and e_[0]["review"] == 1 and "근거 보강 후 수정" in (e_[0]["note"] or "") and "szLine[128]" in (e_[0]["note"] or ""))
    check("A3. 보고서: 근거 찾기 통계(다시 물음 1, 그 뒤 고침 1)", "근거를 찾아 다시 물은 작업 1개(그 뒤 고친 것 1개" in ra["report"]
          and ra["ev"].get("asked") == 1 and ra["ev"].get("fixed") == 1)


def ans_hold_always(user):
    """늘 HOLD"""
    if not gets_line(user):
        return "NO_CHANGE: 해당 없음"
    return "HOLD: pszBuf 는 함수 인자라 버퍼 크기를 알 수 없음"


m = Mock(ans_hold_always)
rb = run("b", pkg, m)
m.close()
nb = [i["note"] or "" for i in rb["issues"] if i["status"] == "manual"]
if NEW210:                                                      # (0.21.0) 근거(부르는 곳)는 처음 물음에 이미 있다: 같은 근거로 다시 묻지 않고 그렇게 적는다
    check("A4. 처음 물음에 근거를 주었는데도 HOLD 면 다시 묻지 않고 보류로 남기며, 이미 준 근거라고 메모에 적음",
          len([p for p in m.prompts if gets_line(p)]) == 1 and any(n.startswith("보류(근거 부족, 모델 판단): pszBuf") and "이미 물음에 있어 다시 묻지 않음" in n
                                                                  for n in nb))
else:
    check("A4. 근거를 주었는데도 HOLD 면 보류로 남기고, 찾은 근거를 메모에 적음(사람이 볼 근거)",
          len([p for p in m.prompts if gets_line(p)]) == 2 and any(n.startswith("보류(근거 부족, 모델 판단): pszBuf") and "여전히 보류" in n
                                                                  and "szLine" in n for n in nb) and rb["ev"].get("still") == 1)
m = Mock(ans_hold_always)
rc = run("c", pkg_alone, m)
m.close()
nc = [i["note"] or "" for i in rc["issues"] if i["status"] == "manual"]
check("A5. 찾을 근거가 없으면(부르는 곳 없음) 다시 묻지 않고 '더 찾은 근거 없음' 으로 보류",
      len([p for p in m.prompts if gets_line(p)]) == 1 and any("코드에서 더 찾은 근거 없음" in n for n in nc) and rc["ev"].get("none") == 1)
m = Mock(ans_hold_always)
rd = run("d", pkg, m, llm={"hold_evidence_rounds": 0})
m.close()
check("A6. hold_evidence_rounds=0 이면 다시 묻지 않음(0.19.0 과 같은 보류)",
      len([p for p in m.prompts if gets_line(p)]) == 1 and any((i["note"] or "").startswith("보류(근거 부족, 모델 판단)") for i in rd["issues"]))


# ---------------------------------------------------------------- B. NO_CHANGE 의 까닭
def ans_nochg_lack(user):
    """NO_CHANGE 인데 까닭이 근거 부족"""
    if not gets_line(user):
        return "NO_CHANGE: 해당 없음"
    if "[근거 찾기" in user and "szLine[128]" in user:
        return fix_block(user, 128)
    return "NO_CHANGE: 버퍼 크기를 알 수 없어 고치지 않음"


m = Mock(ans_nochg_lack)
re_ = run("e", pkg, m)
m.close()
if NEW210:                                                      # (0.21.0) 부르는 곳의 근거는 처음 물음에 있다: 보류로 읽되 새 근거가 없어 다시 묻지 않는다
    check("B1. NO_CHANGE 의 까닭이 근거 부족이면 보류로 읽는다(근거는 처음 물음에 이미 있어 다시 묻지 않음)",
          len([p for p in m.prompts if gets_line(p)]) == 1 and re_["ev"].get("nochg_hold") == 1
          and any((i["note"] or "").startswith("보류(근거 부족, 모델 판단): NO_CHANGE 로 답했으나 까닭이 근거 부족") for i in re_["issues"]))
else:
    check("B1. NO_CHANGE 의 까닭이 근거 부족이면 보류로 읽고 근거 찾기를 한다(그 뒤 고친 수정은 검토 대상)",
          len([p for p in m.prompts if gets_line(p)]) == 2 and any("gets_s(pszBuf, 128)" in (e["after"] or "") and "근거 보강 후 수정" in (e["note"] or "")
                                                                  for e in re_["edits"]) and re_["ev"].get("nochg_hold") == 1)


def ans_nochg_lack_always(user):
    """늘 NO_CHANGE(근거 부족)"""
    if not gets_line(user):
        return "NO_CHANGE: 해당 없음"
    return "NO_CHANGE: 버퍼 크기를 알 수 없어 고치지 않음"


m = Mock(ans_nochg_lack_always)
rf = run("f", pkg_alone, m)
m.close()
nf = [i for i in rf["issues"]]
check("B2. 끝내 NO_CHANGE(근거 부족)면 '수정 불필요' 가 아니라 '보류(근거 부족)' 로 남음",
      any(i["status"] == "manual" and (i["note"] or "").startswith("보류(근거 부족, 모델 판단): NO_CHANGE 로 답했으나 까닭이 근거 부족") for i in nf)
      and not any("수정 불필요" in (i["note"] or "") for i in nf))


def ans_nochg_ok(user):
    """NO_CHANGE(이미 맞음)"""
    if not gets_line(user):
        return "NO_CHANGE: 해당 없음"
    return "NO_CHANGE: 이 줄은 이미 VS2015 에서도 쓰는 사용자 정의 gets 매크로다"


m = Mock(ans_nochg_ok)
rg = run("g", pkg_alone, m)
m.close()
ng = [i["note"] or "" for i in rg["issues"]]
check("B3. NO_CHANGE(이미 맞음)는 지금처럼 고치지 않음: 다시 묻지 않고, 메모에 까닭을 적고 '수정 실패' 로 적지 않음",
      len([p for p in m.prompts if gets_line(p)]) == 1 and any("수정 불필요로 판단" in n and "까닭: 이 줄은 이미" in n and "sLLM 이 고치지 않음(NO_CHANGE)" in n for n in ng)
      and not any("sLLM 수정 실패" in n for n in ng) and not rg["ev"].get("nochg_hold"))
RX = getattr(V, "_EVID_LACK_RE", None)
check("B4. 까닭을 가르는 말: 근거 부족은 보류, 이미 맞음은 아님",
      RX is not None and bool(RX.search("버퍼 크기를 알 수 없음")) and bool(RX.search("근거가 없어 판단 못함"))
      and bool(RX.search("cannot determine the buffer size")) and not RX.search("이미 sizeof 로 크기를 넘기고 있다")
      and not RX.search("요청대로 이미 구조체 필드 접근이다"))

# ---------------------------------------------------------------- C. 프롬프트
src_ = open(os.path.join(vdir, "vupdate.py"), encoding="utf-8").read()
check("C1. 시스템 프롬프트: NO_CHANGE 는 고칠 필요가 없을 때(까닭과 함께), 판단할 수 없으면 HOLD",
      "NO_CHANGE: 까닭 한 줄만 쓴다" in V.SYSTEM_PROMPT and "판단할 수 없으면 NO_CHANGE 가 아니라 HOLD 다" in V.SYSTEM_PROMPT)
check("C2. 근거가 없을 때 NO_CHANGE 를 쓰라던 지시 5곳이 HOLD 로 바뀜",
      "배열인지 알 수 없거나 포인터면 NO_CHANGE" not in src_ and "버퍼의 크기를 알 수 없는 호출은 고치지 않는다(NO_CHANGE)" not in src_
      and "크기를 판정할 재료가 없다. 보안 함수로 바꾸지 않는다(NO_CHANGE)" not in src_ and "나머지는 고치지 않는다(NO_CHANGE)" not in src_
      and "버퍼 크기를 알 수 없으면 NO_CHANGE 를 쓴다" not in src_ and src_.count("HOLD: 사유 를 쓴다(근거 부족)") >= 4)

check("판 0.19.1 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 1))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
