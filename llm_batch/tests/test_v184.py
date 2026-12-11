"""0.18.4: 2026-12-11 재개선 리뷰 4건(커서 치환 금지 문구, 대상별 커서 정책, 관계 근거 전부 수집, 한 줄 클래스 멤버 선언). 문서 111.
사용: python test_v183.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 금지 문구: '커서 치환은 하지않는다', '커서 위치는 변경하지말고 배열만 구조체로 변환해줘' 는 커서를 바꾸지 않는다. 허용·금지가 섞이거나 조건부면 유지하고 사유를 적는다
  B. 대상별 정책: 'ParseA 는 커서 치환, ParseB 는 커서 유지' 는 ParseA 만 바꾸고 ParseB 의 커서 위치는 수정 레코드도 만들지 않는다. 공통 + 대상별 예외도 나눈다
  C. 관계 근거 전부: 같은 헤더 타입을 4바이트·8바이트로 복사하면(앞 4바이트만 전문과 같은 배치) 복사 순서와 상관없이 후보 충돌로 보류
  D. 한 줄 클래스: 'class CProc { public: … private: MSG m_stM; char m_szName[10]; };' 의 멤버도 찾아 커서 접근을 모두 바꾼다
  E. 동작: 바꾼 결과를 g++ 로 실행한 출력이 원본과 같다(g++ 가 있을 때)
모델은 모의 서버(요청문 분석)만 쓴다. 실제 cl 로는 확인하지 않는다.
"""
import json, os, re, shutil, subprocess, sys, threading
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
    for name, rel in (("report", ("out", "report.md")), ("scan", ("out", "struct_scan.md"))):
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
typedef struct _FLAT { char szLen[4]; char szTr[4]; char szName[10]; char szAmt[6]; } FLAT;
typedef struct _HX { char szLen[4]; char szX[2]; char szY[2]; } HX;
#pragma pack(pop)
class CProc { public: int ParseA(char* pOut); int ParseB(char* pOut); int Rel48(char* pOut); int Rel84(char* pOut); int Get() { return m_n; } private: MSG m_stM; char m_szName[10]; int m_n; };
#endif
"""
BODY = """{
    char %s[sizeof(MSG)];
    int  nPos = 0;
    ReadMsg(%s, sizeof(%s));
    memcpy(pOut, %s + nPos, sizeof(m_stM.szCd));
    nPos += sizeof(m_stM.szCd);
    memcpy(pOut + 4, %s + nPos, sizeof(m_szName));
    nPos += sizeof(m_szName);
    memcpy(pOut + 14, %s + nPos, 6);
    return 0;
}
"""
PROC = '#include "Lst.h"\n\n' + "int CProc::ParseA(char* pOut)\n" + BODY % (("ab",) * 6) + "\nint CProc::ParseB(char* pOut)\n" + BODY % (("bb",) * 6) + """
int CProc::Rel48(char* pOut)
{
    char gb[sizeof(FLAT)];
    HX   stX;
    ReadMsg(gb, sizeof(gb));
    memcpy(&stX, gb, 4);
    memcpy(&stX, gb, 8);
    memcpy(pOut, gb, 4);
    memcpy(pOut + 4, gb + 4, 4);
    memcpy(pOut + 8, gb + 8, 10);
    memcpy(pOut + 18, gb + 18, 6);
    return 0;
}

int CProc::Rel84(char* pOut)
{
    char hb[sizeof(FLAT)];
    HX   stX;
    ReadMsg(hb, sizeof(hb));
    memcpy(&stX, hb, 8);
    memcpy(&stX, hb, 4);
    memcpy(pOut, hb, 4);
    memcpy(pOut + 4, hb + 4, 4);
    memcpy(pOut + 8, hb + 8, 10);
    memcpy(pOut + 18, hb + 18, 6);
    return 0;
}
"""
pkg = os.path.join(work, "P")
V.write_bytes(os.path.join(pkg, "Src", "Lst.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
GPP = shutil.which("g++")
CONV_A = "memcpy(pOut + 4, ab + offsetof(MSG, szName), sizeof(m_szName));"
CONV_B = "memcpy(pOut + 4, bb + offsetof(MSG, szName), sizeof(m_szName));"

# ---------------------------------------------------------------- A. 금지 문구
INT = [{"type": "array_to_struct", "instruction": "전문 버퍼를 구조체 필드 접근으로 바꾼다", "names": ["ParseA", "ParseB"]}]
m = Mock(INT)
res = {}
for tag, text in (("no1", "ParseA, ParseB 의 전문 버퍼를 구조체로 바꿔줘. 커서 치환은 하지않는다"),
                  ("no2", "ParseA, ParseB 의 커서 위치는 변경하지말고 배열만 구조체로 변환해줘"),
                  ("mix", "ParseA, ParseB 의 전문 버퍼를 구조체로 바꿔줘. 커서는 치환해줘. 커서는 그대로 둬"),
                  ("may", "ParseA, ParseB 의 전문 버퍼를 구조체로 바꿔줘. 커서는 가능하면 치환해줘"),
                  ("ab", "ParseA 함수는 커서를 치환하고 ParseB 함수는 커서 위치를 변경하지 말 것. 전문 버퍼를 구조체로 바꿔줘"),
                  ("ab2", "ParseA ParseB 전문 버퍼를 구조체로 바꿔줘. 커서는 모두 치환하되 ParseB 는 유지"),
                  ("yes", "ParseA, ParseB 의 전문 버퍼를 구조체로 바꾸고 커서 위치 계산도 offsetof 로 치환해 줘")):
    res[tag] = run(tag, pkg, mock=m, ask=[text])
m.close()
src = lambda t, f: fbody(res[t]["src"], f)
check("A. '커서 치환은 하지않는다' 는 커서를 바꾸지 않음",
      "offsetof" not in src("no1", "ParseA") + src("no1", "ParseB"))
check("A. '커서 위치는 변경하지말고 배열만 구조체로 변환해줘' 는 커서를 바꾸지 않음(뒤 절의 '변환' 은 커서 정책이 아님)",
      "offsetof" not in src("no2", "ParseA") + src("no2", "ParseB"))
check("A. 허용과 금지가 섞이면 유지하고 보고서에 사유(허용 '…' 과 금지 '…')를 적음",
      "offsetof" not in src("mix", "ParseA") + src("mix", "ParseB") and "허용('커서는 치환해줘')과 금지('커서는 그대로 둬')가 함께 있어 바꾸지 않음" in res["mix"]["report"])
check("A. 조건부 표현('가능하면')은 유지하고 사유를 적음",
      "offsetof" not in src("may", "ParseA") + src("may", "ParseB") and "조건부이거나 불명확한 표현" in res["may"]["report"])
check("A. 분명한 허용 문구는 지금처럼 바꿈", CONV_A in src("yes", "ParseA") and CONV_B in src("yes", "ParseB"))

# ---------------------------------------------------------------- B. 대상별 정책
check("B. 'ParseA 는 커서 치환, ParseB 는 커서 유지' 면 ParseA 만 바꾸고 ParseB 의 커서 위치는 그대로",
      CONV_A in src("ab", "ParseA") and "offsetof" not in src("ab", "ParseB"))
ed = res["ab"]["edits"]
lines = PROC.split("\n")
b0 = next(k for k, l in enumerate(lines, 1) if l.startswith("int CProc::ParseB("))
b1 = next(k for k, l in enumerate(lines, 1) if l.startswith("int CProc::Rel48("))
a0 = next(k for k, l in enumerate(lines, 1) if l.startswith("int CProc::ParseA("))
in_b = [e for e in ed if e["origin"] == "request" and e["line"] and b0 <= e["line"] < b1]
in_a = [e for e in ed if e["origin"] == "request" and e["line"] and a0 <= e["line"] < b0]
check("B. ParseB 의 커서 주소는 수정 레코드도 만들지 않음(ParseA 에는 있음)", in_a and not in_b)
check("B. 공통 정책 + 대상별 예외('커서는 모두 치환하되 ParseB 는 유지')", CONV_A in src("ab2", "ParseA") and "offsetof" not in src("ab2", "ParseB"))
check("B. 보고서에 대상별 정책과 원문 위치를 적음",
      re.search(r"\| [^|]*-buf \| (?:CProc::)?ParseA \| 바꿈\(근거가 입증된 접근만\) \| 요청문\(대상 (?:CProc::)?ParseA\): 'ParseA 함수는 커서를 치환하고'\(\d+~\d+자\)", res["ab"]["report"]) is not None
      and re.search(r"\| [^|]*-buf \| (?:CProc::)?ParseB \| 바꾸지 않음 \| 요청문\(대상 (?:CProc::)?ParseB\): 'ParseB 함수는 커서 위치를 변경하지 말 것'\(\d+~\d+자\)", res["ab"]["report"]) is not None)
plan_ab = json.loads(open(os.path.join(res["ab"]["run"], "out", "ask_plan.json"), encoding="utf-8").read()) if os.path.isfile(os.path.join(res["ab"]["run"], "out", "ask_plan.json")) else {}
cp = [i.get("cursor_policy") for a in (plan_ab.get("plan") or plan_ab.get("asks") or []) for i in a.get("intents") or [] if i.get("cursor_policy")] if isinstance(plan_ab, dict) else []
check("B. 요청 계획(ask_plan.json)에 정책의 원문 위치와 대상을 남김",
      bool(cp) and cp[0]["by"] in ({"ParseA": "replace", "ParseB": "keep"}, {"CProc::ParseA": "replace", "CProc::ParseB": "keep"}) and all("s" in x and "e" in x and "target" in x for x in cp[0]["evidence"]))

# ---------------------------------------------------------------- C·D. 관계 근거 전부, 한 줄 클래스(요청 파일 cursor: replace)
rf = run("file", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace"}]})
for f_, b_ in (("Rel48", "gb"), ("Rel84", "hb")):
    sec = scan_sec(rf["scan"], f_, b_)
    check("C. 같은 헤더 타입을 %s 순서로 복사해도 후보 충돌로 보류(앞 4바이트만 같은 배치)" % ("4 -> 8바이트" if f_ == "Rel48" else "8 -> 4바이트"),
          "offsetof" not in fbody(rf["src"], f_) and "실제 후보 충돌" in sec and "HX" in sec)
check("D. 한 줄 클래스 선언의 멤버(m_stM, m_szName)도 찾아 커서 접근 2곳을 모두 바꿈",
      "memcpy(pOut + 4, ab + offsetof(MSG, szName), sizeof(m_szName));" in fbody(rf["src"], "ParseA")
      and "memcpy(pOut + 14, ab + offsetof(MSG, szAmt)," in fbody(rf["src"], "ParseA"))
cur_ex = [c[1] for v in rf["layout"].values() for c in (v if isinstance(v, list) else []) if c and c[0] == "=expr"]
check("D. 검사 식은 실제 멤버 선언의 타입(sizeof(((MSG*)0)->szCd), sizeof(char[10]))", "sizeof(((MSG*)0)->szCd)" in cur_ex and "sizeof(char[10])" in cur_ex)

# ---------------------------------------------------------------- E. 동작
if GPP:
    def gpp(tag, src_, calls):
        """g++ 로 컴파일해 메서드들을 부르고 출력(16진)"""
        d = os.path.join(work, "gpp_" + tag)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "Lst.h"), "w").write(H)
        main = ['#include <stdio.h>', '#include <string.h>', '#include <stddef.h>',
                'static void ReadMsg(char* p, int n) { for (int i = 0; i < n; i++) p[i] = (char)(33 + i % 90); }', src_, 'int main() {', '  CProc c;']
        for f_ in calls:
            main.append('  { char o[256]; memset(o, 0, sizeof(o)); c.%s(o); for (int i = 0; i < 32; i++) printf("%%02x", (unsigned char)o[i]); printf("\\n"); }' % f_)
        main.append('  return 0; }')
        open(os.path.join(d, "m.cpp"), "w").write("\n".join(main))
        rr = subprocess.run([GPP, "-w", "-o", os.path.join(d, "m"), os.path.join(d, "m.cpp")], capture_output=True, text=True)
        if rr.returncode:
            return "컴파일 실패: " + rr.stderr[:300]
        return subprocess.run([os.path.join(d, "m")], capture_output=True, text=True).stdout
    calls = ["ParseA", "ParseB", "Rel48", "Rel84"]
    o0 = gpp("orig", PROC, calls)
    check("E. 바꾼 결과를 g++ 로 실행한 출력이 원본과 같음(요청 파일, 요청문 대상별 정책)",
          o0 and not o0.startswith("컴파일 실패") and o0 == gpp("file", rf["src"], calls) and o0 == gpp("ab", res["ab"]["src"], calls))
else:
    print("[건너뜀] g++ 가 없어 동작 비교는 하지 않음")

check("판 0.18.4 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 4))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
