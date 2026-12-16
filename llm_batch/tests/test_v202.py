"""0.20.2: 사용자 요청과 기본 설정(선언 유지 제약)이 부딪힐 때는 기본 설정이 먼저, 요청은 기각(문서 130).
사용: python test_v202.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 요청문 분석이 의도마다 iface(keep 선언 유지 / change 선언 변경 / unknown)를 낸다
  B. change 인데 기본 설정이 막으면(limit 모드에서 부르는 곳이 있음, 가상 함수) sLLM 에 보내지 않고 '요청 기각(기본 설정과 충돌)'
  C. change 이고 기본 설정이 허용하면(--fix-level 3) 보내고 지침에 '선언과 구현을 함께 바꾼다'
  D. keep 이면 지침에 '선언 유지', 선언을 바꾼 블록은 기각, 그래도 선언을 고쳐야만 한다는 보류는 '요청 기각(선언 유지 요청으로는 풀 수 없음)'
  E. unknown 은 지금과 같다(기본 제약)
sLLM 은 흉내 낸다. 실제 gemma4 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계 일부만 돌린 뒤에도 스냅샷을 읽는다
import json, os, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []
NEW = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 2)


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


STATE = {"intent": None, "fix": []}                             # 분석 답(의도 JSON), 수정 물음의 답 차례


class Srv(BaseHTTPRequestHandler):
    """모의 sLLM: 요청문 분석에는 STATE['intent'], 수정 물음에는 STATE['fix'] 를 차례로"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        elif "[요청 원문]" in user:
            ANALYZE.append(user)
            out = json.dumps({"intents": [STATE["intent"]]}, ensure_ascii=False)
        else:
            PROMPTS.append(user)
            fx = STATE["fix"]
            out = fx[min(len(PROMPTS) - 1, len(fx) - 1)] if fx else "NO_CHANGE"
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


PROMPTS, ANALYZE = [], []
srv = ThreadingHTTPServer(("127.0.0.1", 0), Srv)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
sp = os.path.join(work, "server.json")
with open(sp, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": False}}, fh)


def intent(text, names, iface):
    """모의 분석 답의 의도 하나(iface 가 None 이면 항목을 빼서 옛 답처럼)"""
    it = {"type": "modify", "instruction": text, "names": names, "words": [], "construct": "any", "files": []}
    if iface is not None:
        it["iface"] = iface
    return it


def run(tag, pkg, ask, it, fix=(), **kw):
    """요청문 하나로 끝까지 돌린다. 돌려주는 값: {"prompts", "issues", "report", "trace", "plan"}"""
    del PROMPTS[:], ANALYZE[:]
    STATE["intent"], STATE["fix"] = it, list(fix)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, from_vs="2008", no_compile=True, max_parallel=1, ask=[ask],
                                     server_config=sp, **kw))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        iss = [dict(r) for r in ctx.store.q("SELECT rule_id, path, line, status, llm, note FROM issues WHERE source='request'")]
        rep = open(ctx.p("out", "report.md"), encoding="utf-8").read()
        trace = open(ctx.p("out", "ask_trace.md"), encoding="utf-8").read()
        plan = ctx.store.get_meta("ask_plan", []) or []
    finally:
        ctx.store.close()
        V._SINK.close()
    return {"prompts": list(PROMPTS), "analyze": list(ANALYZE), "issues": iss, "report": rep, "trace": trace, "plan": plan}


# ---------------------------------------------------------------- 패키지: 부르는 곳이 있는 함수, 가상 함수, 선언과 구현이 다른 멤버
pkg = os.path.join(work, "pkg")
put(pkg, "Inc/m.h", "#ifndef M_H\n#define M_H\nint Calc(int a);\nclass CShape\n{\npublic:\n    virtual void Draw(int x);\n};\n"
    "class CMgr\n{\npublic:\n    int Load(const char* p);\n};\n#endif\n")
put(pkg, "Src/a.cpp", '#include "../Inc/m.h"\nint Calc(int a)\n{\n    return a + 1;\n}\nvoid CShape::Draw(int x)\n{\n    x = x + 1;\n}\n'
    "int CMgr::Load(char* p)\n{\n    return p ? 1 : 0;\n}\n")
put(pkg, "Src/b.cpp", '#include "../Inc/m.h"\nint Use()\n{\n    return Calc(1) + Calc(2);\n}\n')
put(pkg, "Src/c.cpp", '#include "../Inc/m.h"\nint Solo(int a)\n{\n    return a * 2;\n}\n')

try:
    # B1. change + limit(기본) + 부르는 곳 있음 -> 보내지 않고 기각
    rb = run("b1", pkg, "Calc 함수에 인자 b 를 추가해 줘", intent("Calc 함수에 인자 b 를 추가한다", ["Calc"], "change"), fix_level="1")
    calc = [i for i in rb["issues"] if i["rule_id"].startswith("ASK-1")]
    check("A1. 요청문 분석 지시문이 iface(keep/change/unknown)를 묻는다", rb["analyze"] and '"iface": "unknown"' in rb["analyze"][0] and "keep  기존 선언(헤더)을 그대로 두고" in rb["analyze"][0])
    check("A2. 요청 추적에 의도의 선언(iface) 칸이 나옴", "| 선언(iface) |" in rb["trace"] and "| 변경 |" in rb["trace"])
    check("B1. 선언 변경 요청 + limit 모드 + 부르는 곳 있음: sLLM 에 보내지 않음", calc and not rb["prompts"] and all(i["llm"] == 0 for i in calc))
    check("B2. 그 줄들은 '요청 기각(기본 설정과 충돌)' 과 까닭(부르는 곳, --fix-level 3)을 적은 수동 검토",
          calc and all(i["status"] == "manual" and (i["note"] or "").startswith("요청 기각(기본 설정과 충돌): Calc 을(를) 부르는 곳이 2곳") for i in calc)
          and "--fix-level 3(전파)" in calc[0]["note"])
    check("B3. 보고서에 사용자 요청 기각 줄", "- 사용자 요청 기각(기본 설정과 충돌하거나 요청 조건으로 풀 수 없음. 기본 설정이 먼저다): %d곳" % len(calc) in rb["report"])

    # B4. change + 가상 함수: --fix-level 3 이어도 기각
    rv = run("b4", pkg, "CShape::Draw 에 인자 y 를 추가해 줘", intent("Draw 에 인자 y 를 추가한다", ["Draw"], "change"), fix_level="3")
    dr = [i for i in rv["issues"] if i["rule_id"].startswith("ASK-1")]
    check("B4. 가상 함수의 선언 변경 요청은 전파 모드(--fix-level 3)여도 기각(기본 설정이 먼저)",
          dr and not rv["prompts"] and all((i["note"] or "").startswith("요청 기각(기본 설정과 충돌): Draw 은(는) 가상 함수다") for i in dr))

    # C. change + --fix-level 3 + 부르는 곳이 있는 일반 함수: 보내고 지침에 선언 변경
    rc = run("c", pkg, "Calc 함수에 인자 b 를 추가해 줘", intent("Calc 에 인자 b 를 추가한다", ["Calc"], "change"), fix_level="3")
    check("C1. 기본 설정(--fix-level 3 전파)이 허용하는 선언 변경 요청은 보내고 지침에 '선언·정의·호출을 함께 바꾼다'",
          rc["prompts"] and "요청 분석: 선언(인터페이스)을 바꾸는 요청이고, 기본 설정(영향도 propagate)이 허용하는 변경이다" in rc["prompts"][0]
          and not any((i["note"] or "").startswith("요청 기각(기본 설정과 충돌)") and i["llm"] == 0 for i in rc["issues"]))
    rs = run("c2", pkg, "Solo 함수에 인자 b 를 추가해 줘", intent("Solo 에 인자 b 를 추가한다", ["Solo"], "change"), fix_level="3")
    so = [i for i in rs["issues"] if i["rule_id"].startswith("ASK-1")]
    check("C2. 전파 모드에서도 부르는 곳이 보이지 않는 함수(콜백·패키지 밖)의 선언 변경 요청은 받는 쪽 검사와 같은 기준으로 미리 기각",
          so and not rs["prompts"] and all("이름으로 부르는 곳이 패키지에 보이지 않는다" in (i["note"] or "") for i in so))

    # D. keep: 지침, 선언을 바꾼 블록 기각, 선언을 고쳐야만 한다는 보류는 요청 기각
    head = "<<<<<<< SEARCH\nint CMgr::Load(char* p)\n=======\nint CMgr::Load(char* p, int n)\n>>>>>>> REPLACE"
    rk = run("d", pkg, "CMgr::Load 의 구현을 헤더 선언에 맞춰 줘. 헤더는 그대로 둬",
             intent("CMgr::Load 의 구현을 헤더의 선언에 맞춘다. 헤더의 선언은 바꾸지 않는다", ["Load"], "keep"),
             fix=[head, "HOLD: [범위밖] 헤더의 선언을 바꿔야 한다", "HOLD: [범위밖] 헤더의 선언을 바꿔야 한다"])
    ld = [i for i in rk["issues"] if i["rule_id"].startswith("ASK-1") and i["path"] == "Src/a.cpp"]
    check("D1. 선언 유지 요청의 지침: 머리·선언을 바꾸지 말고 구현을 기존 선언에 맞춘다",
          rk["prompts"] and "요청 분석: 기존 선언(헤더)을 유지하는 요청이다" in rk["prompts"][0])
    check("D2. 선언을 바꾼 블록은 '선언 유지 요청' 으로 기각해 다시 묻는다",
          any("[이전 응답이 기각된 이유]" in q and "이 요청은 기존 선언(헤더)을 유지하는 요청이다(요청 분석 keep)" in q for q in rk["prompts"]))
    check("D3. 그래도 선언을 고쳐야만 한다는 보류는 '요청 기각(기존 선언 유지 요청으로는 풀 수 없음)'",
          ld and any((i["note"] or "").startswith("요청 기각(기존 선언 유지 요청으로는 풀 수 없음, 모델 판단)") for i in ld))
    check("D4. 보고서의 끝난 까닭에 그 갈래", "요청 기각: 기존 선언 유지 요청으로는 풀 수 없음(모델 판단): 2개" in rk["report"])

    # E. unknown(항목 없음 포함): 지금과 같다
    ru = run("e", pkg, "Calc 를 손봐 줘", intent("Calc 를 손본다", ["Calc"], None))
    cu = [i for i in ru["issues"] if i["rule_id"].startswith("ASK-1")]
    check("E1. iface 가 없는 옛 답은 unknown: 기각하지 않고 보내며 선언 지침도 붙이지 않음",
          ru["prompts"] and not any((i["note"] or "").startswith("요청 기각") for i in cu) and "요청 분석: " not in ru["prompts"][0])
    check("E2. 모르는 iface 값은 unknown 으로 보고 그렇게 적음", NEW and V._check_intents({"intents": [dict(intent("x", ["Calc"], "maybe"))]}, "x")[0][0]["iface"] == "unknown")
finally:
    srv.shutdown()

check("판 0.20.2 이상", NEW)
ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
