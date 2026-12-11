"""0.18.5: 2026-12-11 미개선 리뷰 4건(나열 대상의 커서 정책, 함수 한정 버퍼 정책, memcpy_s 길이, 무변경 접근의 정상 유지). 문서 112.
사용: python test_v183.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 나열 대상: 'ParseA와 ParseB의 커서는 치환하지 않는다' 는 두 함수 모두 유지(실행 설정이 replace 여도). 'A/B', 'A 및 B', 'A, B' 도 묶음. 허용도 묶음 전체
  B. 함수 한정 버퍼: '커서는 유지한다. ParseA함수의 buf 커서 위치도 치환한다' 는 ParseA 의 buf 만 바꾸고 ParseB 의 같은 이름 buf 는 유지. 함수 없이 적은 'buf' 는 모든 buf
  C. memcpy_s: 길이는 넷째 인자. 헤더를 4바이트만 복사하면(앞 4바이트는 전문과 같은 배치) 부분 관계로 보고 전문 기준으로 바꾼다(8바이트면 충돌 보류)
  D. 정상 유지: 관계·배치·길이가 맞고 바꿀 숫자만 없는 헤더 복사는 정상 유지로 세고 수동 검토에 올리지 않는다. 실제 충돌은 그대로 불일치·보류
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
typedef struct _FULL { HDR hdr; char szName[10]; char szAmt[6]; } FULL;
typedef struct _FLAT { char szLen[4]; char szTr[4]; char szName[10]; char szAmt[6]; } FLAT;
typedef struct _HX { char szLen[4]; char szX[2]; char szY[2]; } HX;
#pragma pack(pop)
class CProc
{
public:
    int ParseA(char* pOut);
    int ParseB(char* pOut);
    int S4(char* pOut);
    int S8(char* pOut);
    int Keep1(char* pOut);
    int Keep3(char* pOut);
private:
    MSG  m_stM;
    char m_szName[10];
};
#endif
"""
BODY = """{
    char buf[sizeof(MSG)];
    int  nPos = 0;
    ReadMsg(buf, sizeof(buf));
    memcpy(pOut, buf + nPos, sizeof(m_stM.szCd));
    nPos += sizeof(m_stM.szCd);
    memcpy(pOut + 4, buf + nPos, sizeof(m_szName));
    nPos += sizeof(m_szName);
    memcpy(pOut + 14, buf + nPos, 6);
    return 0;
}
"""
SX = """{
    char gb[sizeof(FLAT)];
    HX   stX;
    ReadMsg(gb, sizeof(gb));
    memcpy_s(&stX, sizeof(stX), gb, %d);
    memcpy(pOut, gb, 4);
    memcpy(pOut + 4, gb + 4, 4);
    memcpy(pOut + 8, gb + 8, 10);
    memcpy(pOut + 18, gb + 18, 6);
    return 0;
}
"""
PROC = '#include "Lst.h"\n\n' + "int CProc::ParseA(char* pOut)\n" + BODY + "\nint CProc::ParseB(char* pOut)\n" + BODY + \
       "\nint CProc::S4(char* pOut)\n" + SX % 4 + "\nint CProc::S8(char* pOut)\n" + SX % 8 + """
int CProc::Keep1(char* pOut)
{
    char hb[sizeof(FULL)];
    HDR  stH;
    ReadMsg(hb, sizeof(hb));
    memcpy(&stH, hb, sizeof(HDR));
    memcpy(pOut, hb + 8, 10);
    memcpy(pOut + 10, hb + 18, 6);
    return 0;
}

int CProc::Keep3(char* pOut)
{
    char kb[sizeof(FLAT)];
    HDR  stH;
    ReadMsg(kb, sizeof(kb));
    memcpy(&stH, kb, sizeof(HDR));
    memcpy(pOut, kb, 4);
    memcpy(pOut + 4, kb + 4, 4);
    memcpy(pOut + 8, kb + 8, 10);
    return 0;
}
"""
pkg = os.path.join(work, "P")
V.write_bytes(os.path.join(pkg, "Src", "Lst.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
GPP = shutil.which("g++")
CONV = "memcpy(pOut + 4, buf + offsetof(MSG, szName), sizeof(m_szName));"

# ---------------------------------------------------------------- A·B. 요청문
INT = [{"type": "array_to_struct", "instruction": "전문 버퍼를 구조체 필드 접근으로 바꾼다", "names": ["ParseA", "ParseB"]}]
m = Mock(INT)
res = {}
for tag, text, lim in (("nolist", "ParseA와 ParseB의 커서는 치환하지 않는다. 전문 버퍼를 구조체로 바꿔줘", {"sx_cursor": "replace"}),
                       ("slash", "ParseA/ParseB 커서는 치환한다. 전문 버퍼를 구조체로 바꿔줘", None),
                       ("and", "ParseA 및 ParseB 의 커서 위치는 그대로 둔다. 전문 버퍼를 구조체로 바꿔줘", {"sx_cursor": "replace"}),
                       ("comma", "ParseA, ParseB 커서는 치환한다. 전문 버퍼를 구조체로 바꿔줘", None),
                       ("fbuf", "ParseA, ParseB 의 전문 버퍼를 구조체로 바꿔줘. 커서는 유지한다. ParseA함수의 buf 커서 위치도 치환한다", None),
                       ("buf", "ParseA, ParseB 의 전문 버퍼를 구조체로 바꿔줘. buf 커서는 치환한다", None)):
    res[tag] = run(tag, pkg, mock=m, ask=[text], limits=lim)
m.close()
src = lambda t, f: fbody(res[t]["src"], f)
both = lambda t: CONV in src(t, "ParseA") and CONV in src(t, "ParseB")
none_ = lambda t: "offsetof" not in src(t, "ParseA") + src(t, "ParseB")
check("A. 'ParseA와 ParseB의 커서는 치환하지 않는다' 는 두 함수 모두 유지(실행 설정 replace 여도 앞 대상 ParseA 를 놓치지 않음)", none_("nolist"))
check("A. 'ParseA 및 ParseB … 그대로 둔다' 도 두 함수 모두 유지", none_("and"))
check("A. 허용도 묶음 전체: 'ParseA/ParseB 커서는 치환한다', 'ParseA, ParseB 커서는 치환한다'", both("slash") and both("comma"))
check("A. 보고서에 묶음의 두 대상 모두 정책을 적음",
      re.search(r"\| [^|]*-buf \| (?:CProc::)?ParseA \| 바꾸지 않음 \|", res["nolist"]["report"]) is not None and re.search(r"\| [^|]*-buf \| (?:CProc::)?ParseB \| 바꾸지 않음 \|", res["nolist"]["report"]) is not None)
check("B. 'ParseA함수의 buf 커서 위치도 치환한다' 는 ParseA 의 buf 만 바꾸고 ParseB 의 같은 이름 buf 는 유지",
      CONV in src("fbuf", "ParseA") and "offsetof" not in src("fbuf", "ParseB")
      and "(요청 대상이 아님)" not in scan_sec(res["fbuf"]["scan"], "ParseB", "buf"))   # ParseB 도 요청 대상(정책만 다름)
check("B. 보고서에 함수로 한정한 대상(ParseA 함수의 버퍼 buf)을 적음",
      re.search(r"\| [^|]*-buf \| (?:CProc::)?ParseA 함수의 버퍼 buf \| 바꿈\(근거가 입증된 접근만\) \|", res["fbuf"]["report"]) is not None)
check("B. 함수 없이 적은 'buf 커서는 치환한다' 는 이름이 buf 인 버퍼 모두에 적용(넓은 범위)", both("buf"))
try:
    sc = V._ask_cursor_scope("ParseA와 ParseB의 커서는 치환하지 않는다", ("ParseA", "ParseB", "buf"), ("ParseA", "ParseB"))
    sc2 = V._ask_cursor_scope("커서는 유지한다. ParseA함수의 buf 커서 위치도 치환한다", ("ParseA", "ParseB", "buf"), ("ParseA", "ParseB"))
    check("A·B. _ask_cursor_scope: 묶음 {ParseA, ParseB: keep}, 함수 한정 {ParseA:buf: replace} + 공통 keep",
          dict(sc["by"]) == {"ParseA": "keep", "ParseB": "keep"} and dict(sc2["by"]) in ({"ParseA:buf": "replace"}, {"ParseA|buf": "replace"}) and sc2["common"] == "keep")
except (AttributeError, TypeError):                       # 0.18.4 까지: 함수 이름 인자가 없다
    check("A·B. _ask_cursor_scope: 묶음 {ParseA, ParseB: keep}, 함수 한정 {ParseA:buf: replace} + 공통 keep", False)

# ---------------------------------------------------------------- C·D. 요청 파일
rf = run("file", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace"}]})
s4, s8 = scan_sec(rf["scan"], "S4", "gb"), scan_sec(rf["scan"], "S8", "gb")
check("C. memcpy_s 의 길이는 넷째 인자: 4바이트 헤더 복사는 부분 관계로 보고 전문 FLAT 기준으로 바꿈",
      "gb + offsetof(FLAT, szTr)" in fbody(rf["src"], "S4") and "HX 는 FLAT 의 처음 4바이트와 배치가 같음" in s4)
check("C. 8바이트 memcpy_s 복사(뒤 4바이트 배치가 다름)는 후보 충돌로 보류", "offsetof" not in fbody(rf["src"], "S8") and "실제 후보 충돌" in s8)
k1, k3 = scan_sec(rf["scan"], "Keep1", "hb"), scan_sec(rf["scan"], "Keep3", "kb")
check("D. 관계·배치·길이가 맞고 바꿀 숫자만 없는 헤더 복사(FULL.hdr)는 정상 유지",
      "그대로 둠(정상): 구조체 FULL 의 필드 hdr 와 위치(0)·길이(8)가 같고" in k1 and "정상 유지 1 / 불일치·보류 0" in k1)
check("D. 부분 관계의 근거인 헤더 복사(HDR 가 FLAT 의 처음 8바이트와 같은 배치)도 정상 유지",
      "그대로 둠(정상): 부분 관계의 근거인 헤더 복사(HDR 는 FLAT 의 처음 8바이트와 배치가 같음)" in k3 and "불일치·보류 0" in k3)
check("D. 정상 유지 접근은 수동 검토에 올리지 않음(Keep1, Keep3), 실제 충돌(S8)은 올림",
      "전문 버퍼 hb 의" not in rf["manual"] and "전문 버퍼 kb 의" not in rf["manual"] and "전문 버퍼 gb 의 위치 접근 5곳을 바꾸지 않음(CProc::S8 함수)" in rf["manual"])
check("D. 접근 집계(report.md)의 정상 유지에 들어감",
      re.search(r"\| REQ-BUF \| \d+ \| \d+ \| ([2-9]|\d\d) \| \d+ \| \d+ \|", rf["report"]) is not None)

# ---------------------------------------------------------------- E. 동작
if GPP:
    def gpp(tag, src_, calls):
        """g++ 로 컴파일해 메서드들을 부르고 출력(16진). memcpy_s 는 간단한 대용"""
        d = os.path.join(work, "gpp_" + tag)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "Lst.h"), "w").write(H)
        main = ['#include <stdio.h>', '#include <string.h>', '#include <stddef.h>',
                'static int memcpy_s(void* d, size_t n, const void* s, size_t c) { if (c > n) return 1; memcpy(d, s, c); return 0; }',
                'static void ReadMsg(char* p, int n) { for (int i = 0; i < n; i++) p[i] = (char)(33 + i % 90); }', src_, 'int main() {', '  CProc c;']
        for f_ in calls:
            main.append('  { char o[256]; memset(o, 0, sizeof(o)); c.%s(o); for (int i = 0; i < 32; i++) printf("%%02x", (unsigned char)o[i]); printf("\\n"); }' % f_)
        main.append('  return 0; }')
        open(os.path.join(d, "m.cpp"), "w").write("\n".join(main))
        rr = subprocess.run([GPP, "-w", "-o", os.path.join(d, "m"), os.path.join(d, "m.cpp")], capture_output=True, text=True)
        if rr.returncode:
            return "컴파일 실패: " + rr.stderr[:300]
        return subprocess.run([os.path.join(d, "m")], capture_output=True, text=True).stdout
    calls = ["ParseA", "ParseB", "S4", "S8", "Keep1", "Keep3"]
    o0 = gpp("orig", PROC, calls)
    check("E. 바꾼 결과를 g++ 로 실행한 출력이 원본과 같음(요청 파일, 함수 한정 버퍼 정책)",
          o0 and not o0.startswith("컴파일 실패") and o0 == gpp("file", rf["src"], calls) and o0 == gpp("fbuf", res["fbuf"]["src"], calls))
else:
    print("[건너뜀] g++ 가 없어 동작 비교는 하지 않음")

check("판 0.18.5 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 5))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
