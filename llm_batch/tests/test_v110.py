"""0.11.0 의 시험: --force-fix (모델이 요청한 정의를 도구가 찾지 못했을 때의 처리)

사용: python test_v110.py <vupdate.py 가 있는 폴더> <작업 폴더>

확인하는 것
  1. false(기본): 지금과 같이 수동 검토로 두고, --force-fix true 를 안내한다
  2. true: 정의 없이 다시 묻는다(물음에 '찾을 수 없다'는 줄이 붙는다). 받은 수정은 '근거 없이 강제 수정'으로 표시하고 보고서에 따로 센다
  3. true: 정의를 모르는 이름에 sizeof·필드 접근·캐스팅을 새로 붙인 블록은 받지 않고 사유를 붙여 다시 묻는다
  4. true: 다시 물었는데 또 정의를 요청하거나 NO_CHANGE 면 수동 검토로 둔다
  5. 명령줄의 값, 설정 limits.force_fix, 이어서 실행할 때의 값
모델은 이 파일 안의 모의 서버다. 실제 sLLM 이 '그 이름에 기대지 말라'는 지시를 지키는지는 이 시험으로 확인되지 않는다.
"""
import json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
import vtest_shim  # noqa: F401  (0.15.0) 옛 시험은 옛 기본값으로

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))


PAD = "".join("// 사이 줄 %d\n" % i for i in range(40))      # 지점마다 따로 작업이 되도록 떨어뜨린다(묶는 기준 30줄)
SRC = """#include <string.h>
#include "ExtTypes.h"

int FnOk(EXT_T* p, char* szOut)
{
    if (p->nLen > 0)
        CopyVal(szOut, p);
    return 0;
}
""" + PAD + """
int FnBad(EXT_T* p, char* szOut)
{
    CopyVal(szOut, p);
    return 0;
}
""" + PAD + """
int FnAgain(EXT_T* p, char* szOut)
{
    CopyVal(szOut, p);
    return 1;
}
""" + PAD + """
int FnNo(EXT_T* p, char* szOut)
{
    CopyVal(szOut, p);
    return 2;
}
"""
pkg = os.path.join(work, "pkg")
V.write_bytes(os.path.join(pkg, "Src", "Use.cpp"), SRC.replace("\n", "\r\n").encode("cp949"))
ANS = {"intents": [{"type": "modify", "instruction": "CopyVal 호출 앞에 szOut 이 NULL 인지 검사를 추가한다", "names": ["CopyVal"],
                    "words": [], "construct": "call", "files": []}]}


def block(search, replace):
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (search, replace)


def answer(user):
    """함수 이름으로 시나리오를 고른다. 정의 없이 다시 물은 물음에는 '찾을 수 없다'는 줄이 붙는다"""
    if "[요청 원문]" in user:
        return json.dumps(ANS, ensure_ascii=False)
    m = re.search(r"int (Fn\w+)\(", user)
    fn = m.group(1) if m else ""
    told = "정의는 패키지 안에서 찾을 수 없다" in user
    if not told:
        return "NEED_CONTEXT: EXT_T"
    if fn == "FnOk":
        return block("        CopyVal(szOut, p);", "        if (szOut != NULL)\n            CopyVal(szOut, p);")
    if fn == "FnBad":
        if "새로 썼다" in user:                      # 사유를 받은 뒤에는 기대지 않는 수정으로 답한다
            return block("    CopyVal(szOut, p);", "    if (szOut != NULL)\n        CopyVal(szOut, p);")
        return block("    CopyVal(szOut, p);", "    if (szOut != NULL)\n        memset(szOut, 0, sizeof(EXT_T));\n    CopyVal(szOut, p);")
    if fn == "FnAgain":
        return "NEED_CONTEXT: EXT_T"
    return "NO_CHANGE"


class Mock:
    def __init__(self):
        self.prompts = []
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
                user = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["messages"][-1]["content"]
                outer.prompts.append(user)
                self._send({"choices": [{"message": {"content": answer(user)}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


mock = Mock()


def run(tag, **over):
    base = dict(from_vs="2010", no_compile=True, ask=["CopyVal 호출 앞에 szOut 이 NULL 인지 검사를 추가한다"], max_parallel=1)
    base.update(over)
    ns = V._selftest_ns(os.path.join(work, tag), pkg, mock.url, **base)
    ctx = V._make_ctx(ns)
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"code": code, "run": ctx.run_dir, "opt": V.force_fix_on(ctx),
               "manual": [dict(r) for r in st.q("SELECT line, note FROM issues WHERE status='manual' ORDER BY line")],
               "edits": [dict(r) for r in st.q("SELECT before, after, note, status FROM edits WHERE origin='llm' ORDER BY start")]}
    finally:
        ctx.store.close()
        V._SINK.close()
    for name, rel in (("log", ("logs", "run.log")), ("report", ("out", "report.md"))):
        res[name] = open(os.path.join(res["run"], *rel), encoding="utf-8").read()
    p = os.path.join(res["run"], "out", "changed", "Src", "Use.cpp")
    res["src"] = open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else ""
    return res


# ---------------------------------------------------------------- 1. false(기본)
r0 = run("off")
check("false(기본): 설정에서도 꺼져 있고, 정의를 찾지 못한 4곳을 모두 수동 검토로 둠", r0["opt"] is False and len(r0["manual"]) == 4 and not r0["edits"])
check("false: 사유에 찾지 못한 이름과 --fix-level 3 의 안내(0.15.0)", all("요청한 정의를 찾지 못함(EXT_T)" in m["note"] and "--fix-level 3" in m["note"] for m in r0["manual"]))
check("false: 정의 없이 다시 묻지 않음", not any("정의는 패키지 안에서 찾을 수 없다" in p for p in mock.prompts))

# ---------------------------------------------------------------- 2~4. true
mock.prompts.clear()
r1 = run("on", force_fix="true")
fixed = {"FnOk": "        if (szOut != NULL)\n            CopyVal(szOut, p);", "FnBad": "    if (szOut != NULL)\n        CopyVal(szOut, p);"}
check("true: 정의 없이 다시 물은 물음에 '찾을 수 없다, 기대지 않는다, 다시 요청하지 않는다'는 줄이 [추가 정의]로 붙음",
      any("[추가 정의]" in p and "EXT_T: 이 이름의 정의는 패키지 안에서 찾을 수 없다" in p and "EXT_T 의 정의를 다시 요청하지 않는다" in p for p in mock.prompts))
check("true: 기대지 않는 수정은 받아 들어감(FnOk)", fixed["FnOk"] in r1["src"])
check("true: sizeof(정의를 모르는 이름)을 새로 쓴 블록은 받지 않고, 사유를 붙여 다시 물은 뒤의 수정이 들어감(FnBad)",
      "sizeof(EXT_T)" not in r1["src"] and fixed["FnBad"] in r1["src"]
      and any("정의를 모르는 EXT_T 에 sizeof 을(를) 새로 썼다" in p for p in mock.prompts)
      and "수정 블록 기각(정의 없이 수정)" in r1["log"])
check("true: 받은 수정 2건에 '근거 없이 강제 수정' 표시", len(r1["edits"]) == 2 and all("근거 없이 강제 수정(정의를 찾지 못함: EXT_T)" in e["note"] for e in r1["edits"]))
check("true: 보고서 7절에 강제 수정을 따로 셈", "**근거 없이 강제 수정한 것 2건(--fix-level 3).**" in r1["report"])
again = [m for m in r1["manual"] if "또 정의를 요청함" in m["note"]]
no = [m for m in r1["manual"] if "정의(EXT_T)를 찾지 못한 채 물었고 sLLM 이 고치지 않음" in m["note"]]
check("true: 다시 물었는데 또 정의를 요청하면 수동 검토(FnAgain). NO_CHANGE 도 건너뜀으로 두지 않고 수동 검토(FnNo. 정의가 없어서 못 고쳤을 수 있다)",
      len(again) == 1 and len(no) == 1 and len(r1["manual"]) == 2 and "    CopyVal(szOut, p);\n    return 1;" in r1["src"])
check("true: 로그에 정의 없이 다시 묻는다는 줄", "요청한 정의 EXT_T 를 찾지 못해 정의 없이 다시 묻습니다(--fix-level 3)" in r1["log"])

# ---------------------------------------------------------------- 5. 단위: 블록 검사
t = {"forced": ["EXT_T", "pRec"]}
cases = [("a = 1;", "a = sizeof(EXT_T);", True), ("x;", "_countof(pRec);", True), ("f(pRec);", "f(pRec->nLen);", True),
         ("g(p);", "g((EXT_T*)p);", True), ("h();", "EXT_T stTmp;\nh();", True), ("f(pRec);", "if (pRec) f(pRec);", False),
         ("n = sizeof(EXT_T);", "m = sizeof(EXT_T);", False), ("f(EXT_T_SIZE);", "f(EXT_T_SIZE + 1);", False), ("s = \"EXT_T x;\";", "s = \"EXT_T y;\";", False)]
got = [bool(V._forced_check(t, [{"before": b, "after": a}])) for b, a, _w in cases]
check("블록 검사: sizeof·_countof·필드 접근·캐스팅·타입 선언을 새로 쓴 것만 잡고, 원래 있던 꼴·다른 이름·문자열 안은 잡지 않음",
      got == [w for _b, _a, w in cases])
if got != [w for _b, _a, w in cases]:
    print(got)

class _C:
    def __init__(self, opt, cfg):
        self.opts, self.cfg = {"force_fix": opt}, {"limits": ({"force_fix": cfg} if cfg is not None else {})}


check("값의 우선순위(0.15.0): 명령줄의 --fix-level > 설정 limits.force_fix > 단계의 값(기본 3 은 켬)",
      [V.force_fix_on(_C(o, c)) for o, c in ((None, None), (None, True), (None, "true"), (False, True), (True, False), (None, "false"))]
      == [True, True, True, False, True, False])
saved = V.collect_opts(V._selftest_ns(os.path.join(work, "x"), pkg, "", fix_level="3"))
again = V.collect_opts(V._selftest_ns(os.path.join(work, "x"), pkg, ""), saved)
again2 = V.collect_opts(V._selftest_ns(os.path.join(work, "x"), pkg, "", fix_level="1"), saved)
check("이어서 실행: 다시 주지 않으면 처음 실행의 값, 다시 주면 그 값", saved["force_fix"] is True and again["force_fix"] is True and again2["force_fix"] is False)

mock.srv.shutdown()
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
