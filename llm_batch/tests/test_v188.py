"""0.18.8: 2026-12-11 추가 개선 2건(요청 종속 판정의 초기화와 요청 이력 분리, 등록되지 않은 외부 규칙 검출기). 문서 115.
사용: python test_v188.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 판정 초기화: 앞 요청(HDR 기준)이 헤더 밖으로 본 접근을 뒤 요청(MSG 기준)이 보류하면 수동 검토에 올린다.
     나누지 않은 버퍼(Two)와 같은 이름을 블록마다 선언해 나눈 버퍼(Dup2) 모두. 요청별 기록(REQ-1 헤더 밖 / REQ-2 보류)은 남는다
  B. 외부 규칙의 검출기(detector)가 없으면 시작할 때 한 번 오류 로그, report.md 에 설정 오류(없음) 표기, 파일마다 실패하지 않고 나머지 규칙으로 진행
  E. 동작: 바꾼 결과를 g++ 로 실행한 출력이 원본과 같다(g++ 가 있을 때)
모델은 쓰지 않는다. 실제 cl 로는 확인하지 않는다.
"""
import json, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW221 = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 1)   # (0.22.1) 종료 코드 1 의 뜻이 넓어지고(확인할 수정, 쓰이는 백업 이름 파일), 요청 대상의 미수정은 수동 검토, gets 는 지침의 꼴만 받는다

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


class Mock:
    """모의 sLLM: 요청문 분석에는 정해 둔 의도를 돌려주고, 그 밖의 요청에는 NO_CHANGE"""

    def __init__(self, intents):
        outer = self
        self.intents = intents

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
                if "[요청 원문]" in user:
                    out = json.dumps({"intents": [dict({"instruction": "", "names": [], "words": [], "construct": "any", "files": []}, **i)
                                                  for i in outer.intents]}, ensure_ascii=False)
                elif "[후보]" in user:
                    out = '{"keep": [1]}'
                else:
                    out = "NO_CHANGE"
                self._send({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()


def run(tag, pkg, mock=None, request=None, limits=None, **over):
    """파이프라인 전체를 돌리고 결과를 모은다(limits: 실행 설정 덮어쓰기)"""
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
    ctx.cfg["limits"].update(limits or {})
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"code": code, "run": ctx.run_dir, "layout": st.get_meta("sx_layout_checks", {}) or {},
               "edits": [dict(r) for r in st.q("SELECT e.id, e.path, e.origin, e.ref, e.status, e.before, e.after, i.line AS line FROM edits e "
                                                "LEFT JOIN issues i ON i.id = CAST(e.issue_ids AS INTEGER) ORDER BY e.id")]}
    finally:
        ctx.store.close()
        V._SINK.close()
    for name, rel in (("report", ("out", "report.md")), ("scan", ("out", "struct_scan.md")), ("manual", ("out", "manual_review.md"))):
        p = os.path.join(res["run"], *rel)
        res[name] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    p = os.path.join(res["run"], "out", "changed", "Src", "Proc.cpp")
    res["src"] = open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else ""
    return res


def fbody(src, name):
    """메서드 하나의 본문(다음 'int CProc::' 머리 앞까지)"""
    key = "int CProc::%s(" % name
    return src.split(key, 1)[1].split("\nint CProc::", 1)[0] if key in src else ""


def scan_sec(scan, func, buf):
    """struct_scan.md 에서 함수·버퍼 한 절"""
    m = re.search(r"### [^\n]*CProc::%s\(\) 의 버퍼 `%s`[^\n]*\n(.*?)(?=\n### |\Z)" % (func, buf), scan, re.S)
    return m.group(1) if m else ""




H = """#ifndef LST_H
#define LST_H
#include <string.h>
#pragma pack(push, 1)
typedef struct _MSG { char szCd[4]; char szName[10]; char szAmt[6]; } MSG;
typedef struct _HDR { char szLen[4]; char szTr[4]; } HDR;
typedef struct _FLAT { char szLen[4]; char szTr[4]; char szName[10]; char szAmt[6]; } FLAT;
#pragma pack(pop)
class CProc { public: int Two(char* pOut); int Dup2(char* pOut, int n); };
#endif
"""
B = """        ReadMsg(tb, sizeof(tb));
        memcpy(pOut, tb, 4);
        memcpy(pOut + 4, tb + 4, 4);
        memcpy(pOut + 8, tb + 8, 10);
        memcpy(pOut + 18, tb + 18, 6);
"""
PROC = '#include "Lst.h"\n\nint CProc::Two(char* pOut)\n{\n    char tb[sizeof(FLAT)];\n' + B + "    return 0;\n}\n\nint CProc::Dup2(char* pOut, int n)\n{\n    if (n) {\n        char tb[sizeof(FLAT)];\n" + B + \
       "    } else {\n        char tb[sizeof(FLAT)];\n" + B + "    }\n    return 0;\n}\n"
pkg = os.path.join(work, "P")
V.write_bytes(os.path.join(pkg, "Src", "Lst.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
GPP = shutil.which("g++")

# ---------------------------------------------------------------- A. 요청 종속 판정의 초기화
ra = run("judge", pkg, request={"features": [
    {"id": "REQ-1", "type": "buffer_fields", "targets": ["Two", "Dup2"], "struct": {"Two": "HDR", "Dup2": "HDR"}, "apply": False},
    {"id": "REQ-2", "type": "buffer_fields", "targets": ["Two", "Dup2"], "struct": {"Two": "MSG", "Dup2": "MSG"}}]})
check("A. 나누지 않은 버퍼(Two): REQ-1 이 헤더 밖으로 본 접근(줄 9, 10)을 REQ-2 가 MSG 경계 불일치로 보류하면 REQ-2 의 수동 검토에 올림",
      re.search(r"REQ-2 \|[^\n]*CProc::Two[^\n]*MSG 의 필드의 경계와 다름 2곳\(줄 9, 10\)", ra["manual"]) is not None)
check("A. 선언별로 나눈 버퍼(Dup2): 재분석 뒤에도 앞 요청의 헤더 밖 판정을 이어받지 않음(줄 21, 22, 28, 29 를 REQ-2 수동 검토에 올림)",
      re.search(r"REQ-2 \|[^\n]*CProc::Dup2[^\n]*MSG 의 필드의 경계와 다름 4곳\(줄 21, 22, 28, 29\)", ra["manual"]) is not None)
sec = re.search(r"### [^\n]*CProc::Dup2\(\) 의 버퍼 `pOut`[^\n]*\n(.*?)(?=\n### |\Z)", ra["scan"], re.S)
rows_ = [l for l in (sec.group(1) if sec else "").split("\n") if l.startswith("| ") and re.search(r"\| (8|18) \| (10|6) \|", l)]
check("A. 요청 이력은 남음: 행에 'REQ-1: 헤더(HDR, 8바이트) 밖' 과 'REQ-2: MSG 의 필드의 경계와 다름' 이 함께",
      len(rows_) == 4 and all("REQ-1: 헤더(HDR, 8바이트) 밖" in l and "REQ-2: MSG 의 필드의 경계와 다름" in l for l in rows_))
m_ = re.search(r"\| REQ-2 \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", ra["report"])
check("A. REQ-2 의 접근 집계에 정상 유지(헤더 밖)로 남은 것이 없음(집계와 수동 검토가 같은 판정)", m_ is not None and m_.group(3) == "0")
st_ = {"ok_keep": True, "outside": True, "kept_field": True, "pos_only": True, "out_was": "x", "llm_fix": {}, "loop_cell": {}, "by_req": {"R": {"out": "o"}}, "out": "o"}
if hasattr(V, "_sx_reset_judge"):
    V._sx_reset_judge(st_)
check("A. 판정 상태(정상 유지, 헤더 밖, 이미 필드, 주소만, sLLM 꼴, 반복 주소)는 지우고 요청 이력(by_req, out)은 남김",
      set(st_) == {"by_req", "out"})

# ---------------------------------------------------------------- B. 등록되지 않은 검출기
pb = os.path.join(work, "PB")
for i in range(3):
    V.write_bytes(os.path.join(pb, "Src", "a%d.cpp" % i), b"#include <winable.h>\r\nint f() { return 0; }\r\n")
rp = os.path.join(work, "rules.json")
with open(rp, "w", encoding="utf-8") as f_:
    json.dump([{"id": "R-X-NODET", "tier": "T3", "title": "없는 검출기", "detector": "no_such_det", "level": 3}], f_)
rb = run("nodet", pb, rules=rp, from_vs="2005")   # winable.h 규칙이 켜지는 원본 판
log = open(os.path.join(rb["run"], "logs", "run.log"), encoding="utf-8").read().split("\n")
errs = [l for l in log if "R-X-NODET" in l and " ERROR " in l]
check("B. 검출기가 없는 규칙은 시작할 때 한 번만 오류 로그(파일 3개에서 파일마다 실패하지 않음)",
      len(errs) == 1 and "검출기(detector) 'no_such_det' 가 없습니다" in errs[0] and not any("에서 실패" in l for l in log if "R-X-NODET" in l))
check("B. report.md 에 설정 오류와 '없음' 표기", "규칙 설정 오류 1건" in rb["report"] and re.search(r"\| R-X-NODET \| [^|]+ \| `no_such_det` \| 없음 \|", rb["report"]) is not None)
check("B. 나머지 규칙으로 진행(R-T2-WINABLE-H 가 3곳 탐지, 실행 끝까지)", rb["code"] in ((1,) if NEW221 else (0, None)) and rb["report"].count("R-T2-WINABLE-H") >= 1   # (0.22.1) 확인 표시가 붙은 규칙 수정이 있어 1
      and len([e for e in rb["edits"] if "winuser.h" in (e["after"] or "")]) == 3)
try:
    tr = V.run_rule_tests([{"id": "R-X-NODET", "tier": "T3", "title": "x", "detector": "no_such_det", "tests": [{"code": "int a;", "hits": 0}, {"code": "int b;", "hits": 0}]}])
    hit = V.rule_hits({"id": "R-X-NODET", "tier": "T3", "title": "x", "detector": "no_such_det"}, V.make_doc("t.cpp", b"int a;"), {})
    ok_b = len(tr) == 1 and "설정 오류" in tr[0][3] and hit == []
except Exception as ex:
    ok_b = False
check("B. 규칙 시험·탐지 함수도 예외 없이 설정 오류로 처리(시험 예마다 실패하지 않음)", ok_b)

# ---------------------------------------------------------------- E. 동작
if GPP:
    def gpp(tag, src_):
        """g++ 로 컴파일해 메서드들을 부르고 출력(16진)"""
        d = os.path.join(work, "gpp_" + tag)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "Lst.h"), "w").write(H)
        main = ['#include <stdio.h>', '#include <string.h>', '#include <stddef.h>',
                'static void ReadMsg(char* p, int n) { for (int i = 0; i < n; i++) p[i] = (char)(33 + i % 90); }', src_, 'int main() {', '  CProc c;']
        for call in ("c.Two(o)", "c.Dup2(o, 1)", "c.Dup2(o, 0)"):
            main.append('  { char o[256]; memset(o, 0, sizeof(o)); %s; for (int i = 0; i < 32; i++) printf("%%02x", (unsigned char)o[i]); printf("\\n"); }' % call)
        main.append('  return 0; }')
        open(os.path.join(d, "m.cpp"), "w").write("\n".join(main))
        rr = subprocess.run([GPP, "-w", "-o", os.path.join(d, "m"), os.path.join(d, "m.cpp")], capture_output=True, text=True)
        if rr.returncode:
            return "컴파일 실패: " + rr.stderr[:300]
        return subprocess.run([os.path.join(d, "m")], capture_output=True, text=True).stdout
    o0 = gpp("orig", PROC)
    check("E. 바꾼 결과를 g++ 로 실행한 출력이 원본과 같음", o0 and not o0.startswith("컴파일 실패") and ra["src"] and o0 == gpp("judge", ra["src"]))
else:
    print("[건너뜀] g++ 가 없어 동작 비교는 하지 않음")

check("판 0.18.8 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 8))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
