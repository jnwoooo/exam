"""0.18.7: 2026-12-11 추가 개선 2건(여러 함수를 나열한 버퍼 정책의 함수 한정, 선언별로 나눈 버퍼의 요청별 기록 보존). 문서 114.
사용: python test_v187.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 나열한 소유 함수: 'ParseA와 ParseB 함수의 buf 커서는 치환' 은 ParseA|buf, ParseB|buf 만(ParseC 의 buf 는 그대로).
     축약 이름이 여러 함수와 맞는 후보 묶음(consume)은 보류하고, 함께 명시한 함수(ParseA)는 따로 적용한다
  B. 선언별로 나눈 버퍼(같은 이름 db 를 블록마다 선언): 뒤 요청이 다시 나눠 분석해도 앞 요청의 접근 기록이 남고, 최종 집계가 요청별 기록과 그 요청의 수정 레코드로 센다
  C. 보고서: 요청 대상이 아닌 함수에 선언별로 나눈 버퍼가 있어도 struct_scan.md 를 만든다(0.17.6 부터 계획 자리에 None 이 들어가 깨졌다)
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
#pragma pack(pop)
class CA { public: int consume(char* pOut); private: MSG m_stM; char m_szName[10]; };
class CB { public: int consume(char* pOut); private: MSG m_stM; char m_szName[10]; };
class CProc
{
public:
    int ParseA(char* pOut);
    int ParseB(char* pOut);
    int ParseC(char* pOut);
    int Dup(char* pOut, int n);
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
DUP = """{
    if (n > 0) {
        char db[sizeof(MSG)];
        ReadMsg(db, sizeof(db));
        memcpy(&m_stM, db, sizeof(MSG));
        memcpy(pOut, db + 4, 10);
        memcpy(pOut + 10, db + 14, 6);
    } else {
        char db[sizeof(MSG)];
        ReadMsg(db, sizeof(db));
        memcpy(&m_stM, db, sizeof(MSG));
        memcpy(pOut, db + 4, 10);
        memcpy(pOut + 10, db + 14, 6);
    }
    return 0;
}
"""
PROC = '#include "Lst.h"\n\n' + "".join("int %s(char* pOut)\n%s\n" % (n, BODY) for n in ("CA::consume", "CB::consume", "CProc::ParseA", "CProc::ParseB", "CProc::ParseC")) + \
       "int CProc::Dup(char* pOut, int n)\n" + DUP
pkg = os.path.join(work, "P")
V.write_bytes(os.path.join(pkg, "Src", "Lst.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
GPP = shutil.which("g++")


def mbody(src_, cls, name):
    """클래스 한정 메서드 하나의 본문"""
    key = "int %s::%s(" % (cls, name)
    return src_.split(key, 1)[1].split("\nint ", 1)[0] if key in src_ else ""


CONV = "memcpy(pOut + 4, buf + offsetof(MSG, szName), sizeof(m_szName));"


def conv(src_, cls, name):
    """그 함수의 커서 접근이 offsetof 로 바뀌었는가"""
    return CONV in mbody(src_, cls, name)


# ---------------------------------------------------------------- A. 나열한 소유 함수
INT = [{"type": "array_to_struct", "instruction": "전문 버퍼를 구조체 필드 접근으로 바꾼다", "names": ["ParseA", "ParseB", "ParseC", "consume"]}]
HEAD = "ParseA, ParseB, ParseC, consume 의 전문 버퍼를 구조체로 바꿔줘. "
m = Mock(INT)
res = {}
for tag, text, lim in (("and", "ParseA와 ParseB 함수의 buf 커서는 치환한다", None),
                       ("comma", "ParseA, ParseB 의 buf 커서는 치환한다", None),
                       ("amb", "consume 함수의 buf 커서는 치환한다", {"sx_cursor": "replace"}),
                       ("mix", "ParseA와 consume 함수의 buf 커서는 치환한다", None)):
    res[tag] = run(tag, pkg, mock=m, ask=[HEAD + text], limits=lim)
m.close()
s_ = res["and"]["src"]
check("A. 'ParseA와 ParseB 함수의 buf 커서는 치환' 은 ParseA·ParseB 의 buf 만 바꾸고 ParseC·consume 의 buf 는 그대로",
      conv(s_, "CProc", "ParseA") and conv(s_, "CProc", "ParseB") and not conv(s_, "CProc", "ParseC")
      and not conv(s_, "CA", "consume") and not conv(s_, "CB", "consume"))
s_ = res["comma"]["src"]
check("A. 쉼표 나열('ParseA, ParseB 의 buf')도 같음", conv(s_, "CProc", "ParseA") and conv(s_, "CProc", "ParseB") and not conv(s_, "CProc", "ParseC"))
check("A. 보고서의 대상은 함수마다 따로(CProc::ParseA 함수의 버퍼 buf, CProc::ParseB 함수의 버퍼 buf)",
      "CProc::ParseA 함수의 버퍼 buf" in res["and"]["report"] and "CProc::ParseB 함수의 버퍼 buf" in res["and"]["report"]
      and re.search(r"\| [^|]*-buf \| buf \| 바꿈", res["and"]["report"]) is None)
s_ = res["amb"]["src"]
check("A. 축약 이름 후보 묶음('consume 함수의 buf', 실행 설정은 replace): CA·CB 의 consume 은 보류(바꾸지 않음), 사유를 적음, 다른 함수는 실행 설정대로 바꿈",
      not conv(s_, "CA", "consume") and not conv(s_, "CB", "consume") and conv(s_, "CProc", "ParseC")
      and "여러 함수(CA::consume, CB::consume)와 맞아 범위를 정하지 못함" in res["amb"]["report"])
s_ = res["mix"]["src"]
check("A. 명시한 함수와 후보 묶음이 함께('ParseA와 consume 함수의 buf'): ParseA 는 바꾸고 consume 후보는 보류, ParseB 는 기본(유지)",
      conv(s_, "CProc", "ParseA") and not conv(s_, "CA", "consume") and not conv(s_, "CB", "consume") and not conv(s_, "CProc", "ParseB"))
F_ = ["CProc::ParseA", "CProc::ParseB", "CA::consume", "CB::consume"]
try:
    sc_ = V._ask_cursor_scope("ParseA 커서는 유지하고 ParseB 커서는 치환하며 buf 커서도 치환한다", ["buf"], F_)
    by_ = dict(sc_["by"])
except TypeError:
    sc_, by_ = {"notes": []}, {}
check("A. 앞에서 말한 함수가 여럿이고 버퍼의 소유 함수를 알 수 없으면 넓혀 쓰지 않음(buf 는 유지, 사유)",
      by_.get("buf") == "keep" and by_.get("CProc::ParseB") == "replace" and any("어느 함수의 버퍼인지 정하지 못해" in n for n in sc_["notes"]))

# ---------------------------------------------------------------- B. 선언별로 나눈 버퍼의 요청별 기록


def dup_rows(scan):
    """struct_scan.md 의 Dup 함수 db 버퍼 절에서 pOut 으로 복사하는 행들"""
    sec = re.search(r"### [^\\n]*CProc::Dup\(\) 의 버퍼 `db`[^\n]*\n(.*?)(?=\n### |\Z)", scan, re.S)
    return [l for l in (sec.group(1) if sec else "").split("\n") if l.startswith("| ") and "`pOut" in l]


rb = run("dup2", pkg, request={"features": [{"id": "REQ-1", "type": "buffer_fields", "targets": ["Dup"]},
                                            {"id": "REQ-2", "type": "buffer_fields", "targets": ["Dup"], "apply": False}]})
rows_ = dup_rows(rb["scan"])
check("B. 뒤 요청이 선언별로 다시 나눠 분석해도 앞 요청(REQ-1)의 기록이 행에 남음(REQ-1: 변환(반영됨) / REQ-2: 대응 확인…)",
      len(rows_) == 4 and all("REQ-1: 변환(반영됨)" in l and "REQ-2: 대응 확인" in l for l in rows_))
check("B. 최종 집계: REQ-1 반영 4(그 요청의 수정 레코드), REQ-2 반영 0",
      re.search(r"\| REQ-1 \| 4 \| 0 \| \d+ \| \d+ \| 0 \|", rb["report"]) is not None and re.search(r"\| REQ-2 \| 0 \| 0 \|", rb["report"]) is not None
      and mbody(rb["src"], "CProc", "Dup").count("offsetof(MSG,") == 4)
ro = run("dupo", pkg, request={"features": [{"id": "REQ-1", "type": "buffer_fields", "targets": ["Dup"]},
                                            {"id": "REQ-2", "type": "buffer_fields", "targets": ["ParseC"]}]})
rows_ = dup_rows(ro["scan"])
check("B. 뒤 요청이 그 함수를 대상으로 하지 않아도 앞 요청의 기록과 계획이 남음(행 4곳 '변환(반영됨)', REQ-1 반영 4)",
      len(rows_) == 4 and all("| 변환(반영됨)" in l for l in rows_) and re.search(r"\| REQ-1 \| 4 \| 0 \|", ro["report"]) is not None)

# ---------------------------------------------------------------- C. 보고서 생성


def warn_of(r_):
    """그 실행의 로그에서 결과 문서를 만들지 못했다는 경고"""
    p_ = os.path.join(r_["run"], "logs", "run.log")
    return [l for l in open(p_, encoding="utf-8").read().split("\n") if "만들지 못했습니다" in l] if os.path.isfile(p_) else ["로그 없음"]


allr = list(res.values()) + [rb, ro]
check("C. 대상이 아닌 함수에 선언별로 나눈 버퍼가 있어도 struct_scan.md 를 만듦(모든 실행에 결과 문서 경고 없음)",
      all(r_["scan"] and not warn_of(r_) for r_ in allr))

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
        for call in ("a.consume(o)", "b.consume(o)", "c.ParseA(o)", "c.ParseB(o)", "c.ParseC(o)", "c.Dup(o, 1)", "c.Dup(o, 0)"):
            main.append('  { char o[256]; memset(o, 0, sizeof(o)); %s; for (int i = 0; i < 32; i++) printf("%%02x", (unsigned char)o[i]); printf("\\n"); }' % call)
        main.append('  return 0; }')
        open(os.path.join(d, "m.cpp"), "w").write("\n".join(main))
        rr = subprocess.run([GPP, "-w", "-o", os.path.join(d, "m"), os.path.join(d, "m.cpp")], capture_output=True, text=True)
        if rr.returncode:
            return "컴파일 실패: " + rr.stderr[:300]
        return subprocess.run([os.path.join(d, "m")], capture_output=True, text=True).stdout
    o0 = gpp("orig", PROC)
    check("E. 바꾼 결과를 g++ 로 실행한 출력이 원본과 같음(나열 함수 정책, 선언별 버퍼)",
          o0 and not o0.startswith("컴파일 실패") and o0 == gpp("and", res["and"]["src"]) and o0 == gpp("mix", res["mix"]["src"]) and o0 == gpp("dup", rb["src"]))
else:
    print("[건너뜀] g++ 가 없어 동작 비교는 하지 않음")

check("판 0.18.7 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 7))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
