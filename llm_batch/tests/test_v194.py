"""0.19.4: 아직 남은 재호출 개선(2026-12-15 요청, 문서 122).
사용: python test_v194.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 빌드 오류: 선행 타입 오류(C2061 'DTO')로 시그니처 분석에 실패한 함수의 범위 안 오류(C4430 등)는 묶어 보류, 다음 독립 함수의 오류는 보낸다.
     C4430 의 'int 를 적는다' 지침은 형식을 생략한 선언임을 확인한 줄에만 준다
  B. 정상 유지: 멤버 타입의 배치를 확정하지 못한 구조체(ok=False)라도 선언·멤버 타입으로 필드임을 확인하면 정상 유지(배치 검증은 오프셋 경로에만)
  C. 근거 찾기: 선언 요약만 준 클래스는 완전한 정의를 보강하고, 선언·구현 시그니처를 함께 비교한다. 정의 전체를 이미 줬으면 빼고,
     완전한 정의를 준 뒤에도 헤더를 고쳐야 한다는 보류는 다시 묻지 않는다
  D. sLLM 연결 확인: 모델 목록에 설정한 모델이 없고 채팅도 실패하는 잘못된 주소면 --compat-llm 3 실행을 단계 전에 멈춘다
컴파일러(cl)와 sLLM 은 흉내 낸다. 실제 Windows 의 cl, gemma4 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계 일부만 돌린 뒤에도 스냅샷을 읽는다
import json, os, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW205 = tuple(int(x) for x in V.VERSION.split(".")) >= (0, 20, 5)   # (0.20.5) 범위 밖 보류는 대상별로 '현재 파일에서 고칠 길이 없음' 일 때만 멈춘다

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


prompts = []                                                    # 모의 sLLM 이 받은 물음


class LLM(BaseHTTPRequestHandler):
    """모의 sLLM: 받은 물음을 모으고 늘 '이미 구조체' 같은 까닭으로 NO_CHANGE 를 답한다(그 말을 믿고 끝내지 않는지 본다)"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        prompts.append(body["messages"][-1]["content"])
        data = json.dumps({"choices": [{"message": {"content": "NO_CHANGE: 이미 구조체 접근이거나 인자로 이미 선언되어 있으므로 문제없음"}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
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


srv = ThreadingHTTPServer(("127.0.0.1", 0), LLM)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]


# ---------------------------------------------------------------- A. 빌드 오류: 실패한 함수 범위와 C4430 지침
apkg = os.path.join(work, "pkg_a")
put(apkg, "Src/DAO.h", "#ifndef DAO_H\n#define DAO_H\nclass DAO\n{\npublic:\n    int get(DTO* pDto);\n};\n#endif\n")
put(apkg, "Src/DAO.cpp", """#include "DAO.h"
int DAO::get(DTO* pDto)
{
    nRet = pDto->nAge;
    return nRet;
}
int Other(int a)
{
    total = a;
    return missing_symbol;
}
const MAXV = 10;
""")
VCP = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
       '<Configuration Name="Release|Win32" CharacterSet="1"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
       '<Files><File RelativePath="..\\Src\\DAO.cpp"/></Files></VisualStudioProject>')
V.write_bytes(os.path.join(apkg, "Proj", "P.vcproj"), VCP.encode("cp949"))
C4430 = "형식 지정자가 없습니다. int로 가정합니다. 참고: C++에서는 기본 int를 지원하지 않습니다."


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: 헤더·정의 머리의 C2061 'DTO', 실패한 함수 본문의 C4430·C2065, 다음 함수의 C4430·C2065, 파일 범위의 형식 생략 선언 C4430"""
    diags = []
    hdr = os.path.join(os.path.dirname(src_abs), "DAO.h")
    for no, line in enumerate(open(hdr, encoding="cp949").read().split("\n"), 1):
        if "DTO* pDto" in line:
            diags.append({"file": hdr, "line": no, "kind": "error", "code": "C2061", "msg": "구문 오류: 식별자 'DTO'"})
    for no, line in enumerate(open(src_abs, encoding="cp949").read().split("\n"), 1):
        if "DTO* pDto" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2061", "msg": "구문 오류: 식별자 'DTO'"})
        if "nRet = pDto" in line or "total = a" in line or "const MAXV" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C4430", "msg": C4430})
        if "missing_symbol" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'missing_symbol': 선언되지 않은 식별자입니다."})
    return True, diags, "\n".join("%s(%d): %s %s: %s" % (d["file"], d["line"], d["kind"], d["code"], d["msg"]) for d in diags)


keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"
try:
    sp = os.path.join(work, "a_server.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump({"limits": {"llm_gate": False}}, fh)
    del prompts[:]
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "a"), apkg, url, scope="all", to_cpp="c++17", server_config=sp))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        at = {(r["path"], r["line"]): dict(r) for r in ctx.store.q("SELECT path, line, status, note, detail FROM issues WHERE rule_id='R-T3-BUILD-ERR'")}
    finally:
        ctx.store.close()
        V._SINK.close()
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
ps = list(prompts)
l4 = at.get(("Src/DAO.cpp", 4)) or {}
check("A1. 시그니처 분석에 실패한 함수(DAO::get) 본문의 C4430 은 선행 타입 오류의 후속으로 묶어 보류(sLLM 에 보내지 않음)",
      l4.get("status") == "manual" and "분석에 실패한 함수 DAO::get" in (l4.get("note") or "") and "NO_CHANGE" not in (l4.get("note") or ""))
l9, l10, l12 = (at.get(("Src/DAO.cpp", k)) or {} for k in (9, 10, 12))
check("A2. 다음 독립 함수(Other)의 오류는 무조건 보류하지 않고 보냄(sLLM 답이 메모에 있음)",
      "NO_CHANGE" in (l9.get("note") or "") and "NO_CHANGE" in (l10.get("note") or ""))
check("A3. 함수 본문의 C4430(형식 생략 선언으로 확인되지 않음)에는 'int 를 적는다' 대신 확인하지 못했다는 지침",
      "도구가 확인하지 못했다" in (l9.get("detail") or "") and "int 를 적는다" not in (l9.get("detail") or "")
      and any("도구가 확인하지 못했다" in p for p in ps))
check("A4. 형식을 생략한 선언으로 확인한 줄(const MAXV = 10;)에는 지금처럼 int 를 적는다는 지침", "int 를 적는다" in (l12.get("detail") or ""))

# ---------------------------------------------------------------- B. 정상 유지와 배치 확정의 분리
bpkg = os.path.join(work, "pkg_b")
put(bpkg, "Src/item.h", """#ifndef ITEM_H
#define ITEM_H
typedef struct _REC
{
    char szKey[8];
    char szVal[12];
    CTime tmWhen;
} REC;
class CProc
{
public:
    REC m_stRec;
    int Run(char* pBuf, int n);
    int Recv(char* pIn, int n);
};
#endif
""")
put(bpkg, "Src/proc.cpp", """#include <string.h>
#include "item.h"

int CProc::Run(char* pBuf, int n)
{
    int k = n;
    memcpy(m_stRec.szKey + k, pBuf, 4);
    memcpy(m_stRec.szVal + 2, pBuf, k);
    memcpy(m_stRec.szKey + 2, pBuf, k);
    memcpy(m_stRec.szVal + k, pBuf, 2);
    return 0;
}

int CProc::Recv(char* pIn, int n)
{
    char szBuf[sizeof(REC)];
    memcpy(szBuf + 8, pIn, 12);
    memcpy(szBuf + 0, pIn, 8);
    return n;
}
""")
rq = os.path.join(work, "b_req.json")
with open(rq, "w", encoding="utf-8") as fh:
    json.dump({"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]}, fh)
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "b"), bpkg, url, from_vs="2010", no_compile=True, compat_llm=1, request=rq))
try:
    V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    iss = [dict(r) for r in ctx.store.q("SELECT line, status, note FROM issues WHERE source='request'")]
    ed = [dict(r) for r in ctx.store.q("SELECT before, after FROM edits WHERE path='Src/proc.cpp'")]   # 이 파일의 수정
    scan = open(os.path.join(ctx.run_dir, "out", "struct_scan.md"), encoding="utf-8").read()
finally:
    ctx.store.close()
    V._SINK.close()
check("B1. 배치를 확정하지 못한 구조체(REC 에 CTime 멤버)의 필드 m_stRec.szKey 접근은 선언·멤버 타입으로 정상 유지",
      "이미 구조체 REC 의 필드 szKey(선언 `char szKey[8]`)" in scan and "바이트 배치는 확정하지 못함" in scan)
check("B2. 그 접근(7~10줄)은 수동 검토·sLLM 으로 가지 않음", not any(r["line"] in (7, 8, 9, 10) for r in iss))
check("B3. 숫자 오프셋을 바꾸는 경로(szBuf[sizeof(REC)])는 배치를 확정하지 못하면 지금처럼 바꾸지 않음",
      not any("szBuf" in (e["before"] or "") for e in ed))

# ---------------------------------------------------------------- C. 근거 찾기: 요약과 완전한 정의, 시그니처 비교, 헤더 보류
cpkg = os.path.join(work, "pkg_c")
members = "\n".join("    int m_nField%02d;" % k for k in range(30))
put(cpkg, "Inc/big.h", "#ifndef BIG_H\n#define BIG_H\nclass CBig\n{\npublic:\n    int Run(int n, const char* p);\n%s\n    char m_szLast[16];\n};\n#endif\n" % members)
put(cpkg, "Src/big.cpp", '#include "../Inc/big.h"\nint CBig::Run(int n, const char* p)\n{\n    return m_nField00 + n + (p ? 1 : 0);\n}\n')
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "c"), cpkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    d = V.get_doc(ctx, "Src/big.cpp")
    fnr = [dict(r) for r in ctx.store.q("SELECT * FROM functions WHERE name='CBig::Run'")]
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]

    def mk(refs):
        """근거 찾기에 넘길 작업 하나(대상 줄 4)"""
        return {"id": 1, "path": "Src/big.cpp", "view": "", "refs_text": refs, "extra": "", "prompt": "", "text1": d.text, "ls1": ls1,
                "plan": {"members": [(4, 0)], "fn": fnr, "d": d}, "attempts": 1, "feedback": ""}
    summary = "// 참고 선언(요약)\nclass CBig\n{\npublic:\n    int Run(int n, const char* p);\n    ..."
    t1 = mk(summary)
    txt1, found1, brief1 = V._hold_evidence(ctx, t1, ["CBig 의 정의가 없어 판단할 수 없음"])
    full = V.find_symbol_snippet(ctx, "CBig", "Src/big.cpp")
    t2 = mk(full)
    txt2, found2, brief2 = V._hold_evidence(ctx, t2, ["CBig 의 정의가 없어 판단할 수 없음"])
    t3 = mk(summary)
    t3["ev_rounds"], t3["ev_full_other"], t3["ev_names"] = 1, True, ["CBig"]
    t3["extra"], t3["view"] = full, d.text                     # (0.19.5) 완전한 정의와 조각을 실제로 준 상태(줬는지 확인한 뒤에만 멈춘다)
    again = V._hold_evidence_round(ctx, t3, ["CBig 의 선언(헤더 big.h)을 고쳐야 하는데 이 작업 범위 밖이다"])
    note3 = V._hold_ev_note(t3)
finally:
    ctx.store.close()
    V._SINK.close()
check("C1. 앞서 선언 요약(첫 줄 class CBig 만 같음)만 줬으면 완전한 정의를 보강함(끝 멤버 m_szLast 까지)",
      "CBig" in found1 and "m_szLast[16];" in txt1 and "m_nField29;" in txt1 and "완전한 정의" in txt1)
check("C2. 선언과 구현 시그니처를 함께 비교해 근거에 넣음", "// 선언 Inc/big.h" in txt1 and "// 구현 Src/big.cpp" in txt1 and "인자 형식 같음" in txt1)
check("C3. 정의 본문 전체를 이미 줬으면 그 정의는 다시 넣지 않음", "CBig" not in found2)
check("C4. 완전한 정의를 준 뒤에도 헤더를 고쳐야 한다는 보류는 다시 묻지 않고 그 사유를 남김",
      (again is False and "헤더" in note3 and "다시 묻지 않음" in note3) if not NEW205 else
      (again is False and not t3.get("ev_hdr") and "헤더를 고칠 수 없어" not in note3))   # (0.20.5) 대상과 잇지 못한 작업은 '헤더를 고쳐야 함' 으로 단정하지 않는다

# ---------------------------------------------------------------- D. sLLM 연결 확인
class Wrong(BaseHTTPRequestHandler):
    """잘못된 주소 흉내: 모델 목록은 다른 모델만 주고, 채팅은 404"""
    def do_GET(self):
        data = json.dumps({"data": [{"id": "other-model"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        data = json.dumps({"error": {"message": "The model `gemma4-31b` does not exist."}}).encode()
        self.send_response(404)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


wsrv = ThreadingHTTPServer(("127.0.0.1", 0), Wrong)
threading.Thread(target=wsrv.serve_forever, daemon=True).start()
wurl = "http://127.0.0.1:%d/v1" % wsrv.server_address[1]
cfg = dict(V.DEFAULT_SERVER["llm"], endpoint=wurl, model="gemma4-31b", timeout_sec=10)
ok_w, why_w = V.llm_connect_check(cfg)
ok_m, why_m = V.llm_connect_check(dict(V.DEFAULT_SERVER["llm"], endpoint=url, model="gemma4-31b", timeout_sec=10))
check("D1. 모델 목록에 설정한 모델이 없고 채팅도 실패하면 닿지 않음으로 판정", ok_w is False and ("짧은 채팅 실패" in why_w or "생성(짧은 채팅): 실패" in why_w))
check("D2. 목록에 모델이 없어도 채팅이 되는 서버(별칭 중계)는 지금처럼 통과", ok_m is True)
dpkg = os.path.join(work, "pkg_d")
put(dpkg, "Src/a.cpp", "int f(int a)\n{\n    return a;\n}\n")
spd = os.path.join(work, "d_server.json")
with open(spd, "w", encoding="utf-8") as fh:
    json.dump({"llm": {"endpoint": wurl, "model": "gemma4-31b", "timeout_sec": 10}, "limits": {"llm_gate": True}}, fh)
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "d"), dpkg, wurl, from_vs="2010", no_compile=True, compat_llm=3, server_config=spd))
import time as _time
t0 = _time.time()
try:
    rc = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    done = ctx.store.get_meta("stages_done", [])
    failed = ctx.store.get_meta("failed_stage", "")
finally:
    ctx.store.close()
    V._SINK.close()
check("D3. --compat-llm 3 에서 잘못된 주소면 S0 전에 멈춤(분석을 돌지 않음)", rc != 0 and not done and failed == "sLLM 연결 확인" and _time.time() - t0 < 60)
wsrv.shutdown()
srv.shutdown()

check("판 0.19.4 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 4))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
