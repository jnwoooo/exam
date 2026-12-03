"""문서 72(연도별 처리 범위 개선 목록)를 vupdate.py 의 규칙과 변경 항목 표에서 만든다.
사용: python tools/mkdoc72.py <vupdate.py 폴더> <출력 md>. 규칙이나 변경 항목 표를 바꾸면 다시 만든다"""
import argparse, io, contextlib, sys, os, re
from collections import OrderedDict

sys.path.insert(0, os.path.abspath(sys.argv[1]))                # 도구를 모듈로 읽는다
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    import vupdate as V                                         # 읽을 때 나는 로그는 버린다

SCOPES = ("build", "warn", "all")                               # 문서에 싣는 범위(suppress 는 build 와 같은 분석)
RB = {r["id"]: r for r in V.RULES}                              # 규칙 ID -> 규칙
TWINS = {}                                                      # 설정 규칙 -> 코드 처리 짝
for r in V.RULES:
    if r.get("twin_of"):
        TWINS.setdefault(r["twin_of"], []).append(r["id"])
YEARS = ["2005", "2008", "2010", "2012", "2013", "2015", "2017", "2019", "2022", "2026", "모든 판", "x64", "문자셋", "인코딩", "제품"]


def rule_env(rule, to_vs):
    """규칙이 켜질 수 있는 대표 환경(원본 VS2005, 대상 to_vs, 규칙이 요구하는 표준·준수 모드·플랫폼)"""
    w = rule.get("when") or {}
    std = w.get("min_std") or "c++14"                           # 요구 표준이 있으면 그 표준, 없으면 기본 c++14
    if "below_std" in w:
        std = "c++14"                                           # 이 표준보다 낮을 때만 켜지는 규칙
    if std in ("c++23",) and to_vs < 2026:
        std = "c++23preview"                                    # VS2022 는 c++23preview 까지
    ns = argparse.Namespace(from_vs="2005", to_vs=str(to_vs), to_cpp=std, conformance=w.get("conformance"),
                            platform=w.get("platform"), scope="build")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        e = V.build_env(ns)                                     # 입력 검사를 거친 환경값
    e["compat"] = w.get("compat_max") or 3                      # 가장 깊은 처리(compat_max 가 있으면 그 값)
    e["cl_ok"] = not w.get("compat_max")                        # (0.16.2) 컴파일러가 있는 PC(컴파일 검증이 필요한 sLLM 규칙이 켜진다). 2단계 이하 규칙은 그 반대 환경
    return e


def action(rule):
    """규칙이 하는 일의 짧은 이름"""
    w = rule.get("when") or {}
    if rule["tier"] == "T0":
        return "설정 안내"
    if rule["tier"] in ("T1", "T2"):
        return "자동 수정" + (" (compat %d+)" % w["compat"] if w.get("compat") else "")
    if rule.get("llm"):
        return "sLLM 수정 (compat %d)" % w.get("compat", 3) if w.get("compat") else "sLLM 수정"
    if rule.get("mode") == "hold":
        return "보류 목록"
    return "수동 검토" + (" (compat ≤%d)" % w["compat_max"] if w.get("compat_max") else "")


def cells(ids, to_vs):
    """범위마다 켜지는 규칙의 일(같은 일은 한 번). 단계가 다른 코드 처리 규칙이 섞인 줄은 단계별로 나눠 적는다"""
    out = OrderedDict((s, []) for s in SCOPES)
    lv_of = {}                                                  # 일 -> 단계들
    for rid in ids:
        for x in [rid] + TWINS.get(rid, []):                    # 설정 규칙에는 코드 처리 짝도 함께 본다
            rule = RB.get(x)
            if not rule:
                continue
            e = rule_env(rule, to_vs)
            for s in SCOPES:
                e["scope"] = s
                if V.rule_state(rule, e)[0]:
                    a = action(rule)
                    lv = V.rule_level(rule, e) if rule["tier"] != "T0" else 0   # 설정 안내는 단계와 무관(늘)
                    if (lv, a) not in out[s]:
                        out[s].append((lv, a))
    order = ["자동 수정", "sLLM", "수동 검토", "보류 목록", "설정 안내"]   # 셀 안의 차례
    key = lambda a: next(i for i, k in enumerate(order) if a.startswith(k))
    multi = len({lv for v in out.values() for lv, _a in v if lv}) > 1   # 코드 처리 규칙의 단계가 둘 이상
    res = {}
    for s, v in out.items():
        if not v:
            res[s] = "—"
            continue
        if not multi:
            acts = []
            for _lv, a in v:
                if a not in acts:
                    acts.append(a)
            res[s] = " · ".join(sorted(acts, key=key))
            continue
        parts = []
        for lv in sorted({lv for lv, _a in v if lv}):
            parts.append("[%d단계] %s" % (lv, " · ".join(sorted({a for l2, a in v if l2 == lv}, key=key))))
        if any(lv == 0 for lv, _a in v):
            parts.append("설정 안내")
        res[s] = "; ".join(parts)
    return res


rows = [r for r in V.coverage_rows(V.RULES) if not r[0].startswith("SQL")]   # DB(SQL Server 판)는 범위와 무관해 따로
by_year = OrderedDict((y, []) for y in YEARS)
for r in rows:
    by_year.setdefault(r[0], []).append(r)

L = ["# 연도별 처리 범위(--scope build·warn·all) 개선 목록", "",
     "| 항목 | 내용 |", "|---|---|",
     "| 작성일 | 2026-12-03(0.16.4 로 다시 만듦) |",
     "| 대상 코드 | `vupdate.py` %s (규칙 %d개, 변경 항목 표 %d건) |" % (V.VERSION, len(V.RULES), len(V.coverage_rows(V.RULES))),
     "| 만든 방법 | 변경 항목 표(`vupdate rules --coverage`)의 줄마다 그 규칙(과 설정 항목의 코드 처리 짝)이 범위별로 켜지는지를 도구의 판정 함수(rule_state)로 계산했다(`tools/mkdoc72.py`). 손으로 적은 칸은 없다 |",
     "| 확인 범위 | 규칙의 켜짐 판정만이다. 실제 cl, gemma4, Windows 에서의 결과는 확인하지 않음 |", "",
     "## 1. 읽는 법", "",
     "- **기준 연도**: 그 문제가 처음 생긴 VS 연도다. 원본이 그보다 앞이고 대상이 그 연도 이상이면 해당한다(경고 계열은 원본이 그 뒤여도 남아 있을 수 있어 늘 본다).",
     "- **계산 전제**: 원본 VS2005, 대상 VS2022(기준 2026 줄만 대상 VS2026), `--compat-llm 3`(가장 깊게), 컴파일러가 있는 PC(컴파일 검증이 필요한 sLLM 규칙과 원본 컴파일 오류 처리가 켜진다. 컴파일러가 없으면 그 일은 수동 검토). 표준·준수 모드·플랫폼은 그 규칙이 켜지는 값(예: C++17 규칙은 `--to-cpp c++17`)으로 둔다. `--compat-llm` 이 낮으면 `(compat N+)` 이 붙은 일은 빠진다.",
     "- **단계**: 1 빌드 실패(코드), 2 빌드 실패(설정), 3 실행·동작, 4 경고, 5 권고, 0 환경.",
     "- **범위**: build(기본) 1~3단계, warn 1~4단계, all 1~5단계를 코드로 처리한다. 설정 안내는 늘 낸다. suppress 는 build 와 같은 분석을 하고 고친 사본을 만들지 않는다(표의 build 칸과 같고, 수정은 제안으로만 나온다).",
     "- **칸의 말**: 자동 수정(도구 규칙이 고친다), sLLM 수정(sLLM 이 고치고 도구가 검사), 수동 검토(목록에 올림), 보류 목록(바꾸지 못한 사유와 함께 목록에), 설정 안내(프로젝트 설정 항목. 코드는 그대로), — (하지 않음).",
     "- **범위 무관**: 오류표(컴파일 오류가 나면 대응), 프로젝트 점검, 환경값, 처리 없음 줄은 범위와 관계없이 같다.", ""]

# 2. 요약
L += ["## 2. 요약: 범위별로 코드 처리가 켜지는 항목 수", "",
      "코드 처리 = 자동 수정, sLLM 수정, 수동 검토, 보류 목록 가운데 하나라도 하는 것. 설정 안내만 하는 항목은 넣지 않았다.", "",
      "| 기준 | 항목 | build | warn | all | 범위 무관 |", "|---|---|---|---|---|---|"]
detail = OrderedDict()
tot = [0, 0, 0, 0, 0]
for y, rs in by_year.items():
    if not rs:
        continue
    cnt = [0, 0, 0]
    fixed = 0
    det = []
    for r in rs:
        ids = [x.strip() for x in r[5].split(",") if x.strip() in RB] if r[3] in ("규칙", "설정") else []
        if ids:
            c = cells(ids, 2026 if y == "2026" else 2022)
            for i, s in enumerate(SCOPES):
                if any(k in c[s] for k in ("수정", "검토", "보류")):
                    cnt[i] += 1
        else:
            c = None
            fixed += 1
        det.append((r, c))
    detail[y] = det
    L.append("| %s | %d | %d | %d | %d | %d |" % ({"제품": "DB·HMI 제품(범위 무관)"}.get(y, y), len(rs), cnt[0], cnt[1], cnt[2], fixed))
    tot = [a + b for a, b in zip(tot, [len(rs)] + cnt + [fixed])]
L += ["| **합계** | **%d** | **%d** | **%d** | **%d** | **%d** |" % tuple(tot), ""]
L += ["범위를 넓히면 더해지는 항목(대상 VS2022 기준):", ""]
for frm, to, what in (("build", "warn", "build → warn (4단계 경고를 코드로)"), ("warn", "all", "warn → all (2단계 설정으로 풀리는 빌드 실패와 5단계 권고를 코드로)")):
    short = lambda t: re.sub(r"\s*\([^()]*\)\s*$", "", t).strip()   # 끝의 괄호 설명만 뗀다
    items = ["VS%s %s" % (y, short(r[2])) if y.isdigit() else "%s %s" % (y, short(r[2]))
             for y, det in detail.items() for r, c in det if c is not None and c[frm] != c[to]]
    L.append("- **%s**: %d건" % (what, len(items)))
    L += ["  - %s" % x for x in items]                       # 항목마다 한 줄
L.append("")

# 3. 연도별 표
L += ["## 3. 연도별 목록", ""]
names = {"모든 판": "모든 판(연도 무관)", "x64": "x64(플랫폼 축)", "문자셋": "문자셋", "인코딩": "인코딩", "제품": "DB·HMI 제품(0단계 환경: 범위 무관)"}
for y, det in detail.items():
    L += ["### %s" % (("VS" + y) if y.isdigit() else names.get(y, y)), "",
          "| 분류 | 변경 항목 | 단계 | build | warn | all |", "|---|---|---|---|---|---|"]
    for r, c in det:
        item = r[2].replace("|", "\\|")
        lv = r[4] if r[4] not in ("", "-") else "-"
        if c is None:
            how = {"없음": "처리 없음(알림만)", "오류표": "오류 나면 대응(오류표)", "프로젝트 점검": "프로젝트 점검", "환경값": "환경값으로 처리"}.get(r[3], r[3])
            how = "범위 무관: " + how
            L.append("| %s | %s | %s | %s | %s | %s |" % (r[1], item, lv, how, how, how))
        else:
            mark = lambda s, prev: ("**%s**" % c[s]) if prev is not None and c[s] != c[prev] else c[s]   # 앞 범위보다 늘어난 칸은 굵게
            L.append("| %s | %s | %s | %s | %s | %s |" % (r[1], item, lv, c["build"], mark("warn", "build"), mark("all", "warn")))
    L.append("")

# 4. DB
db = [r for r in V.coverage_rows(V.RULES) if r[0].startswith("SQL")]
L += ["## 4. DB(SQL Server 판) — 범위 무관", "",
      "DB·HMI 규칙은 0단계(환경)라 `--scope` 와 관계없이 `--from-db`/`--to-db` 와 `--compat-llm` 으로 처리한다.", "",
      "| 기준 | 변경 항목 | 처리 |", "|---|---|---|"]
for r in db:
    L.append("| %s | %s | %s |" % (r[0], r[2].replace("|", "\\|"), r[6].replace("|", "\\|")))
L.append("")

# 5. 대상 VS2026 에서 달라지는 것
L += ["## 5. 대상을 VS2026 으로 하면 달라지는 줄", "",
      "VS2026(MSVC 14.51 이상)에서 없어진 기능(tr1, hash_map, experimental/filesystem, checked_array_iterator)은 설정으로 풀 수 없어 1단계(빌드 실패·코드)가 된다. "
      "위 표(대상 VS2022)와 칸이 다른 줄만 싣는다. '→ VS2026 제거 줄' 은 이 줄의 규칙이 꺼지고 3절 VS2026 의 '제거' 줄(자동 수정·수동 검토)이 맡는다는 뜻이다.", "",
      "| 기준 | 변경 항목 | 대상 | build | warn | all |", "|---|---|---|---|---|---|"]
for y, det in detail.items():
    if y == "2026":
        continue
    for r, c in det:
        if c is None:
            continue
        ids = [x.strip() for x in r[5].split(",") if x.strip() in RB]
        c26 = cells(ids, 2026)
        if c26 != c:
            f = lambda v: "→ VS2026 제거 줄" if v == "—" else v
            item = r[2].replace("|", "\\|")
            L.append("| %s | %s | VS2022 | %s | %s | %s |" % (y, item, c["build"], c["warn"], c["all"]))
            L.append("| %s | %s | VS2026 | %s | %s | %s |" % (y, item, f(c26["build"]), f(c26["warn"]), f(c26["all"])))
L.append("")
L += ["## 6. 관련 문서", "", "- 69(사용 중단 전수조사), 70(단계와 처리 범위 설계·결정), 71(0.16.1 변경), 23(옵션별 사용 예)",
      "- 항목별 규칙 ID 와 비고: `vupdate rules --coverage`", ""]
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L[:60]))
