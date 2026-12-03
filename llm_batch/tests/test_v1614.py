"""0.16.14: 2026-12-03 추가 개선 3건(예외 명세 안의 중괄호, operator()·멤버 템플릿 정의, 괄호 안 중괄호의 템플릿 인자)을 시험한다. 문서 85.
사용: python test_v1614.py <vupdate.py 가 있는 폴더> <작업 폴더>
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


check("판 0.16.14 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 14))
e1 = env(from_vs="2008", to_vs="2022")
e3 = env(from_vs="2015", to_vs="2022", to_cpp="c++17", scope="warn")
hold = lambda src: len(V.rule_hits(R["R-T3-MFC-SIG-CHECK"], V.make_doc("t.cpp", src.encode()), e1))

# 1. 예외 명세 안의 중괄호 초기화
m1 = "typedef UINT TimerId;\nclass W : public CWnd { afx_msg void OnTimer(UINT n); };\nvoid W::OnTimer(TimerId n) noexcept(noexcept(int{})) {}\n"
h = "struct HIt : std::iterator<std::forward_iterator_tag, int> { int get() const; };"
check("1: 'void W::OnTimer(TimerId n) noexcept(noexcept(int{})) {' 를 정의로 찾아 선언도 보류(수동 검토). iterator 의 같은 정의가 있으면 상속을 없애지 않음",
      apply("R-T1-MFC-ONTIMER", m1, e1) == m1 and hold(m1) >= 1
      and apply("R-T2-ITERATOR-BASE", h, e3, "h.h", [("m.cpp", "int HIt::get() const noexcept(noexcept(int{})) { return 0; }\n")]) == h)
st = lambda t: V._def_scan(t, t.index(")"))[0]
check("1: 정의 판정: noexcept(noexcept(int{})) 는 unsure, 짝이 깨진 예외 명세·본문도 none 이 아니라 unsure. 호출(f(a);)은 그대로 none",
      st("f(a) noexcept(noexcept(int{})) {}") == "unsure" and st("f(a) noexcept(noexcept(x {) {}") == "unsure" and st("f(a);") == "none"
      and st("f(a) const {}") == "def")

# 2. operator()() 와 멤버 템플릿 f<int>() 의 클래스 밖 정의
i2 = "struct I : std::iterator<std::forward_iterator_tag, int> { int operator()(); template<class T> int f(); operator const char*(); };"
check("2: I::operator()(), I::f<int>(), I::operator const char*() 의 본문이 iterator 를 쓰면 상속을 없애지 않음. 쓰지 않으면 바꿈",
      apply("R-T2-ITERATOR-BASE", i2, e3, "h.h", [("m.cpp", "int I::operator()() { typedef iterator B; return 0; }\n")]) == i2
      and apply("R-T2-ITERATOR-BASE", i2, e3, "h.h", [("m.cpp", "template<> int I::f<int>() { iterator* p = 0; return 0; }\n")]) == i2
      and apply("R-T2-ITERATOR-BASE", i2, e3, "h.h", [("m.cpp", "I::operator const char*() { iterator* p = 0; return 0; }\n")]) == i2
      and apply("R-T2-ITERATOR-BASE", i2, e3, "h.h", [("m.cpp", "int I::operator()() { return 0; }\ntemplate<> int I::f<int>() { return 0; }\n")]) != i2)

# 3. 괄호 안 중괄호가 든 템플릿 인자
i3 = "template<int N> struct I3 : std::iterator<std::forward_iterator_tag, int> { int f(); };"
check("3: I3<sizeof(int{})>::f() 의 iterator 사용을 찾아 상속을 없애지 않음. 쓰지 않으면 바꿈",
      apply("R-T2-ITERATOR-BASE", i3, e3, "h.h", [("m.cpp", "template<> int I3<sizeof(int{})>::f() { typedef iterator B; return 0; }\n")]) == i3
      and apply("R-T2-ITERATOR-BASE", i3, e3, "h.h", [("m.cpp", "template<> int I3<sizeof(int{})>::f() { return 0; }\n")]) != i3)
check("3: 템플릿 인자 짝(_skip_targs): 괄호 안 중괄호를 건너뜀, 꺾쇠 밖 중괄호는 실패. 짝을 못 찾고 '::' 가 이어지면 보류",
      V._skip_targs("I3<sizeof(int{})>::f", 2) == 17 and V._skip_targs("I3<x>{", 2) == 5 and V._skip_targs("I3 < a { b", 3) == -1
      and apply("R-T2-ITERATOR-BASE", i3, e3, "h.h", [("m.cpp", "template<> int I3<sizeof(int{)>::f() { return 0; }\n")]) == i3)

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
