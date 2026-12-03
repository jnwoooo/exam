"""0.16.12: 2026-12-03 중첩 noexcept·decltype 정의 보류와 템플릿 클래스의 클래스 밖 멤버 정의를 시험한다. 문서 83.
사용: python test_v1612.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


check("판 0.16.12 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 12))
e1 = env(from_vs="2008", to_vs="2022")
e3 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
hold = lambda src: len(V.rule_hits(R["R-T3-MFC-SIG-CHECK"], V.make_doc("t.cpp", src.encode()), e1))

# 1. MFC 정의에 중첩 noexcept, 인자는 별칭(TimerId = UINT)
m1 = "typedef UINT TimerId;\nclass W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::OnTimer(TimerId n) noexcept(noexcept(probe())) {}\n"
check("1: MFC 정의가 'void W::OnTimer(TimerId n) noexcept(noexcept(probe())) {' 면 선언도 고치지 않고 수동 검토(R-T3-MFC-SIG-CHECK)",
      apply("R-T1-MFC-ONTIMER", m1, e1) == m1 and hold(m1) >= 1)
m1b = "class W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::OnTimer(UINT n) noexcept(noexcept(probe())) {}\n"
check("1: 인자가 꼴에 맞아도 정의 뒤(중첩 noexcept)를 다 풀지 못하면 보류", apply("R-T1-MFC-ONTIMER", m1b, e1) == m1b and hold(m1b) >= 1)

# 2·3. iterator 클래스 밖 정의의 중첩 noexcept, -> decltype(0)
h = "struct HIt : std::iterator<std::forward_iterator_tag, int> { int get() const; };"
n2 = ("m.cpp", '#include "h.h"\nint HIt::get() const noexcept(noexcept(probe())) { return 0; }\n')
n3 = ("m.cpp", '#include "h.h"\nauto HIt::get() const -> decltype(0) { return 0; }\n')
ok = ("m.cpp", '#include "h.h"\nint HIt::get() const noexcept { return 0; }\n')
check("2·3: iterator 의 클래스 밖 정의에 중첩 noexcept 나 '-> decltype(0)' 가 있으면 상속을 없애지 않음(수동 검토 짝 R-T3-STD17-DEPRECATED-FIX 가 남음). 단순한 noexcept 면 바꿈",
      apply("R-T2-ITERATOR-BASE", h, e3, "h.h", [n2]) == h and apply("R-T2-ITERATOR-BASE", h, e3, "h.h", [n3]) == h
      and apply("R-T2-ITERATOR-BASE", h, e3, "h.h", [ok]) != h)

# 정의 판정(_def_scan)
st = lambda t: V._def_scan(t, t.index(")"))[0]
check("정의 판정: noexcept(noexcept(…))·-> decltype(…)·매크로는 unsure, noexcept·throw()·-> int·try/catch·초기화 목록은 def, 호출·= default 는 none",
      st("f(a) noexcept(noexcept(probe())) {}") == "unsure" and st("f(a) -> decltype(0) {}") == "unsure" and st("f(a) MY_NOTHROW {}") == "unsure"
      and st("f(a) const noexcept {}") == "def" and st("f(a) throw() {}") == "def" and st("f(a) -> int {}") == "def"
      and st("f(a) try { } catch (...) { }") == "def" and st("f(a) : b(1), m{2} { }") == "def"
      and st("f(a);") == "none" and st("f(a) = default;") == "none" and st("f(a) + 1;") == "none")

# 4. 템플릿 클래스의 클래스 밖 멤버 정의(W<TAG>::, W<TAG, ...>::)
t1 = "template<class TAG> struct W : std::iterator<std::forward_iterator_tag, TAG> { int get() const; };"
t2 = "template<class TAG, class X> struct W2 : std::iterator<std::forward_iterator_tag, TAG> { int get() const; };"
check("4: 템플릿 iterator 클래스의 클래스 밖 정의 W<TAG>::get, W2<TAG, std::pair<X, X>>::get 의 iterator 사용을 찾아 상속을 없애지 않음",
      apply("R-T2-ITERATOR-BASE", t1, e3, "h.h", [("m.cpp", "template<class TAG> int W<TAG>::get() const { iterator* p = 0; return 0; }\n")]) == t1
      and apply("R-T2-ITERATOR-BASE", t2, e3, "h.h", [("m.cpp", "template<class TAG, class X> int W2<TAG, std::pair<X, X>>::get() const { typedef iterator B; return 0; }\n")]) == t2)
mt = "template<class T> class CWinT : public CWnd { afx_msg UINT OnNcHitTest(CPoint p); afx_msg void OnTimer(UINT n); };\ntemplate<class T> UINT CWinT<T>::OnNcHitTest(CPoint p) { return 0; }\ntemplate<class T> void CWinT<T>::OnTimer(UINT n) {}\n"
o4 = apply("R-T1-MFC-ONTIMER", apply("R-T1-MFC-NCHITTEST", mt, e1), e1)
mt2 = "typedef UINT TimerId;\ntemplate<class T> class CWinT : public CWnd { afx_msg void OnTimer(UINT n); };\ntemplate<class T> void CWinT<T>::OnTimer(TimerId n) {}\n"
mt3 = "template<int N> class CW : public CWnd { afx_msg void OnTimer(UINT n); };\ntemplate<> void CW<(3>1)>::OnTimer(UINT n) {}\n"
check("4: MFC 템플릿 클래스의 정의 CWinT<T>::OnNcHitTest·OnTimer 를 선언과 함께 고침. 별칭 인자 정의면 보류, 한정자를 읽지 못하는 정의(CW<(3>1)>::)가 있으면 보류",
      o4.count("LRESULT") == 2 and o4.count("UINT_PTR n") == 2 and apply("R-T1-MFC-ONTIMER", mt2, e1) == mt2
      and apply("R-T1-MFC-ONTIMER", mt3, e1) == mt3 and hold(mt3) >= 1)
check("4: 한정자 읽기(_strip_targs): NS::W<T, X<Y>> -> NS::W", V._strip_targs("NS::W<T, X<Y>>") == "NS::W")

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
