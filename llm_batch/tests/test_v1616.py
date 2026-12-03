"""0.16.16: 2026-12-03 '확실한 경우만 자동 변경, 그 밖은 보류(수동 검토)' 방침 7건을 시험한다. 문서 87.
사용: python test_v1616.py <vupdate.py 가 있는 폴더> <작업 폴더>
컴파일러(cl), sLLM 은 쓰지 않는다(규칙의 탐지·치환만 본다)."""
import argparse, os, shutil, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록
R = {r["id"]: r for r in V.RULES}                              # 규칙 ID -> 규칙


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def env(**kw):
    """build_env 로 환경값을 만든다(compat 3)"""
    e = V.build_env(argparse.Namespace(**kw))
    e["compat"] = 3
    return e


def hits(rid, src, e, rel="t.cpp", others=()):
    """규칙의 탐지 결과. others: 패키지의 다른 파일 [(경로, 글)]"""
    d = V.make_doc(rel, src.encode("utf-8"))
    docs = [d] + [V.make_doc(r, c.encode("utf-8")) for r, c in others]
    keep = V._pkg_docs
    V._pkg_docs = lambda doc: docs                             # 패키지 전체를 보는 검사가 이 파일들을 보게 한다
    try:
        return sorted(V.rule_hits(R[rid], d, e), key=lambda h: h["start"])
    finally:
        V._pkg_docs = keep


def kinds(rid, src, e, rel="t.cpp", others=()):
    """규칙의 탐지 종류 목록: fix(고침) / hold(보류)"""
    return ["fix" if "after" in h else "hold" for h in hits(rid, src, e, rel, others)]


check("판 0.16.16 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 16))
ea = env(from_vs="2008", to_vs="2022", to_cpp="c++17", scope="all")       # 4단계 규칙까지 켠다
SNP = "#define snprintf _snprintf\n"

# 1. snprintf 매크로: 반환값을 쓰는 호출이 있으면 보류
check("1: (0.16.19) 호출이 모두 단독 문장이어도 잘리면 버퍼 내용이 달라 가드로 감싸지 않고 보류",
      kinds("R-T1-SNPRINTF-MACRO", SNP, ea, "c.h", [("a.cpp", "void f(char* b) { snprintf(b, 8, \"%d\", 1); }\n")]) == ["hold"])
h1 = hits("R-T1-SNPRINTF-MACRO", SNP, ea, "c.h", [("a.cpp", "int f(char* b) { int n = snprintf(b, 8, \"%d\", 1); return n; }\n")])
check("1: 다른 파일에서 반환값을 쓰면(int n = snprintf(…)) 보류하고 사유에 위치(a.cpp:1)",
      len(h1) == 1 and "after" not in h1[0] and "a.cpp:1" in h1[0]["hold"])
check("1: if (snprintf(…) < 0) 처럼 조건식에 쓰여도 보류",
      kinds("R-T1-SNPRINTF-MACRO", SNP, ea, "c.h", [("a.cpp", "void f(char* b) { if (snprintf(b, 8, \"x\") < 0) b[0] = 0; }\n")]) == ["hold"])

# 2. C99 수학 매크로: 늘 보류
h2 = hits("R-T2-C99-MATH-MACRO", "#define round(x) floor((x) + 0.5)\nint a;\n", ea)
check("2: #define round(x) 는 표준 round 와 음수·0.5 경계 동작이 달라 가드로 감싸지 않고 보류(가둘 꼴은 사유에)",
      len(h2) == 1 and "after" not in h2[0] and "_MSC_VER < 1800" in h2[0]["hold"])

# 3. result_of: 단순한 인자만
check("3: std::result_of<F(int, double)>::type 은 invoke_result 로 바꿈",
      kinds("R-T2-RESULT-OF", "typedef std::result_of<F(int, double)>::type T;\n", ea) == ["fix"])
check("3: 배열 인자(int[3]), 최상위 const 인자는 decay 가 달라질 수 있어 보류. 함수 포인터 인자(int(*)(int))는 바꾸지 않음(사용 중단 목록에 남음)",
      kinds("R-T2-RESULT-OF", "typedef std::result_of<F(int[3])>::type T;\n", ea) == ["hold"]
      and "fix" not in kinds("R-T2-RESULT-OF", "typedef std::result_of<F(int(*)(int))>::type T;\n", ea)
      and kinds("R-T2-RESULT-OF", "typedef std::result_of<F(const int)>::type T;\n", ea) == ["hold"])

# 4. not1/not2: 표준 알고리즘의 직접 인자일 때만 람다로
check("4: std::find_if(b, e, std::not1(p)) 는 람다로 바꿈",
      kinds("R-T1-NOT-FN", "void f() { std::find_if(b, e, std::not1(p)); }\n", ea) == ["fix"])
check("4: 사용자 함수 인자 g(std::not1(p)), 변수에 받는 auto n = std::not1(p) 는 형식이 바뀌어 보류",
      kinds("R-T1-NOT-FN", "void f() { g(std::not1(p)); }\n", ea) == ["hold"]
      and kinds("R-T1-NOT-FN", "void f() { auto n = std::not1(p); }\n", ea) == ["hold"])
check("4: 이항 술어 알고리즘의 not2 는 바꾸고(std::sort), 단항 알고리즘에 쓴 not2 는 보류",
      kinds("R-T1-NOT-FN", "void f() { std::sort(b, e, std::not2(c)); }\n", ea) == ["fix"]
      and kinds("R-T1-NOT-FN", "void f() { std::find_if(b, e, std::not2(c)); }\n", ea) == ["hold"])

# 5. WINVER: --to-os 가 없으면 보류
h5 = hits("R-T2-WINVER-OLD", "#define WINVER 0x0400\n", ea)
check("5: 대상 OS 를 모르면 WINVER 를 추정해 올리지 않고 보류(후보 값은 사유에)",
      len(h5) == 1 and "after" not in h5[0] and "0x0601" in h5[0]["hold"])
check("5: --to-os \"Windows 10\" 이면 0x0A00 으로 바꿈",
      [h.get("after") for h in hits("R-T2-WINVER-OLD", "#define WINVER 0x0400\n", env(from_vs="2008", to_vs="2022", to_os="Windows 10"))] == ["0x0A00"])

# 6. ODBC SNAC 드라이버 이름: 늘 보류
edb = env(from_vs="2008", to_vs="2022", from_db="2008", to_db="2022")
h6 = hits("R-T2-DB-ODBC-SNAC", 'const char* s = "Driver={SQL Server Native Client 10.0};Server=db1";\n', edb)
check("6: SNAC 이름은 실행 PC 의 드라이버 설치를 확인해야 해 바꾸지 않고 보류(바꿀 이름은 사유에)",
      len(h6) == 1 and "after" not in h6[0] and "ODBC Driver 17 for SQL Server" in h6[0]["hold"])

# 7. 보안 CRT: 호출 대상이 CRT 함수인지 확실하지 않으면 보류
L = "void f()\n{\n    char b[32];\n    strcpy(b, \"hello\");\n}\n"
check("7: 패키지에 같은 이름이 없으면 지역 배열의 strcpy 를 strcpy_s 로 바꿈",
      kinds("R-T2-CRT-SECURE-LOCAL", L, ea) == ["fix"])
h7 = hits("R-T2-CRT-SECURE-LOCAL", L, ea, others=[("my.h", "#define strcpy MyCopy\n")])
check("7: 다른 파일의 #define strcpy 가 있으면 보류(사유에 위치 my.h:1)",
      len(h7) == 1 and "after" not in h7[0] and "my.h:1" in h7[0]["hold"])
check("7: #undef strcpy, 같은 이름의 함수 선언(char* strcpy(char*, const char*);)이 있어도 보류",
      kinds("R-T2-CRT-SECURE-LOCAL", L, ea, others=[("u.h", "#undef strcpy\n")]) == ["hold"]
      and kinds("R-T2-CRT-SECURE-LOCAL", L, ea, others=[("p.h", "char* strcpy(char* d, const char* s);\n")]) == ["hold"])
check("7: strsafe.h 를 include 한 파일은 이름이 매크로로 바뀔 수 있어 보류",
      kinds("R-T2-CRT-SECURE-LOCAL", "#include <strsafe.h>\n" + L, ea) == ["hold"])
check("7: 호출(return strcpy(…), if (x) strcpy(…), 멤버 o.strcpy(…))은 같은 이름의 선언으로 보지 않음",
      kinds("R-T2-CRT-SECURE-LOCAL", L, ea, others=[("o.cpp", "char* g(char* d) { if (d) strcpy(d, \"a\"); o.strcpy(d); return strcpy(d, \"b\"); }\n")]) == ["fix"])
h7b = hits("R-T3-CRT-SECURE-REST", "char* g;\nvoid f(const char* s) { strcpy(g, s); }\n", ea, others=[("my.h", "#define strcpy MyCopy\n")])
check("7: sLLM 으로 보내는 나머지 호출(R-T3-CRT-SECURE-REST)도 호출 대상이 불확실하면 보류",
      len(h7b) == 1 and "my.h:1" in h7b[0].get("hold", ""))

# 덧: --compat-llm 기본값은 3(0.16.2 부터. 이번 판에서 확인)
check("덧: --compat-llm 을 주지 않으면 처리 깊이 3(환경값·실행 옵션 모두)",
      V.build_env(argparse.Namespace(from_vs="2008", to_vs="2022"))["compat"] == 3
      and V.compat_level_of(None, 3) == 3)

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
