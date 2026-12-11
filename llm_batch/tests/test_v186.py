"""0.18.6: 2026-12-11 추가 개선 4건(클래스 한정 함수 이름, 복사 길이 확정 여부, 헤더 복사의 호출 위치 대응, 요청별 정상 유지 초기화). 문서 113.
사용: python test_v183.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 클래스 한정: CA::consume, CB::consume 가 있을 때 'CA::consume 의 커서는 치환' 은 CA 만. 축약 'consume' 은 여러 함수와 맞아 범위 불명확(유지, 사유)
  B. 복사 길이: 0바이트 복사는 관계 근거가 아님, 길이 변수(n)는 범위 미확정(구조체 크기로 대신하지 않음), 크기 초과는 검토 필요로 적음
  C. 헤더 복사 대응: 같은 줄의 다른 호출(memcpy(pOut, kb, 8))은 근거 호출이 아니므로 정상 유지로 덮어쓰지 않음
  D. 정상 유지 초기화: 앞 요청이 정상 유지로 본 접근도 다음 요청이 보류하면 보류로 세고 수동 검토에 올림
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
class CA { public: int consume(char* pOut); private: MSG m_stM; char m_szName[10]; };
class CB { public: int consume(char* pOut); private: MSG m_stM; char m_szName[10]; };
class CProc
{
public:
    int Z0(char* pOut, int n);
    int ZN(char* pOut, int n);
    int ZO(char* pOut, int n);
    int Line2(char* pOut, int n);
    int Keep1(char* pOut, int n);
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
ZB = """{
    char gb[sizeof(FLAT)];
    HX   stX;
    ReadMsg(gb, sizeof(gb));
    memcpy(&stX, gb, %s);
    memcpy(pOut, gb, 4);
    memcpy(pOut + 4, gb + 4, 4);
    memcpy(pOut + 8, gb + 8, 10);
    return 0;
}
"""
PROC = '#include "Lst.h"\n\n' + "int CA::consume(char* pOut)\n" + BODY + "\nint CB::consume(char* pOut)\n" + BODY + \
       "\nint CProc::Z0(char* pOut, int n)\n" + ZB % "0" + "\nint CProc::ZN(char* pOut, int n)\n" + ZB % "n" + "\nint CProc::ZO(char* pOut, int n)\n" + ZB % "12" + """
int CProc::Line2(char* pOut, int n)
{
    char kb[sizeof(FLAT)];
    HDR  stH;
    ReadMsg(kb, sizeof(kb));
    memcpy(&stH, kb, sizeof(HDR)); memcpy(pOut, kb, 8);
    memcpy(pOut + 8, kb + 8, 10);
    memcpy(pOut + 18, kb + 18, 6);
    return 0;
}

int CProc::Keep1(char* pOut, int n)
{
    char hb[sizeof(FULL)];
    HDR  stH;
    ReadMsg(hb, sizeof(hb));
    memcpy(&stH, hb, sizeof(HDR));
    memcpy(pOut, hb + 8, 10);
    memcpy(pOut + 10, hb + 18, 6);
    return 0;
}
"""
pkg = os.path.join(work, "P")
V.write_bytes(os.path.join(pkg, "Src", "Lst.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
GPP = shutil.which("g++")


def mbody(src_, cls, name):
    """클래스 한정 메서드 하나의 본문"""
    key = "int %s::%s(" % (cls, name)
    return src_.split(key, 1)[1].split("\nint ", 1)[0] if key in src_ else ""


CONV = "memcpy(pOut + 4, buf + offsetof(MSG, szName), sizeof(m_szName));"

# ---------------------------------------------------------------- A. 클래스 한정 함수 이름
INT = [{"type": "array_to_struct", "instruction": "전문 버퍼를 구조체 필드 접근으로 바꾼다", "names": ["consume"]}]
m = Mock(INT)
res = {}
for tag, text in (("full", "consume 의 전문 버퍼를 구조체로 바꿔줘. CA::consume 의 커서는 치환한다"),
                  ("short", "consume 의 전문 버퍼를 구조체로 바꿔줘. consume 의 커서는 치환한다"),
                  ("fbuf", "consume 의 전문 버퍼를 구조체로 바꿔줘. CA::consume 함수의 buf 커서도 치환한다")):
    res[tag] = run(tag, pkg, mock=m, ask=[text])
m.close()
check("A. 'CA::consume 의 커서는 치환' 은 CA::consume 만 바꾸고 같은 이름의 CB::consume 은 그대로",
      CONV in mbody(res["full"]["src"], "CA", "consume") and "offsetof" not in mbody(res["full"]["src"], "CB", "consume"))
check("A. 'CA::consume 함수의 buf' 도 CA 의 buf 만", CONV in mbody(res["fbuf"]["src"], "CA", "consume") and "offsetof" not in mbody(res["fbuf"]["src"], "CB", "consume"))
check("A. 축약 이름 'consume' 이 두 함수와 맞으면 범위 불명확: 둘 다 바꾸지 않고 사유를 적음",
      "offsetof" not in mbody(res["short"]["src"], "CA", "consume") + mbody(res["short"]["src"], "CB", "consume")
      and "여러 함수(CA::consume, CB::consume)와 맞아 범위를 정하지 못함" in res["short"]["report"])
check("A. 보고서의 대상은 전체 한정 이름(CA::consume)",
      re.search(r"\| [^|]*-buf \| CA::consume \| 바꿈\(근거가 입증된 접근만\) \|", res["full"]["report"]) is not None
      and re.search(r"\| [^|]*-buf \| CA::consume 함수의 버퍼 buf \| 바꿈", res["fbuf"]["report"]) is not None)

# ---------------------------------------------------------------- B·C. 요청 파일
rf = run("file", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace", "targets": ["Z0", "ZN", "ZO", "Line2", "Keep1"]}]})
z0, zn, zo = scan_sec(rf["scan"], "Z0", "gb"), scan_sec(rf["scan"], "ZN", "gb"), scan_sec(rf["scan"], "ZO", "gb")
check("B. 0바이트 복사(memcpy(&stX, gb, 0))는 관계 근거가 아님: 충돌로 막지 않고 전문 FLAT 기준으로 바꿈",
      "gb + offsetof(FLAT, szTr)" in fbody(rf["src"], "Z0") and "HX" not in z0.split("| 줄 |")[0])
check("B. 길이 변수 n 의 복사는 범위 미확정(구조체 크기 8 로 대신하지 않음): 충돌로 막지 않고 미확정을 적음",
      "gb + offsetof(FLAT, szTr)" in fbody(rf["src"], "ZN") and "복사 길이 미상" in zn and "복사 범위가 확정되지 않아 배치를 견주지 않음" in zn)
check("B. 크기를 넘는 복사(12 > 8)는 범위 근거로 쓰지 않고 '검토 필요' 로 적음", "복사 길이 12 가 구조체 크기 8 보다 큼: 검토 필요" in zo)
l2 = scan_sec(rf["scan"], "Line2", "kb")
row_l2 = [l for l in l2.split("\n") if l.startswith("| ") and "`pOut`" in l and "| 0 | 8 |" in l]
check("C. 같은 줄의 다른 호출(memcpy(pOut, kb, 8))은 근거 호출이 아니라 정상 유지로 덮어쓰지 않음(근거 호출만 정상 유지)",
      row_l2 and "그대로 둠(정상)" not in row_l2[0] and "그대로 둠(정상): 부분 관계의 근거인 헤더 복사" in l2)

# ---------------------------------------------------------------- D. 요청이 둘: 앞 요청의 정상 유지가 뒤 요청에 남지 않음
r2 = run("two", pkg, request={"features": [{"id": "REQ-1", "type": "buffer_fields", "targets": ["Keep1"]},
                                           {"id": "REQ-2", "type": "buffer_fields", "targets": ["Keep1"], "struct": {"Keep1": "MSG"}}]})
k1 = scan_sec(r2["scan"], "Keep1", "hb")
row_k = [l for l in k1.split("\n") if l.startswith("| ") and "`&stH`" in l]
check("D. 뒤 요청(REQ-2)이 보류한 접근은 앞 요청(REQ-1)의 정상 유지가 남지 않음(결과 글·집계·수동 검토가 같은 판정)",
      row_k and "REQ-2: 그대로 둠(정상)" not in row_k[0] and "REQ-2: MSG 의 필드의 경계와 다름" in row_k[0] and re.search(r"\| REQ-2 \| \d+ \| \d+ \| 0 \| [1-9]\d* \| \d+ \|", r2["report"]) is not None
      and re.search(r"REQ-2 \| 요청사항: 전문 버퍼 hb 의 위치 접근 \d+곳을 바꾸지 않음", r2["manual"]) is not None)
check("D. 앞 요청(REQ-1)의 판정은 따로 남음: 행에 'REQ-1: 그대로 둠(정상)', 'REQ-1: 변환(반영됨)', 집계 반영 2·정상 유지 1",
      row_k and "REQ-1: 그대로 둠(정상)" in row_k[0] and "REQ-1: 변환(반영됨)" in k1
      and re.search(r"\| REQ-1 \| 2 \| 0 \| 1 \| 0 \| 0 \|", r2["report"]) is not None)

# ---------------------------------------------------------------- E. 동작
if GPP:
    def gpp(tag, src_):
        """g++ 로 컴파일해 메서드들을 부르고 출력(16진)"""
        d = os.path.join(work, "gpp_" + tag)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "Lst.h"), "w").write(H)
        main = ['#include <stdio.h>', '#include <string.h>', '#include <stddef.h>',
                'static void ReadMsg(char* p, int n) { for (int i = 0; i < n; i++) p[i] = (char)(33 + i % 90); }', src_, 'int main() {',
                '  CA a; CB b; CProc c;']
        for call in ("a.consume(o)", "b.consume(o)", "c.Z0(o, 4)", "c.ZN(o, 4)", "c.ZO(o, 8)", "c.Line2(o, 0)", "c.Keep1(o, 0)"):
            main.append('  { char o[256]; memset(o, 0, sizeof(o)); %s; for (int i = 0; i < 32; i++) printf("%%02x", (unsigned char)o[i]); printf("\\n"); }' % call)
        main.append('  return 0; }')
        open(os.path.join(d, "m.cpp"), "w").write("\n".join(main))
        rr = subprocess.run([GPP, "-w", "-o", os.path.join(d, "m"), os.path.join(d, "m.cpp")], capture_output=True, text=True)
        if rr.returncode:
            return "컴파일 실패: " + rr.stderr[:300]
        return subprocess.run([os.path.join(d, "m")], capture_output=True, text=True).stdout
    o0 = gpp("orig", PROC.replace("memcpy(&stX, gb, 12);", "memcpy(&stX, gb, 8);"))
    o1 = gpp("file", rf["src"].replace("memcpy(&stX, gb, 12);", "memcpy(&stX, gb, 8);"))
    check("E. 바꾼 결과를 g++ 로 실행한 출력이 원본과 같음(요청 파일, 클래스 한정 정책)",
          o0 and not o0.startswith("컴파일 실패") and o0 == o1 and o0 == gpp("full", res["full"]["src"].replace("memcpy(&stX, gb, 12);", "memcpy(&stX, gb, 8);")))
else:
    print("[건너뜀] g++ 가 없어 동작 비교는 하지 않음")

check("판 0.18.6 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 6))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
