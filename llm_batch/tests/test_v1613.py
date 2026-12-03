"""0.16.13: 2026-12-03 추가 개선 3건({} 기본 인자, 괄호가 든 템플릿 인자, MFC 주 템플릿과 특수화)을 시험한다. 문서 84.
사용: python test_v1613.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


check("판 0.16.13 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 13))
e1 = env(from_vs="2008", to_vs="2022")
e3 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
hold = lambda src: len(V.rule_hits(R["R-T3-MFC-SIG-CHECK"], V.make_doc("t.cpp", src.encode()), e1))

# 1. {} 기본 인자가 있는 정의
m1 = "typedef UINT TimerId;\nclass W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::OnTimer(TimerId n = TimerId{}) {}\n"   # (0.16.15) 처리 함수는 인자 1개
m1b = "class W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::OnTimer(UINT n = UINT{1}) {}\n"
check("1: MFC 정의 'void W::OnTimer(TimerId n, Opt o = {}) {' 를 정의로 찾아 짝이 어긋나니 선언도 보류(수동 검토). 꼴이 맞으면({} 기본 인자 있어도) 둘 다 고침",
      apply("R-T1-MFC-ONTIMER", m1, e1) == m1 and hold(m1) >= 1 and apply("R-T1-MFC-ONTIMER", m1b, e1).count("UINT_PTR") == 2)
h = "struct HIt : std::iterator<std::forward_iterator_tag, int> { int get(Opt o) const; };"
check("1: iterator 의 클래스 밖 정의 'int HIt::get(Opt o = {}) const { iterator* p; }' 를 찾아 상속을 없애지 않음",
      apply("R-T2-ITERATOR-BASE", h, e3, "h.h", [("m.cpp", "int HIt::get(Opt o = {}) const { iterator* p = 0; return 0; }\n")]) == h)
check("1: 인자 목록 짝(_param_close): {} 기본 인자·Foo{1} 을 건너뜀, 짝이 없으면 -1",
      V._param_close("f(UINT n, Foo f = {}, Bar b = Bar{1}) {", 1) == 36 and V._param_close("f(UINT n, Foo f = { 1 ) {", 1) == -1)

# 2. 괄호가 든 템플릿 인자
i2 = "template<int N> struct I : std::iterator<std::forward_iterator_tag, int> { int f(); };"
check("2: I<sizeof(int)>::f(), I<(3>1)>::f() 의 iterator 사용을 찾아 상속을 없애지 않음. 쓰지 않으면 바꿈",
      apply("R-T2-ITERATOR-BASE", i2, e3, "h.h", [("m.cpp", "template<> int I<sizeof(int)>::f() { typedef iterator B; return 0; }\n")]) == i2
      and apply("R-T2-ITERATOR-BASE", i2, e3, "h.h", [("m.cpp", "template<> int I<(3>1)>::f() { typedef iterator B; return 0; }\n")]) == i2
      and apply("R-T2-ITERATOR-BASE", i2, e3, "h.h", [("m.cpp", "template<> int I<sizeof(int)>::f() { return 0; }\n")]) != i2)
check("2: 템플릿 인자 짝(_skip_targs)과 한정자 정리(_strip_targs): 괄호가 들어도",
      V._skip_targs("I<sizeof(int)>::f", 1) == 14 and V._skip_targs("I<(3>1)>::f", 1) == 8 and V._strip_targs("I<sizeof(int)>") == "I")

# 3. MFC 주 템플릿과 비 MFC 전체 특수화
m3 = ("template<class T> class CW : public CWnd { afx_msg void OnTimer(UINT n); };\ntemplate<> class CW<int> { public: void OnTimer(UINT n); };\n"
      "template<class T> void CW<T>::OnTimer(UINT n) {}\nvoid CW<int>::OnTimer(UINT n) {}\n")
m3b = "template<class T> class CW : public CWnd { afx_msg void OnTimer(UINT n); };\ntemplate<class T> void CW<T>::OnTimer(UINT n) {}\ntemplate<> void CW<int>::OnTimer(UINT n) {}\n"
m3c = "template<class T> class CW : public CWnd { afx_msg void OnTimer(UINT n); };\ntemplate<class T> void CW<T>::OnTimer(UINT n) {}\n"
check("3: 비 MFC 전체 특수화(class CW<int>)가 있으면 특수화의 정의 CW<int>::OnTimer 를 주 템플릿(MFC)의 것으로 고치지 않고 관련 변경을 모두 보류(수동 검토)",
      apply("R-T1-MFC-ONTIMER", m3, e1) == m3 and hold(m3) >= 2)
check("3: 멤버의 명시적 특수화(template<> void CW<int>::OnTimer)도 보류. 주 템플릿만 있으면 선언과 정의를 함께 고침",
      apply("R-T1-MFC-ONTIMER", m3b, e1) == m3b and hold(m3b) >= 1 and apply("R-T1-MFC-ONTIMER", m3c, e1).count("UINT_PTR") == 2)
c = "template<class T, int N = 3> void CW<T, N>::f() {}"
c2 = "void CW<int>::f() {}"
check("3: 한정자 구분(_targ_kind): template<class T, int N> … CW<T, N>:: 는 주 템플릿, CW<int>:: 는 특수화",
      V._targ_kind(c, 0, c.index("CW"), "CW<T, N>") == "primary" and V._targ_kind(c2, 0, c2.index("CW"), "CW<int>") == "spec")

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
