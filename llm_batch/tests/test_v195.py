"""0.19.5: 추가 개선(2026-12-15 요청, 문서 123).
사용: python test_v195.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 선언·구현 비교: 작업의 첫 함수만이 아니라 대상 이슈가 속한 함수마다(중복 없이) 비교하고, 대응 선언이 없으면 그렇다고 적는다
  B. 보류 사유: '정의가 더 필요' 와 '선언·헤더 자체를 고쳐야 함' 을 나누고, 대상 정의를 실제로 준 뒤 범위 밖 수정이 확인될 때만 질의를 멈춘다
  C. 접속 점검: 모델 목록이 정상이어도 생성(짧은 채팅)을 확인하고 상태를 나눈다
  D. 근거 보강 횟수: 기본 1(처음 1회 + 보강 1회), run 옵션 --hold-evidence-rounds 1~5
sLLM 은 흉내 낸다. 실제 gemma4 로는 확인하지 않는다.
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



# ---------------------------------------------------------------- A. 대상 함수별 선언·구현 비교
apkg = os.path.join(work, "pkg_a")
put(apkg, "Inc/ipc.h", """#ifndef IPC_H
#define IPC_H
typedef struct _MSG_T
{
    int nType;
    char szBody[64];
} MSG_T;
typedef struct _OTHER_T
{
    int nCode;
    char szName[16];
} OTHER_T;
class CIpc
{
public:
    int handler(MSG_T* pMsg, int nLen, int nFlag);
    int send(const char* p);
    int m_nState;
};
#endif
""")
put(apkg, "Src/ipc.cpp", """#include "../Inc/ipc.h"
int CIpc::receive(char* pBuf, int n)
{
    MSG_T* pMsg = (MSG_T*)pBuf;
    return pMsg->nType + n;
}
int CIpc::handler(MSG_T* pMsg, int nLen)
{
    return pMsg->nType + nLen;
}
int CIpc::send(const char* p)
{
    return p ? 1 : 0;
}
""")
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "a"), apkg, "", from_vs="2010", no_compile=True, no_llm=True))
try:
    V.run_pipeline(ctx, ["S0", "S1"])
    d = V.get_doc(ctx, "Src/ipc.cpp")
    fr = {r["name"]: dict(r) for r in ctx.store.q("SELECT * FROM functions WHERE path='Src/ipc.cpp'")}
    ls1 = [0] + [k + 1 for k, ch in enumerate(d.text) if ch == "\n"]

    def mk(members, refs="", extra=""):
        """근거 찾기에 넘길 작업(대상 줄 members, 계획의 함수는 첫 대상의 함수 receive)"""
        return {"id": 1, "path": "Src/ipc.cpp", "view": "", "refs_text": refs, "extra": extra, "prompt": "", "text1": d.text, "ls1": ls1,
                "plan": {"members": [(l, 0) for l in members], "fn": [fr["CIpc::receive"]], "d": d}, "attempts": 1, "feedback": ""}
    ta = mk([4, 5, 9, 9, 13])
    txt, found, brief = V._hold_evidence(ctx, ta, ["pMsg 의 형식을 확인할 수 없음"])
    tfns = [f["name"] for f in V._task_fns(ctx, ta)] if hasattr(V, "_task_fns") else []

    # ------------------------------------------------------------ B. 보류 사유 갈래
    full = V.find_symbol_snippet(ctx, "CIpc", "Src/ipc.cpp") + "\n" + V.find_symbol_snippet(ctx, "MSG_T", "Src/ipc.cpp")
    ctx.cfg["llm"]["hold_evidence_rounds"] = 2
    tb1 = mk([9], extra=full)
    tb1.update(ev_rounds=1, ev_full_other=True, ev_names=["CIpc"])
    r_need = V._hold_evidence_round(ctx, tb1, ["헤더의 다른 타입 정의(OTHER_T)가 더 필요하다"])
    n_need = V._hold_ev_note(tb1)
    tb2 = mk([9], extra=full)
    tb2.update(ev_rounds=1, ev_full_other=True, ev_names=["CIpc"], view=d.text)   # 실제 작업처럼 조각(구현 본문)도 이미 줬다
    r_mod = V._hold_evidence_round(ctx, tb2, ["CIpc 의 헤더 선언(handler 인자 3개)을 수정해야 하는데 이 작업 범위 밖이다"])
    n_mod = V._hold_ev_note(tb2)
    tb3 = mk([9], refs="class CIpc\n{\npublic:\n    ...")
    tb3.update(ev_rounds=1, ev_full_other=True, ev_names=["CIpc"])
    r_mod2 = V._hold_evidence_round(ctx, tb3, ["CIpc 의 헤더 선언을 수정해야 하는데 이 작업 범위 밖이다"])
    ctx.cfg["llm"]["hold_evidence_rounds"] = 1
    tb4 = mk([9], extra=full)
    tb4.update(ev_rounds=1, ev_full_other=True, ev_names=["CIpc"])
    r_need1 = V._hold_evidence_round(ctx, tb4, ["헤더의 다른 타입 정의가 더 필요하다"])
    n_need1 = V._hold_ev_note(tb4)
    kinds = [V._ev_hold_kind([x]) for x in ("헤더의 다른 타입 정의가 더 필요하다", "헤더 선언을 수정해야 한다", "헤더를 보았다")] if hasattr(V, "_ev_hold_kind") else []
    rounds_default = V.hold_evidence_rounds(ctx) if hasattr(V, "hold_evidence_rounds") else None
finally:
    ctx.store.close()
    V._SINK.close()
check("A1. 대상 이슈가 속한 함수를 모두(중복 없이) 모음: receive, handler, send", tfns == ["CIpc::receive", "CIpc::handler", "CIpc::send"])
check("A2. 첫 함수 receive 는 대응 선언이 없다고 적음(빈 글로 넘기지 않음)", "CIpc::receive" in txt and "대응 선언 receive( 을 찾지 못함" in txt)
check("A3. handler 도 비교해 헤더 인자 3개와 구현 인자 2개가 다르다고 근거에 넣음",
      "CIpc::handler" in txt and "인자 형식 다름: 선언 (MSG_T *, int, int) / 구현 (MSG_T *, int)" in txt)
check("A4. send 는 인자 형식 같음", "선언과 구현 시그니처(CIpc::send)" in txt and txt.count("인자 형식 같음") >= 1)
check("B1. 사유 갈래: '정의가 더 필요' 는 need, '선언을 수정해야' 는 modify, 낱말만 있으면 그 밖", kinds == ["need", "modify", ""])
check("B2. '헤더의 다른 타입 정의가 더 필요' 는 헤더 수정 보류로 적지 않고, 보강 2회 설정이면 근거를 더 찾아 다시 물음(OTHER_T)",
      r_need is True and not tb1.get("ev_hdr") and "OTHER_T" in tb1["extra"] and "헤더를 고칠 수 없어" not in n_need)
check("B3. 대상 정의를 실제로 준 뒤 선언 자체를 고쳐야 한다(범위 밖)고 하면 다시 묻지 않고 그 사유를 적음",
      (r_mod is False and tb2.get("ev_hdr") and "헤더를 고칠 수 없어" in n_mod) if not NEW205 else
      (not tb2.get("ev_hdr") and "헤더를 고칠 수 없어" not in n_mod))   # (0.20.5) 정의를 다 줬다는 것만으로 멈추지 않는다(대상별 판정)
check("B4. 같은 사유라도 대상 정의(CIpc 전체)를 아직 다 주지 않았으면 헤더 수정 보류로 확정하지 않음", not tb3.get("ev_hdr"))
check("B5. 보강 1회 설정에서 '정의가 더 필요' 로 다시 보류하면 헤더 사유가 아니라 '여전히 보류' 로 적음",
      r_need1 is False and not tb4.get("ev_hdr") and "헤더를 고칠 수 없어" not in n_need1 and "여전히 보류" in n_need1)

# ---------------------------------------------------------------- C. 접속 점검: 생성 확인과 상태
class ListOkGenFail(BaseHTTPRequestHandler):
    """모델 목록은 정상(설정 모델 있음), 생성 요청만 실패(500)"""
    def do_GET(self):
        data = json.dumps({"data": [{"id": "gemma4-31b"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        data = json.dumps({"error": {"message": "model is loading"}}).encode()
        self.send_response(500)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


bsrv = ThreadingHTTPServer(("127.0.0.1", 0), ListOkGenFail)
threading.Thread(target=bsrv.serve_forever, daemon=True).start()
burl = "http://127.0.0.1:%d/v1" % bsrv.server_address[1]
cfg = dict(V.DEFAULT_SERVER["llm"], endpoint=burl, model="gemma4-31b", timeout_sec=10, retries=0)
ok_b, why_b = V.llm_connect_check(cfg)
st_b = V.llm_connect_state(cfg) if hasattr(V, "llm_connect_state") else {}
st_m = V.llm_connect_state(dict(V.DEFAULT_SERVER["llm"], endpoint=url, model="gemma4-31b", timeout_sec=10)) if hasattr(V, "llm_connect_state") else {}
bsrv.shutdown()
check("C1. 모델 목록에 설정 모델이 있어도 생성 요청이 실패하면 실패로 판정", ok_b is False)
check("C2. 상태를 '목록 정상·생성 실패' 로 나눔", st_b.get("state") == "목록 정상·생성 실패" and st_b.get("models", "").startswith("정상"))
check("C3. 정상 서버는 '생성 가능'", st_m.get("ok") is True and st_m.get("state") == "생성 가능")

# ---------------------------------------------------------------- D. 근거 보강 횟수 옵션
p = V.build_parser()
import contextlib, io
try:                                                           # 옛 판에는 이 옵션이 없다
    with contextlib.redirect_stderr(io.StringIO()):
        a3 = p.parse_args(["run", "--package", apkg, "--from-vs", "2008", "--to-vs", "2022", "--hold-evidence-rounds", "3"])
    o3 = V.collect_opts(a3)
except SystemExit:
    o3 = {}
a0 = p.parse_args(["run", "--package", apkg, "--from-vs", "2008", "--to-vs", "2022"])
o0 = V.collect_opts(a0)
bad = False
try:
    import contextlib, io
    with contextlib.redirect_stderr(io.StringIO()):
        p.parse_args(["run", "--package", apkg, "--hold-evidence-rounds", "6"])
except SystemExit:
    bad = True
ex_dir = os.path.join(work, "ex")
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    V.cmd_options_example(type("A", (), {"out": ex_dir})())
full_ex = open(os.path.join(ex_dir, "run_options.example.jsonc"), encoding="utf-8").read()
check("D1. 기본 보강 횟수는 1(처음 요청 1회 + 보강 1회)", rounds_default == 1 and V.DEFAULT_SERVER["llm"]["hold_evidence_rounds"] == 1 and o0.get("hold_evidence_rounds") is None)
check("D2. run 옵션 --hold-evidence-rounds 3 을 받음", o3.get("hold_evidence_rounds") == 3)
check("D3. 1~5 밖(6)은 받지 않음", bad)
check("D4. 전체 옵션 예시(run_options.example.jsonc)에 hold-evidence-rounds 와 고를 수 있는 값 1~5", '"hold-evidence-rounds": null' in full_ex and "[기본] 1 (server.json 의 llm.hold_evidence_rounds" in full_ex and "[값] 1, 2, 3, 4, 5" in full_ex)
srv.shutdown()

check("판 0.19.5 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 5))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
