"""0.18.2: 2026-12-11 리뷰 5건(선형식, 커서, 관계 후보, 반복 범위, 요청 제약)과 0.18.1 점검 4건. 문서 109.
사용: python test_v182.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 선형식: i + i*(i-1)*(i-2) 처럼 변수끼리 곱한 식은 1차식으로 보지 않고 바꾸지 않는다. 덧셈·상수 곱으로 된 식은 바꾸고 동작이 같다
  B. 커서: 누적식(nPos = nPos + sizeof(st.f))은 증분으로 나눠 검사하고, 접근보다 뒤의 문장·다른 선언의 근거는 쓰지 않는다.
     sizeof(변수.필드) 는 sizeof(((T*)0)->필드) 로 바꿔 검사한다. 필드 처음 일부 복사는 주소만 바꾸고 길이 4 그대로. 기본(cursor 없음)은 보류
  C. 관계 후보: 배치 1순위가 관계에서 떨어지면 관계가 입증되는 다른 후보(실제 타입)를 고른다. 관계 근거가 둘이면 사유를 적고 보류
  D. 반복 범위: 횟수가 실행 중에 정해져도 앞선 범위 검사·지역 값·&& 상수 조건이 있으면 바꾸고(코드의 조건·검사는 그대로), 없으면 주소식과 범위를 나눈 사유로 보류
  E. 요청 제약: 캐스팅 금지·새 로컬 구조체 금지를 켜면 기계적으로 만든 수정에 금지 꼴이 0개. 최종 편집 검토가 계획을 빠져나온 위반도 뺀다
  F. 보고: report.md 의 접근 집계는 최종 반영 상태
모델은 쓰지 않는다. 실제 cl 로는 확인하지 않는다(g++ 가 있으면 변환 전후 실행 결과와 배치 검사 식을 g++ 로 확인한다).
"""
import json, os, re, shutil, subprocess, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def run(tag, pkg, request=None, **over):
    """파이프라인 전체를 돌리고 결과를 모은다(모델 없음)"""
    base = dict(from_vs="2010", no_compile=True, compat_llm=1, no_llm=True)
    base.update(over)
    if request is not None:
        rp = os.path.join(work, tag + "_req.json")
        with open(rp, "w", encoding="utf-8") as f:
            json.dump(request, f, ensure_ascii=False)
        base["request"] = rp
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, "", **base))
    try:
        code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"code": code, "run": ctx.run_dir,
               "edits": [dict(r) for r in st.q("SELECT id, path, origin, ref, status, before, after, note FROM edits ORDER BY id")],
               "layout": st.get_meta("sx_layout_checks", {}) or {}}
    finally:
        ctx.store.close()
        V._SINK.close()
    for name, rel in (("report", ("out", "report.md")), ("scan", ("out", "struct_scan.md")), ("manual", ("out", "manual_review.md"))):
        p = os.path.join(res["run"], *rel)
        res[name] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    p = os.path.join(res["run"], "out", "changed", "Src", "Proc.cpp")
    res["src"] = open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else ""
    return res


def make_pkg(tag, h, src):
    """헤더와 소스로 패키지를 만든다(CRLF, cp949)"""
    pkg = os.path.join(work, tag + "_PKG")
    V.write_bytes(os.path.join(pkg, "Src", "Lst.h"), h.replace("\n", "\r\n").encode("cp949"))
    V.write_bytes(os.path.join(pkg, "Src", "Proc.cpp"), src.replace("\n", "\r\n").encode("cp949"))
    return pkg


def fbody(src, name):
    """함수 하나의 본문(다음 'int ' 함수 머리 앞까지)"""
    if ("int %s(" % name) not in src:
        return ""
    return src.split("int %s(" % name, 1)[1].split("\nint ", 1)[0]


def scan_rows(scan, line):
    """struct_scan.md 에서 줄 번호가 line 인 접근 행들"""
    return [l for l in scan.split("\n") if re.match(r"^\| %d \|" % line, l)]


GPP = shutil.which("g++")


def gpp_run(tag, h, src, calls):
    """g++ 로 헤더+소스를 컴파일해 calls(함수 이름 목록)를 부르고 출력(16진)을 돌려준다. g++ 가 없으면 None"""
    if not GPP:
        return None
    d = os.path.join(work, "gpp_" + tag)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "Lst.h"), "w").write(h)
    main = ['#include <stdio.h>', '#include <string.h>', '#include <stddef.h>', '#include "Lst.h"',
            'static void ReadMsg(char* p, int n) { for (int i = 0; i < n; i++) p[i] = (char)(33 + i % 90); }',
            'static int GetLen() { return 0; }', 'static int GetCnt() { return 3; }', src.replace('#include "Lst.h"', ''),
            'int main() {']
    for c in calls:
        main.append('  { char o[2048]; memset(o, 0, sizeof(o)); %s(o, 3, 0); for (int i = 0; i < 64; i++) printf("%%02x", (unsigned char)o[i]); printf("\\n"); }' % c)
    main.append('  return 0; }')
    open(os.path.join(d, "m.cpp"), "w").write("\n".join(main))
    r = subprocess.run([GPP, "-w", "-fpermissive", "-o", os.path.join(d, "m"), os.path.join(d, "m.cpp")], capture_output=True, text=True)
    if r.returncode:
        return "컴파일 실패: " + r.stderr[:300]
    return subprocess.run([os.path.join(d, "m")], capture_output=True, text=True).stdout


def gpp_checks(tag, h, lines):
    """배치 검사 식(typedef 줄)을 g++ 로 컴파일한다. 참이면 True, 거짓·오류면 오류 글. g++ 가 없으면 None"""
    if not GPP:
        return None
    d = os.path.join(work, "chk_" + tag)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "Lst.h"), "w").write(h)
    open(os.path.join(d, "c.cpp"), "w").write('#include <stddef.h>\n#include "Lst.h"\n' + "\n".join(lines) + "\n")
    r = subprocess.run([GPP, "-fsyntax-only", os.path.join(d, "c.cpp")], capture_output=True, text=True)
    return True if r.returncode == 0 else r.stderr[:300]


H = """#ifndef LST_H
#define LST_H
#include <string.h>
#define MAX_ITEM 70
#pragma pack(push, 1)
typedef struct _ITEM { char szCd[4]; char szAmt[6]; char szSpare[10]; } ITEM;
typedef struct _LISTMSG { char szCnt[2]; ITEM item[MAX_ITEM]; } LISTMSG;
typedef struct _MSG { char szCd[4]; char szName[10]; char szAmt[6]; } MSG;
typedef struct _OTH { char szA[4]; char szB[10]; char szC[6]; char szD[2]; } OTH;
typedef struct _RA { char szName[10]; char szTel[12]; char szSpare[20]; } RA;
typedef struct _RB { char szName[10]; char szAddr[30]; char szEtc[2]; } RB;
#pragma pack(pop)
#endif
"""

# ---------------------------------------------------------------- 1. 리뷰 1~4(cursor: replace)
LOOP = """    for (i = 0; %s; i++)
    {
        memcpy(pOut, %s + nPos, 4);
        memcpy(pOut + 4, %s + nPos + 4, 6);
        nPos += 20;
    }
    return 0;
}
"""


def lf(name, b, pre, cond):
    """반복 횟수 사례 함수 하나"""
    return ("int %s(char* pOut, int nCount, int k)\n{\n    char %s[sizeof(LISTMSG)];\n    int  i, nPos = 2;\n    ReadMsg(%s, sizeof(%s));\n%s"
            % (name, b, b, b, pre)) + LOOP % (cond, b, b) + "\n"


PROC = """#include "Lst.h"

int NonLin(char* pOut, int nCount, int k)
{
    char buf[sizeof(LISTMSG)];
    int  i;
    ReadMsg(buf, sizeof(buf));
    for (i = 0; i < 4; i++)
    {
        memcpy(pOut + i * 4, buf + 2 + (i + i * (i - 1) * (i - 2)) * 20, 4);
        memcpy(pOut + 20 + i * 6, buf + 6 + (i + i * (i - 1) * (i - 2)) * 20, 6);
    }
    return 0;
}

int LinOk(char* pOut, int nCount, int k)
{
    char lb[sizeof(LISTMSG)];
    int  i;
    ReadMsg(lb, sizeof(lb));
    for (i = 0; i < 4; i++)
    {
        memcpy(pOut + i * 4, lb + 2 + (i + 1 - 1) * 20, 4);
        memcpy(pOut + 20 + i * 6, lb + 6 + 20 * i, 6);
    }
    return 0;
}

int CurAcc(char* pOut, int nCount, int k)
{
    char cb[sizeof(MSG)];
    MSG  stM;
    int  nPos = 0;
    ReadMsg(cb, sizeof(cb));
    memcpy(pOut, cb + nPos, 4);
    nPos = nPos + sizeof(stM.szCd);
    memcpy(pOut + 4, cb + nPos, 4);
    nPos += sizeof(stM.szName);
    memcpy(pOut + 8, cb + nPos, 6);
    nPos += GetLen();
    return 0;
}

int CurTwo(char* pOut, int nCount, int k)
{
    if (k)
    {
        char tb[sizeof(MSG)];
        int  nAdd = 4;
        int  nPos = 0;
        ReadMsg(tb, sizeof(tb));
        nPos += nAdd;
        memcpy(pOut, tb + nPos, 10);
        memcpy(pOut + 10, tb + nPos + 10, 6);
        return 1;
    }
    {
        char ub[sizeof(MSG)];
        int  nPos = 0;
        ReadMsg(ub, sizeof(ub));
        memcpy(pOut, ub + nPos, 4);
        nPos += 4;
        memcpy(pOut + 4, ub + nPos, 10);
    }
    return 0;
}

int RelOth(char* pOut, int nCount, int k)
{
    char rb[sizeof(OTH)];
    ReadMsg(rb, sizeof(rb));
    memcpy(pOut, rb, 4);
    memcpy(pOut + 4, rb + 4, 10);
    memcpy(pOut + 14, rb + 14, 6);
    return 0;
}

int TwoRel(char* pOut, int nCount, int k)
{
    char qb[sizeof(RA)];
    RB   stB;
    ReadMsg(qb, sizeof(qb));
    memcpy(&stB, qb, sizeof(RB));
    memcpy(pOut, qb, 10);
    memcpy(pOut + 10, qb + 10, 12);
    memcpy(pOut + 22, qb + 25, 3);
    return 0;
}

""" + "".join(lf(n, "b%d" % j, pre, c) for j, (n, pre, c) in enumerate([
    ("GuardRet", "    if (nCount > MAX_ITEM)\n        return -1;\n", "i < nCount"),
    ("GuardSet", "    if (nCount > MAX_ITEM)\n        nCount = MAX_ITEM;\n", "i < nCount"),
    ("AndCond", "", "i < nCount && i < MAX_ITEM"),
    ("LocalCnt", "    int nCnt = 3;\n", "i < nCnt"),
    ("NoGuard", "", "i < nCount"),
    ("GuardBig", "    if (nCount > 80)\n        return -1;\n", "i < nCount"),
    ("GuardElse", "    if (k)\n        nPos = 2;\n    else if (nCount > MAX_ITEM)\n        return -1;\n", "i < nCount"),
    ("GuardAfter", "    if (nCount > MAX_ITEM)\n        return -1;\n    nCount = GetCnt();\n", "i < nCount")]))
pkg = make_pkg("a", H, PROC)
ra = run("a", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace"}]})
sa = ra["src"]
NAMES = ["NonLin", "LinOk", "CurAcc", "CurTwo", "RelOth", "TwoRel", "GuardRet", "GuardSet", "AndCond", "LocalCnt", "NoGuard", "GuardBig", "GuardElse", "GuardAfter"]

# A. 선형식
check("A. 변수끼리 곱한 식(i + i*(i-1)*(i-2))은 1차식이 아니라 바꾸지 않음",
      "offsetof" not in fbody(sa, "NonLin") and "buf + 2 + (i + i * (i - 1) * (i - 2)) * 20" in fbody(sa, "NonLin")
      and "1차식임을 입증하지 못함" in ra["scan"])
check("A. 덧셈·상수 곱으로 된 1차식((i + 1 - 1) * 20, 20 * i)은 칸 주소로 바꿈",
      fbody(sa, "LinOk").count("+ (i) * sizeof(((LISTMSG*)0)->item[0])") == 2)
check("A. _sx_linear: 비선형은 None, 1차식은 (상수, 계수)",
      hasattr(V, "_sx_linear") and V._sx_linear("2 + (i + i * (i - 1) * (i - 2)) * 20", {}, "i") is None and V._sx_linear("i * i", {}, "i") is None
      and V._sx_linear("i / 2", {}, "i") is None and V._sx_linear("(i + 1) * 4 - 2", {}, "i") == (2, 4) and V._sx_linear("N * i + 2", {"N": 20}, "i") == (2, 20))

# B. 커서
cu = fbody(sa, "CurAcc")
check("B. 누적식·sizeof(변수.필드) 커서도 cursor: replace 로 바꿈(나중 문장 nPos += GetLen() 은 근거로 쓰지 않음)",
      "memcpy(pOut, cb + offsetof(MSG, szCd), sizeof(((MSG*)0)->szCd));" in cu and "memcpy(pOut + 8, cb + offsetof(MSG, szAmt), sizeof(((MSG*)0)->szAmt));" in cu
      and "nPos = nPos + sizeof(stM.szCd);" in cu and "nPos += GetLen();" in cu)
check("B. 필드 처음 일부(szName 10 중 4) 복사는 주소만 바꾸고 길이 4 그대로", "memcpy(pOut + 4, cb + offsetof(MSG, szName), 4);" in cu)
chk_all = [c for v in ra["layout"].values() for c in (v if isinstance(v, list) else [])]
cur_ex = [c[1] for c in chk_all if c and c[0] == "=expr"]
check("B. 커서 근거 검사 식은 실제 타입으로 바꾼 꼴(sizeof(((MSG*)0)->szCd), sizeof(((MSG*)0)->szName))이고 변수 이름이 없음",
      "sizeof(((MSG*)0)->szCd)" in cur_ex and "sizeof(((MSG*)0)->szName)" in cur_ex and not any("stM" in x or "nPos" in x for x in cur_ex))
if GPP:
    lines = ["typedef char c%d[((%s) == %d) ? 1 : -1];" % (k, c[1], c[2]) for k, c in enumerate(chk_all) if c and c[0] == "=expr"]
    check("B. 커서 근거 검사 식을 g++ 로 컴파일: 모두 참", lines and gpp_checks("cur", H, lines) is True)
ct = fbody(sa, "CurTwo")
check("B. 같은 이름 커서의 다른 선언(블록)의 근거를 섞지 않음: 둘째 블록은 바꾸고, 첫 블록(증분이 지역 변수 nAdd 라 컴파일로 확인할 수 없음)은 그대로",
      "memcpy(pOut + 4, ub + offsetof(MSG, szName), sizeof(((MSG*)0)->szName));" in ct and "memcpy(pOut, tb + nPos, 10);" in ct
      and "커서에 더한 식 nAdd 을(를) 컴파일로 확인할 수 없음" in ra["scan"])

# C. 관계 후보
check("C. 배치 1순위(MSG)가 관계에서 떨어지면 관계가 입증되는 OTH(선언 sizeof(OTH))를 다시 고름",
      "rb + offsetof(OTH, szB)" in fbody(sa, "RelOth") and ("(배치가 맞는 MSG 는 관계 근거가 없어 다시 고름)" in ra["scan"]
                                                             or "(배치가 맞는 MSG 대신 관계로 정한 OTH)" in ra["scan"]))   # 0.18.3 부터 같은 판정 글
check("C. 관계 근거가 있는 구조체가 둘(RA 선언, RB 복사)이면 연결하지 않고 사유를 적음",
      "offsetof" not in fbody(sa, "TwoRel") and ("관계 근거가 있는 구조체가 둘 이상(RA: 선언: qb[sizeof(RA)], RB: 복사" in ra["scan"]
                                                    or ("관계 근거가 있는 구조체가 둘 이상(RA: 선언: qb[sizeof(RA)](0~42바이트), RB: 복사: memcpy(&stB, qb, sizeof(RB))(0~42바이트))" in ra["scan"]
                                                        and "(실제 후보 충돌)" in ra["scan"])))   # 0.18.3 부터 근거의 범위와 충돌을 적음

# D. 반복 범위
conv = {n: "offsetof(LISTMSG, item[0].szCd) + (i) * sizeof(((LISTMSG*)0)->item[0])" in fbody(sa, n) for n in NAMES[6:]}
check("D. 앞선 범위 검사(return / 대입), && 상수 조건, 반복 전에 정해진 지역 값이 있으면 반복 주소를 바꿈",
      conv["GuardRet"] and conv["GuardSet"] and conv["AndCond"] and conv["LocalCnt"])
check("D. 기존 nCount·검사·조건은 그대로(횟수를 고정하거나 범위를 자르지 않음)",
      "if (nCount > MAX_ITEM)\n        return -1;" in fbody(sa, "GuardRet") and "for (i = 0; i < nCount; i++)" in fbody(sa, "GuardRet")
      and "nCount = MAX_ITEM;" in fbody(sa, "GuardSet") and "for (i = 0; i < nCount && i < MAX_ITEM; i++)" in fbody(sa, "AndCond"))
check("D. 근거 없음·검사가 배열보다 큼·else 갈래의 검사·검사 뒤에 바뀜이면 바꾸지 않음",
      not conv["NoGuard"] and not conv["GuardBig"] and not conv["GuardElse"] and not conv["GuardAfter"])
check("D. 보고서: 주소식 동치와 반복 범위를 나눈 사유, 바꾼 것에는 반복 범위의 근거",
      "주소식은 item[0 + 바퀴].szCd 와 같지만(시작 2, 간격 20), 반복 횟수가 실행 중에 정해지고" in ra["scan"]
      and "반복 범위: 앞선 검사 if (nCount > MAX_ITEM) return -1;" in ra["scan"] and "반복 80번이 배열 item 의 칸 0부터 70개를 넘음" in ra["scan"])
if GPP:
    calls = [n for n in NAMES if n not in ("TwoRel",)]
    o0, o1 = gpp_run("orig", H, PROC, calls), gpp_run("conv", H, sa, calls)
    check("동작: 바꾼 결과를 g++ 로 실행한 출력이 원본과 같음(선형식·커서·관계·반복 범위)", o0 and not o0.startswith("컴파일 실패") and o0 == o1)
else:
    print("[건너뜀] g++ 가 없어 변환 전후 동작 비교는 하지 않음")

# F. 보고
check("F. report.md 의 접근 집계는 최종 반영 상태(반영 / 반영 안 됨 / 정상 유지 / 불일치·보류 / sLLM)",
      "전문 버퍼 접근의 집계(최종 반영 상태" in ra["report"] and "| 요청 | 반영 | 반영 안 됨 | 정상 유지 | 불일치·보류 | sLLM 에 맡김 |" in ra["report"])

# ---------------------------------------------------------------- 2. 기본(cursor 없음): 커서·반복은 보류
rd = run("d", pkg, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields"}]})
check("B. 기본(cursor: replace 없음)이면 커서 위치·반복 주소는 바꾸지 않음(보류 정책 유지)",
      "cb + nPos" in fbody(rd["src"], "CurAcc") and "offsetof" not in fbody(rd["src"], "GuardRet"))

# ---------------------------------------------------------------- 3. 요청 제약(E)
P2 = """#include "Lst.h"

int RelOth(char* x, int nCount, int k)
{
    char rb[sizeof(OTH)];
    ReadMsg(rb, sizeof(rb));
    memcpy(x, rb, 4);
    memcpy(x + 4, rb + 4, 10);
    memcpy(x + 14, rb + 14, 6);
    return 0;
}

int ParseIn(const char* pIn, char* x)
{
    MSG stM;
    memcpy(&stM, pIn, sizeof(MSG));
    memcpy(x, pIn, 4);
    memcpy(x + 4, pIn + 4, 10);
    memcpy(x + 14, pIn + 14, 6);
    return 0;
}

int LoopNC(char* pOut, int nCount, int k)
{
    char lb[sizeof(LISTMSG)];
    int  i, nPos = 2;
    ReadMsg(lb, sizeof(lb));
    for (i = 0; i < 3; i++)
    {
        memcpy(pOut, lb + nPos, 4);
        memcpy(pOut + 4, lb + nPos + 4, 6);
        nPos += 20;
    }
    return 0;
}
"""
pk2 = make_pkg("e", H, P2)
CAST = re.compile(r"\(\s*(?:const\s+)?[A-Za-z_]\w*\s*\*+\s*\)|_cast\s*<")
LOCAL = re.compile(r"^\s*(?:const\s+)?(?:MSG|OTH|LISTMSG|ITEM)\s+[A-Za-z_]\w*\s*;", re.M)
rc = run("nocast", pk2, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cast": "add", "cursor": "replace"}], "common": ["캐스팅을 추가하지 말 것"]})
live = [e for e in rc["edits"] if e["status"] in V._LIVE]
check("E. 캐스팅 금지: 기계적으로 만든 수정에 캐스팅 꼴이 0개(겹쳐 보기 포인터·(T*)0 꼴 sizeof 를 만들지 않음)",
      live and not [e for e in live if len(CAST.findall(e["after"] or "")) > len(CAST.findall(e["before"] or ""))])
check("E. 캐스팅 금지: 쓸 수 있는 꼴(offsetof, 길이 숫자 그대로, 칸 크기는 sizeof(ITEM))로는 바꿈",
      "memcpy(x + 4, rb + offsetof(OTH, szB), 10);" in rc["src"] and "offsetof(LISTMSG, item[0].szCd) + (i) * sizeof(ITEM)" in rc["src"]
      and "cast: add 를 요청 조건(캐스팅을 넣지 않음)으로 쓰지 않음" in rc["report"])
rl = run("noloc", pk2, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "method": "local_copy"}], "common": ["새 로컬 구조체를 만들지 말 것"]})
check("E. 새 로컬 구조체 금지: 로컬 구조체 변수를 만드는 수정이 0개, 사유와 함께 보류",
      not [e for e in rl["edits"] if LOCAL.search(e["after"] or "")] and "보류(요청 조건): method: local_copy" in rl["scan"])
# 최종 편집 검토: 계획 단계 검토를 빠져나온 위반(예: sLLM 수정)도 S8 에서 뺀다. 계획 단계에는 조건을 숨겨 위반 수정을 만들게 한다
orig_c, flag = V._req_conditions, {"on": False}
orig_f = getattr(V, "_req_cond_final", None)            # 0.18.1 까지는 없다(최종 편집 검토가 없음)


def fake_c(ctx):
    """계획 단계에서는 캐스팅 금지를 모르는 척한다(S8 의 최종 편집 검토에서만 안다)"""
    out = orig_c(ctx)
    return out if flag["on"] else dict(out, no_cast=False)


def fake_f(ctx):
    """S8 의 최종 편집 검토에서만 위반을 본다"""
    flag["on"] = True
    try:
        return orig_f(ctx)
    finally:
        flag["on"] = False


V._req_conditions = fake_c
if orig_f is not None:
    V._req_cond_final = fake_f
try:
    rf = run("final", pk2, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cast": "add"}], "common": ["캐스팅을 쓰지 말 것"]})
finally:
    V._req_conditions = orig_c
    if orig_f is not None:
        V._req_cond_final = orig_f
rej = [e for e in rf["edits"] if (e["note"] or "").startswith("요청 조건 위반으로 뺌")]
live_f = [e for e in rf["edits"] if e["status"] in V._LIVE]
check("E. 최종 편집 검토: 계획을 빠져나온 캐스팅 수정은 S8 에서 빼고 결과본에도 없음(남은 위반 0개)",
      rej and not [e for e in live_f if len(CAST.findall(e["after"] or "")) > len(CAST.findall(e["before"] or ""))]
      and "(OTH*)" not in rf["src"] and "최종 편집 검토" in rf["report"])

# 요청에서 나온 sLLM 수정도 본다: S8 직전에 캐스팅 수정을 sLLM 수정(origin llm, 요청 이슈에 묶임)으로 바꿔 둔다
def fake_f2(ctx):
    """S8 의 최종 편집 검토 직전에 요청 수정 가운데 캐스팅 꼴을 sLLM 수정으로 바꾼다"""
    ctx.store.x("UPDATE edits SET origin='llm', ref='task1' WHERE origin='request' AND after LIKE '%*)%'")
    return fake_f(ctx)


V._req_conditions = fake_c
if orig_f is not None:
    V._req_cond_final = fake_f2
try:
    rg = run("final_llm", pk2, request={"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cast": "add"}], "common": ["캐스팅을 쓰지 말 것"]})
finally:
    V._req_conditions = orig_c
    if orig_f is not None:
        V._req_cond_final = orig_f
rej2 = [e for e in rg["edits"] if e["origin"] == "llm" and (e["note"] or "").startswith("요청 조건 위반으로 뺌")]
check("E. 최종 편집 검토: 요청에서 나온 sLLM 수정의 캐스팅도 빼고 결과본에 없음",
      rej2 and not [e for e in rg["edits"] if e["status"] in V._LIVE and len(CAST.findall(e["after"] or "")) > len(CAST.findall(e["before"] or ""))]
      and "(OTH*)" not in rg["src"])

check("판 0.18.2 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 18, 2))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
