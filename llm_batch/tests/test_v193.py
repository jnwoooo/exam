"""0.19.3: sLLM 재호출 근거·대상 정리(2026-12-15 요청, 문서 121).
사용: python test_v193.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 정의 검색: typedef struct {필드} 이름; 꼴의 정의를 구조 분석의 정의로 찾아 전문과 중첩 타입을 준다. 안쪽 필드(sHead)를 정의 이름으로 잡지 않는다
  B. 호출처 근거: Class::method 는 소속 클래스·객체 선언 타입·인자 수가 맞는 호출만 받는다(이름만 같은 다른 클래스의 두 인자 호출은 뺀다)
  C. 빌드 오류: 같은 번역 단위의 선행 타입 오류(C2061 'DTO')와 후속 진단(C2065 'pDto')을 묶어 보류하고, 본문 오류만 따로 sLLM 에 묻지 않는다
  D. 구조 변환: 선언 타입으로 확인한 구조체 필드·구조체 배열은 S5 에서 정상 유지, 후보 전문과 관계 근거가 없는 임시 버퍼는 sLLM 에 보내지 않는다
컴파일러(cl)와 sLLM 은 흉내 낸다. 실제 Windows 의 cl, gemma4 로는 확인하지 않는다.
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

# ---------------------------------------------------------------- A. 정의 검색
apkg = os.path.join(work, "pkg_a")
put(apkg, "Inc/dto.h", """#ifndef DTO_H
#define DTO_H
typedef int COUNT;
typedef struct _HDR
{
    char szLen[4];
    char szCode[6];
} HDR;
typedef struct
{
    HDR sHead;
    char szName[20];
    int nAge;
} MEMBER_DTO;
typedef struct
{
    HDR sHead;
    char szAddr[40];
} ADDR_DTO;
#endif
""")
put(apkg, "Src/use.cpp", '#include "../Inc/dto.h"\nint Use(MEMBER_DTO* p)\n{\n    return p->nAge;\n}\n')
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "a"), apkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    s_mem = V.find_symbol_snippet(ctx, "MEMBER_DTO", "Src/use.cpp")
    s_head = V.find_symbol_snippet(ctx, "sHead", "Src/use.cpp")
    s_hdr = V.find_symbol_snippet(ctx, "HDR", "Src/use.cpp")
    s_cnt = V.find_symbol_snippet(ctx, "COUNT", "Src/use.cpp")
finally:
    ctx.store.close()
    V._SINK.close()
check("A1. typedef struct {필드} MEMBER_DTO; 를 찾아 정의 전문(필드와 꼬리 이름)을 줌",
      "} MEMBER_DTO;" in s_mem and "char szName[20];" in s_mem and "HDR sHead;" in s_mem)
check("A2. 필요한 중첩 타입(멤버 sHead 의 타입 HDR)의 정의도 붙임", "멤버 sHead 의 타입" in s_mem and "} HDR;" in s_mem and "char szLen[4];" in s_mem)
check("A3. 안쪽 필드 sHead 를 정의 이름으로 잡지 않음(다른 전문 구조체 앞부분을 주지 않음)", "ADDR_DTO" not in s_head and "MEMBER_DTO" not in s_head)
check("A4. 태그와 이름이 다른 typedef struct _HDR {..} HDR; 도 이름 HDR 로 찾음", "} HDR;" in s_hdr)
check("A5. 본문 없는 typedef(typedef int COUNT;)는 지금처럼 찾음", "typedef int COUNT;" in s_cnt)

# ---------------------------------------------------------------- B. 호출처 근거
bpkg = os.path.join(work, "pkg_b")
put(bpkg, "Src/dao.h", """#ifndef DAO_H
#define DAO_H
struct DTO { int nAge; };
class DAO
{
public:
    int get(DTO* pDto);
    int load();
};
class Cache
{
public:
    int get(int a, int b);
};
int Calc(int x, int y = 0);
#endif
""")
put(bpkg, "Src/dao.cpp", """#include "dao.h"
int DAO::get(DTO* pDto)
{
    return pDto->nAge;
}
int DAO::load()
{
    DTO dto;
    return get(&dto);
}
int Calc(int x, int y)
{
    return x + y;
}
""")
put(bpkg, "Src/use.cpp", """#include "dao.h"
int no[10000];
int Cache::get(int a, int b)
{
    return a + b;
}
int Run(Cache& c, DAO* pDao)
{
    DTO stDto;
    int r = c.get(no[0], 3);
    r += pDao->get(&stDto);
    DAO dao2;
    r += dao2.get(&stDto);
    r += Calc(1) + Calc(1, 2) + c.Calc(5);
    return r;
}
""")
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "b"), bpkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    fr = {r["name"]: r for r in ctx.store.q("SELECT * FROM functions")}
    rng = getattr(V, "_fn_param_range", None)
    kw = (lambda n, f: {"nargs": rng(V.get_doc(ctx, f["path"]), f)}) if rng else (lambda n, f: {})
    dao = [(x[0], x[1]) for x in V._caller_sites(ctx, "DAO::get", limit=10, **kw("DAO::get", fr["DAO::get"]))]
    cache = [(x[0], x[1]) for x in V._caller_sites(ctx, "Cache::get", limit=10, **kw("Cache::get", fr["Cache::get"]))]
    calc = [(x[0], x[1]) for x in V._caller_sites(ctx, "Calc", limit=10, **kw("Calc", fr["Calc"]))]
    dh = V.get_doc(ctx, "Src/dao.h")
    a_ = dh.text.find("int Calc(")                             # 선언 머리의 위치
    r_calc = rng(dh, {"sig_start": a_, "body_start": a_ + len("int Calc(int x, int y = 0)")}) if rng else None
finally:
    ctx.store.close()
    V._SINK.close()
check("B1. DAO::get 의 근거에 이름만 같은 Cache 의 두 인자 호출(c.get(no[0], 3))을 넣지 않음", ("Src/use.cpp", 10) not in dao)
check("B2. DAO::get 은 같은 클래스 안의 호출, DAO* 인자, DAO 지역 변수의 호출을 받음",
      {("Src/dao.cpp", 9), ("Src/use.cpp", 11), ("Src/use.cpp", 13)} <= set(dao))
check("B3. Cache::get 은 Cache& 인자의 두 인자 호출만", cache == [("Src/use.cpp", 10)])
check("B4. 자유 함수 Calc 는 기본값을 헤아린 인자 수(1~2)의 한정 없는 호출만(c.Calc(5) 는 뺌)",
      sorted(calc) == [("Src/use.cpp", 14)] or (len(calc) == 2 and all(x == ("Src/use.cpp", 14) for x in calc)))
check("B5. 인자 수 범위: Calc(int x, int y = 0) -> (1, 2)", r_calc == (1, 2))

# ---------------------------------------------------------------- C. 빌드 오류: 선행 타입 오류와 후속 진단
cpkg = os.path.join(work, "pkg_c")
put(cpkg, "Src/DAO.h", "#ifndef DAO_H\n#define DAO_H\nclass DAO\n{\npublic:\n    int get(DTO* pDto);\n};\n#endif\n")
put(cpkg, "Src/DAO.cpp", '#include "DAO.h"\nint DAO::get(DTO* pDto)\n{\n    int n = pDto->nAge;\n    return n + missing_symbol;\n}\n')
VCP = ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
       '<Configuration Name="Release|Win32" CharacterSet="1"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
       '<Files><File RelativePath="..\\Src\\DAO.cpp"/></Files></VisualStudioProject>')
V.write_bytes(os.path.join(cpkg, "Proj", "P.vcproj"), VCP.encode("cp949"))


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: DAO.h 의 DTO 줄에 C2061, DAO.cpp 의 정의 머리에 C2061, 본문의 pDto 에 C2065(후속), missing_symbol 에 C2065(따로 원인)"""
    diags = []
    hdr = os.path.join(os.path.dirname(src_abs), "DAO.h")
    for no, line in enumerate(open(hdr, encoding="cp949").read().split("\n"), 1):
        if "DTO* pDto" in line:
            diags.append({"file": hdr, "line": no, "kind": "error", "code": "C2061", "msg": "구문 오류: 식별자 'DTO'"})
    for no, line in enumerate(open(src_abs, encoding="cp949").read().split("\n"), 1):
        if "DTO* pDto" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2061", "msg": "구문 오류: 식별자 'DTO'"})
        if "pDto->" in line:
            diags.append({"file": src_abs, "line": no, "kind": "error", "code": "C2065", "msg": "'pDto': 선언되지 않은 식별자입니다."})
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


def run_c(tag, pkg):
    """흉내 낸 Windows 에서 끝까지 돌리고 빌드 오류 이슈와 build_errors.md 를 돌려준다"""
    sp = os.path.join(work, tag + "_server.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump({"limits": {"llm_gate": False}}, fh)
    del prompts[:]
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, scope="all", to_cpp="c++17", server_config=sp))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        rows = [dict(r) for r in ctx.store.q("SELECT path, line, status, note FROM issues WHERE rule_id='R-T3-BUILD-ERR'")]
    finally:
        ctx.store.close()
        V._SINK.close()
    p = os.path.join(ctx.run_dir, "out", "build_errors.md")
    return rows, (open(p, encoding="utf-8").read() if os.path.isfile(p) else ""), list(prompts)


try:
    rows, be, ps = run_c("c1", cpkg)
    at = {(r["path"], r["line"]): r for r in rows}
    f4 = at.get(("Src/DAO.cpp", 4)) or {}
    h6 = at.get(("Src/DAO.h", 6)) or {}
    check("C1. 본문의 후속 진단(C2065 'pDto')은 sLLM 에 보내지 않고 보류: 앞선 원인 DAO.h:6 C2061 'DTO' 를 적음",
          f4.get("status") == "manual" and "선행 타입 오류의 후속 진단" in (f4.get("note") or "") and "Src/DAO.h:6" in (f4.get("note") or "")
          and not any("'pDto': 선언되지 않은" in p for p in ps))
    check("C2. 선행 타입 오류(DAO.h:6 C2061)를 원인으로 보류: 형식 정의 없음, 만들거나 바꾸지 않음, 후속 진단을 묶음",
          h6.get("status") == "manual" and "정의를 패키지에서 찾지 못함" in (h6.get("note") or "") and "새로 만들거나" in (h6.get("note") or "")
          and "Src/DAO.cpp:4 C2065 'pDto'" in (h6.get("note") or ""))
    f5 = at.get(("Src/DAO.cpp", 5)) or {}
    if tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 4):   # (0.19.4) 분석에 실패한 함수(DAO::get) 안의 오류는 묶어 보류한다. 독립 함수의 오류를 보내는 것은 test_v194 A2
        check("C3. 분석에 실패한 함수 안의 다른 오류(missing_symbol)도 후속 진단으로 묶어 보류(0.19.4)",
              f5.get("status") == "manual" and "분석에 실패한 함수 DAO::get" in (f5.get("note") or "") and not any("missing_symbol" in p for p in ps))
    else:
        check("C3. 형식과 이어지지 않는 다른 오류(missing_symbol)는 지금처럼 sLLM 에 보냄", any("missing_symbol" in p for p in ps))
    check("C4. build_errors.md 의 처리 칸에 묶어 보류한 것을 적음", "보류(선행 타입 오류): DTO" in be and "보류(선행 타입 오류의 후속): DTO" in be)
    put(cpkg, "Src/Types.h", "typedef struct\n{\n    int nAge;\n} DTO;\n")    # 정의는 있으나 이 번역 단위가 include 하지 않음
    rows2, be2, ps2 = run_c("c2", cpkg)
    h6b = {(r["path"], r["line"]): r for r in rows2}.get(("Src/DAO.h", 6)) or {}
    check("C5. 정의가 패키지에 있으나 보이지 않으면 그 위치를 적고 보류(본문만 따로 묻지 않음)",
          "정의는 Src/Types.h:1 에 있으나" in (h6b.get("note") or "") and not any("'pDto': 선언되지 않은" in p for p in ps2))
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep

# ---------------------------------------------------------------- D. 구조 변환: 정상 유지와 관계 근거
dpkg = os.path.join(work, "pkg_d")
put(dpkg, "Src/item.h", """#ifndef ITEM_H
#define ITEM_H
typedef struct _ITEM
{
    char szCd[4];
    char szAmt[6];
} ITEM;
typedef struct _REC
{
    char szKey[8];
    char szVal[12];
} REC;
typedef struct _TELE
{
    char szLen[4];
    char szCode[6];
    char szData[20];
} TELE;
class CProc
{
public:
    ITEM m_arItem[10];
    REC m_stRec;
    int Run(char* pBuf, int n);
    int Send(char* pOut, int n);
    int Recv(char* pIn, int n);
};
#endif
""")
put(dpkg, "Src/proc.cpp", """#include <string.h>
#include <stdio.h>
#include "item.h"

int CProc::Run(char* pBuf, int n)
{
    int k = n;
    memcpy(m_stRec.szKey + k, pBuf, 4);
    memcpy(m_stRec.szVal + 2, pBuf, k);
    memcpy(m_stRec.szKey + 2, pBuf, k);
    memcpy(m_stRec.szVal + k, pBuf, 2);
    memcpy(m_arItem + k, pBuf, sizeof(ITEM));
    memcpy(m_arItem + 1, pBuf, k);
    return 0;
}

int CProc::Send(char* pOut, int n)
{
    char szTmp[64];
    TELE* pT = (TELE*)pOut;
    memcpy(pT->szCode, "AB", 2);
    int k = n;
    sprintf(szTmp + k, "%d", n);
    memcpy(szTmp + 10, pOut, k);
    return 0;
}

int CProc::Recv(char* pIn, int n)
{
    char szBuf[sizeof(TELE)];
    ITEM stIt;
    int k = n;
    memcpy(szBuf + k, pIn, 6);
    memcpy(szBuf + 4, pIn, k);
    memcpy(stIt.szCd, pIn, 4);
    return 0;
}
""")
rq = os.path.join(work, "d_req.json")
with open(rq, "w", encoding="utf-8") as fh:
    json.dump({"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]}, fh)
del prompts[:]
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "d"), dpkg, url, from_vs="2010", no_compile=True, compat_llm=1, request=rq))
try:
    V.run_pipeline(ctx, [s for s, _n in V.STAGES])
    iss = [dict(r) for r in ctx.store.q("SELECT line, title, status, note FROM issues WHERE source='request'")]
    scan = open(os.path.join(ctx.run_dir, "out", "struct_scan.md"), encoding="utf-8").read()
finally:
    ctx.store.close()
    V._SINK.close()
srv.shutdown()
sent_lines = {r["line"] for r in iss if "sLLM 의 판단" in (r["title"] or "")}
check("D1. 선언 타입을 확인한 구조체 필드(m_stRec.szKey/szVal)의 위치·길이 모름 접근은 sLLM 에 보내지 않고 정상 유지",
      not (sent_lines & {8, 9, 10, 11}) and "이미 구조체 REC 의 필드" in scan)
check("D2. 구조체 배열 멤버(ITEM m_arItem[10])의 접근은 S5 에서 정상 유지(sLLM 에 보내지 않음)",
      not (sent_lines & {12, 13}) and "이미 구조체 ITEM 의 배열인 버퍼" in scan)
check("D3. 후보 전문(TELE)과 관계 근거가 없는 임시 버퍼(szTmp)는 sLLM 에 보내지 않고 사유를 남김",
      not (sent_lines & {23, 24}) and any("관계 근거" in (r["note"] or "") and "TELE" in (r["note"] or "") for r in iss if r["status"] == "manual"))
check("D4. 관계 근거(선언 sizeof(TELE))가 있는 전문 버퍼(szBuf)는 지금처럼 sLLM 에 보냄", {33, 34} <= sent_lines)
gp = [p for p in prompts if "memcpy(szBuf + k" in p]
check("D5. 보낸 물음의 필드 표는 관계를 확인한 후보(TELE)만(조각에 나온 ITEM 은 넣지 않음)",
      bool(gp) and all("TELE(크기" in p and "ITEM(크기" not in p for p in gp))
check("D6. sLLM 이 '이미 구조체'라고 답해도 완료로 두지 않음(수동 검토)",
      all(r["status"] == "manual" for r in iss if r["line"] in (33, 34)))

check("판 0.19.3 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 3))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
