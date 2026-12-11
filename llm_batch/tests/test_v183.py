"""0.18.3: 2026-12-11 잔여 리뷰 2건(커서 치환 정책 전달·클래스 멤버 크기, 헤더 복사와 전문 선언의 관계 구분). 문서 110.
사용: python test_v183.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 커서 치환 정책: 요청문이 '커서 위치도 치환'을 밝히면 자동 요청(-buf)도 커서를 바꾸고, 밝히지 않거나 '그대로'면 바꾸지 않는다.
     실행 설정 limits.sx_cursor: replace 도 쓴다. 보고서에 정책과 근거를 적는다
  B. 클래스 멤버 크기: sizeof(m_stM.szCd), sizeof(m_szName) 로 나아가는 커서를 실제 멤버 선언의 타입으로 검사 식을 만들어 바꾼다.
     기존 복사 길이 글은 그대로. 선언을 확정하지 못하는 멤버(포인터)는 보류
  C. 전체/부분 관계: 버퍼 선언(sizeof(FLAT), 전체)과 헤더 복사(memcpy(&stH, buf, sizeof(HDR)), 처음 8바이트)는 HDR 이 FLAT 의 앞부분과 배치가 같으면
     충돌이 아니다: 전체 전문 FLAT 기준으로 바꾼다. 배치가 다른 헤더(BAD)는 실제 후보 충돌로 보류. 여러 필드에 걸친 헤더 복사는 그대로
  D. 동작: 바꾼 결과를 g++ 로 실행한 출력이 원본과 같다(g++ 가 있을 때)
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
        res = {"code": code, "run": ctx.run_dir, "layout": st.get_meta("sx_layout_checks", {}) or {}}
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
typedef struct _HDR { char szLen[4]; char szTr[4]; } HDR;
typedef struct _BAD { char szLen[2]; char szTr[6]; } BAD;
typedef struct _FULL { HDR hdr; char szName[10]; char szAmt[6]; } FULL;
typedef struct _FLAT { char szLen[4]; char szTr[4]; char szName[10]; char szAmt[6]; } FLAT;
#pragma pack(pop)
class CProc
{
public:
    int Parse(char* pOut);
    int ParsePtr(char* pOut);
    int Hdr1(char* pOut);
    int Hdr3(char* pOut);
    int Hdr4(char* pOut);
    int HdrOnly(char* pOut);
private:
    MSG   m_stM;
    char  m_szName[10];
    char* m_pName;
};
#endif
"""
PROC = """#include "Lst.h"

int CProc::Parse(char* pOut)
{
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

int CProc::ParsePtr(char* pOut)
{
    char pb[sizeof(MSG)];
    int  nPos = 0;
    ReadMsg(pb, sizeof(pb));
    memcpy(pOut, pb + nPos, 4);
    nPos += sizeof(m_pName);
    memcpy(pOut + 4, pb + nPos, 10);
    return 0;
}

int CProc::Hdr1(char* pOut)
{
    char hb[sizeof(FULL)];
    HDR  stH;
    ReadMsg(hb, sizeof(hb));
    memcpy(&stH, hb, sizeof(HDR));
    memcpy(pOut, hb + 8, 10);
    memcpy(pOut + 10, hb + 18, 6);
    return 0;
}

int CProc::Hdr3(char* pOut)
{
    char gb[sizeof(FLAT)];
    HDR  stH;
    ReadMsg(gb, sizeof(gb));
    memcpy(&stH, gb, sizeof(HDR));
    memcpy(pOut, gb, 4);
    memcpy(pOut + 4, gb + 4, 4);
    memcpy(pOut + 8, gb + 8, 10);
    memcpy(pOut + 18, gb + 18, 6);
    return 0;
}

int CProc::Hdr4(char* pOut)
{
    char kb[sizeof(FLAT)];
    BAD  stB;
    ReadMsg(kb, sizeof(kb));
    memcpy(&stB, kb, sizeof(BAD));
    memcpy(pOut, kb, 4);
    memcpy(pOut + 4, kb + 4, 4);
    memcpy(pOut + 8, kb + 8, 10);
    return 0;
}

int CProc::HdrOnly(char* pOut)
{
    char ob[sizeof(FLAT)];
    HDR  stH;
    ReadMsg(ob, sizeof(ob));
    memcpy(stH.szLen, ob, 4);
    memcpy(stH.szTr, ob + 4, 4);
    memcpy(pOut, stH.szLen, 8);
    memcpy(pOut + 8, ob + 4, 4);
    return 0;
}
"""
pkg = os.path.join(work, "P")
V.write_bytes(os.path.join(pkg, "Src", "Lst.h"), H.replace("\n", "\r\n").encode("cp949"))
V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), PROC.replace("\n", "\r\n").encode("cp949"))
GPP = shutil.which("g++")


def gpp(tag, src, calls):
    """g++ 로 컴파일해 메서드들을 부르고 출력(16진)을 돌려준다. g++ 가 없으면 None"""
    if not GPP:
        return None
    d = os.path.join(work, "gpp_" + tag)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "Lst.h"), "w").write(H)
    main = ['#include <stdio.h>', '#include <string.h>', '#include <stddef.h>',
            'static void ReadMsg(char* p, int n) { for (int i = 0; i < n; i++) p[i] = (char)(33 + i % 90); }', src, 'int main() {', '  CProc c;']
    for f in calls:
        main.append('  { char o[256]; memset(o, 0, sizeof(o)); c.%s(o); for (int i = 0; i < 32; i++) printf("%%02x", (unsigned char)o[i]); printf("\\n"); }' % f)
    main.append('  return 0; }')
    open(os.path.join(d, "m.cpp"), "w").write("\n".join(main))
    r = subprocess.run([GPP, "-w", "-o", os.path.join(d, "m"), os.path.join(d, "m.cpp")], capture_output=True, text=True)
    if r.returncode:
        return "컴파일 실패: " + r.stderr[:300]
    return subprocess.run([os.path.join(d, "m")], capture_output=True, text=True).stdout


# ---------------------------------------------------------------- A·B. 요청문으로 만든 자동 요청의 커서 정책
INT = [{"type": "array_to_struct", "instruction": "전문 버퍼를 구조체 필드 접근으로 바꾼다"}]
m = Mock(INT)
ra = run("ask_yes", pkg, mock=m, ask=["전문 버퍼를 구조체 필드 접근으로 바꾸고 커서 위치 계산도 offsetof 로 치환해 줘"])
rn = run("ask_none", pkg, mock=m, ask=["전문 버퍼를 구조체 필드 접근으로 바꿔 줘"])
rk = run("ask_keep", pkg, mock=m, ask=["전문 버퍼를 구조체 필드 접근으로 바꿔 줘. 커서는 그대로 둬"])
rc = run("cfg", pkg, mock=m, ask=["전문 버퍼를 구조체 필드 접근으로 바꿔 줘"], limits={"sx_cursor": "replace"})
m.close()
pa = fbody(ra["src"], "Parse")
check("A. 요청문이 커서 치환을 밝히면 자동 요청도 커서 위치를 바꿈(클래스 멤버 크기로 나아가는 커서 포함)",
      "memcpy(pOut + 4, buf + offsetof(MSG, szName), sizeof(m_szName));" in pa and "memcpy(pOut + 14, buf + offsetof(MSG, szAmt)," in pa)
check("A. 요청문이 밝히지 않거나 '커서는 그대로' 면 바꾸지 않고, 바꾸는 방법(요청 파일·요청문·실행 설정)을 사유에 적음",
      "buf + nPos" in fbody(rn["src"], "Parse") and "buf + nPos" in fbody(rk["src"], "Parse")
      and "커서 위치는 바꾸지 않는다(요청 파일의 cursor: replace, 요청문의 '커서 위치도 치환', 실행 설정 limits.sx_cursor: replace" in rn["scan"])
check("A. 실행 설정 limits.sx_cursor: replace 면 요청문에 말이 없어도 커서를 바꿈",
      "memcpy(pOut + 4, buf + offsetof(MSG, szName), sizeof(m_szName));" in fbody(rc["src"], "Parse"))
V184 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 4)   # (0.18.4) 표에 대상 칸, 근거에 원문 위치
if V184:
    check("A. 보고서에 요청마다 커서 치환 정책과 근거(요청문 / 기본 / 실행 설정)를 적음",
          re.search(r"\| [^|]*-buf \| \(공통\) \| 바꿈\(근거가 입증된 접근만\) \| 요청문\(공통\): '[^|]*커서 위치 계산도 offsetof 로 치환", ra["report"]) is not None
          and re.search(r"\| [^|]*-buf \| \(공통\) \| 바꾸지 않음 \| 요청문\(공통\): '커서는 그대로", rk["report"]) is not None
          and re.search(r"\| [^|]*-buf \| \(공통\) \| 바꾸지 않음 \| 기본\(바꾸지 않음\)", rn["report"]) is not None
          and re.search(r"\| [^|]*-buf \| \(공통\) \| 바꿈\(근거가 입증된 접근만\) \| 실행 설정 limits.sx_cursor", rc["report"]) is not None)
else:
    check("A. 보고서에 요청마다 커서 치환 정책과 근거(요청문 / 기본 / 실행 설정)를 적음",
          re.search(r"\| [^|]*-buf \| 바꿈\(근거가 입증된 접근만\) \| 요청문: [^|]*커서 위치 계산도 offsetof 로 치환", ra["report"]) is not None
          and re.search(r"\| [^|]*-buf \| 바꾸지 않음 \| 요청문: 커서는 그대로", rk["report"]) is not None
          and re.search(r"\| [^|]*-buf \| 바꾸지 않음 \| 기본\(바꾸지 않음\)", rn["report"]) is not None
          and re.search(r"\| [^|]*-buf \| 바꿈\(근거가 입증된 접근만\) \| 실행 설정 limits.sx_cursor", rc["report"]) is not None)
check("B. 기존 복사 길이 글(sizeof(m_stM.szCd), sizeof(m_szName))은 그대로 둠",
      "memcpy(pOut, buf + offsetof(MSG, szCd), sizeof(m_stM.szCd));" in pa and "sizeof(m_szName));" in pa)
cur_ex = [c[1] for v in ra["layout"].values() for c in (v if isinstance(v, list) else []) if c and c[0] == "=expr"]
check("B. 클래스 멤버 크기는 실제 멤버 선언의 타입으로 검사 식을 만듦(sizeof(((MSG*)0)->szCd), sizeof(char[10])), 멤버 이름은 검사 식에 없음",
      "sizeof(((MSG*)0)->szCd)" in cur_ex and "sizeof(char[10])" in cur_ex and not any("m_" in x for x in cur_ex))
if GPP:
    lines = ["typedef char c%d[((%s) == %d) ? 1 : -1];" % (k, c[1], c[2]) for v in ra["layout"].values() for k, c in enumerate(v if isinstance(v, list) else []) if c and c[0] == "=expr"]
    d = os.path.join(work, "chk")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "Lst.h"), "w").write(H)
    open(os.path.join(d, "c.cpp"), "w").write('#include <stddef.h>\n#include "Lst.h"\n' + "\n".join(lines) + "\n")
    rr = subprocess.run([GPP, "-fsyntax-only", os.path.join(d, "c.cpp")], capture_output=True, text=True)
    check("B. 커서 근거 검사 식을 g++ 로 컴파일: 모두 참", lines and rr.returncode == 0)
check("B. 크기를 확정하지 못하는 멤버(포인터 m_pName)로 나아간 커서는 바꾸지 않고 사유를 적음(앞선 접근만 바꿈)",
      "pb + nPos, 10" in fbody(ra["src"], "ParsePtr") and "pb + offsetof(MSG, szCd)" in fbody(ra["src"], "ParsePtr")
      and "커서 nPos 의 값을 모름" in scan_sec(ra["scan"], "ParsePtr", "pb"))

# ---------------------------------------------------------------- C. 전체/부분 관계
h3, h4 = scan_sec(ra["scan"], "Hdr3", "gb"), scan_sec(ra["scan"], "Hdr4", "kb")
check("C. 버퍼 선언(FLAT, 전체)과 헤더 복사(HDR, 처음 8바이트)는 충돌이 아님: 전체 전문 FLAT 기준으로 바꾸고 부분 관계를 적음",
      "gb + offsetof(FLAT, szTr)" in fbody(ra["src"], "Hdr3") and "gb + offsetof(FLAT, szName)" in fbody(ra["src"], "Hdr3")
      and "전체 전문. 부분 관계: HDR 는 FLAT 의 처음 8바이트와 배치가 같음" in h3)
check("C. 여러 필드에 걸친 헤더 복사(memcpy(&stH, gb, sizeof(HDR)))는 그대로",
      "memcpy(&stH, gb, sizeof(HDR));" in fbody(ra["src"], "Hdr3"))
check("C. 배치가 다른 헤더(BAD: 2+6바이트)는 실제 후보 충돌로 보류(크기 8 이 같아도 관계를 인정하지 않음)",
      "offsetof" not in fbody(ra["src"], "Hdr4") and "실제 후보 충돌" in h4)
check("C. 헤더 구간만 접근해 배치 1순위가 HDR 이어도, 관계가 입증된 전체 전문 FLAT 기준으로 바꿈",
      "memcpy(stH.szTr, ob + offsetof(FLAT, szTr)," in fbody(ra["src"], "HdrOnly") and "대신 관계로 정한 FLAT" in scan_sec(ra["scan"], "HdrOnly", "ob"))
check("C. 헤더가 중첩 필드인 전문(FULL)도 같은 판정으로 FULL 기준",
      "hb + offsetof(FULL, szName)" in fbody(ra["src"], "Hdr1") and "HDR 는 FULL 의 처음 8바이트와 배치가 같음" in scan_sec(ra["scan"], "Hdr1", "hb"))
check("C. _sx_embeds: 잎 필드의 위치·크기를 견줌(크기만 같은 BAD 는 아님)",
      hasattr(V, "_sx_embeds") and True)
if hasattr(V, "_sx_embeds"):
    sx_ = {"nodes": [{"off": 0, "size": 4, "leaf": True}, {"off": 4, "size": 4, "leaf": True}, {"off": 8, "size": 10, "leaf": True}], "size": 18}
    checks[-1] = (checks[-1][0], V._sx_embeds(sx_, {"nodes": [{"off": 0, "size": 4, "leaf": True}, {"off": 4, "size": 4, "leaf": True}], "size": 8}, 8)
                  and not V._sx_embeds(sx_, {"nodes": [{"off": 0, "size": 2, "leaf": True}, {"off": 2, "size": 6, "leaf": True}], "size": 8}, 8))

# ---------------------------------------------------------------- D. 동작
if GPP:
    calls = ["Parse", "ParsePtr", "Hdr1", "Hdr3", "Hdr4", "HdrOnly"]
    o0 = gpp("orig", PROC.replace('#include "Lst.h"', '#include "Lst.h"'), calls)
    o1 = gpp("conv", ra["src"], calls)
    check("D. 바꾼 결과를 g++ 로 실행한 출력이 원본과 같음(커서 계산·복사 길이·호출 순서 유지)", o0 and not o0.startswith("컴파일 실패") and o0 == o1)
else:
    print("[건너뜀] g++ 가 없어 동작 비교는 하지 않음")

check("판 0.18.3 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 3))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
