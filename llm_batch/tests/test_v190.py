"""0.19.0: 2026-12-11 0.17~0.18 에 덧붙인 판정을 이름 있는 함수로 나눈 리팩토링(동작 불변). 문서 116.
사용: python test_v190.py <vupdate.py 가 있는 폴더> <작업 폴더>

나눈 함수를 직접 불러 0.18.x 의 판정과 같은지 본다(파이프라인 전체의 동작은 test_v183~188 과 전체 회귀가 본다).
  A. 커서 정책: _sx_cursor_policy(요청 > 실행 설정 > 기본, 불명확은 유지), _sx_cursor_opts(함수|버퍼 > 함수 > 버퍼 > 공통, 충돌은 유지)
  B. 요청문: _ask_clause_cuts(나열 묶음), _ask_name_resolve(축약 이름), _ask_clause_targets(소유 함수), _ask_policy_decide, _ask_attach_cursor
  C. 집계: _sx_is_llm, _sx_access_cat, _sx_record_access(이 요청이 계획한 접근만), _sx_row_view(요청별 기록, 여러 요청), _sx_merge_units
모델과 컴파일러는 쓰지 않는다.
"""
import os, re, sys
from collections import OrderedDict

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

checks = []


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


class Ctx:
    """_sx_cursor_policy 가 보는 실행 설정만 가진 가짜 실행 문맥"""

    def __init__(self, cur):
        self.cfg = {"limits": {"sx_cursor": cur}}


have = all(hasattr(V, n) for n in ("_sx_cursor_policy", "_sx_cursor_opts", "_ask_clause_cuts", "_ask_name_resolve", "_ask_clause_targets",
                                    "_ask_policy_decide", "_ask_attach_cursor", "_sx_is_llm", "_sx_access_cat", "_sx_record_access",
                                    "_sx_row_view", "_sx_merge_units"))
check("나눈 함수 12개가 모두 있음", have)
if not have:
    for name, c in checks:
        print(("통과  " if c else "실패  ") + name)
    print("결과: %d 개 중 %d 개 통과" % (len(checks), sum(1 for _n, c in checks if c)))
    sys.exit(1)

# ---------------------------------------------------------------- A. 커서 정책
p1 = V._sx_cursor_policy(Ctx("replace"), {"cursor": "keep", "_cursor_src": "요청문(공통)"})
p2 = V._sx_cursor_policy(Ctx("replace"), {"_cursor_notes": ["충돌"]})
p3 = V._sx_cursor_policy(Ctx("replace"), {})
p4 = V._sx_cursor_policy(Ctx("keep"), {"_cursor_by": {"CA::f": ["replace", "근거"]}})
check("A. 공통 정책: 요청 > 실행 설정 > 기본, 불명확하고 대상별 정책이 없으면 실행 설정으로 넘기지 않고 유지",
      p1[:2] == ("keep", "요청문(공통)") and p2[0] == "keep" and "불명확" in p2[1] and p3[:2] == ("replace", "실행 설정 limits.sx_cursor")
      and p4[0] == "keep" and p4[2] == OrderedDict([("CA::f", ["replace", "근거"])]))
by = OrderedDict([("CA::f|buf", ["replace", ""]), ("CA::f", ["keep", ""]), ("buf", ["keep", ""]), ("CB::g", ["replace", ""]), ("x", ["replace", ""])])
base = {"cursor": "keep", "cast": None}
check("A. 버퍼 정책: 함수|버퍼 > 함수 > 버퍼 > 공통",
      V._sx_cursor_opts(base, by, "CA::f", "buf")["cursor"] == "replace" and V._sx_cursor_opts(base, by, "CA::f", "kb")["cursor"] == "keep"
      and V._sx_cursor_opts(base, by, "CB::g", "buf")["cursor"] == "replace" and V._sx_cursor_opts(base, by, "CC::h", "buf")["cursor"] == "keep"
      and V._sx_cursor_opts(base, by, "CC::h", "zz") is base)
by2 = OrderedDict([("x|buf", ["replace", ""]), ("y", ["keep", ""])])
check("A. 대상별 정책이 없는 버퍼는 계획 옵션을 그대로 씀(사본을 만들지 않음)", V._sx_cursor_opts(base, by2, "z", "buf") is base)

# ---------------------------------------------------------------- B. 요청문
F = ["CProc::ParseA", "CProc::ParseB", "CA::consume", "CB::consume"]
sm = OrderedDict()
for fq in sorted(F):
    sm.setdefault(fq.split("::")[-1], []).append(fq)
names = sorted(set(F) | set(sm) | {"buf"}, key=len, reverse=True)
rx = re.compile(r"(?<![A-Za-z0-9_:])(%s)(?![A-Za-z0-9_]|::)" % "|".join(re.escape(n) for n in names))
sent = "ParseA와 ParseB 함수의 buf 커서는 치환한다"
cuts = V._ask_clause_cuts(sent, rx)
check("B. 절 나누기: 나열한 이름(ParseA와 ParseB) 사이에서는 나누지 않고 buf 앞에서 나눔",
      [sent[a:b] for a, b in zip(cuts, cuts[1:])] == ["ParseA와 ParseB 함수의 ", "buf 커서는 치환한다"])
r1, w1 = V._ask_name_resolve("consume", "consume 의", set(F), sm)
r2, w2 = V._ask_name_resolve("ParseA", "ParseA", set(F), sm)
check("B. 이름 해석: 축약 이름이 여러 함수와 맞으면 후보와 사유, 하나면 전체 이름",
      r1 == ["CA::consume", "CB::consume"] and "범위를 정하지 못함" in w1 and r2 == ["CProc::ParseA"] and w2 == "")
notes = []
grp = [("CProc::ParseA", ""), ("CProc::ParseB", "")]
t1 = V._ask_clause_targets("buf 커서는 치환한다", [("buf", "")], set(F), grp, list(grp), set(), "replace", notes)
t2 = V._ask_clause_targets("buf 커서도 치환한다", [("buf", "")], set(F), None, list(grp), {"CProc::ParseA"}, "replace", notes)
t3 = V._ask_clause_targets("커서는 유지", [], set(F), None, [], set(), "keep", notes)
check("B. 절의 대상: 바로 앞에 나열한 함수 묶음이면 함수마다, 소유를 모르면 유지와 사유, 이름이 없으면 공통",
      t1 == ([("CProc::ParseA|buf", ""), ("CProc::ParseB|buf", "")], "replace") and t2 == ([("buf", "")], "unsure")
      and any("어느 함수의 버퍼인지 정하지 못해" in n for n in notes) and t3 == ([(None, "")], "keep"))
n2 = []
d1 = V._ask_policy_decide([{"pol": "replace", "text": "a"}, {"pol": "keep", "text": "b"}], "공통", n2)
d2 = V._ask_policy_decide([{"pol": "replace", "text": "a"}], "공통", n2)
check("B. 정책 결정: 허용과 금지가 섞이면 유지와 사유, 허용만이면 치환, 없으면 None",
      d1 == "keep" and d2 == "replace" and V._ask_policy_decide([], "x", n2) is None and any("허용('a')과 금지('b')" in n for n in n2))
sc = V._ask_cursor_scope("커서는 유지한다. ParseA와 ParseB 함수의 buf 커서는 치환한다", ["buf"], F)
ft_ = {"id": "Q-buf"}
V._ask_attach_cursor(ft_, sc)
ft0 = {"id": "Q0"}
V._ask_attach_cursor(ft0, {"common": None, "by": OrderedDict(), "ev": [], "notes": []})
check("B. 요청에 붙이기: 공통 정책과 원문 위치, 대상별 정책, 정책이 없으면 아무것도 붙이지 않음",
      ft_.get("cursor") == "keep" and "요청문(공통)" in ft_.get("_cursor_src", "")
      and list(ft_.get("_cursor_by", {})) == ["CProc::ParseA|buf", "CProc::ParseB|buf"] and ft0 == {"id": "Q0"})

# ---------------------------------------------------------------- C. 집계
check("C. sLLM 판정과 집계 갈래(sLLM 은 계획 글, 나머지는 최종 글)",
      V._sx_is_llm("위치 모름 -> sLLM 에 수정 요청") and not V._sx_is_llm("변환")
      and V._sx_access_cat("위치 모름 -> sLLM 에 수정 요청", "변환(반영됨)") == "sLLM 에 맡김"
      and V._sx_access_cat("변환", "변환 후보였으나 반영 안 됨(x)") == "반영 안 됨" and V._sx_access_cat("그대로 둠(정상): x") == "정상 유지")
stat = {}
rows = [{"out": "변환", "_planned": "R1"}, {"out": "MSG 의 필드의 경계와 다름", "_planned": "R1"}, {"out": "변환", "_planned": "R0"}, {"out": "", "_planned": "R1"}]
V._sx_record_access(stat, rows, "R1")
st0 = {}
V._sx_record_access(st0, [{"out": "변환", "_planned": "R0"}], "R1")
check("C. 접근 기록: 이 요청이 계획한 접근만 세고 요청별 기록을 남김(아무것도 없으면 집계 자리를 만들지 않음)",
      stat.get("access") == OrderedDict([("변환(계획)", 1), ("불일치·보류", 1)]) and rows[0]["by_req"]["R1"]["out"] == "변환"
      and "by_req" not in rows[2] and "by_req" not in rows[3] and st0 == {})
fin = {"a.cpp": [(10, 20, True, "accepted", "", "R1"), (10, 20, False, "rejected", "검증 취소", "R2")]}
r_ = {"a": 10, "b": 20, "by_req": OrderedDict([("R1", {"out": "변환", "note": "주소만 바꿈"}), ("R2", {"out": "변환", "note": ""})])}
o_, c_, acc_ = V._sx_row_view(r_, True, fin, "a.cpp", None)
r1_ = {"a": 10, "b": 20, "out": "변환", "by_req": OrderedDict([("R1", {"out": "변환", "note": ""})])}
o1, c1, a1 = V._sx_row_view(r1_, True, fin, "a.cpp", None)
o2, c2, a2 = V._sx_row_view({"a": 0, "b": 1, "out": "변환", "out_note": "주소만"}, False, {}, "a.cpp", None)
check("C. 보고서 행: 요청마다 그 요청의 수정 레코드로 판정하고 함께 적음, 요청이 하나면 결과 글만, 계획 단계는 계획 글",
      o_ == "R1: 변환(반영됨) — 주소만 바꿈 / R2: 변환 후보였으나 반영 안 됨(rejected: 검증 취소)" and c_ == "반영"
      and acc_ == [("R1", "반영"), ("R2", "반영 안 됨")] and o1 == "변환(반영됨)" and a1 == [("R1", "반영")]
      and o2 == "변환 — 주소만" and c2 == "반영" and a2 == [])


class Fn:
    """접근 목록만 가진 가짜 함수 분석"""

    def __init__(self, rows):
        self.rows = rows


f0, fn0 = {"plans": {"db": "old"}, "split": {"db": [("(3줄 선언)", "P1"), ("(9줄 선언)", "P2")]}}, Fn([{"buf": "x"}, {"buf": "db", "old": 1}])
u1, u2 = Fn([{"buf": "db", "n": 1}, {"buf": "x"}]), Fn([{"buf": "db", "n": 2}])
V._sx_merge_units(f0, fn0, "db", [({"plans": {}}, u1, "(3줄 선언)"), ({"plans": {"db": "Q2"}}, u2, "(9줄 선언)")])
f1 = {"plans": {"db": "old"}}
V._sx_merge_units(f1, Fn([]), "db", [({"plans": {}}, Fn([]), "(3줄 선언)")])
check("C. 선언별 결과 병합: 접근을 모으고, 이번에 계획하지 않은 선언은 앞 계획을 남기고, 계획이 없으면 자리를 비움",
      [r.get("n") for r in fn0.rows if r["buf"] == "db"] == [1, 2] and f0["split"]["db"] == [("(3줄 선언)", "P1"), ("(9줄 선언)", "Q2")]
      and f0["plans"]["db"] == "P1" and "db" not in f1["plans"])

check("판 0.19.0 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 0))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
