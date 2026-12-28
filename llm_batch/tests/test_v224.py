"""0.22.4: sLLM 근거의 대상-함수 연결, 인자 형식 읽기, C2511 안내, '찾지 못함' 목록(문서 144).
사용: python test_v224.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A 대상 좌표: 규칙이 .cpp 앞쪽의 중복 정의(C2084)를 지워 줄이 밀려도, 대상은 원본에서 속한 함수의 선언·구현 대조와 이어진다
  B 인자 형식: 주석을 먼저 지운다(abc x/*=NULL*/ 는 abc). 이름을 생략한 선언, 초기화 목록도 가짜 차이를 만들지 않는다
  C C2511 안내: 헤더 선언이 있고 구현이 조각에 있으면 구현을 선언에 맞춘다. 선언·호출부를 바꿔야만 풀릴 때만 HOLD
  D '찾지 못함' 목록에 대상 함수의 인자 이름을 넣지 않는다. 밖에 정의가 있어야 하는 이름은 전처럼 적는다
sLLM·cl 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import io, os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
src = io.open(os.path.join(here, "test_v212.py"), encoding="utf-8").read()      # 모의 sLLM·모의 cl 과 실행 틀은 test_v212 의 것을 쓴다
exec(compile(src[:src.index("# ================================================================ A. 항목 1")], "test_v212(틀)", "exec"))
has = lambda n: hasattr(V, n)                                                    # 옛 판에는 없는 함수가 있다

# ================================================================ B. 인자 형식
pt = V._param_types
check("B1. abc x=NULL 과 abc x/*=NULL*/ 가 같은 형식(abc)으로 읽힘", pt("void f(abc x=NULL)") == pt("void f(abc x/*=NULL*/)") == ["abc"])
check("B2. 주석 안의 쉼표·등호·별표와 줄 주석도 형식에 섞이지 않음",
      pt("void f(abc x /* = NULL, *p */, int n)") == ["abc", "int"] and pt("void f(abc x, // a=1, *b\n int n)") == ["abc", "int"])
check("B3. 진짜 포인터는 그대로 포인터(abc* 와 abc 는 다름)", pt("void f(abc* x/*=NULL*/)") == ["abc *"] != pt("void f(abc x)"))
check("B4. 헤더에서 이름을 생략한 인자도 구현과 같은 형식(ns::T*, long long, unsigned long)",
      pt("void f(ns::T*, long long, unsigned long)") == pt("void f(ns::T* p, long long n, unsigned long k)"))
check("B5. 생성자의 초기화 목록은 인자가 아님", pt("C::C(int a) : m_a(a), m_b(0)") == ["int"])
check("B6. 글자 상수의 쉼표에서 나누지 않음", pt("void f(char c = ',', int n)") == ["char", "int"])


class D_:                                                                        # 함수 정의 한 행을 흉내 낸 문서
    text = "void f(abc x/*=NULL*/, int n/*=0*/, int k)\n{\n}\n"


F_ = {"sig_start": 0, "body_start": D_.text.index("{")}
check("B7. 인자 이름과 인자 수도 주석의 '=' 에 속지 않음(이름 x·n·k, 3개 모두 필요)", V._fn_param_names(D_, F_) == ["x", "n", "k"] and V._fn_param_range(D_, F_) == (3, 3))

# ================================================================ A. 대상 좌표(신고된 꼴)
# 헤더에 본문이 있는 생성자·소멸자가 .cpp 앞쪽에도 있어 규칙이 지운다. 그 뒤로 줄이 밀려, 수정 후 Handler 의 줄이 원본의 Purge 범위에 든다
H_Q = ("#pragma once\nstruct MSG_T { int nType; };\ntypedef void* abc;\nclass CQueue\n{\npublic:\n    CQueue()\n    {\n        m_n = 0;\n        m_k = 0;\n        m_z = 0;\n    }\n"
       "    ~CQueue()\n    {\n        m_n = 0;\n        m_k = 0;\n        m_z = 0;\n    }\n    int Purge(int nKind, abc pFilter = NULL);\n"
       "    int Handler(int nMessageNo, MSG_T* pMsg, int nFlag);\n    int m_n, m_k, m_z;\n};\n")
CTOR = "CQueue::CQueue()\n{\n    m_n = 0;\n    m_k = 0;\n    m_z = 0;\n}\nCQueue::~CQueue()\n{\n    m_n = 0;\n    m_k = 0;\n    m_z = 0;\n}\n"
PURGE = "int CQueue::Purge(int nKind, abc pFilter/*=NULL*/)\n{\n    int r = nKind;\n    r += m_n;\n    r += m_k;\n    r += m_z;\n    r += 1;\n    r += 2;\n    r += 3;\n    r += 4;\n    r += 5;\n    if (pFilter == NULL)\n        r = 0;\n    return r;\n}\n"
HEAD = "int CQueue::Handler(int MessageNo, MSG_T* handler)"
S_Q = '#include "../Inc/q.h"\n' + CTOR + PURGE + HEAD + "\n{\n    return MessageNo + handler->nType;\n}\n"
FQ = {"Inc/q.h": H_Q, "Src/q.cpp": S_Q}
L0 = S_Q.split("\n").index(HEAD) + 1                                             # Handler 의 원본 줄
FIX_Q = blk(HEAD, "int CQueue::Handler(int MessageNo, MSG_T* handler, int nFlag)")


def tab_q(path, ls):
    """모의 cl: 중복 정의 둘(C2084)과 Handler 의 C2511"""
    out = []
    for k, l in enumerate(ls, 1):
        if path.endswith("Src/q.cpp") and l == "CQueue::CQueue()":
            out.append((k, "C2084", "'CQueue::CQueue(void)' 함수에 이미 본문이 있습니다."))
        if path.endswith("Src/q.cpp") and l == "CQueue::~CQueue()":
            out.append((k, "C2084", "'CQueue::~CQueue(void)' 함수에 이미 본문이 있습니다."))
        if path.endswith("Src/q.cpp") and l == HEAD:
            out.append((k, "C2511", "'int CQueue::Handler(int,MSG_T *)': 오버로드된 멤버 함수가 'CQueue'에 없습니다."))
    return out


HOLD_Q = "HOLD: [범위밖] 헤더 q.h 의 Handler 선언은 인자가 3개인데 구현은 2개다. MessageNo, handler 의 선언을 헤더에서 고쳐야 한다"
rq = full("q1", FQ, answer=lambda n, u: HOLD_Q if n == 1 else FIX_Q, cl=lines_cl(tab_q))
p1 = rq["prompts"][0] if rq["prompts"] else ""
p2 = rq["prompts"][1] if len(rq["prompts"]) > 1 else ""
code1 = p1.split("-----BEGIN CODE-----")[-1]
print("  A:", len(rq["prompts"]), {k: v[0] for k, v in st_of(rq, "").items()}, [l[:150] for l in p1.split("\n") if "대조(" in l], re.findall(r"원본 \d+~\d+줄", p1), L0)
check("A0. 시험의 전제: 규칙이 앞의 두 정의를 지워 조각에 없고, Handler 는 대상으로 나옴", "CQueue::~CQueue()" not in code1 and HEAD in code1 and p1.count(HEAD) >= 1)
check("A1. 처음 물음의 선언·구현 대조가 Handler 에 이어짐(선언 q.h:20, 원본 줄 %d)" % L0,
      "선언·구현 대조(CQueue::Handler)" in p1 and "Inc/q.h:20" in p1 and "Src/q.cpp:%d" % L0 in p1)
check("A2. 관계없는 Purge 의 대조가 붙지 않고, 'abc *' 라는 가짜 형식이 물음 어디에도 없음", all("대조(CQueue::Purge)" not in u and "시그니처(CQueue::Purge)" not in u and "abc *" not in u for u in rq["prompts"]))
check("A3. 대조가 진짜 차이를 적음: 선언 (int, MSG_T *, int) / 구현 (int, MSG_T *)", "인자 형식 다름: 선언 (int, MSG_T *, int) / 구현 (int, MSG_T *)" in p1)
check("A4. 범위 밖 보류 뒤 다시 묻는 물음의 확인 사실도 Handler 의 것(원본 줄 %d 과 조각의 줄을 함께 적음)" % L0,
      "대상 줄 %d(원본 줄. 코드 조각의 " % L0 in p2 and "(CQueue::Handler)" in p2 and "구현을 선언에 맞추는 길이 있을 수 있다" in p2)
check("A5. 고친 답을 받아 구현이 헤더의 세 인자 선언과 같아지고 헤더는 그대로",
      st_of(rq, "BUILD-ERR").get(("Src/q.cpp", L0), ("",))[0] == "fixed" and "MSG_T* handler, int nFlag)" in rq["changed"]["Src/q.cpp"] and rq["changed"]["Inc/q.h"] == H_Q)
m = re.search(r"원본 (\d+)~(\d+)줄", p1)
check("A6. 조각 머리의 '원본 N~M줄' 이 수정 후 줄이 아니라 원본 줄(대상 줄 %d 을 포함하고 끝은 원본의 끝)" % L0, m and int(m.group(1)) <= L0 <= int(m.group(2)) and int(m.group(2)) >= S_Q.count("\n"))
# 줄이 밀리지 않으면 전과 같음
rs = full("q2", {"Inc/q.h": H_Q, "Src/q.cpp": S_Q.replace(CTOR, "")}, answer=lambda n, u: FIX_Q, cl=lines_cl(tab_q))
check("A7. 앞에서 지운 것이 없으면 전처럼 이어지고 고침", "대조(CQueue::Handler)" in rs["prompts"][0] and len(rs["prompts"]) == 1 and "int nFlag)" in rs["changed"]["Src/q.cpp"])
# 규칙이 줄을 지운 뒤의 부르는 곳 근거: 대상 줄이 속한 함수의 부르는 곳을 준다
H_G = H_Q.replace("    int Handler(", "    void Read(char* pBuf);\n    void Run();\n    int Handler(")
S_G = ('#include "../Inc/q.h"\n#include <stdio.h>\n' + CTOR + PURGE + "void CQueue::Read(char* pBuf)\n{\n    gets(pBuf);\n}\n"
       "void CQueue::Run()\n{\n    char line[80];\n    Read(line);\n}\n")
rg = full("q3", {"Inc/q.h": H_G, "Src/q.cpp": S_G}, answer=lambda n, u: "HOLD: [근거부족] pBuf 의 크기", cl=lines_cl(tab_q))
g1 = next((u for u in rg["prompts"] if "gets(pBuf)" in u), "")
check("A8. 줄이 밀려도 대상 함수(Read)를 부르는 곳과 버퍼 크기(line[80])를 처음 물음에 줌", "이 함수(CQueue::Read)를 부르는 곳 Src/q.cpp" in g1 and "char line[80]" in g1)

# ================================================================ D. 찾지 못함
nf = [l for u in rq["prompts"] for l in u.split("\n") if "[찾지 못함]" in l]
print("  D:", [x[:120] for x in nf])
check("D1. 인자 이름(MessageNo, handler)이 '찾지 못함' 에 나오지 않음", not any(re.search(r"\b(?:MessageNo|handler)\b", x) for x in nf))
S_N = S_Q.replace(CTOR, "").replace("return MessageNo + handler->nType;", "return MessageNo + EXT_LIMIT_V;")
rn = full("q4", {"Inc/q.h": H_Q, "Src/q.cpp": S_N}, answer=lambda n, u: ("HOLD: [근거부족] EXT_LIMIT_V 와 MessageNo, CQueue 의 정의" if n == 1 else FIX_Q), cl=lines_cl(tab_q))
nn = [l for u in rn["prompts"] for l in u.split("\n") if "[찾지 못함]" in l]
print("  D2:", [x[:100] for x in nn])
check("D2. 밖에 정의가 있어야 하는 이름(매크로 EXT_LIMIT_V)은 전처럼 '찾지 못함' 에 적고 인자 이름은 뺌", any("EXT_LIMIT_V" in x for x in nn) and not any("MessageNo" in x for x in nn))

# ================================================================ C. C2511 안내
g = V._BUILD_LLM_ERR["C2511"]
rg_ = next(r for r in V.RULES if r["id"] == "R-T3-BUILD-ERR")["guidance"]
check("C1. C2511 안내: 헤더는 바꾸지 말고 이 파일의 구현을 선언과 정확히 일치시킨다. 선언·호출부를 바꿔야만 풀릴 때만 HOLD",
      "헤더는 바꾸지 말고" in g and "구현 시그니처" in g and "정확히 일치" in g and "바꿔야만 풀릴 때만 HOLD: [범위밖]" in g and "맞출 곳이 다른 파일" not in g)
check("C2. 빌드 오류 규칙의 공통 지침도 구현 머리를 헤더 선언에 맞추는 것은 인터페이스 변경이 아니라고 적음", "인터페이스 변경이 아니므로 고친다" in rg_ and "HOLD: [범위밖]" in rg_)
check("C3. 그 안내가 실제 물음에 들어감", "헤더는 바꾸지 말고" in p1 and "인터페이스 변경이 아니므로 고친다" in p1)

srv.shutdown()
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("  [%s] %s" % ("통과" if ok else "실패", n))
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
