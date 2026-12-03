"""0.16.15: 2026-12-03 위험도 높은 개선 15건의 재현을 시험한다. 문서 86.
사용: python test_v1615.py <vupdate.py 가 있는 폴더> <작업 폴더>
컴파일러(cl), sLLM 은 흉내 낸다."""
import argparse, json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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


def apply(rid, code, e, rel="t.cpp", others=()):
    """규칙의 치환을 적용한 글. others: 패키지의 다른 파일 [(경로, 글)]"""
    d = V.make_doc(rel, code.encode("utf-8"))
    docs = [d] + [V.make_doc(r, c.encode("utf-8")) for r, c in others]
    keep = V._pkg_docs
    V._pkg_docs = lambda doc: docs                             # 패키지 전체를 보는 검사가 이 파일들을 보게 한다
    try:
        hits = sorted(V.rule_hits(R[rid], d, e), key=lambda h: h["start"])
    finally:
        V._pkg_docs = keep
    out, last = [], 0
    for h in hits:
        out.append(d.text[last:h["start"]] + h.get("after", d.text[h["start"]:h["end"]]))
        last = h["end"]
    return "".join(out) + d.text[last:]


check("판 0.16.15 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 15))
e1 = env(from_vs="2008", to_vs="2022")
e3 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
ea = env(from_vs="2008", to_vs="2022", to_cpp="c++17", scope="all")


def kinds(rid, src, e, rel="t.cpp", others=()):
    """규칙의 탐지 종류 목록: fix(고침) / hold(보류)"""
    d = V.make_doc(rel, src.encode("utf-8"))
    docs = [d] + [V.make_doc(r, c.encode("utf-8")) for r, c in others]
    keep = V._pkg_docs
    V._pkg_docs = lambda doc: docs
    try:
        return ["fix" if "after" in h else "hold" for h in V.rule_hits(R[rid], d, e)]
    finally:
        V._pkg_docs = keep


I = "struct I : std::iterator<std::forward_iterator_tag, int> { template<class T> int operator()(T); operator int(); struct Inner { void g(); }; int f(); };"
J = "template<int N> struct J : std::iterator<std::forward_iterator_tag, int> { int f(); };"
it = lambda src, others=(): kinds("R-T2-ITERATOR-BASE", src, e3, "h.h", others)
check("1: I::operator()<int>(int), I::operator decltype(0)() 의 본문이 iterator 를 쓰면 상속을 지우지 않고 보류(수동 검토)",
      it(I, [("m.cpp", "template<> int I::operator()<int>(int) { typedef iterator B; return 0; }\n")]) == ["hold"]
      and it(I, [("m.cpp", "I::operator decltype(0)() { iterator* p = 0; return 0; }\n")]) == ["hold"])
check("1: 풀지 못하는 연산자 정의(operator decltype(0))는 본문이 iterator 를 쓰지 않아도 보류. 단순한 정의만 있으면 바꿈",
      it(I, [("m.cpp", "I::operator decltype(0)() { return 0; }\n")]) == ["hold"]
      and it(I, [("m.cpp", "int I::f() { return 0; }\nI::operator int() { return 0; }\n")]) == ["fix"])
check("2: using Alias = I; / typedef I Alias2; 뒤 Alias::f() 정의가 iterator 를 쓰면 보류(별칭을 원래 클래스에 잇는다. 다른 파일의 별칭도)",
      it(I, [("a.h", "using Alias = I;\n"), ("m.cpp", '#include "a.h"\nint Alias::f() { iterator* p = 0; return 0; }\n')]) == ["hold"]
      and it(I, [("a.h", "typedef I Alias2;\n"), ("m.cpp", "int Alias2::f() { iterator* p = 0; return 0; }\n")]) == ["hold"])
check("3: C++20 분기의 J<[](){return 1;}()>::f() 가 iterator 를 쓰면 보류. 템플릿 인자 짝이 람다 본문의 ';' 를 건너뜀",
      it(J, [("m.cpp", "#if __cplusplus >= 202002L\ntemplate<> int J<[](){return 1;}()>::f() { typedef iterator B; return 0; }\n#endif\n")]) == ["hold"]
      and V._skip_targs("J<[](){return 1;}()>::f", 1) == 20)
check("4: 함수 본문 안 'IF_FAIL(x) throw(e);' 는 지우지 않고 보류, 함수 선언의 throw(int) 는 지움",
      kinds("R-T1-DYN-EXCEPT-REMOVE", "void h(int x)\n{\n    IF_FAIL(x) throw(e);\n}\nvoid g() throw(int);", e3) == ["hold", "fix"])
nf = apply("R-T1-NOT-FN", "auto it = std::find_if(a, b, std::not1(pred));", ea)
check("5: std::not1(pred) 를 not1 과 같이 부르는 람다로(술어 복사, argument_type 의 const 참조, const 호출). 없어진 어댑터와 함께면 보류",
      "[vu_pred_ = (pred)](const typename std::decay_t<decltype(pred)>::argument_type& vu_a_) -> bool { return !vu_pred_(vu_a_); }" in nf
      and "not_fn" not in nf and kinds("R-T1-NOT-FN", "x = std::not1(std::ptr_fun(f));", ea) == ["hold"])
check("6: std::make_pair<unsigned char,int>(257,0) -> std::pair<unsigned char, int>(257,0)(첫 값 1 유지). 사용자 make_pair<T> 는 지우지 않고 보류",
      apply("R-T2-MAKE-PAIR", "auto p = std::make_pair<unsigned char,int>(257,0);", ea) == "auto p = std::pair<unsigned char, int>(257,0);"
      and kinds("R-T2-MAKE-PAIR", "template<class T> std::pair<T,T> make_pair(T a);\nauto q = make_pair<int>(1);", ea) == ["hold"])
check("7: pair<int,int> p = make_pair(NULL,1) 은 그대로(정수), pair<char*,int> 면 nullptr, 받는 형식을 모르면 보류",
      kinds("R-T2-MAKE-PAIR-NULL", "std::pair<int,int> p = std::make_pair(NULL,1);", ea) == []
      and apply("R-T2-MAKE-PAIR-NULL", "std::pair<char*,int> p = std::make_pair(NULL,1);", ea) == "std::pair<char*,int> p = std::make_pair(nullptr,1);"
      and kinds("R-T2-MAKE-PAIR-NULL", "f(std::make_pair(NULL,1));", ea) == ["hold"])
check("8: 사용자가 정의한 getch() 는 _getch() 로 바꾸지 않고 수동 검토(R-T3-CRT-NONSTDC-HOLD). CRT 헤더가 없어도 보류, 있으면 바꿈",
      kinds("R-T1-CRT-NONSTDC", "#include <conio.h>\nint getch() { return 0; }\nint (*reader)() = getch;\nint x = getch();", ea) == []
      and len(kinds("R-T3-CRT-NONSTDC-HOLD", "#include <conio.h>\nint getch() { return 0; }\nint x = getch();", ea)) == 1
      and kinds("R-T1-CRT-NONSTDC", "int x = getch();", ea) == [] and kinds("R-T1-CRT-NONSTDC", "#include <conio.h>\nint x = getch();", ea) == ["fix"])
m9 = "class W : public CWnd { afx_msg void OnTimer(UINT n); void OnTimer(UINT n, int k); };\nvoid W::OnTimer(UINT n) {}\nvoid W::OnTimer(UINT n, int k) {}"
o9 = apply("R-T1-MFC-ONTIMER", m9, e1)
check("9: 인자가 둘인 OnTimer(UINT, int) 오버로드는 처리 함수가 아니라 그대로, 처리 함수 OnTimer(UINT) 만 선언·정의를 고침",
      "void OnTimer(UINT n, int k)" in o9 and "void W::OnTimer(UINT n, int k)" in o9 and o9.count("UINT_PTR") == 2)
s10 = 'int operator"" _tag(const char*, size_t);\n#if __cpp_user_defined_literals\nauto x = "ab"_tag;\n#endif\nconst char* f = "%"PRId64; auto y = "cd"s;'
check('10: 사용자 정의 리터럴 "ab"_tag 과 표준 "cd"s 는 그대로, 매크로 "%"PRId64 는 띄움, 확인 못 하는 "x"_unknown 은 보류',
      apply("R-T1-LITERAL-SPACE", s10, ea) == s10.replace('"%"PRId64', '"%" PRId64') and kinds("R-T1-LITERAL-SPACE", 'auto x = "ab"_unknown;', ea) == ["hold"])
check("11: ::std::uncaught_exception() 을 앞의 :: 까지 한 덩이로 바꾸되 (0.16.18) ::std:: 는 지킨다(지역 std 를 가리지 않게), 다른 이름공간의 x::std:: 는 그대로",
      apply("R-T1-UNCAUGHT-EXC", "bool b = ::std::uncaught_exception();", ea) == "bool b = (::std::uncaught_exceptions() > 0);"
      and apply("R-T1-UNCAUGHT-EXC", "bool b = x::std::uncaught_exception();", ea) == "bool b = x::std::uncaught_exception();")
check("12: struct reference {…} 같은 같은 이름의 직접 멤버가 있으면 typedef 를 더하지 않고 보류",
      kinds("R-T2-ITERATOR-BASE", "struct K : std::iterator<std::forward_iterator_tag, int> { struct reference { int x; }; };", e3) == ["hold"])
o13 = apply("R-T2-ITERATOR-BASE", "struct F : std::iterator<std::forward_iterator_tag, void(*)()> { int v; };", e3)
check("13: 값 형식이 함수 포인터(void(*)())면 using value_type = void(*)(); 와 value_type*, value_type& 로(잘못된 typedef 를 만들지 않음)",
      "using value_type = void(*)();" in o13 and "typedef value_type* pointer;" in o13 and "typedef value_type& reference;" in o13 and "void(*)()*" not in o13)
st = lambda t: V._def_scan(t, t.index(")"))[0]
check("14: 매개변수 뒤 긴 주석·공백(2000자)이 있어도 정의를 찾고, 공백 아닌 글자가 한도를 넘으면 정의 아님이 아니라 보류. 그 정의가 iterator 를 쓰면 보류",
      st("f(a)" + " " * 2000 + "{}") == "def" and st("f(a) " + "x " * 900 + "{}") == "unsure"
      and it(I, [("m.cpp", "int I::f()" + " " * 1500 + "{ iterator* p = 0; return 0; }\n")]) == ["hold"])
check("15: try 본문 뒤 긴 공백·주석 뒤의 catch 본문까지 모으고, catch 를 다 읽지 못하면 보류. 그 catch 가 iterator 를 쓰면 상속을 지우지 않음",
      len(V._def_scan("f(a) try { } " + " " * 900 + " catch (int) { y; }", 3)[1]) == 2 and st("f(a) try { } catch (int") == "unsure"
      and it(I, [("m.cpp", "int I::f() try { return 0; }" + " " * 500 + " catch (...) { typedef iterator B; return 1; }\n")]) == ["hold"])
check("덧: 중첩 클래스의 클래스 밖 정의(I::Inner::g)가 iterator 를 쓰면 보류",
      it(I, [("m.cpp", "void I::Inner::g() { iterator* p = 0; }\n")]) == ["hold"])

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
