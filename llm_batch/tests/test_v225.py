"""0.22.5: 요청 작업의 [참고: 이 함수의 실패 처리]에 기본 반환값(int result = -1; … return result;)을 넣는다(문서 145).
사용: python test_v225.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A 신고된 꼴: malloc 줄 앞에서 result = -1 로 초기화하고 끝에서 return result; 하는 함수. HOLD 안내 없이 return 근거를 주고, 그 답을 받는다
  B 기본 반환값으로 인정하는 꼴(형식·값의 갈래)   C 인정하지 않고 보수적으로 HOLD 하는 꼴(기본값 없음, 앞에서 덮어씀, 성공일 수 있는 값 등)
  D ASSERT 는 릴리스의 NULL 처리로 보지 않는다   E '찾지 못함' 에 지역 변수와 SDK 형식을 넣지 않는다
sLLM 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import io, os, re, sys

os.environ["VUPDATE_KEEP_WORK"] = "1"                                          # 끝난 실행의 스냅샷을 시험이 읽는다

here = os.path.dirname(os.path.abspath(__file__))
src = io.open(os.path.join(here, "test_v155.py"), encoding="utf-8").read()      # 모의 sLLM 과 실행 틀은 test_v155 의 것을 쓴다
exec(compile(src[:src.index("# ================================================================ 단위")], "test_v155(틀)", "exec"))

# ================================================================ A. 신고된 꼴
MAL = "    LPINT order = (LPINT)malloc(sizeof(int) * count);"
SRC = ("#include <windows.h>\n#include <stdlib.h>\nint CGrid::FindColumn(LPCTSTR name)\n{\n    int result = -1;\n    int count = GetCount();\n" + MAL
       + "\n    ASSERT(order);\n    GetOrder(order, count);\n    for (int i = 0; i < count; i++)\n    {\n        if (IsColumn(order[i], name))\n        {\n"
       "            result = i;\n            break;\n        }\n    }\n    free(order);\n    return result;\n}\n")
HDR = "class CGrid\n{\npublic:\n    int FindColumn(LPCTSTR name);\n    int GetCount();\n    void GetOrder(int* p, int n);\n    BOOL IsColumn(int c, LPCTSTR s);\n};\n"
ASK = ["malloc 뒤에 NULL 처리가 없으면 넣어 주세요"]
GOOD = blk(MAL, MAL + "\n    if (order == NULL)\n        return result;")


def ans(*replies):
    """요청 분석에는 의도를, 수정 물음에는 차례대로 replies 를 답한다(마지막 답을 되풀이한다)"""
    n = [0]

    def f(user):
        if "[코드 조각]" not in user:
            return intents("malloc 결과가 NULL 인 경우의 처리를 넣는다", names=("malloc",)) if "[요청 원문]" in user else '{"keep": [1]}'
        n[0] += 1
        return replies[min(n[0], len(replies)) - 1]
    return f


def ask_of(r):
    """요청 이슈의 상태"""
    return [i["status"] for i in r["issues"] if str(i["rule_id"]).startswith("ASK-")]


r1 = run("a1", make_pkg("A1", {"Src/Grid.h": HDR, "Src/Grid.cpp": SRC}), Mock(ans(GOOD)), ASK)
p1 = r1["prompts"][0] if r1["prompts"] else ""
ref = p1[p1.find("[참고: 이 함수의 실패 처리]"):].split("\n\n")[0].split("[API")[0]
print(ref[:1500])
check("A1. 처음 물음: 기본 반환값 `result = -1`(5줄)과 끝의 `return result;`(19줄)을 잇고 '실패 분기에서 돌려줄 수 있다'고 적음",
      "기본 반환값: `result = -1`(5줄)" in ref and "함수 끝(19줄)에서 `return result;`" in ref and "실패 분기에서 `return result;` 로 돌려줄 수 있다" in ref)
check("A2. HOLD 안내가 없고 쓸 수 있는 처리에 `return result;` 가 있음", "HOLD: 사유 를 쓴다" not in ref and "다음 중 하나만 쓴다: `return result;`" in ref)
check("A3. `return result;` 로 답한 수정을 받아 한 번에 고침", len(r1["prompts"]) == 1 and ask_of(r1) == ["fixed"] and "if (order == NULL)\n        return result;" in r1["out"]("Src/Grid.cpp"))
r2 = run("a2", make_pkg("A2", {"Src/Grid.h": HDR, "Src/Grid.cpp": SRC}), Mock(ans(GOOD.replace("return result;", "return -1;"))), ASK)
check("A4. 같은 값을 바로 쓴 `return -1;` 도 받음", ask_of(r2) == ["fixed"] and "return -1;" in r2["out"]("Src/Grid.cpp"))
r3 = run("a3", make_pkg("A3", {"Src/Grid.h": HDR, "Src/Grid.cpp": SRC}), Mock(ans(GOOD.replace("return result;", "return 0;"), GOOD)), ASK)
check("A5. 근거에 없는 값(`return 0;`)은 여전히 되묻고, 쓸 수 있는 처리로 `return result;` 를 알림",
      len(r3["prompts"]) == 2 and "`return 0;` 은(는) 이 함수의 실패 처리에 없다. 쓸 수 있는 처리: `return result;`" in r3["prompts"][1] and ask_of(r3) == ["fixed"])
r4 = run("a4", make_pkg("A4", {"Src/Grid.h": HDR, "Src/Grid.cpp": SRC}),
         Mock(ans("HOLD: [근거부족] order 할당 실패 때 돌려줄 값을 모른다. LPINT, order, GetOrder, name 의 정의가 필요하다", GOOD)), ASK)
later = r4["prompts"][1:]
print("  A6:", len(r4["prompts"]), ask_of(r4), [l[:110] for u in later for l in u.split("\n") if "찾지 못함]" in l])
check("A6. HOLD 로 답해 다시 물을 때도 바로잡힌 안내가 그대로 가고(HOLD 지시 없음), 두 번째 답을 받음",
      len(later) >= 1 and all("돌려줄 수 있다" in u and "근거가 없다(반환형" not in u for u in later) and ask_of(r4) == ["fixed"])
nf = [l for u in later for l in u.split("\n") if "[찾지 못함]" in l]
check("E1. 2차 물음의 '찾지 못함' 에 대상 줄의 지역 변수(order)와 SDK 형식(LPINT)이 없음", later and not any(re.search(r"\b(?:order|LPINT|name)\b", x.split(":")[0]) for x in nf))
r5 = run("a5", make_pkg("A5", {"Src/Grid.h": HDR, "Src/Grid.cpp": SRC.replace("sizeof(int) * count", "sizeof(int) * EXT_COLS_V")}),
         Mock(ans("HOLD: [근거부족] EXT_COLS_V 와 order, GetOrder 의 정의가 필요하다")), ASK)
nf5 = [l for u in r5["prompts"] for l in u.split("\n") if "[찾지 못함]" in l]
check("E2. 밖에 정의가 있어야 하는 이름(EXT_COLS_V)은 전처럼 '찾지 못함' 에 적음", any("EXT_COLS_V" in x for x in nf5) and not any(re.search(r"\border\b", x.split(":")[0]) for x in nf5))

# ================================================================ B, C, D. 함수 하나씩: 안내 글과 쓸 수 있는 처리
T = "    p = (char*)malloc(n);"                                                 # 대상 줄
CASES = {}
CASES["b_int"] = "int F(int n)\n{\n    char* p;\n    int i, rc = -1;\n%s\n    if (Go(p)) rc = 0;\n    free(p);\n    return rc;\n}"
CASES["b_later"] = "int F(int n)\n{\n    char* p;\n    int rc;\n    rc = 0;\n    rc = -1;\n%s\n    rc = Go(p);\n    return (rc);\n}"
CASES["b_ptr"] = "CNode* F(int n)\n{\n    char* p;\n    CNode* ret = NULL;\n%s\n    ret = Make(p);\n    return ret;\n}"
CASES["b_bool"] = "BOOL F(int n)\n{\n    char* p;\n    BOOL bRet = FALSE;\n%s\n    bRet = Go(p);\n    return bRet;\n}"
CASES["b_handle"] = "HANDLE F(int n)\n{\n    char* p;\n    HANDLE h = INVALID_HANDLE_VALUE;\n%s\n    h = Open(p);\n    return h;\n}"
CASES["b_hr"] = "HRESULT F(int n)\n{\n    char* p;\n    HRESULT hr = E_FAIL;\n%s\n    hr = Go(p);\n    return hr;\n}"
CASES["b_macro"] = "#define NO_COL (-1)\nint F(int n)\n{\n    char* p;\n    int rc = NO_COL;\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["b_cast"] = "UINT F(int n)\n{\n    char* p;\n    UINT rc = (UINT)-1;\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["b_read"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    if (rc == -1 && n > 0)\n        TRACE(\"%%d\", rc);\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["b_ifblock"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    if (n > 0)\n    {\n%s\n        rc = Go(p);\n    }\n    return rc;\n}"
CASES["c_none"] = "int F(int n)\n{\n    char* p;\n%s\n    Go(p);\n    return n;\n}"
CASES["c_noinit"] = "int F(int n)\n{\n    char* p;\n    int rc;\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["c_over"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    rc = Count(n);\n%s\n    Go(p);\n    return rc;\n}"
CASES["c_overif"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    if (n > 3)\n        rc = 7;\n%s\n    Go(p);\n    return rc;\n}"
CASES["c_inc"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    rc++;\n%s\n    Go(p);\n    return rc;\n}"
CASES["c_addr"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    Query(n, &rc);\n%s\n    Go(p);\n    return rc;\n}"
CASES["c_ref"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    Query(n, rc);\n%s\n    Go(p);\n    return rc;\n}"
CASES["c_loop"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    for (int i = 0; i < n; i++)\n    {\n%s\n        rc = Go(p);\n    }\n    return rc;\n}"
CASES["c_goto"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\nagain:\n%s\n    rc = Go(p);\n    if (rc > 3)\n        goto again;\n    return rc;\n}"
CASES["c_shadow"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    {\n        int rc;\n%s\n        Go(p);\n    }\n    return rc;\n}"
CASES["c_static"] = "int F(int n)\n{\n    char* p;\n    static int rc = -1;\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["c_member"] = "int CNode::F(int n)\n{\n    char* p;\n    m_rc = -1;\n%s\n    m_rc = Go(p);\n    return m_rc;\n}"
CASES["c_zero"] = "int F(int n)\n{\n    char* p;\n    int rc = 0;\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["c_true"] = "BOOL F(int n)\n{\n    char* p;\n    BOOL bRet = TRUE;\n%s\n    bRet = Go(p);\n    return bRet;\n}"
CASES["c_condinit"] = "int F(int n)\n{\n    char* p;\n    int rc;\n    if (n)\n        rc = -1;\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["c_ifdef"] = "int F(int n)\n{\n    char* p;\n    int rc;\n#ifdef OLD\n    rc = -1;\n#endif\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["c_expr"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n%s\n    rc = Go(p);\n    return rc + 1;\n}"
CASES["c_res"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    FILE* fp = fopen(\"a\", \"r\");\n%s\n    rc = Go(p);\n    fclose(fp);\n    return rc;\n}"
CASES["c_stale"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    if (n < 0)\n        return rc;\n    rc = 0;\n%s\n    rc = Go(p);\n    return rc;\n}"
CASES["c_hr"] = "HRESULT F(int n)\n{\n    char* p;\n    HRESULT hr = Open(n);\n    if (FAILED(hr))\n        return hr;\n%s\n    hr = Go(p);\n    return hr;\n}"
CASES["c_two"] = "int F(int n)\n{\n    int rc = -1;\n    char* p = (char*)malloc(n);\n    char* q = (char*)malloc(n);\n    ASSERT(p && q); // @@\n    rc = Go(p, q);\n    return rc;\n}"
CASES["d_clean"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    FILE* fp = fopen(\"a\", \"r\");\n%s\n    if (!Go(p))\n        goto done;\n    rc = 0;\ndone:\n    fclose(fp);\n    return rc;\n}"
CASES["d_line"] = "int F(int n)\n{\n    char* p;\n    int rc = -1;\n    p = (char*)malloc(n);\n    ASSERT(p); // @@\n    rc = Go(p);\n    free(p);\n    return rc;\n}"
CASES["d_only"] = "int F(int n)\n{\n    char* p;\n%s\n    ASSERT(p != NULL);\n    return Go(p);\n}"
CASES["d_real"] = "int F(int n)\n{\n    char* p;\n%s\n    ASSERT(p);\n    if (!p)\n        return -3;\n    return Go(p);\n}"
files = {"Src/%s.cpp" % k: "struct CNode { int F(int n); int m_rc; };\n" + ((v % T) if "%s" in v else v.replace("%%", "%")) + "\n" for k, v in CASES.items()}
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "u"), make_pkg("U", files), "http://127.0.0.1:9/v1", from_vs="2008", no_compile=True, no_llm=True))
G = {}                                                                           # 이름 -> (안내 글, 재료)
try:
    V.run_pipeline(ctx, [s for s, _n in V.STAGES][:2])                           # S0, S1 만: 함수 표를 만든다
    for k in CASES:
        rel = "Src/%s.cpp" % k
        d = V.get_doc(ctx, rel)
        at = d.text.index("// @@" if "// @@" in CASES[k] else T.strip())
        a = d.line_starts[d.line_of(at) - 1]
        fn = ctx.store.q("SELECT * FROM functions WHERE path=? AND body_start<=? AND end>?", (rel, a, a))
        G[k] = V._fail_ref(ctx, rel, d, fn, [(d.line_of(a), {"start": a})]) if fn else ("함수 없음", {"allowed": [], "hold": "?"})
finally:
    ctx.store.close()
    V._SINK.close()
for k, (txt, m) in G.items():
    print("  %-10s %s | %s" % (k, m["allowed"], (m["hold"] or "")[:110]))
for k, want in (("b_int", "return rc;"), ("b_later", "return rc;"), ("b_ptr", "return ret;"), ("b_bool", "return bRet;"), ("b_handle", "return h;"), ("b_hr", "return hr;"),
                ("b_macro", "return rc;"), ("b_cast", "return rc;"), ("b_read", "return rc;"), ("b_ifblock", "return rc;")):
    check("B %s: `%s` 을 쓸 수 있는 처리로 주고 HOLD 안내가 없음" % (k, want), G[k][1]["allowed"] == [want] and not G[k][1]["hold"] and "HOLD: 사유" not in G[k][0])
for k, why in (("c_none", "기본값 없음"), ("c_noinit", "초기화하지 않음"), ("c_over", "앞에서 덮어씀"), ("c_overif", "조건 안에서 덮어씀"), ("c_inc", "증감"), ("c_addr", "주소를 넘김"),
               ("c_ref", "참조로 받을 수 있는 호출"), ("c_loop", "반복이 되돌아옴"), ("c_goto", "goto 로 되돌아옴"), ("c_shadow", "안쪽에서 같은 이름을 다시 선언"),
               ("c_static", "static"), ("c_member", "멤버 변수"), ("c_zero", "int 의 0 은 성공일 수 있음"), ("c_true", "TRUE 는 성공"), ("c_condinit", "초기화가 조건 안"),
               ("c_ifdef", "초기화가 조건부 컴파일 안"), ("c_expr", "끝에서 식을 돌려줌"), ("c_res", "앞에서 연 자원이 있고 정리 경로가 없음"),
               ("c_stale", "앞 분기의 return rc; 는 대상 줄에서 다른 값"),
               ("c_hr", "FAILED(hr) 를 지나온 뒤의 hr 는 성공값"), ("c_two", "ASSERT(p && q): 하나는 열려 있을 수 있음")):
    check("C %s(%s): 쓸 수 있는 처리가 없고 HOLD 를 지시" % (k, why), G[k][1]["allowed"] == [] and G[k][1]["hold"] and "HOLD: 사유 를 쓴다" in G[k][0])
check("C 덮어쓴 경우에는 어느 줄 때문인지 적음", "`rc = Count(n)`(6줄)가 있으나" in G["c_over"][0]
      and "`rc = -1`(5줄)가 있으나" in G["c_overif"][0] and "7줄에서 값을 바꾸거나" in G["c_overif"][0])
check("D1. 신고된 꼴의 안내에 ASSERT(order)는 릴리스 빌드의 NULL 처리가 아니라고 적음", "`ASSERT(order)`(8줄): 디버그 빌드에서만 멈춘다. 릴리스 빌드의 NULL 처리가 아니므로" in ref)
check("D2. 대상이 ASSERT(p) 줄이어도 p 를 '닫지 않은 자원'으로 막지 않고 `return rc;` 를 줌", G["d_line"][1]["allowed"] == ["return rc;"] and "NULL 처리가 아니므로" in G["d_line"][0])
check("D3. ASSERT 만 있고 기본값이 없으면 여전히 HOLD", G["d_only"][1]["hold"] and G["d_only"][1]["allowed"] == [] and "NULL 처리가 아니므로" in G["d_only"][0])
check("D4. ASSERT 뒤에 진짜 if 처리가 있으면 그 말을 적지 않고 그 반환을 씀", G["d_real"][1]["allowed"] == ["return -3;"] and "NULL 처리가 아니므로" not in G["d_real"][0])

check("D5. 앞에서 연 자원이 있고 뒤에 정리 라벨이 있으면 전처럼 goto 만 줌", G["d_clean"][1]["allowed"] == ["goto done;"])

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("  [%s] %s" % ("통과" if ok else "실패", n))
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
