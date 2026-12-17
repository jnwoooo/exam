"""0.21.1: 보고서·요약·로그의 sLLM 건수를 단위별로 따로 적는다(문서 136).
사용: python test_v211.py <vupdate.py 가 있는 폴더> <작업 폴더>

  대상(곳) = 고칠 자리 하나 / 작업(개) = sLLM 에 한 번에 묻는 코드 조각 / 호출(회) = 서버에 실제로 보낸 요청
  A 같은 작업을 다시 물은 실행: 대상 2곳, 작업 1개, 호출 2회가 보고서 6절·단계 표·요약·로그·호출 목록에 따로 적힘
  B 캐시에서 답한 실행: 서버가 받은 요청이 0 이면 호출도 0회(캐시 재사용으로 따로 셈)
  C 의도 둘의 대상이 한 작업에 든 요청: 의도마다의 작업·호출은 되풀이해 적히고, 합계 행은 겹침 없이 한 번씩. 요청문 분석 호출도 호출 수에 들어감
  D 연결 확인(생성 요청)도 호출 수에 들어감
보고서의 호출 수는 모의 서버가 실제로 받은 요청 수와 견준다. sLLM·cl 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계가 끝난 뒤에도 결과 폴더를 읽는다
import json, os, re, shutil, sqlite3, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []                                                     # (이름, 통과)


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


def vcp(*srcs):
    """소스 목록을 싣는 .vcproj 글"""
    return ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
            '<Configuration Name="Release|Win32" CharacterSet="2"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
            '<Files>%s</Files></VisualStudioProject>' % "".join('<File RelativePath="..\\%s"/>' % x.replace("/", "\\") for x in srcs))


STATE = {"edit": None, "analyze": None, "n_edit": 0, "n_an": 0, "n_other": 0, "n_ping": 0}


class Srv(BaseHTTPRequestHandler):
    """모의 sLLM: 받은 요청을 종류별로 센다(연결 확인 / 요청문 분석 / 그 밖의 분석 / 수정 작업)"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            STATE["n_ping"] += 1
            out = "OK"
        elif "[요청 원문]" in user:
            STATE["n_an"] += 1
            out = STATE["analyze"](user) if STATE["analyze"] else "{}"
        elif "[후보]" in user:
            STATE["n_other"] += 1
            out = '{"keep": [1]}'
        else:
            STATE["n_edit"] += 1
            out = STATE["edit"](STATE["n_edit"], user) if STATE["edit"] else "NO_CHANGE"
        data = json.dumps({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        data = json.dumps({"data": [{"id": "mock"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), Srv)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
sp_off = os.path.join(work, "server_off.json")                  # 연결 확인을 하지 않는 설정
with open(sp_off, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": False}}, fh)
sp_on = os.path.join(work, "server_on.json")                    # 연결 확인을 하는 설정(모델 이름은 모의 서버의 목록과 같게)
with open(sp_on, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": True}, "llm": {"model": "mock"}}, fh)
STAGE_IDS = [s for s, _n in V.STAGES]


def full(tag, files, edit=None, analyze=None, before_s6=None, **kw):
    """파일 묶음으로 패키지를 만들어 끝까지 돌린 결과: 보고서·요약·로그·호출 목록·요청 추적의 글, 건수(도구가 센 것), 서버가 받은 요청 수.
    before_s6(ctx) 를 주면 S5 까지 돈 뒤 그 함수를 부르고 나머지를 돈다(캐시를 미리 채우는 데 쓴다)"""
    pkg = os.path.join(work, "pkg_" + tag.split("_")[0])        # 꼬리표의 앞부분이 같으면 같은 패키지(같은 물음이 나오게)
    for rel, text in files.items():
        put(pkg, rel, text)
    V.write_bytes(os.path.join(pkg, "Proj", "P.vcproj"), vcp(*[r for r in files if r.lower().endswith((".cpp", ".c"))]).encode("cp949"))
    STATE.update(edit=edit, analyze=analyze, n_edit=0, n_an=0, n_other=0, n_ping=0)
    base = dict(to_cpp="c++17", server_config=sp_off, compat_llm=3, platform="x64")
    base.update(kw)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, **base))
    res = {}
    try:
        if before_s6:
            V.run_pipeline(ctx, STAGE_IDS[:STAGE_IDS.index("S6")])
            before_s6(ctx)
            V.run_pipeline(ctx, STAGE_IDS[STAGE_IDS.index("S6"):])
        else:
            V.run_pipeline(ctx, STAGE_IDS)
        st = ctx.store
        res["counts"] = V._llm_counts(ctx) if hasattr(V, "_llm_counts") else {}
        res["n_tasks"] = st.one("SELECT COUNT(*) FROM tasks") or 0
        res["n_rows"] = st.one("SELECT COUNT(*) FROM llm_calls") or 0
        res["status"] = {r["line"]: r["status"] for r in st.q("SELECT line, status FROM issues WHERE llm=1")}
        res["run"] = ctx.run_dir
    finally:
        ctx.store.close()
        V._SINK.close()
    for name, rel in (("report", ("out", "report.md")), ("summary", ("out", "summary.md")), ("log", ("logs", "run.log")),
                      ("index", ("out", "llm_index.md")), ("trace", ("out", "ask_trace.md"))):
        p = os.path.join(res["run"], *rel)
        res[name] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    res["got"] = dict(edit=STATE["n_edit"], an=STATE["n_an"], other=STATE["n_other"], ping=STATE["n_ping"])
    res["got_all"] = STATE["n_edit"] + STATE["n_an"] + STATE["n_other"] + STATE["n_ping"]
    return res


def sec6(res):
    """보고서 6절(sLLM 사용)의 글"""
    r = res["report"]
    a = r.find("## 6. sLLM 사용")
    b = r.find("\n## 7.", a)
    return r[a:b] if a >= 0 else ""


def unit(res, name):
    """6절의 '대상·작업·호출' 표에서 단위 name 의 수(없으면 None)"""
    m = re.search(r"(?m)^\| %s \| (\d+) \|" % re.escape(name), sec6(res))
    return int(m.group(1)) if m else None


def blk(a, b):
    """수정 블록 하나"""
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE\n" % (a, b)


# ---------------------------------------------------------------- A. 같은 작업을 다시 물은 실행(대상 2곳, 작업 1개, 호출 2회)
H_V = "#pragma once\n#include <windows.h>\nstruct Ctx { HWND h; LONG_PTR old; };\n"
S_V = ('#include "../Inc/v.h"\nvoid Hook(Ctx* c, HWND hWnd)\n{\n    int x = 1;\n    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);\n    x = x + 1;\n'
       "    SetWindowLong(hWnd, GWL_WNDPROC, (LONG)c->old);\n}\n")
FV = {"Inc/v.h": H_V, "Src/v.cpp": S_V}
B1 = blk("    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);", "    SetWindowLongPtr(hWnd, GWLP_USERDATA, (LONG_PTR)c);")
B2 = blk("    SetWindowLong(hWnd, GWL_WNDPROC, (LONG)c->old);", "    SetWindowLongPtr(hWnd, GWLP_WNDPROC, (LONG_PTR)c->old);")


def edit_a(n, user):
    """첫 답은 형식이 틀린 글(다시 묻게 된다), 둘째 답은 두 대상의 수정 블록"""
    return "잘 모르겠습니다" if n == 1 else B1 + B2


ra = full("a_1", FV, edit=edit_a)
c = ra["counts"]
print("  A:", {k: c.get(k) for k in ("req", "sent", "sent_fixed", "tasks", "calls", "calls_first", "calls_again", "cache", "calls_all")}, ra["got"])
check("A1. 도구가 센 건수: 대상 2곳(보낸 것 2, 고침 2), 작업 1개, 호출 2회(첫 물음 1, 다시 물음 1), 캐시 재사용 0회",
      (c.get("req"), c.get("sent"), c.get("sent_fixed"), c.get("tasks"), c.get("calls"), c.get("calls_first"), c.get("calls_again"), c.get("cache")) == (2, 2, 2, 1, 2, 1, 1, 0))
check("A2. 호출 수는 서버가 실제로 받은 요청 수와 같다(2회)", ra["got_all"] == 2 and c.get("calls_all") == ra["got_all"])
check("A3. 보고서 6절: 단위 설명과 표에 대상(곳) 2 / 작업(개) 1 / 호출(회) 2 / 캐시 재사용(회) 0 이 따로 적힘",
      "단위가 셋이다" in sec6(ra) and (unit(ra, "대상(곳)"), unit(ra, "작업(개)"), unit(ra, "호출(회)"), unit(ra, "캐시 재사용(회)")) == (2, 1, 2, 0)
      and "수정 작업 2회(작업의 첫 물음 1, 같은 작업을 다시 물음 1)" in sec6(ra) and "보낸 것 2곳(고침 2, 고치지 않음 0)" in sec6(ra))
check("A4. 단계별 표: '보낸 것(작업/호출)' 한 칸이 아니라 보낸 대상 / 걸친 작업 / 그 호출 세 칸(2 / 1 / 2)",
      "| 처리 단계 | 대상 | 규칙 수정 | sLLM 수정 요청 | 보낸 대상 | 걸친 작업 | 그 호출 | sLLM 수정 | 설정으로 처리 | 미수정 |" in ra["report"]
      and "| 3단계 sLLM 수정 | 2 | 0 | 2 | 2 | 1 | 2 | 2 | 0 | 0 |" in ra["report"] and "보낸 것(작업/호출)" not in ra["report"])
check("A5. 요약의 S6 줄: 대상·작업·호출을 따로(대상 2곳(보낸 것 2곳)을 작업 1개(완료 1)로 물음, 서버 호출 2회)",
      "| S6 sLLM 수정 | ○ | 대상 2곳(보낸 것 2곳)을 작업 1개(완료 1)로 물음, 서버 호출 2회 |" in ra["summary"])
check("A6. 로그: 시작 줄은 '작업 1개(대상 2곳)', 끝 줄은 작업 수와 따로 대상·호출을 적음",
      "sLLM 작업 1개(대상 2곳)" in ra["log"] and "sLLM 수정 완료(작업 수): 수용 1개" in ra["log"]
      and "sLLM 건수: 대상 2곳 가운데 2곳을 작업 1개로 물음 / 수정 작업의 서버 호출 2회(작업의 첫 물음 1, 다시 물음 1, 실패 0)" in ra["log"]
      and "sLLM 건수(전체, 겹침 없이): 대상 2곳(보낸 것 2곳: 고침 2, 고치지 않음 0 / 보내지 않은 것 0곳) / 작업 1개 / 서버 호출 2회(수정 작업 2, 실패 0) / 캐시 재사용 0회" in ra["log"])
check("A7. 호출 목록: 줄마다 그 작업의 대상 수, 머리에 서버 호출·캐시 재사용·작업 수",
      "모두 2번. 그 가운데 서버 호출 2번, 캐시 재사용 0번. 작업 1개." in ra["index"]
      and "| 작업 | 파일 | 조각 줄 | 규칙 | 대상 | 시도 | 결과 |" in ra["index"] and "| 1 | Src/v.cpp |" in ra["index"] and "| R-T3-WINDOWLONG | 2 | 1 |" in ra["index"])

# ---------------------------------------------------------------- B. 캐시에서 답한 실행(서버 요청 0 -> 호출 0회)
def fill_cache(ctx):
    """앞 실행(A)의 답을 이 실행의 캐시에 넣는다(같은 패키지·같은 물음이라 캐시에서 답하게 된다)"""
    con = sqlite3.connect(os.path.join(ra["run"], "state.db"))
    try:
        for key, resp in con.execute("SELECT key, response FROM llm_cache"):
            ctx.store.x("INSERT OR REPLACE INTO llm_cache(key,response) VALUES(?,?)", (key, resp))
    finally:
        con.close()
    ctx.store.commit()


rb = full("a_2", FV, edit=edit_a, before_s6=fill_cache)
c = rb["counts"]
print("  B:", {k: c.get(k) for k in ("req", "sent", "sent_fixed", "tasks", "calls", "cache", "calls_all", "cache_all")}, rb["got"], rb["n_rows"])
check("B1. 같은 물음의 답이 캐시에 있으면 서버에 보내지 않고(받은 요청 0) 대상 2곳을 고침", rb["got_all"] == 0 and sorted(rb["status"].values()) == ["fixed", "fixed"])
check("B2. 그 실행의 호출은 0회, 캐시 재사용 2회(물음 기록 2줄을 호출로 세지 않음)",
      rb["n_rows"] == 2 and (c.get("calls"), c.get("cache"), c.get("calls_all")) == (0, 2, 0)
      and (unit(rb, "호출(회)"), unit(rb, "캐시 재사용(회)"), unit(rb, "대상(곳)"), unit(rb, "작업(개)")) == (0, 2, 2, 1))
check("B3. 단계별 표의 '그 호출'도 0, 요약은 '서버 호출 0회, 캐시 재사용 2회', 호출 목록의 결과에 '(캐시)'",
      "| 3단계 sLLM 수정 | 2 | 0 | 2 | 2 | 1 | 0 | 2 | 0 | 0 |" in rb["report"] and "서버 호출 0회, 캐시 재사용 2회" in rb["summary"]
      and "모두 2번. 그 가운데 서버 호출 0번, 캐시 재사용 2번. 작업 1개." in rb["index"] and "성공(캐시)" in rb["index"])

# ---------------------------------------------------------------- C. 의도 둘의 대상이 한 작업에 든 요청
S_Q = ("int OldA(int v);\nint OldB(int v);\nint Use(int v)\n{\n    int a = OldA(v);\n    int b = OldB(v);\n    return a + b;\n}\n")


def analyze_c(user):
    """요청문 분석의 답: 이름이 다른 의도 둘"""
    return json.dumps({"intents": [
        {"type": "modify", "instruction": "OldA 호출의 인자에 1 을 더한다", "names": ["OldA"], "words": [], "construct": "any", "files": []},
        {"type": "modify", "instruction": "OldB 호출의 인자에 2 를 더한다", "names": ["OldB"], "words": [], "construct": "any", "files": []}]}, ensure_ascii=False)


rc = full("c_1", {"Src/q.cpp": S_Q}, edit=lambda n, user: "NO_CHANGE", analyze=analyze_c, ask=["OldA 호출과 OldB 호출의 인자를 고친다"], compat_llm=1)
c = rc["counts"]
rows = re.findall(r"(?m)^\| ASK-1 \| (ASK-1-\d) \| modify \|[^|]*\| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", rc["report"])
tot = re.search(r"(?m)^\| \*\*합계\*\* \| - \| - \|[^|]*\| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", rc["report"])
print("  C:", {k: c.get(k) for k in ("req", "sent", "tasks", "calls", "calls_all")}, rc["got"], rows, tot.groups() if tot else None, c.get("side"))
n_task, n_edit = rc["n_tasks"], rc["got"]["edit"]
n_tgt = sum(int(r[1]) for r in rows)                            # 의도 둘의 대상(선언 줄과 호출 줄)
check("C1. 의도 둘의 대상이 작업 하나에 함께 들어감(작업 수가 의도 수보다 적다)", n_task >= 1 and len(rows) == 2 and all(int(r[5]) >= 1 for r in rows)
      and sum(int(r[5]) for r in rows) > n_task)
check("C2. 의도별 표: 보낸 대상 / 걸친 작업 / 그 호출이 따로 있고, 의도마다의 작업·호출은 그 작업의 것(각 행에 되풀이)",
      "| 요청 | 의도 | 종류 | 이름 | 대상 | 규칙 수정 | sLLM 수정 요청 | 보낸 대상 | 걸친 작업 | 그 호출 | sLLM 수정 | 미수정 | 처리 경로와 결과 |" in rc["report"]
      and all(int(r[6]) == n_edit for r in rows))
check("C3. 합계 행은 대상은 더하고 작업·호출은 겹침 없이 한 번씩(작업 = 실제 작업 수, 호출 = 서버가 받은 수정 작업 요청 수)",
      tot is not None and int(tot.group(1)) == sum(int(r[1]) for r in rows) and int(tot.group(5)) == n_task and int(tot.group(6)) == n_edit
      and "행을 더하면 실제보다 클 수 있다" in rc["report"])
check("C4. 6절의 호출(회)은 요청문 분석까지 넣은 수로, 서버가 실제로 받은 요청 수와 같다",
      unit(rc, "호출(회)") == rc["got_all"] and rc["got"]["an"] >= 1 and "요청문 분석 %d회" % (rc["got"]["an"] + rc["got"]["other"]) in sec6(rc)
      and unit(rc, "작업(개)") == n_task and unit(rc, "대상(곳)") == c.get("req") == n_tgt and n_tgt >= 2)
check("C5. 요청 추적 문서: 단위 설명과 '의도 합계(작업·호출은 겹침 없이 한 번씩)' 줄",
      "- 의도 합계(작업·호출은 겹침 없이 한 번씩): 대상 %d곳 / sLLM 수정 요청 %d곳(보낸 대상 %d곳) / 작업 %d개 / 호출 %d회" % (n_tgt, n_tgt, n_tgt, n_task, n_edit) in rc["trace"]
      and "한 작업에 여러 의도의 대상이 함께 들면 의도마다 되풀이해 적힌다" in rc["trace"])
check("C6. 의도별 집계 줄(로그·요청 추적)의 꼴은 그대로: sLLM 수정 요청 N(보낸 것 N, 작업 1, 호출 M)",
      bool(rows) and "집계: 대상 %s / 규칙 수정 0 / sLLM 수정 요청 %s(보낸 것 %s, 작업 %s, 호출 %d)" % (rows[0][1], rows[0][3], rows[0][4], rows[0][5], n_edit) in rc["trace"])

# ---------------------------------------------------------------- D. 연결 확인도 호출이다
rd = full("a_3", FV, edit=edit_a, server_config=sp_on)
c = rd["counts"]
print("  D:", {k: c.get(k) for k in ("calls", "calls_all")}, rd["got"], c.get("side"))
check("D1. 연결 확인의 생성 요청 1회가 호출 수에 들어감(수정 작업 2 + 연결 확인 1 = 서버가 받은 3)",
      rd["got"]["ping"] == 1 and rd["got_all"] == 3 and unit(rd, "호출(회)") == 3 and "연결 확인 1회" in sec6(rd)
      and "| 3단계 sLLM 수정 | 2 | 0 | 2 | 2 | 1 | 2 | 2 | 0 | 0 |" in rd["report"])

check("판 0.21.1 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 21, 1))
srv.shutdown()
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("  [%s] %s" % ("통과" if ok else "실패", n))
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
