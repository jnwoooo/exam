"""rules.md 를 만든다: 규칙이 코드 판(Visual Studio·C++ 표준·플랫폼)과 DB 판(SQL Server)에 따라 무엇을 어떻게 바꾸는지.
사용: python tools/mkrulesmd.py <vupdate.py 가 있는 폴더> <쓸 파일(docs/rules.md)>
규칙(RULES)과 켜지는 조건(rule_state)을 그대로 읽어 표를 만든다. 규칙을 고치면 다시 돌린다."""
import argparse, collections, os, re, sys

vdir, out = os.path.abspath(sys.argv[1]), sys.argv[2]          # 도구 폴더와 쓸 파일
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V                                            # noqa: E402

R = V.RULES                                                    # 내장 규칙 전체
BY = {r["id"]: r for r in R}                                   # 규칙 ID -> 규칙

# 자동 변경 규칙(T1·T2)이 지금(0.16.22) 실제로 하는 일. 제목은 처음 만든 때의 글이라 바뀐 동작은 여기에 적는다
FIX = {
    "R-T2-CRT-SECURE-LOCAL": "지역 char 배열의 `strcpy(b, \"x\")` → `strcpy_s(b, sizeof(b), \"x\")`(strcat·sprintf 도). 버퍼 크기와 원본 길이를 증명한 것만. 호출 대상이 CRT 인지 불확실(같은 이름의 선언·매크로·람다)하면 보류",
    "R-T1-CRT-NONSTDC": "`strdup(s)` → `_strdup(s)` 같은 POSIX 이름 → 밑줄 이름. CRT 헤더를 include 하고 같은 이름으로 가린 곳이 없을 때만(아니면 R-T3-CRT-NONSTDC-HOLD 로 보류)",
    "R-T1-CRT-NONSTDC-EXT": "`open`·`close`·`unlink` 등 82 개 POSIX 이름 → 밑줄 이름(조건과 보류는 R-T1-CRT-NONSTDC 와 같음)",
    "R-T1-LITERAL-SPACE": "`\"abc\"PFX` → `\"abc\" PFX`(문자열 뒤에 붙은 매크로). 사용자 정의 리터럴인지 확인 못 하면 보류",
    "R-T1-SNPRINTF-MACRO": "**늘 보류**(0.16.19). `#define snprintf _snprintf` 는 잘림 동작이 달라 가두지 않고 수동 검토",
    "R-T1-TR1-NAMESPACE": "`std::tr1::shared_ptr` → `std::shared_ptr`",
    "R-T1-TR1-NAMESPACE-W": "`std::tr1::` → `std::`(C++14 대상의 경고, `--scope warn` 이상)",
    "R-T2-MAKE-PAIR": "`std::make_pair<A, B>(x, y)` → `std::pair<A, B>(x, y)`. 한정자(`s::` 등)를 std 로 확인 못 하면 보류",
    "R-T2-WINABLE-H": "`#include <winable.h>` → `#include <winuser.h>`",
    "R-T2-AUTO-STORAGE": "`auto int i` → `int i`. `auto DWORD = 7;`(형식 추론 변수)은 그대로, 가리지 못하면 보류",
    "R-T2-MAKE-PAIR-NULL": "받는 형식이 포인터인 `make_pair(…, NULL)` 의 NULL → `nullptr`. typedef 를 따라가 정하고, 모르면 보류",
    "R-T2-WINVER-OLD": "`#define WINVER 0x0400` → `--to-os` 의 값(Windows 10: 0x0A00). **`--to-os` 가 없거나 값이 식이면 보류**",
    "R-T2-C99-MATH-MACRO": "**늘 보류**(0.16.16). `#define round(x) …` 는 표준 함수와 동작이 달라 가두지 않고 수동 검토",
    "R-T1-POW-INT": "`pow(2, n)` → `pow(2.0, n)`(대상 VS2010 이하만)",
    "R-T1-MFC-NCHITTEST": "`afx_msg UINT OnNcHitTest(CPoint)` → `LRESULT`. MFC 클래스이고 선언·정의 짝이 맞을 때만(아니면 R-T3-MFC-SIG-CHECK 로 보류)",
    "R-T1-MFC-ONTIMER": "`OnTimer(UINT)` → `OnTimer(UINT_PTR)`(선언·정의 함께). static 함수는 제외, 확인 못 하면 보류",
    "R-T1-MFC-ACTIVATEAPP": "`OnActivateApp(BOOL, HTASK)` → `(BOOL, DWORD)`. 확인 못 하면 보류",
    "R-T1-REGISTER-REMOVE": "`register int i` → `int i`",
    "R-T1-DYN-EXCEPT-REMOVE": "`void f() throw(A)` → `void f()`(`throw()` 는 그대로)",
    "R-T1-UNCAUGHT-EXC": "`std::uncaught_exception()` → `(std::uncaught_exceptions() > 0)`. `::std::` 는 유지, 지역 std 가 있으면 보류",
    "R-T1-NOT-FN": "`std::not1(p)` → 같은 일을 하는 람다. 표준 알고리즘의 직접 인자만, decltype·sizeof 안이면 보류",
    "R-T2-RESULT-OF": "`std::result_of<F(A)>` → `std::invoke_result<F, A>`. 인자가 함수 형식에서 바뀌지 않음(별칭 추적)을 증명한 것만, 아니면 보류",
    "R-T2-ITERATOR-BASE": "`struct It : std::iterator<Tag, T>` → 상속을 지우고 typedef 다섯 줄. 어디서도 `It::iterator` 를 쓰지 않을 때만, 아니면 보류",
    "R-T2-DB-ODBC-SNAC": "**늘 보류**(0.16.16). `Driver={SQL Server Native Client 10.0}` → ODBC Driver 17 은 사유에만(설치 확인 필요)",
}


def short(t, n=70):
    """긴 글을 한 줄로 자른다"""
    t = " ".join(str(t).split())
    return t if len(t) <= n else t[:n - 1] + "…"


def how(r):
    """규칙 하나가 코드에 하는 일(한 줄)"""
    if r["id"] in FIX:
        return FIX[r["id"]]
    if r["tier"] == "T0":
        if r.get("defines"):
            return "코드 그대로. 설정 안내: 정의 " + ", ".join("`%s`" % d for d in r["defines"])
        if r.get("cl_opts"):
            return "코드 그대로. 설정 안내: 옵션 " + ", ".join("`%s`" % d for d in r["cl_opts"])
        return "코드 그대로. 안내: " + short(r.get("setting") or "", 50)
    if r.get("llm"):
        return "sLLM 이 고침(도구 검사를 통과한 것만)"
    return "코드 그대로. 수동 검토 목록"


def kind(r):
    """처리 방식 이름"""
    if r["tier"] == "T0":
        return "설정"
    if r["tier"] in ("T1", "T2"):
        if FIX.get(r["id"], "").startswith("**늘 보류**"):
            return "늘 보류(수동)"
        return "자동(보류 있음)" if r["id"] in FIX and "보류" in FIX[r["id"]] else "자동"
    return "sLLM" if r.get("llm") else "수동"


def env(**kw):
    """환경값(--compat-llm 3, 컴파일 가능)"""
    e = V.build_env(argparse.Namespace(**kw))
    e["compat"] = int(kw.get("compat", 3))
    e["cl_ok"] = True
    return e


def on(e):
    """그 환경에서 켜지는 규칙 ID 집합"""
    return {r["id"] for r in R if V.rule_state(r, e)[0]}


def row_of(r, cols=("id", "kind", "how")):
    """표의 한 줄"""
    m = {"id": "`%s`" % r["id"], "kind": kind(r), "how": how(r), "when": V.rule_when_text(r), "title": short(_title(r), 60),
         "lv": str(V.rule_level(r, E0))}
    return "| " + " | ".join(m[c].replace("|", "\\|") for c in cols) + " |"


def _title(r):
    """규칙 제목에서 '찾는 것'만(괄호의 옵션 설명, [DB] 같은 머리를 뺀다)"""
    t = re.sub(r"^\[(DB|HMI)\]\s*", "", r["title"])
    t = re.sub(r"^\(코드 수정 검토, --scope \w+\)\s*", "(설정 대신 코드 수정 검토) ", t)
    return t


def table(rules, cols=("id", "title", "kind", "how", "when"), head=("규칙", "찾는 것", "처리", "코드에 하는 일", "켜지는 조건")):
    """규칙 표"""
    if not rules:
        return ["(없음)", ""]
    L = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    order = {"설정": 0, "자동": 1, "자동(보류 있음)": 2, "늘 보류(수동)": 3, "sLLM": 4, "수동": 5}
    return L + [row_of(r, cols) for r in sorted(rules, key=lambda r: (order[kind(r)], r["id"]))] + [""]


E0 = env(from_vs="2008", to_vs="2022")                         # 기준 환경(단계 계산용)
W = lambda r: r.get("when") or {}                              # noqa: E731
code_rules = [r for r in R if r.get("category") not in ("DB", "HMI")]
db_rules = [r for r in R if r.get("category") == "DB"]
hmi_rules = [r for r in R if r.get("category") == "HMI"]
cnt = collections.Counter(r["tier"] for r in R)
L = ["# vupdate 규칙: 코드 판·DB 판에 따라 무엇을 바꾸나", "",
     "| 항목 | 내용 |", "|---|---|",
     "| 대상 | `vupdate.py` %s 의 내장 규칙 %d 개(T0 %d, T1 %d, T2 %d, T3 %d) |" % (V.VERSION, len(R), cnt["T0"], cnt["T1"], cnt["T2"], cnt["T3"]),
     "| 만든 방법 | `python tools/mkrulesmd.py . docs/rules.md`(규칙 정의와 켜지는 조건을 코드에서 그대로 읽는다. 규칙을 고치면 다시 만든다) |",
     "| 읽는 법 | 1 절(처리 방식)과 2 절(언제 켜지나)을 먼저 본다. 3~5 절은 판마다 새로 켜지는 규칙, 6 절은 경우별 수, 7 절은 전체 목록 |", "",
     "## 1. 처리 방식(코드에 무엇을 하나)", "",
     "| 등급 | 처리 | 코드 | 남는 곳 |", "|---|---|---|---|",
     "| T0 | 설정 | 바꾸지 않는다. 프로젝트에 넣을 정의·옵션을 안내한다(컴파일 검사에는 넣는다) | `project_settings.md` |",
     "| T1 | 자동 | 정해진 꼴로 기계적으로 바꾼다 | `changed/`, `diff/` |",
     "| T2 | 자동(판정 후) | 선언·형식·사용처를 읽어 안전하다고 판정한 곳만 바꾼다 | `changed/`, `diff/` |",
     "| T3 | sLLM 또는 수동 | sLLM 규칙은 sLLM 이 고치고 도구가 검사한다. 그 밖은 수동 검토 목록에 올린다 | `manual_review.md` |", "",
     "- **보류**: T1·T2 라도 동작이 같다고 증명하지 못한 곳은 바꾸지 않고 사유와 함께 수동 검토로 보낸다(0.16.16~). 표의 처리 '자동(보류 있음)' 은 "
     "증명한 곳만 바꾸는 규칙, '늘 보류(수동)' 는 T1·T2 로 남아 있지만 지금은 바꾸지 않고 늘 수동 검토로 보내는 규칙이다.",
     "- **모든 자동 변경 공통**: MSVC 가 컴파일하지 않는 분기(`#ifdef __unix` 등)는 바꾸지 않는다. 다른 플랫폼용으로 보이는 분기는 보류(0.16.20).",
     "- 바뀐 결과는 S8 에서 다시 검증하고, 걸리면 그 수정은 빠진다.", "",
     "## 2. 언제 켜지나", "",
     "규칙마다 `when` 조건이 있고, 모두 만족해야 켜진다.", "",
     "| 조건 | 뜻 | 예 |", "|---|---|---|",
     "| VS 연도(since) | 원본 VS < 그 연도 ≤ 대상 VS 일 때(그 판에서 새로 생긴 문제) | VS2010부터 |",
     "| standing | 원본이 이미 그 연도 이후여도 켠다(늘 남는 문제) | VS2005부터(원본이 그 뒤여도) |",
     "| removed / until | 그 VS 에서 없어져 오류가 됨 / 그 VS 부터 설정으로 끄는 처리가 안 통함 | VS2026 에서 제거 |",
     "| C++ 표준(min_std, below_std) | `--to-cpp` 가 그 표준 이상 / 미만일 때 | 표준>=c++17 |",
     "| 플랫폼, 준수 모드 | `--platform x64`, `/permissive-`(C++20 이상은 자동으로 켜짐) | 플랫폼=x64 |",
     "| --compat-llm | 처리 깊이(1 규칙만, 2 판정 변환까지, 3 sLLM 까지. 기본 3) | --compat-llm>=3 |",
     "| 컴파일 검사 가능 | Windows 의 cl 이 있고 `--no-compile` 이 아닐 때 | 컴파일 검사 가능 |",
     "| SQL Server 판(db_since) | `--from-db`, `--to-db` 를 줬고 원본 < 그 판 ≤ 대상일 때 | SQL Server 2012부터 |",
     "| 처리 단계와 --scope | 코드 처리는 단계마다 범위가 다르다(아래). T0 설정 안내는 범위와 관계없이 낸다 | |", "",
     "| 단계 | 뜻 | 코드 처리가 켜지는 --scope |", "|---|---|---|"]
for lv in (1, 2, 3, 4, 5):
    L.append("| %d | %s | %s |" % (lv, V.LEVEL_NAMES[lv], {"build": "build(기본) 이상", "warn": "warn 이상", "all": "all"}[V.LEVEL_CODE_SCOPE[lv]]))
L += ["| 0 | 환경(DB·HMI 등) | 범위와 관계없음 |", ""]

# 3. 코드 판(VS 연도)별
L += ["## 3. 코드 판(Visual Studio)에 따라", "",
      "원본 VS 보다 뒤이고 대상 VS 까지인 연도의 규칙이 켜진다. 예: VS2008 → VS2022 면 2010~2022 의 규칙 + '늘 남는' 규칙.", ""]
always = [r for r in code_rules if not W(r) or (W(r).get("standing") and W(r).get("since") in (2005, 2008) and not any(
    k in W(r) for k in ("min_std", "platform", "conformance", "removed", "until", "below_std")))]
L += ["### 3.1 대상 VS 와 관계없이 늘 켜지는 것(VS2005 이후 계속 남는 문제)", ""] + table(always)
years = sorted({int(W(r)["since"]) for r in code_rules if "since" in W(r)} | {int(W(r)["removed"]) for r in code_rules if "removed" in W(r)})
sec = 1
for y in years:
    rs = [r for r in code_rules if r not in always and (W(r).get("since") == y or W(r).get("removed") == y)
          and not any(k in W(r) for k in ("min_std", "platform", "conformance", "below_std"))]
    if not rs:
        continue
    vm = V.VERSION_MAP.get(y, {})
    sec += 1
    L += ["### 3.%d VS%d 에서 생긴 것 (툴셋 %s, _MSC_VER %s) — 원본 < VS%d ≤ 대상이면" % (sec, y, vm.get("toolset", "?"), vm.get("msc_ver", "?"), y),
          ""] + table(rs)
# 3.x C++ 표준과 플랫폼
std_rules = [r for r in code_rules if any(k in W(r) for k in ("min_std", "below_std"))]
L += ["## 4. 대상 C++ 표준(--to-cpp)과 플랫폼에 따라", "",
      "VS2015 이상의 기본 표준은 C++14. `--to-cpp c++17` 이상을 주면 아래가 더 켜진다(대상 VS 가 그 표준을 지원해야 한다).", ""]
for lab, keyf in (("C++17 이상", lambda w: w.get("min_std") == "c++17"), ("C++20 이상", lambda w: w.get("min_std") == "c++20"),
                  ("C++23(preview)", lambda w: str(w.get("min_std", "")).startswith("c++23")), ("C++17 미만(C++14 대상)일 때만", lambda w: "below_std" in w)):
    rs = [r for r in std_rules if keyf(W(r))]
    L += ["### %s" % lab, ""] + table(rs)
plat = [r for r in code_rules if "platform" in W(r)]
conf = [r for r in code_rules if "conformance" in W(r)]
L += ["### x64(--platform x64)", ""] + table(plat) + ["### 준수 모드(/permissive-)", ""] + table(conf)

# 5. DB 판
L += ["## 5. DB 판(SQL Server)에 따라", "",
      "DB 규칙은 코드에서 DB API·SQL 문을 찾는다. 대부분은 판과 관계없이 늘 켜지고(쓰는 기술에 대한 안내), "
      "SQL Server 판에 묶인 것은 `--from-db`, `--to-db` 를 줬을 때만 켜진다.", ""]
db_always = [r for r in db_rules if not any(k in W(r) for k in ("db_since", "platform"))]
L += ["### 5.1 DB 판과 관계없이 늘 켜지는 것", ""] + table(db_always)
dys = sorted({float(W(r)["db_since"]) for r in db_rules if "db_since" in W(r)})
for i, y in enumerate(dys):
    rs = [r for r in db_rules if W(r).get("db_since") is not None and float(W(r)["db_since"]) == y]
    L += ["### 5.%d SQL Server %s — 원본 < %s ≤ 대상이면" % (i + 2, V._mssql_txt(y), V._mssql_txt(y)), ""] + table(rs)
dbx = [r for r in db_rules if "platform" in W(r)]
L += ["### 5.%d x64 에서만" % (len(dys) + 2), ""] + table(dbx)
L += ["- `-M` 이 붙은 규칙은 같은 항목의 수동 검토 판이다(`--compat-llm` 2 이하. 3 이면 sLLM 판이 맡는다).", "",
      "### 5.%d HMI(판과 관계없음)" % (len(dys) + 3), ""] + table(hmi_rules)

# 6. 경우별 수
L += ["## 6. 경우별로 켜지는 규칙 수", "", "원본 VS2008, `--compat-llm 3`, 컴파일 검사 가능, DB 판 없음 기준.", "",
      "| 대상 VS | build(기본) | warn | all |", "|---|---|---|---|"]
for y in (2010, 2012, 2013, 2015, 2017, 2019, 2022, 2026):
    L.append("| VS%d | %s |" % (y, " | ".join(str(len(on(env(from_vs="2008", to_vs=str(y), scope=s)))) for s in ("build", "warn", "all"))))
L += ["", "| VS2022 대상에서 바꾼 것(--scope all) | 켜지는 규칙 수 |", "|---|---|"]
base = on(env(from_vs="2008", to_vs="2022", scope="all"))
L.append("| C++14(기본) | %d |" % len(base))
for lab, kw in (("--to-cpp c++17", {"to_cpp": "c++17"}), ("--to-cpp c++20", {"to_cpp": "c++20"}), ("--platform x64", {"platform": "x64"}),
                ("--from-db 2008 --to-db 2022", {"from_db": "2008", "to_db": "2022"})):
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        n = len(on(env(from_vs="2008", to_vs="2022", scope="all", **kw)))
    L.append("| %s | %d |" % (lab, n))
L += [""]

# 7. 전체 목록
L += ["## 7. 전체 규칙 목록", "", "분류마다 처리 방식 순. '단계'는 2 절의 처리 단계(VS2008 → VS2022 기준).", ""]
for cat in sorted({r.get("category") or "기타" for r in R}):
    rs = [r for r in R if (r.get("category") or "기타") == cat]
    L += ["### %s (%d)" % (cat, len(rs)), ""] + table(rs, ("id", "title", "kind", "lv", "how", "when"), ("규칙", "찾는 것", "처리", "단계", "코드에 하는 일", "켜지는 조건"))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(L) + "\n")
print("규칙 %d 개, %d 줄: %s" % (len(R), len(L), out))
