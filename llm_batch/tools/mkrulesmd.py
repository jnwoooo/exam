"""rules.md 를 만든다: 어떤 판에서 어떤 판으로 갈 때 어떤 규칙이 켜지나(경계 계단표).
사용: python tools/mkrulesmd.py <vupdate.py 가 있는 폴더> <쓸 파일(docs/rules.md)>
규칙(RULES)의 켜지는 조건(when)을 읽어 계단(VS·C++·SQL Server)과 상자(항상·옵션·꺼짐)에 나눠 넣는다.
끝에 '읽는 법대로 고른 규칙 = 도구(rule_state)가 실제로 켜는 규칙' 을 여러 조합에서 대조하고, 다르면 1 로 끝난다.
규칙을 고치면 다시 돌린다."""
import argparse, collections, contextlib, io, os, re, sys

vdir, out = os.path.abspath(sys.argv[1]), sys.argv[2]          # 도구 폴더와 쓸 파일
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V                                            # noqa: E402

R = V.RULES                                                    # 내장 규칙 전체
BY = {r["id"]: r for r in R}                                   # 규칙 ID -> 규칙
W = lambda r: r.get("when") or {}                              # noqa: E731  규칙의 켜지는 조건
YEARS = sorted(V.VERSION_MAP)                                  # VS 연도(2005 … 2026)
STDS = ["c++17", "c++20", "c++23preview"]                      # C++ 계단(C++14 는 VS2015 이상의 기본)
STD_TXT = {"c++17": "C++17", "c++20": "C++20", "c++23preview": "C++23"}   # 표에 쓰는 이름

# 자동 변경 규칙(T1·T2)이 지금 실제로 하는 일. 제목은 처음 만든 때의 글이라 바뀐 동작은 여기에 적는다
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

# 한눈 표의 경계별 요약(사람이 적은 것. 규칙이 바뀌면 함께 고친다. 줄 수는 코드에서 센다)
KEY = {
    ("VS", 2005): "time_t 구조체 입출력 — 원본이 VS2005 앞이어야 켜지는데 원본은 VS2005 부터만 받으므로 지금은 켜지지 않음",
    ("VS", 2008): "winable.h 헤더, 없어진 CRT 전역(_osver 등)",
    ("VS", 2010): "C++11 일부(auto 저장 지정자, 새 키워드 이름, make_pair 의 NULL), stdint 재정의, trigraph, 반복자 디버그 정의, WINVER, VC 런타임 어셈블리, stdext::checked_*",
    ("VS", 2012): "make_pair 명시 인자, 키워드 매크로",
    ("VS", 2013): "Winsock 사용 중단, GetVersionEx, C99 수학 매크로·함수",
    ("VS", 2015): "C++11/14 적용(좁히기, 리터럴 뒤 공백, 키워드 이름, 소멸자 noexcept, sized delete, char16_t), UCRT(gets, FILE 내부, snprintf, timespec, wcstok, abs(double)), hash_map",
    ("VS", 2017): "(새로 켜지는 것 없음. C++14 대상의 tr1 경고는 ①)",
    ("VS", 2019): "experimental/filesystem 사용 중단",
    ("VS", 2022): "(새로 켜지는 것 없음. 17.8 의 stdext 반복자 경고는 C++17 줄)",
    ("VS", 2026): "제거: tr1, hash_map, experimental/filesystem, stdext 반복자 (MSVC 14.51 이상 기준. `--to-msvc 14.50` 이면 제거되지 않아 이 줄 대신 경고 규칙이 남는다)",
    ("STD", "c++17"): "auto_ptr 등 제거된 기능, register, throw(형식), std::byte 충돌, 함수 어댑터, iterator 상속, not1·result_of·uncaught_exception 자동 변경, tr1",
    ("STD", "c++20"): "새 키워드 이름, u8 리터럴(char8_t), operator== 재작성, 집합체 초기화, 제거·사용 중단 라이브러리",
    ("STD", "c++23preview"): "사용 중단 라이브러리(aligned_storage 등)",
    ("DB", 2012.0): "없어진 것: COMPUTE, SQL-DMO, 호환성 수준 80, sp_dboption, DATABASEPROPERTY, FASTFIRSTROW, `*=` 외부 조인, 옛 RAISERROR",
    ("DB", 2014.0): "호환성 수준 90 없어짐(최소 100)",
    ("DB", 2019.0): "문자열 잘림 오류 번호 8152 → 2628",
    ("DB", 2022.0): "SNAC 드라이버 이름, 새 드라이버의 연결 암호화(Encrypt) 기본값",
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
            return "늘 보류"
        return "자동(보류 있음)" if r["id"] in FIX and "보류" in FIX[r["id"]] else "자동"
    return "sLLM" if r.get("llm") else "수동"


def _title(r):
    """규칙 제목에서 '찾는 것'만(괄호의 옵션 설명, [DB] 같은 머리를 뺀다)"""
    t = re.sub(r"^\[(DB|HMI)\]\s*", "", r["title"])
    t = re.sub(r"^\(코드 수정 검토, --scope \w+\)\s*", "(설정 대신 코드 수정 검토) ", t)
    return t


def env(**kw):
    """환경값. 기본: --compat-llm 3, 컴파일 검사 가능"""
    cl = kw.pop("cl", True)                                    # 컴파일 검사 가능
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        e = V.build_env(argparse.Namespace(**kw))
    e["compat"] = int(kw.get("compat_llm") or 3)
    e["cl_ok"] = cl
    return e


def on(e):
    """그 환경에서 도구가 켜는 규칙 ID 집합"""
    return {r["id"] for r in R if V.rule_state(r, e)[0]}


# ---------------------------------------------------------------- 규칙을 계단·상자에 놓기
# 자리(place): ("ALWAYS", 대상 최소 VS) | ("VS", 연도) | ("STD", 표준) | ("X64",) | ("CONF",) | ("DB", 판) | ("DBALWAYS",)
# 꼬리표(tag): 자리와 별도로 모두 맞아야 하는 조건 — (글, 환경 -> 참/거짓)
def places(r):
    """규칙이 켜지는 자리(하나라도 맞으면 켜짐)"""
    w, p = W(r), []
    if r.get("category") in ("DB", "HMI"):                      # DB·HMI 는 따로
        if "db_since" in w:
            p.append(("DBSTAND" if w.get("db_standing") else "DB", float(w["db_since"])))
        elif "platform" in w:
            p.append(("X64",))
        else:
            p.append(("DBALWAYS",))
        return p
    if "platform" in w:
        return [("X64",)]
    if "conformance" in w:
        return [("CONF",)]
    if "removed" in w:                                         # 대상 VS 에서 없어짐(이 경계를 넘으면 다른 조건과 무관하게 켬)
        p.append(("VS", int(w["removed"])))
    if "min_std" in w:
        p.append(("STD", w["min_std"], int(w["since"]) if "since" in w else None))   # since: 원본 VS 뒤에 새로 생긴 것은 --from-cpp 로 빼지 않는다
    elif "since" in w:
        if w.get("standing"):
            p.append(("ALWAYS", int(w["since"])))
        elif not ("removed" in w and int(w["since"]) == int(w["removed"])):
            p.append(("VS", int(w["since"])))
    if not p:
        p.append(("ALWAYS", None))                             # 조건 없음: 늘
    return p


def tags(r):
    """자리와 함께 맞아야 하는 조건들"""
    w, t = W(r), []
    if "min_std" in w and "since" in w and w.get("standing"):
        y = int(w["since"])
        t.append(("대상 VS%d%s 이상" % (y, " 17.8(MSVC 14.38)" if w.get("min_cl") == "stl4043" else ""), lambda e, y=y: e["to_vs"] >= y))
    if "below_std" in w:
        t.append(("%s 미만 대상(C++14)" % STD_TXT.get(w["below_std"], w["below_std"]),
                  lambda e, s=w["below_std"]: V.std_rank(e["cpp_standard"]) < V.std_rank(s)))
    if "until" in w:
        t.append(("대상 VS%d 이면 꺼짐" % int(w["until"]), lambda e, y=int(w["until"]): e["to_vs"] < y))
    if "max_vs" in w:
        t.append(("대상 VS%d 이하만" % int(w["max_vs"]), lambda e, y=int(w["max_vs"]): e["to_vs"] <= y))
    c = w.get("compat") or w.get("db_compat")
    if c:
        t.append(("--compat-llm %d 이상" % int(c), lambda e, c=int(c): e["compat"] >= c))
    c = w.get("compat_max") or w.get("db_compat_max")
    if c:
        t.append(("--compat-llm %d 이하" % int(c), lambda e, c=int(c): e["compat"] <= c))
    if w.get("need_cl"):
        t.append(("컴파일 검사 가능", lambda e: bool(e.get("cl_ok"))))
    if "unless" in w:
        o = w["unless"]
        t.append(("%s 가 꺼졌을 때" % o, lambda e, o=o: not V.rule_state(BY[o], e)[0]))
    return t


def place_hit(pl, e):
    """자리 하나가 이 환경에서 맞는가(읽는 법 그대로)"""
    k = pl[0]
    if k == "ALWAYS":
        return pl[1] is None or e["to_vs"] >= pl[1]
    if k == "VS":
        return e["from_vs"] < pl[1] <= e["to_vs"]
    if k == "STD":
        if V.std_rank(e["cpp_standard"]) < V.std_rank(pl[1]):
            return False
        if pl[2] is not None and e["from_vs"] < pl[2] <= e["to_vs"]:   # 원본 VS 뒤의 판에서 새로 생긴 것: 원본 표준과 무관
            return True
        fs = e.get("from_std")                                 # 원본도 이미 그 표준이면 뺀다
        return not (fs and V.std_rank(fs) >= V.std_rank(pl[1]))
    if k == "X64":
        return e.get("platform") == "x64"
    if k == "CONF":
        return e.get("conformance") == "on"
    a = e.get("db") or {}
    f, t = V.mssql_ver(a.get("from")), V.mssql_ver(a.get("to"))
    if k == "DBALWAYS":
        return True
    if f is None or t is None:
        return False
    if k == "DB":
        return f < pl[1] <= t
    if k == "DBSTAND":
        return t >= pl[1]
    return False


def predict(e):
    """읽는 법대로 고른 규칙(--scope all 기준)"""
    return {r["id"] for r in R if any(place_hit(p, e) for p in places(r)) and all(f(e) for _t, f in tags(r))}


# ---------------------------------------------------------------- 표 만들기
def lv_text(r, e):
    """처리 단계와 기본 범위(build)에서 코드 처리하는지"""
    if r["tier"] == "T0":
        return "설정"
    lv = V.rule_level(r, e)
    if lv == 0:
        return "환경"
    return "%d%s" % (lv, "" if V.LEVEL_CODE_SCOPE.get(lv) in (None, "build") else " (%s)" % V.LEVEL_CODE_SCOPE[lv])


def rows(rs, e, note=None):
    """계단·상자의 규칙 표"""
    if not rs:
        return ["(없음)", ""]
    order = {"설정": 0, "자동": 1, "자동(보류 있음)": 2, "늘 보류": 3, "sLLM": 4, "수동": 5}
    L = ["| 규칙 | 찾는 것 | 처리 | 단계 | 붙는 조건 |", "|---|---|---|---|---|"]
    for r in sorted(rs, key=lambda r: (order[kind(r)], r["id"])):
        tg = [t for t, _f in tags(r)] + ([note(r)] if note and note(r) else [])
        L.append("| `%s` | %s | %s | %s | %s |" % (r["id"], short(_title(r), 58).replace("|", "\\|"), kind(r), lv_text(r, e), ", ".join(tg) or ""))
    return L + [""]


def also(r, here):
    """같은 규칙이 다른 자리에도 있으면 알려 준다"""
    o = [p for p in places(r) if p[:2] != here[:2]]
    if not o:
        return ""
    p = o[0]
    return {"VS": "VS%s 줄에도" % p[1] if p[0] == "VS" else "", "STD": "%s 줄에도" % STD_TXT.get(p[1], p[1]) if p[0] == "STD" else ""}.get(p[0], "")


code = [r for r in R if r.get("category") not in ("DB", "HMI")]
dbr = [r for r in R if r.get("category") in ("DB", "HMI")]
at = lambda kind_, key=None: [r for r in code if any(p[0] == kind_ and (key is None or p[1] == key) for p in places(r))]   # noqa: E731
cnt = collections.Counter(r["tier"] for r in R)

L = ["# vupdate 규칙: 어떤 판에서 어떤 판으로 갈 때 무엇이 켜지나", "",
     "| 항목 | 내용 |", "|---|---|",
     "| 대상 | `vupdate.py` %s 의 내장 규칙 %d 개(코드 %d, DB·HMI %d) |" % (V.VERSION, len(R), len(code), len(dbr)),
     "| 만든 방법 | `python tools/mkrulesmd.py . docs/rules.md`. 규칙의 켜지는 조건을 코드에서 그대로 읽는다(규칙을 고치면 다시 만든다) |",
     "| 확인 | 만들 때 VS·C++·플랫폼·--compat-llm·DB 조합 __N__ 가지에서 '아래 읽는 법으로 고른 규칙 = 도구가 실제로 켜는 규칙' 을 대조했다(다르면 만들지 않는다) |", "",
     "## 0. 읽는 법", "",
     "```",
     "켜지는 규칙 = ① 항상 상자        (대상 VS 가 그 판 이상이면. 원본 판과 무관)",
     "           + ② VS 계단          원본 VS < 경계 ≤ 대상 VS 인 줄 모두",
     "           + ③ C++ 계단         대상 --to-cpp 까지의 줄 (원본 --from-cpp 가 이미 그 이상이면 그 줄은 뺌)",
     "           + ④ 옵션 상자        --platform x64 / 준수 모드(/permissive-, C++20 이상은 저절로)",
     "           + ⑤ DB 계단          --from-db·--to-db 를 줬을 때 (DB·HMI 기술 안내는 늘)",
     "  단, 표의 '붙는 조건' 이 맞아야 한다 (예: --compat-llm 3 이상, 대상 VS2026 이면 꺼짐)",
     "",
     "그 다음 --scope 로 코드 처리 여부가 갈린다(표의 '단계' 칸):",
     "  " + " / ".join("단계 %s → %s" % ("·".join(str(k) for k in sorted(V.LEVEL_CODE_SCOPE) if V.LEVEL_CODE_SCOPE[k] == s),
                                         {"build": "기본(build)부터 처리", "warn": "--scope warn 이상", "all": "--scope all 에서만"}[s])
                       for s in ("build", "warn", "all")),
     "  (단계 2 는 설정 한 줄로 풀리는 빌드 실패라 코드 수정은 all 에서만. 칸에 '2 (all)' 로 적힘)",
     "  처리 '설정'(T0) 과 단계 '환경'(DB·HMI) 은 범위와 관계없이 늘 안내한다",
     "```", "",
     "예) VS2008 → VS2022, `--to-cpp c++17`, x64: ① 전부 + ② VS2010·2012·2013·2015·2017·2019·2022 줄 + ③ C++17 줄 + ④ x64 상자.", "",
     "## 1. 한눈 표", "",
     "| 구분 | 경계 | 규칙 수 | 무엇이 바뀌나 |", "|---|---|---:|---|"]
L.append("| ① 항상 | 원본 판 무관 | %d | 보안 CRT, POSIX 이름, MFC 처리 함수 시그니처, time_t 64비트, 폐기 CRT·MFC·ATL 함수, 원본 컴파일 오류(sLLM), `_MSC_VER` 분기, 표준 헤더(VS2010~), C++14 대상의 tr1 경고(VS2017~) |" % len(at("ALWAYS")))
for y in YEARS:
    L.append("| ② VS 계단 | →VS%d | %d | %s |" % (y, len(at("VS", y)), KEY[("VS", y)]))
for s in STDS:
    L.append("| ③ C++ 계단 | →%s | %d | %s |" % (STD_TXT[s], len(at("STD", s)), KEY[("STD", s)]))
L.append("| ④ 옵션 | x64 | %d | 포인터 잘림, SetWindowLong, 인라인 어셈블리, 32비트 time_t, size_t 받기·출력 |" % len(at("X64")))
L.append("| ④ 옵션 | 준수 모드 | %d | 문자열 리터럴을 char* 로 받음 |" % len(at("CONF")))
L.append("| ⑤ DB·HMI | SQL Server 판 / 늘 | %d | 5 절 |" % len(dbr))
L.append("")

# 2. 자주 쓰는 전환별 수
L += ["## 2. 자주 쓰는 전환에서 켜지는 규칙 수", "",
      "원본 VS2008, `--compat-llm 3`, 컴파일 검사 가능, 플랫폼 그대로, DB 판 없음. 칸의 값은 **기본 build / --scope all**.", "",
      "| 대상 VS | 기본 표준 | C++17 | C++20 |", "|---|---|---|---|"]
for y in YEARS[2:]:
    cells = []
    for s in (None, "c++17", "c++20"):
        try:
            nb = len(on(env(from_vs="2008", to_vs=str(y), to_cpp=s, scope="build")))
            na = len(on(env(from_vs="2008", to_vs=str(y), to_cpp=s, scope="all")))
            cells.append("%d / %d" % (nb, na))
        except SystemExit:
            cells.append("-")                                  # 그 VS 가 지원하지 않는 표준
        except Exception:
            cells.append("-")
    L.append("| VS%d | %s |" % (y, " | ".join(cells)))
L += ["", "- 기본 표준: VS2015 이상은 C++14, VS2013 이하는 표준 옵션이 없다. `-` 는 그 VS 가 그 표준을 지원하지 않음(입력 오류).",
      "- VS2026 의 all 수가 VS2022 보다 적은 것은 설정으로 끄던 규칙이 꺼지고 제거 규칙 하나가 대신 맡기 때문이다(6 절 '꺼지는 것').", ""]

# 3. ① 항상
E22 = env(from_vs="2008", to_vs="2022")
L += ["## 3. ① 항상 상자 — 원본 판과 무관", "",
      "출발 판이 이미 그 판 이후여도 켜진다(코드에 계속 남는 문제). 대상 VS 가 그 판 이상이기만 하면 된다.", ""]
groups = collections.OrderedDict()
for r in at("ALWAYS"):
    y = [p[1] for p in places(r) if p[0] == "ALWAYS"][0]
    groups.setdefault(y, []).append(r)
for y in sorted(groups, key=lambda v: v or 0):
    L += ["### 대상 VS%s 이상" % y if y else "### 늘(조건 없음)", ""] + rows(groups[y], E22)

# 4. ② VS 계단
L += ["## 4. ② VS 계단 — 원본 VS < 경계 ≤ 대상 VS", "",
      "대상 VS 를 올리면 넘는 경계. 원본이 VS2008 이면 VS2010 줄부터 읽는다.", ""]
for i, y in enumerate(YEARS):
    vm = V.VERSION_MAP.get(y, {})
    rs = at("VS", y)
    e = env(from_vs=str(YEARS[i - 1]), to_vs=str(y)) if i else env(from_vs="2005", to_vs="2008")   # VS2005 줄은 원본이 될 수 없어 다음 판으로 단계만 잰다
    L += ["### →VS%d (툴셋 %s, `_MSC_VER` %s) — %d 개" % (y, vm.get("toolset", "?"), vm.get("msc_ver", "?"), len(rs)), "",
          KEY[("VS", y)], ""] + (rows(rs, e, lambda r, y=y: also(r, ("VS", y))) if rs else [])

# 5. ③ C++ 계단
L += ["## 5. ③ C++ 계단 — 대상 `--to-cpp` 까지", "",
      "- VS2015 이상의 기본은 C++14. C++11/14 의 변경은 MSVC 에서 표준을 고를 수 없어 ② VS 계단(VS2010·VS2015 줄)에 있다.",
      "- 대상 VS 가 그 표준을 지원해야 한다: C++17 은 VS2017 이상, C++20 은 VS2019 이상, C++23 은 VS2022 17.13 이상.",
      "- `--from-cpp` 로 원본도 이미 그 표준이었다고 주면 그 줄은 빠진다. 단, 원본 VS 뒤의 판에서 새로 생긴 것(붙는 조건에 '대상 VS… 이상')은 빠지지 않는다.", ""]
for s in STDS:
    rs = at("STD", s)
    e = env(from_vs="2008", to_vs="2022", to_cpp=s)
    L += ["### →%s — %d 개" % (STD_TXT[s], len(rs)), "", KEY[("STD", s)], ""] + rows(rs, e, lambda r, s=s: also(r, ("STD", s)))

# 6. ④ 옵션
L += ["## 6. ④ 옵션 상자", "", "### `--platform x64`", ""] + rows(at("X64"), env(from_vs="2008", to_vs="2022", platform="x64"))
L += ["### 준수 모드(`/permissive-`)", "", "`--to-cpp c++20` 이상이면 저절로 켜진다(대상 VS2019 이상의 c++latest 도).", ""]
L += rows(at("CONF"), env(from_vs="2008", to_vs="2022", to_cpp="c++20"))
off = [r for r in R if "until" in W(r) or "max_vs" in W(r)]
L += ["### 꺼지는 것(다른 규칙이 대신 맡음)", "",
      "| 규칙 | 꺼지는 때 | 대신 |", "|---|---|---|"]
for r in sorted(off, key=lambda r: r["id"]):
    w = W(r)
    if "until" in w:
        L.append("| `%s` | 대상 VS%d | 설정으로 끄는 방식이 안 통함 → VS2026 줄의 제거 규칙 |" % (r["id"], w["until"]))
    else:
        L.append("| `%s` | 대상 VS%d 뒤 | VS2012 부터 C++11 오버로드로 모호하지 않음 |" % (r["id"], w["max_vs"]))
alt = [r for r in R if "compat_max" in W(r) or "db_compat_max" in W(r)]
uns = [r for r in R if "unless" in W(r)]
L += ["", "- '--compat-llm 2 이하' 가 붙은 규칙 %d 개(`-W`·`-M` 으로 끝남)는 같은 항목의 수동 검토 판이다. 3(기본)이면 sLLM 판이 맡는다." % len(alt),
      "- '…가 꺼졌을 때' 가 붙은 규칙 %d 개(%s)도 같은 식의 대신 규칙이다." % (len(uns), ", ".join("`%s`" % r["id"] for r in uns)), ""]

# 7. ⑤ DB·HMI
L += ["## 7. ⑤ DB·HMI", "",
      "- DB 기술(ODBC, OLE DB, DAO, ESQL 등)과 HMI(ActiveX, DDE 등)는 판과 관계없이 늘 안내한다.",
      "- SQL Server 판에 묶인 것은 `--from-db`, `--to-db` 를 줬고 원본 < 경계 ≤ 대상일 때만(★ 는 원본이 이미 넘었어도 켬).",
      "- DB·HMI 규칙의 단계는 '환경'이라 `--scope` 와 관계없이 처리한다.", ""]
Edb = env(from_vs="2008", to_vs="2022", from_db="2008", to_db="2022")
dys = sorted({p[1] for r in dbr for p in places(r) if p[0] in ("DB", "DBSTAND")})
L += ["| 경계 | 규칙 수 | 무엇 |", "|---|---:|---|"]
for y in dys:
    rs = [r for r in dbr if any(p[0] in ("DB", "DBSTAND") and p[1] == y for p in places(r))]
    L.append("| →SQL Server %s | %d | %s |" % (V._mssql_txt(y), len(rs), KEY[("DB", y)]))
L += [""]
for y in dys:
    rs = [r for r in dbr if any(p[0] in ("DB", "DBSTAND") and p[1] == y for p in places(r))]
    L += ["### →SQL Server %s" % V._mssql_txt(y), ""] + rows(rs, Edb, lambda r: "★ 원본 판 무관" if any(p[0] == "DBSTAND" for p in places(r)) else "")
L += ["### x64 에서만", ""] + rows([r for r in dbr if ("X64",) in places(r)], env(from_vs="2008", to_vs="2022", platform="x64"))
L += ["### 늘(판과 관계없음)", ""] + rows([r for r in dbr if ("DBALWAYS",) in places(r)], Edb)

# 8. 처리 방식
L += ["## 8. 처리 방식", "",
      "| 처리 | 코드에 하는 일 | 남는 곳 |", "|---|---|---|",
      "| 설정 (T0) | 바꾸지 않는다. 프로젝트에 넣을 정의·옵션을 안내한다 | `project_settings.md` |",
      "| 자동 (T1·T2) | 정해진 꼴로 바꾼다 | `changed/`, `diff/` |",
      "| 자동(보류 있음) | 동작이 같다고 증명한 곳만 바꾸고, 나머지는 보류(수동 검토) | `changed/` + `manual_review.md` |",
      "| 늘 보류 | T1·T2 로 남아 있지만 지금은 바꾸지 않고 늘 수동 검토 | `manual_review.md` |",
      "| sLLM (T3) | sLLM 이 고치고 도구가 검사한다(통과한 것만) | `changed/` 또는 `manual_review.md` |",
      "| 수동 (T3) | 바꾸지 않고 수동 검토 목록에 올린다 | `manual_review.md` |", "",
      "- 모든 자동 변경 공통: MSVC 가 컴파일하지 않는 분기(`#ifdef __unix` 등)는 바꾸지 않고, 다른 플랫폼용으로 보이는 분기는 보류한다.",
      "- 단계: " + ", ".join("%d %s" % (k, v) for k, v in V.LEVEL_NAMES.items() if k) + ". 대상 VS 에서 없어진 기능에 걸리면 1 로 올라간다.", ""]

# 부록: 전체 목록
L += ["## 부록. 전체 규칙 — 코드에 하는 일", "", "분류마다 처리 방식 순.", ""]
order = {"설정": 0, "자동": 1, "자동(보류 있음)": 2, "늘 보류": 3, "sLLM": 4, "수동": 5}
for cat in sorted({r.get("category") or "기타" for r in R}):
    rs = [r for r in R if (r.get("category") or "기타") == cat]
    L += ["### %s (%d)" % (cat, len(rs)), "", "| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |", "|---|---|---|---|---|"]
    for r in sorted(rs, key=lambda r: (order[kind(r)], r["id"])):
        L.append("| `%s` | %s | %s | %s | %s |" % (r["id"], short(_title(r), 60).replace("|", "\\|"), kind(r), how(r).replace("|", "\\|"), V.rule_when_text(r).replace("|", "\\|")))
    L.append("")

# ---------------------------------------------------------------- 대조: 읽는 법 = 도구의 판정
n_env, bad = 0, []
for fv in YEARS[:-1]:
    for tv in [y for y in YEARS if y > fv]:
        for s in (None, "c++17", "c++20", "c++23preview"):
            for fc in (None, "c++17"):
                for plat in ("keep", "x64"):
                    for comp in ("3", "2", "1"):
                        for cl in (True, False):
                            try:
                                e = env(from_vs=str(fv), to_vs=str(tv), to_cpp=s, from_cpp=fc, platform=plat, compat_llm=comp, scope="all", cl=cl)
                            except (SystemExit, Exception):
                                continue                       # 그 조합은 입력 오류
                            n_env += 1
                            a, b = on(e), predict(e)
                            if a != b:
                                bad.append((fv, tv, s, fc, plat, comp, cl, sorted(a - b), sorted(b - a)))
                            if comp == "3" and cl:             # 범위(build·warn): 읽는 법의 '단계' 칸으로 거른 것 = 도구
                                for sc in ("build", "warn"):
                                    es = env(from_vs=str(fv), to_vs=str(tv), to_cpp=s, from_cpp=fc, platform=plat, compat_llm=comp, scope=sc, cl=cl)
                                    n_env += 1
                                    bs = {i for i in b if BY[i]["tier"] == "T0" or V.LEVEL_CODE_SCOPE.get(V.rule_level(BY[i], es)) is None
                                          or V.SCOPE_RANK[sc] >= V.SCOPE_RANK[V.LEVEL_CODE_SCOPE[V.rule_level(BY[i], es)]]}
                                    if on(es) != bs:
                                        bad.append((sc, fv, tv, s, fc, plat, sorted(on(es) - bs), sorted(bs - on(es))))
for fd, td in (("2008", "2012"), ("2008", "2014"), ("2008", "2019"), ("2008", "2022"), ("2012", "2022"), ("2019", "2022"), ("2022", "2022")):
    for comp in ("3", "2"):
        for plat in ("keep", "x64"):
            e = env(from_vs="2008", to_vs="2022", from_db=fd, to_db=td, compat_llm=comp, platform=plat, scope="all")
            n_env += 1
            a, b = on(e), predict(e)
            if a != b:
                bad.append(("db", fd, td, comp, plat, sorted(a - b), sorted(b - a)))
if bad:
    for x in bad[:20]:
        print("다름:", x)
    print("읽는 법과 도구의 판정이 %d 조합에서 다름 — 문서를 만들지 않음" % len(bad))
    sys.exit(1)
L = [l.replace("__N__", str(n_env)) for l in L]
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(L) + "\n")
print("규칙 %d 개, %d 줄, 대조 %d 조합 일치: %s" % (len(R), len(L), n_env, out))
