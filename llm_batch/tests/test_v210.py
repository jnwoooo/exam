"""0.21.0: 기계적 변경의 경계값, sLLM 응답의 보류·범위 처리, 물음에 붙는 근거(문서 135).
사용: python test_v210.py <vupdate.py 가 있는 폴더> <작업 폴더>

  M 기계적 변경(보안 CRT, 이름 치환): static 배열, 겹치는 복사, 크기를 안 적은 배열, 중괄호 없는 반복, 8진수·접미사 상수,
    #ifdef 로 갈리는 크기 매크로, NUL 글자가 든 상수, 조건식 원본, 선언 자리, 클래스 멤버와 같은 이름, 별칭이 가려지는 경우,
    내보낸 함수의 인자, MFC 헤더로 닿는 CRT 헤더. 넘침·겹침 의심은 단계와 관계없이 줄 단위 수동 검토
  R 응답 처리: 보류 사유를 대상마다 나눔, 사유 없는 대상·빠뜨린 대상만 다시 물음, 지우기만 한 블록·관계없는 줄을 바꾼 블록·
    보안 함수 말고 다른 글을 바꾼 블록은 받지 않음, 한 줄 여러 호출의 이슈별 판정, 컴파일 오류를 다른 줄에서 고친 수정의 재컴파일 확인
  E 근거: 선언 위치, 본문 없는 함수 선언, '찾지 못함'에서 지침·명세의 이름 제외, 대상 줄마다 이름 상한, 부르는 곳을 처음 물음에
sLLM·cl 은 흉내 낸다. 실제 gemma4·cl 로는 확인하지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'                          # 단계가 끝난 뒤에도 결과 폴더를 읽는다
import json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []                                                     # (이름, 통과)


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def fn(name):
    """vupdate 의 함수(옛 판에 없으면 None 을 돌려주는 함수: 시험이 멈추지 않고 실패로 적히게)"""
    return getattr(V, name, None) or (lambda *a, **k: None)


def put(root, rel, text):
    """패키지에 파일 하나를 CP949·CRLF 로 쓴다"""
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    V.write_bytes(p, text.replace("\n", "\r\n").encode("cp949"))


def vcp(*srcs):
    """소스 목록을 싣는 .vcproj 글"""
    return ('<?xml version="1.0"?><VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="P"><Configurations>'
            '<Configuration Name="Release|Win32" CharacterSet="2"><Tool Name="VCCLCompilerTool" RuntimeLibrary="2"/></Configuration></Configurations>'
            '<Files>%s</Files></VisualStudioProject>' % "".join('<File RelativePath="..\\%s"/>' % x.replace("/", "\\") for x in srcs))


STATE = {"answer": None, "seen": []}


class Srv(BaseHTTPRequestHandler):
    """모의 sLLM: STATE['answer'](물음 글) 의 답"""
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
        user = body["messages"][-1]["content"]
        if user == getattr(V, "LLM_PING_USER", None):
            out = "OK"
        else:
            STATE["seen"].append(user)
            out = STATE["answer"](user) if STATE["answer"] else "NO_CHANGE"
        data = json.dumps({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        data = json.dumps({"data": [{"id": "mock"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), Srv)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/v1" % srv.server_address[1]
sp = os.path.join(work, "server.json")
with open(sp, "w", encoding="utf-8") as fh:
    json.dump({"limits": {"llm_gate": False}}, fh)


def _task_notes(st):
    """sLLM 작업의 결과 메모 목록(작업 표의 메모 열. 표나 열이 없으면 빈 목록)"""
    out = []
    for tb, col in (("tasks", "note"), ("llm_calls", "note")):
        try:
            out += [str(r[col] or "") for r in st.q("SELECT %s FROM %s ORDER BY id" % (col, tb))]
        except Exception:
            continue
    return out


def full(tag, files, answer=None, **kw):
    """파일 묶음으로 패키지를 만들어 끝까지 돌린 결과: 이슈, sLLM 수정 메모, 바뀐 파일, 물음"""
    pkg = os.path.join(work, tag + "_pkg")
    for rel, text in files.items():
        put(pkg, rel, text)
    V.write_bytes(os.path.join(pkg, "Proj", "P.vcproj"), vcp(*[r for r in files if r.lower().endswith((".cpp", ".c"))]).encode("cp949"))
    STATE["answer"], STATE["seen"] = answer, []
    base = dict(to_cpp="c++17", server_config=sp)
    if answer is None:
        base["no_llm"] = True
    base.update(kw)
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, url, **base))
    res = {}
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res["issues"] = [dict(r) for r in st.q("SELECT id, path, line, rule_id, status, detail, note FROM issues ORDER BY path, line, id")]
        res["enotes"] = [str(r["note"] or "") for r in st.q("SELECT note FROM edits WHERE origin='llm' ORDER BY id")]
        res["tasknotes"] = _task_notes(st)
        run_dir = ctx.run_dir
    finally:
        ctx.store.close()
        V._SINK.close()
    res["changed"] = {}
    for rel in files:
        p = os.path.join(run_dir, "out", "changed", *rel.split("/"))
        res["changed"][rel] = open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else files[rel]
    res["prompts"] = list(STATE["seen"])
    return res


def line_of(res, rel, tag):
    """바뀐 파일에서 tag 가 든 첫 줄(없으면 빈 글)"""
    return next((l for l in res["changed"][rel].split("\n") if tag in l), "")


def notes(res, line, rule=""):
    """그 줄의 수동 검토 메모 목록"""
    return [i["note"] or "" for i in res["issues"] if i["line"] == line and i["status"] == "manual" and rule in i["rule_id"]]


def blk(a, b):
    """수정 블록 하나"""
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE\n" % (a, b)


# ---------------------------------------------------------------- M. 기계적 변경의 경계값(함수 단위)
ov = fn("_scrt_overlap")
check("M1. 겹침 판정: 목적지가 원본 인자에 포인터로 들어가면 겹침(s + 1, &s[2], this->s, 함수에 넘김)",
      all(ov(d, r) for d, r in (("s", ["s + 1"]), ("s", ['"%s"', "s"]), ("s", ["&s[2]"]), ("this->s", ["s + 1"]), ("a.f", ["a.f"]),
                                ("buf + 4", ["buf"]), ("s", ['"%s"', "GetName(s)"]), ("rows[i]", ["rows[i]"]))))
check("M2. 겹침이 아닌 것: 문자열 상수 안의 같은 글, strlen·sizeof·atoi 의 인자, 글자 하나 읽기 s[0], 다른 객체의 같은 이름 필드",
      not any(ov(d, r) for d, r in (("s", ['"%d"', "(int)strlen(s)"]), ("s", ['"s %d"', "n"]), ("s", ['"%c"', "s[0]"]), ("s", ["p->s"]),
                                    ("a.f", ["b.f"]), ("s", ['"%d"', "atoi(s) + 1"]), ("s", ["s2"]), ("rows[i]", ["rows[i + 1]"]),
                                    ("s", ['"%d"', "sizeof(s)"]))))
ci = fn("_c_int")
check("M3. C 의 정수 상수: 010 은 8(8진수), 0x10 은 16, 10UL 은 10, 089 는 읽지 않음", (ci("010"), ci("0x10"), ci("10UL"), ci("089"), ci("0")) == (8, 16, 10, None, 0))


class _D(object):
    """크기 식 시험용 문서(이 파일의 #define 만 본다)"""
    code = "#define N 5\n"


sz = V._scrt_size
check("M4. 배열 크기 식: 접미사(10U)·8진수(010)·16진수를 C 와 같이 읽고, 나눗셈은 0 쪽으로 버림(20 - (N-10)/2 = 22)",
      (sz("10U", _D()), sz("010", _D()), sz("0x10", _D()), sz("20 - (N-10)/2", _D()), sz("(8)/3", _D()), sz("1<<4", _D())) == (10, 8, 16, 22, 2, None))
cs = fn("_lit_cstr")
check("M5. 문자열 상수의 C 문자열 길이: 처음 NUL 글자(\\0, \\x00) 앞까지. \\012(줄 바꿈)는 NUL 이 아님",
      cs(["ab\\0cdefgh"]) == ["ab"] and cs(["ab\\012cd"]) == ["ab\\012cd"] and cs(["a", "b\\x00", "c"]) == ["a", "b"])
check("M6. 한글 상수의 바이트: cp949 원본은 2바이트로 확정, UTF-8 원본은 하한 2·상한 3(실행 문자 집합이 달라질 수 있다)",
      V._lit_min_len(["가나다"], "cp949", False) == 6 and V._lit_max_len(["가나다"], "cp949", False) == 6
      and V._lit_min_len(["가나다"], "utf-8", False) == 6 and V._lit_max_len(["가나다"], "utf-8", False) == 9)
tp, up = fn("_tern_parts"), fn("_unparen")
check("M7. 조건식의 두 갈래와 바깥 괄호: f ? \"ab\" : \"abcd\", (\"abc\")", tp('f ? "ab" : "abcd"') == ('"ab"', '"abcd"') and tp("a::b") is None
      and up('(("abc"))') == '"abc"' and up("(a) + (b)") == "(a) + (b)")
mn, mx, _w = V._scrt_need("strcpy", ['f ? "ab" : "abcd"'], "cp949")
check("M8. strcpy 의 원본이 리터럴 둘의 조건식이면 긴 쪽(4바이트)을 상한으로 센다", mx == 4)

# ---------------------------------------------------------------- M. 파이프라인(2단계 규칙)
SRC_M = r'''#include <stdio.h>
#include <string.h>
#define NOCT 010
#ifdef BIG
#define VLEN 64
#else
#define VLEN SMALL_LEN
#endif
#define SMALL_LEN 4
void M01() { static char s1[16] = "ab"; strcat(s1, "cd"); }
void M02() { char s2[16] = "abcdef"; strcpy(s2, s2 + 1); }
void M03() { char n5[32] = "x"; sprintf(n5, "%s", n5); }
void M04() { char n6[32] = "x"; sprintf(n6, "%d", (int)strlen(n6)); }
void M05() { char a[] = "hello"; strcpy(a, "abc"); }
void M06() { char b[] = "hi"; strcpy(b, "abcdef"); }
void M07() { char n4[2]; strcpy(n4, "abcdef"); }
void M08() { static char st[16]; strcpy(st, "abc"); strcat(st, "def"); }
void M09() { char a[8] = "a"; int i; for (i = 0; i < 3; i++) strcat(a, "ab"); }
void M10() { char a[NOCT]; strcpy(a, "123456789"); }
void M11() { char a[10U]; strcpy(a, "123456789"); }
void M12() { char v[VLEN]; strcpy(v, "abcdefg"); }
void M13() { char a[4]; strcpy(a, "ab\0cdefgh"); }
void M14(int f) { char a[8]; strcpy(a, f ? "ab" : "abcd"); }
void M15() { char a[4]; (void)strcpy(a, "abc"); }
void M16() { char a[4]; strcpy(a, ("abc")); }
void M17(int n) { auto char t[12]; sprintf(t, "%d", n); }
void M18() { char a[8]; strcpy(a, "x"); strcpy(a, "y"); char b[4]; strcpy(b, "abcd"); }
void M19() { char buf[16]; char* p = buf; { char buf[4]; buf[0] = 0; strcpy(p, "abcdefg"); } }
void M20() { char buf[16]; char* p = buf; strcpy(p, "abc"); }
'''
r2 = full("m2", {"Src/m.cpp": SRC_M}, compat_llm=2)
got = {k: line_of(r2, "Src/m.cpp", "void %s(" % k) for k in ("M%02d" % n for n in range(1, 21))}
print("  2단계 변환:", {k: ("_s(" in v) for k, v in got.items()})
check("M9. static 지역 배열의 strcat 은 바꾸지 않음(선언의 초기값은 지금 길이가 아니다). 새로 쓴 뒤(strcpy) 붙이는 것은 바꿈",
      "strcat(s1," in got["M01"] and "strcpy_s(st, sizeof(st)" in got["M08"] and "strcat_s(st, sizeof(st)" in got["M08"])
check("M10. 목적지가 원본에도 들어가는 복사·서식은 바꾸지 않고 '원래 코드 결함 의심'으로 줄 단위 수동 검토. strlen 으로 값만 읽는 것은 바꿈",
      "strcpy(s2, s2 + 1)" in got["M02"] and "sprintf(n5," in got["M03"] and "sprintf_s(n6, sizeof(n6)" in got["M04"]
      and any("원래 코드 결함 의심" in n and "s2 + 1" in n for n in notes(r2, 11, "CRT-SECURE-LOCAL"))
      and any("원래 코드 결함 의심" in n for n in notes(r2, 12, "CRT-SECURE-LOCAL")))
check("M11. 크기를 안 적은 배열은 초기화 글 + NUL 로 크기를 센다: 들어가면 바꾸고, 넘치면 넘침 의심(3바이트에 6바이트)",
      "strcpy_s(a, sizeof(a), \"abc\")" in got["M05"] and "strcpy(b, \"abcdef\")" in got["M06"]
      and any("넘침 의심" in n and "배열 3바이트" in n for n in notes(r2, 15, "CRT-SECURE-LOCAL")))
check("M12. 넘침 의심은 --compat-llm 2 에서도 줄 단위 수동 검토로 남음(통계의 예시로만 두지 않음)",
      any("원래 코드가 넘침 의심" in n and "배열 2바이트" in n for n in notes(r2, 16, "CRT-SECURE-LOCAL")))
check("M13. 중괄호 없는 반복문의 strcat 은 바꾸지 않음(되풀이해 붙는다)", "strcat(a, \"ab\")" in got["M09"])
check("M14. 배열 크기 매크로 010 은 8바이트: 9글자 복사를 바꾸지 않고 넘침 의심. 10U 는 10바이트로 읽어 바꿈",
      "strcpy(a, \"123456789\")" in got["M10"] and any("넘침 의심" in n and "배열 8바이트" in n for n in notes(r2, 19, "CRT-SECURE-LOCAL"))
      and "strcpy_s(a, sizeof(a)" in got["M11"])
check("M15. #ifdef 의 한 갈래만 숫자이고 다른 갈래가 다른 매크로인 크기(64 / SMALL_LEN=4)는 값이 하나가 아니므로 바꾸지 않음",
      "strcpy(v, \"abcdefg\")" in got["M12"])
check("M16. 상수 안의 NUL 글자 앞까지만 센다(\"ab\\0cdefgh\" 는 2글자): 4바이트 배열에 바꿈",
      "strcpy_s(a, sizeof(a), \"ab\\0cdefgh\")" in got["M13"])
check("M17. 조건식 원본, (void) 로 버린 반환값, 괄호로 감싼 리터럴, auto 저장 클래스 배열도 판정해 바꿈",
      "strcpy_s(a, sizeof(a), f ?" in got["M14"] and "(void)strcpy_s(a, sizeof(a)" in got["M15"] and "strcpy_s(a, sizeof(a), (\"abc\"))" in got["M16"]
      and "sprintf_s(t, sizeof(t)" in got["M17"])
check("M18. 한 줄의 셋째 호출이 넘침 의심이면 그 줄은 바꾸지 않고, 그 호출의 넘침 의심을 수동 검토로 남김",
      "strcpy_s" not in got["M18"] and any("넘침 의심" in n and "배열 4바이트" in n for n in notes(r2, 27, "CRT-SECURE-LOCAL")))
check("M19. 포인터가 가리키는 배열 이름이 호출 자리에서 안쪽 블록의 같은 이름에 가려지면 바꾸지 않음(sizeof 가 다른 배열이 된다). 가려지지 않으면 바꿈",
      "strcpy(p, \"abcdefg\")" in got["M19"] and "strcpy_s(p, sizeof(buf), \"abc\")" in got["M20"])

# 규칙이 고친 줄의 3단계 이슈는 sLLM 을 건너뛴 실행에서도 '규칙 수정 범위에 포함됨'
r3n = full("m3n", {"Src/m.cpp": "#include <string.h>\nvoid F() { char a[8]; strcpy(a, \"abc\"); }\n"}, compat_llm=3)
check("M20. --no-llm 이어도 2단계 규칙이 고친 줄의 3단계 이슈는 '보내지 않음'이 아니라 '규칙 수정 범위에 포함됨'으로 닫음",
      any(i["rule_id"] == "R-T3-CRT-SECURE-REST" and i["status"] == "skipped" and "규칙 수정 범위에 포함됨" in (i["note"] or "") for i in r3n["issues"]))

# 같은 이름의 패키지 함수(재정의)와 선언 자리
r_re = full("m_re", {"Src/m.cpp": "#include <string.h>\nnamespace my { char* strcpy(char* d, const char* s); }\nvoid F() { char a[8]; strcpy(a, \"abc\"); }\n"}, compat_llm=2)
check("M21. 패키지에 같은 이름의 선언이 있으면 실제 실행에서도 CRT 호출로 단정하지 않고 보류(문서 묶음을 두 번 돌 수 있어야 찾는다). 선언 줄은 호출로 세지 않음",
      "strcpy(a, \"abc\")" in r_re["changed"]["Src/m.cpp"] and any("확실하지 않음" in n for n in notes(r_re, 3, "CRT-SECURE-LOCAL"))
      and not any(i["line"] == 2 and i["rule_id"] == "R-T2-CRT-SECURE-LOCAL" for i in r_re["issues"]))

# POSIX 이름: 클래스의 멤버와 같은 이름
H_P = "#pragma once\n#include <io.h>\n#include <string.h>\nclass CPort { public: int open(const char* p); int close(); void Run(); };\nclass CSerial : public CPort { public: void Go(); };\nclass COther { public: void Use(const char* p); };\n"
S_P = ('#include "../Inc/p.h"\n#include <fcntl.h>\nint CPort::open(const char* p) { return 0; }\nint CPort::close() { return 0; }\n'
       'void CPort::Run() { open("COM1"); close(); }\nvoid CSerial::Go() { open("COM2"); close(); }\n'
       'void COther::Use(const char* p) { int fd = open(p, O_RDONLY); close(fd); }\nvoid Free1(const char* p) { int fd = open(p, O_RDONLY); close(fd); }\n')
r_p = full("m_p", {"Inc/p.h": H_P, "Src/p.cpp": S_P}, compat_llm=2)
cp = r_p["changed"]["Src/p.cpp"]
check("M22. 클래스에 open·close 멤버가 있어도, 그 클래스 밖(다른 클래스의 메서드, 자유 함수)의 open(…)·close(…) 는 CRT 호출이라 밑줄 이름으로 바꿈",
      "int fd = _open(p, O_RDONLY); _close(fd); }\nvoid Free1" in cp and "void Free1(const char* p) { int fd = _open(p, O_RDONLY); _close(fd); }" in cp)
check("M23. 그 클래스와 파생 클래스의 메서드 안의 open()·close() 는 멤버 호출: 바꾸지 않고 수동 검토에도 올리지 않음",
      'void CPort::Run() { open("COM1"); close(); }' in cp and 'void CSerial::Go() { open("COM2"); close(); }' in cp
      and not any("NONSTDC-HOLD" in i["rule_id"] for i in r_p["issues"]))

# 내보낸 함수·가상 함수의 인자(선언 쪽의 표지), 구조체 끝의 크기 1 배열
H_X = ("#pragma once\n#include <string.h>\nstruct Msg { int len; char data[1]; };\n__declspec(dllexport) void Exported(char* out);\nvoid Fill(char* out);\n"
       "class CB { public: virtual void Get(char* out); };\n")
S_X = ('#include "../Inc/x.h"\nvoid Exported(char* out) { strcpy(out, "abc"); }\nvoid Fill(char* out) { strcpy(out, "abc"); }\n'
       'void CB::Get(char* out) { strcpy(out, "abc"); }\nvoid Tail(Msg* m) { strcpy(m->data, "hello"); }\n'
       'void Caller(CB* b) { char b1[8]; Exported(b1); Fill(b1); b->Get(b1); }\n')
r_x = full("m_x", {"Inc/x.h": H_X, "Src/x.cpp": S_X}, answer=lambda u: "NO_CHANGE", compat_llm=3)
cx = r_x["changed"]["Src/x.cpp"]
check("M24. 헤더의 선언에 dllexport 가 있는 함수, 가상 함수의 인자는 부르는 곳의 크기로 바꾸지 않음(패키지 밖에서 부를 수 있다). 일반 함수는 바꿈",
      'void Exported(char* out) { strcpy(out, "abc"); }' in cx and 'void CB::Get(char* out) { strcpy(out, "abc"); }' in cx
      and 'void Fill(char* out) { strcpy_s(out, 8, "abc"); }' in cx
      and any("패키지 밖에서 부를 수 있다" in n and "dllexport" in n for n in notes(r_x, 2)) and any("virtual" in n for n in notes(r_x, 4)))
check("M25. 크기 1 인 멤버 배열의 넘침 의심에는 가변 길이 꼬리 관용구일 수 있다고 적음", any("넘침 의심" in n and "관용구" in n for n in notes(r_x, 5)))

# WINDOWLONG: GWL_STYLE 은 탐지하지 않음
S_W = ("#include <windows.h>\nvoid W(HWND h)\n{\n    LONG s = GetWindowLong(h, GWL_STYLE);\n    SetWindowLong(h, GWL_EXSTYLE, s | 1);\n"
       "    SetWindowLong(h, GWL_USERDATA, 0);\n}\n")
r_w = full("m_w", {"Src/w.cpp": S_W}, compat_llm=3, platform="x64")
check("M26. 인덱스가 GWL_STYLE·GWL_EXSTYLE 인 호출은 고칠 것이 없어 탐지하지 않음(수동 검토에 올리지 않음). GWL_USERDATA 는 탐지",
      [i["line"] for i in r_w["issues"] if i["rule_id"] == "R-T3-WINDOWLONG"] == [6])

# MFC 헤더(stdafx.h -> afxwin.h)로 닿는 CRT 헤더
S_A = ('#include "stdafx.h"\n#include <io.h>\nvoid A(char* b, const char* p)\n{\n    itoa(1, b, 10);\n    if (stricmp(b, "a") == 0) { }\n'
       "    char* d = strdup(b);\n    int h = open(p, 0);\n    getcwd(b, 10);\n}\n")
r_a = full("m_a", {"Src/stdafx.h": "#pragma once\n#include <afxwin.h>\n", "Src/a.cpp": S_A}, compat_llm=2)
ca = r_a["changed"]["Src/a.cpp"]
check("M27. stdafx.h 가 afxwin.h 를 include 하면 <string.h>·<stdlib.h> 를 include 한 것으로 본다(afx.h 가 include 한다): itoa·stricmp·strdup 를 "
      "밑줄 이름으로 바꾸고 수동 검토에 올리지 않음. afx.h 가 include 하지 않는 <direct.h> 의 getcwd 는 전처럼 수동 검토",
      "_itoa(1, b, 10);" in ca and "_stricmp(b," in ca and "_strdup(b)" in ca and "_open(p, 0)" in ca and "    getcwd(b, 10);" in ca
      and [i["line"] for i in r_a["issues"] if i["rule_id"] == "R-T3-CRT-NONSTDC-HOLD"] == [9])

# ---------------------------------------------------------------- R. 응답 처리
H_V = "#pragma once\n#include <windows.h>\n#define KEY_LEN 16\nstruct Ctx { HWND h; LONG old; char key[KEY_LEN]; };\n"
S_V = ('#include "../Inc/v.h"\nvoid Hook(Ctx* c, HWND hWnd)\n{\n    int x = 1;\n    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);\n    x = x + 1;\n'
       "    SetWindowLong(hWnd, GWL_WNDPROC, (LONG)c->old);\n}\n")
FV = {"Inc/v.h": H_V, "Src/v.cpp": S_V}
B1 = blk("    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);", "    SetWindowLongPtr(hWnd, GWLP_USERDATA, (LONG_PTR)c);")
B2 = blk("    SetWindowLong(hWnd, GWL_WNDPROC, (LONG)c->old);", "    SetWindowLongPtr(hWnd, GWLP_WNDPROC, (LONG_PTR)c->old);")
HOLD7 = "HOLD: [범위밖] c->old(LONG)의 형식을 헤더에서 LONG_PTR 로 바꿔야 한다"


def wl(res):
    """WINDOWLONG 이슈: {줄: (상태, 메모)}"""
    return {i["line"]: (i["status"], i["note"] or "") for i in res["issues"] if i["rule_id"] == "R-T3-WINDOWLONG"}


# R1: 블록 없이 한 대상만 가리키는 HOLD -> 그 대상은 보류, 사유 없는 대상만 다시 묻고 고침
def a_r1(u):
    return (B1 + HOLD7) if "사유가 없는 대상 줄" in u else HOLD7


rr = full("r1", FV, answer=a_r1, compat_llm=3, platform="x64")
w = wl(rr)
ask2 = [p for p in rr["prompts"] if "사유가 없는 대상 줄" in p]
check("R1. 보류 사유가 한 대상(7줄 c->old)만 가리키면 그 대상만 그 사유로 보류하고, 사유가 없는 대상(5줄)만 한 번 더 물음",
      len(ask2) == 1 and "5번째 줄" in ask2[0].split("사유가 없는 대상 줄")[1][:60] and w[7][0] == "manual" and "c->old(LONG)" in w[7][1])
check("R2. 다시 물어 받은 블록으로 5줄은 고쳐지고, 7줄의 사유는 5줄에 적히지 않음",
      w[5][0] == "fixed" and "SetWindowLongPtr(hWnd, GWLP_USERDATA" in rr["changed"]["Src/v.cpp"] and "SetWindowLong(hWnd, GWL_WNDPROC" in rr["changed"]["Src/v.cpp"])
check("R3. 보류 메모에 도구가 확인한 선언 위치(사유의 이름 old: Ctx 의 필드, 다른 파일 Inc/v.h:4)가 붙고, '고칠 수 있다'·'대조가 없음' 같은 단정은 적지 않음",
      "사유의 이름 old: Ctx 의 필드 선언 `LONG old;` 이 Inc/v.h:4(다른 파일" in w[7][1] and "현재 파일에서 고칠 수 있다" not in w[7][1]
      and "대조가 없음" not in w[7][1])
check("R4. 보류에 이어 묻는 물음의 머리글은 '기각'이 아니라 '앞 답에 이어 묻는 안내'", any("[앞 답에 이어 묻는 안내]" in p for p in rr["prompts"])
      and not any("[이전 응답이 기각된 이유]" in p for p in rr["prompts"]))

# R5: 끝까지 한 대상의 사유만 답하면 다른 대상에는 그 사유를 적지 않는다
rr = full("r5", FV, answer=lambda u: HOLD7, compat_llm=3, platform="x64")
w = wl(rr)
check("R5. 끝내 한 대상의 사유만 오면 다른 대상에는 그 사유를 보류 사유로 적지 않고 '이 대상의 수정·사유 없음'으로 적음",
      w[7][1].startswith("보류(작업 범위 밖 수정 필요, 모델 판단)") and w[5][1].startswith("보류(이 대상의 수정·사유 없음)"))

# R6: 블록 일부만(사유 없이) -> 빠뜨린 대상만 한 번 더 묻는다
def a_r6(u):
    return B2 if "수정도 사유도 없었다" in u else B1


rr = full("r6", FV, answer=a_r6, compat_llm=3, platform="x64")
w = wl(rr)
check("R6. 답이 대상 일부만 고치고 나머지에 사유도 없으면 빠뜨린 대상만 한 번 더 물어 고침(앞 답에서 받은 줄은 그대로)",
      len(rr["prompts"]) == 2 and w[5][0] == "fixed" and w[7][0] == "fixed" and "7번째 줄" in rr["prompts"][1].split("[수정 대상 줄]")[1][:200]
      and "5번째 줄 [R-T3-WINDOWLONG]" not in rr["prompts"][1])
check("R6b. 그 작업의 결과 메모는 '보류한 대상' 이 아니라 '답에 수정도 사유도 없는 대상 … 이어서 물음' 으로 적음",
      any("답에 수정도 사유도 없는 대상 1곳은 그 대상만 이어서 물음" in x for x in rr["tasknotes"]) and not any("보류한 대상" in x for x in rr["tasknotes"]))

# R7: 지우기만 한 블록, R8: 관계없는 줄을 바꾼 블록
rr = full("r7", FV, answer=lambda u: blk("    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);", "") + B2, compat_llm=3, platform="x64")
w = wl(rr)
check("R7. 대상 줄을 지우기만 한 블록은 받지 않음(호출이 사라지면 동작이 달라진다). 다른 블록은 받음",
      "SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);" in rr["changed"]["Src/v.cpp"] and w[5][0] == "manual" and "지우기만 했다" in w[5][1] and w[7][0] == "fixed")
BAD8 = blk("    SetWindowLong(hWnd, GWL_USERDATA, (LONG)c);\n    x = x + 1;", "    SetWindowLongPtr(hWnd, GWLP_USERDATA, (LONG_PTR)c);\n    x = x + 2;")
rr = full("r8", FV, answer=lambda u: BAD8 + B2, compat_llm=3, platform="x64")
w = wl(rr)
check("R8. 대상 줄과 관계없는 줄(x = x + 1)을 바꾼 블록은 받지 않고, 다른 수정이 옆 줄을 바꿨다고 '처리된 것으로 보임'을 붙이지 않음",
      "x = x + 1;" in rr["changed"]["Src/v.cpp"] and "x = x + 2;" not in rr["changed"]["Src/v.cpp"] and w[5][0] == "manual"
      and "관계없는 줄을 바꿨다" in w[5][1] and "다른 수정으로 처리된 것으로 보임" not in w[5][1] and w[7][0] == "fixed")

# R9: HOLD 읽기(블록 밖의 줄만, 보류:·hold: 도), 응답마다 표지 초기화
rr = full("r9", FV, answer=lambda u: "보류: 근거가 부족하다", compat_llm=3, platform="x64")
check("R9. '보류: 사유' 도 HOLD 로 읽음(형식 오류로 다시 묻지 않음)", all(v[1].startswith("보류(근거 부족, 모델 판단): 근거가 부족하다") for v in wl(rr).values()))
hr = V._HOLD_RE
check("R10. 수정 블록 안의 이름표(HOLD:)는 보류 사유로 읽지 않음", hr.findall(V._SR_RE.sub("", blk("a", "HOLD: x = 1;") + "\nHOLD: 진짜 사유")) == ["진짜 사유"])

# R11~R14: 보안 CRT 작업
S_C = ('#include <string.h>\n#include <stdio.h>\nvoid A(const char* s, int n)\n{\n    char p[12];\n    sprintf(p, "%d", n); strcat(p, "x");\n}\n'
       'void B(int n)\n{\n    char q[12];\n    char big[64];\n    sprintf(q, "%s", big);\n    q[0] = (char)n;\n}\n')
L6 = '    sprintf(p, "%d", n); strcat(p, "x");'


def crt(res):
    """보안 CRT 3단계 이슈 목록: (줄, 상태, 메모)"""
    return [(i["line"], i["status"], i["note"] or "") for i in res["issues"] if i["rule_id"] == "R-T3-CRT-SECURE-REST"]


rr = full("r11", {"Src/c.cpp": S_C}, answer=lambda u: blk(L6, '    sprintf_s(p, sizeof(p), "%d", n); strcat(p, "x");'), compat_llm=3)
c6 = [x for x in crt(rr) if x[0] == 6]
check("R11. 한 줄에 호출이 둘이면 이슈마다 제 호출의 판정을 씀: sprintf 는 고침, strcat 은 도구 사유로 보류(고침으로 적지 않음)",
      sorted(x[1] for x in c6) == ["fixed", "manual"] and any(x[1] == "manual" and "strcat" in x[2] and "12바이트" in x[2] for x in c6))
check("R12. 물음의 대상 줄과 [근거]는 한 줄에 한 번씩만(같은 줄을 두 번 적지 않음)",
      rr["prompts"] and rr["prompts"][0].count("6번째 줄 [R-T3-CRT-SECURE-REST]") == 1 and rr["prompts"][0].count('6번째 줄 sprintf(p, "%d", n)') == 1)
rr = full("r13", {"Src/c.cpp": S_C}, answer=lambda u: blk(L6, '    sprintf_s(p, sizeof(p), "%u", n + 1); strcat(p, "x");'), compat_llm=3)
check("R13. 보안 함수로 바꾸면서 형식·인자(%d -> %u, n -> n + 1)까지 바꾼 블록은 받지 않음",
      L6 in rr["changed"]["Src/c.cpp"] and any("다른 글이 바뀌었다" in x[2] for x in crt(rr) if x[0] == 6))


def a_r14(u):
    if "'바꿀 수 있다'인 호출만 보안 함수로 바꾼다" in u:
        return blk(L6, '    sprintf_s(p, sizeof(p), "%d", n); strcat(p, "x");')
    return blk(L6, '    sprintf_s(p, sizeof(p), "%d", n); strcat_s(p, sizeof(p), "x");')


rr = full("r14", {"Src/c.cpp": S_C}, answer=a_r14, compat_llm=3)
check("R14. '바꾸지 않는다(HOLD)'인 호출까지 바꾼 블록은 받지 않되, '바꿀 수 있다'인 호출만 바꾸라고 한 번 더 물어 그 호출은 고침",
      'sprintf_s(p, sizeof(p), "%d", n); strcat(p, "x");' in rr["changed"]["Src/c.cpp"] and len(rr["prompts"]) == 2)

# R15: 관계있는 줄(대상 줄의 이름이 든 선언)을 함께 바꾼 수정은 받고 메모에 적는다
S_S = ("#include <windows.h>\nvoid S(HWND h)\n{\n    LONG lOld;\n    int k = 7;\n    lOld = GetWindowLong(h, GWL_WNDPROC);\n    k = k + (int)lOld;\n}\n")
OK15 = blk("    LONG lOld;\n    int k = 7;\n    lOld = GetWindowLong(h, GWL_WNDPROC);", "    LONG_PTR lOld;\n    int k = 7;\n    lOld = GetWindowLongPtr(h, GWLP_WNDPROC);")
rr = full("r15", {"Src/s.cpp": S_S}, answer=lambda u: OK15, compat_llm=3, platform="x64")
check("R15. 대상 줄의 변수 선언(LONG lOld -> LONG_PTR lOld)처럼 관계있는 줄의 변경은 받고, 수정 메모에 '대상 줄이 아닌 줄도 바뀜'을 적음",
      "LONG_PTR lOld;" in rr["changed"]["Src/s.cpp"] and any("대상 줄이 아닌 줄도 바뀜(4줄)" in n for n in rr["enotes"]))

# R16: 보류 사유를 대상에 잇기(일부 대상에만 있는 이름, 한 글자 이름)
d0 = V.make_doc("t.cpp", b"void f()\n{\n    if (i < n)\n        return i;\n    static Count(p);\n    char* s = q;\n}\n")
ls = [0] + [k + 1 for k, ch in enumerate(d0.text) if ch == "\n"]
tt = {"text1": d0.text, "ls1": ls, "vline_of": {3: 3, 4: 4, 5: 5, 6: 6}, "issue_ids": [1, 2, 3, 4],
      "plan": {"members": [(3, {"id": 1}), (4, {"id": 2}), (5, {"id": 3}), (6, {"id": 4})]}}
hm = V._hold_by_target(tt, ["[근거부족] i 의 선언이 없다", "[범위밖] 6번째 줄: 헤더를 고쳐야 한다", "근거가 없다"])
check("R16. 보류 사유의 이름이 대상 줄 일부(3·4줄의 i)에만 있으면 그 줄들에 잇고, 줄 번호가 있으면 그 줄, 가리지 못하면 빈 집합",
      hm["[근거부족] i 의 선언이 없다"] == {1, 2} and hm["[범위밖] 6번째 줄: 헤더를 고쳐야 한다"] == {4} and hm["근거가 없다"] == set())

# ---------------------------------------------------------------- R. 컴파일 오류: 다른 줄을 고쳐 풀린 오류(모의 cl)
H_B = "#pragma once\nclass CList\n{\npublic:\n    int Find(int id);\n    int m_ids[10];\n    int m_nCount;\n};\n"
S_B = ('#include "../Inc/b.h"\nint CList::Find(int id)\n{\n    for (int i = 0; i < m_nCount; i++)\n    {\n        if (m_ids[i] == id)\n            break;\n    }\n'
       "    if (i < m_nCount)\n        return i;\n    return -1;\n}\n")
ERR_B = {9: "'i': 선언되지 않은 식별자입니다.", 10: "'i': 선언되지 않은 식별자입니다."}


def fake_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """모의 cl: for 문 밖에서 쓴 i 에 C2065. for 문 앞에 선언(int i;)이 생기면 오류가 없다"""
    diags = []
    if src_abs.replace("\\", "/").endswith("Src/b.cpp"):
        lines = open(src_abs, encoding="cp949").read().replace("\r\n", "\n").split("\n")
        if "    int i;" not in lines:
            for no, msg in ERR_B.items():
                orig = S_B.split("\n")[no - 1]
                diags += [{"file": src_abs, "line": k, "kind": "error", "code": "C2065", "msg": msg} for k, l in enumerate(lines, 1) if l == orig]
    return True, diags, ""


keep = (V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner)
V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "",
                                                "cl_in_path": "", "vs_path_given": vs_path}
V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
V.get_vs_env = lambda tools, arch="x86": {"PATH": ""}
V.run_cl_syntax = fake_cl
V.cl_banner = lambda tools: "Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 for x86\n"
try:
    FIXB = blk("    for (int i = 0; i < m_nCount; i++)", "    int i;\n    for (i = 0; i < m_nCount; i++)")
    rb = full("be", {"Inc/b.h": H_B, "Src/b.cpp": S_B}, answer=lambda u: FIXB, compat_llm=3, scope="all", no_compile=False)
    rb2 = full("be2", {"Inc/b.h": H_B, "Src/b.cpp": S_B}, answer=lambda u: "HOLD: [근거부족] i 의 선언이 없다", compat_llm=3, scope="all", no_compile=False)
    MERGED = os.sep + os.path.join("work", "merged") + os.sep

    def fake_cl_norecheck(tools, src_abs, cwd, flags, timeout, arch="x86"):
        """모의 cl: 결과본(work/merged)은 컴파일하지 못한다(시간 초과). 그 밖에는 fake_cl 과 같다"""
        if MERGED in src_abs:
            return False, [], "시간 초과"
        return fake_cl(tools, src_abs, cwd, flags, timeout, arch)
    V.run_cl_syntax = fake_cl_norecheck
    rb3 = full("be3", {"Inc/b.h": H_B, "Src/b.cpp": S_B}, answer=lambda u: FIXB, compat_llm=3, scope="all", no_compile=False)
finally:
    V.find_tools, V.smoke_test_compiler, V.get_vs_env, V.run_cl_syntax, V.cl_banner = keep
be = {i["line"]: (i["status"], i["note"] or "") for i in rb["issues"] if i["rule_id"] == "R-T3-BUILD-ERR"}
print("  컴파일 오류:", {k: (v[0], v[1][:50]) for k, v in be.items()})
check("R17. 오류 줄(9·10줄)이 아니라 같은 함수의 for 문을 고쳐 푼 컴파일 오류: 블록을 받고(대상 줄을 건드리지 않았다고 기각하지 않음) 재컴파일 뒤 '고침'",
      be.get(9, ("",))[0] == "fixed" and be.get(10, ("",))[0] == "fixed" and len(rb["prompts"]) == 1
      and "    int i;\n    for (i = 0; i < m_nCount; i++)" in rb["changed"]["Src/b.cpp"]
      and any("같은 함수의 다른 줄을 고친 수정" in n for n in rb["enotes"]) and "재컴파일 확인: 이 자리에 같은 오류가 없음" in be[9][1])
be2 = {i["line"]: i["status"] for i in rb2["issues"] if i["rule_id"] == "R-T3-BUILD-ERR"}
check("R18. 고친 것이 없으면(보류) 재컴파일 확인으로 고침이 되지 않음", be2.get(9) == "manual" and be2.get(10) == "manual")

be3 = {i["line"]: (i["status"], i["note"] or "") for i in rb3["issues"] if i["rule_id"] == "R-T3-BUILD-ERR"}
print("  컴파일 오류(재컴파일 못함):", {k: (v[0], v[1][:60]) for k, v in be3.items()})
check("R19. 오류 줄을 직접 고치지 않은 수정은 재컴파일로 확인하지 못하면 '고침'으로 두지 않고 수동 검토(고친 글은 그대로)",
      be3.get(9, ("",))[0] == "manual" and be3.get(10, ("",))[0] == "manual" and "재컴파일로 확인하지 못함" in be3[9][1]
      and "    int i;\n    for (i = 0; i < m_nCount; i++)" in rb3["changed"]["Src/b.cpp"])

# ---------------------------------------------------------------- E. 근거
H_E = ("#pragma once\n#include <windows.h>\n#define LINE_MAX_LEN 128\nclass CDlg\n{\npublic:\n    WNDPROC m_pOld;\n    char m_szLine[LINE_MAX_LEN];\n"
       "    void Sub(HWND h);\n    void Read();\n    static LRESULT CALLBACK Proc(HWND, UINT, WPARAM, LPARAM);\n};\nextern char g_szBuf[LINE_MAX_LEN];\n")
S_E = ('#include "../Inc/e.h"\n#include <stdio.h>\nchar g_szBuf[LINE_MAX_LEN];\nvoid CDlg::Sub(HWND h)\n{\n    m_pOld = (WNDPROC)GetWindowLong(h, GWL_WNDPROC);\n'
       "    SetWindowLong(h, GWL_WNDPROC, (LONG)CDlg::Proc);\n    CDlg* p = (CDlg*)GetWindowLong(h, GWL_USERDATA);\n    LONG l = GetWindowLong(h, GWL_USERDATA);\n}\n"
       "void CDlg::Read()\n{\n    gets(m_szLine);\n    gets(g_szBuf);\n}\nstatic void ReadTo(char* out)\n{\n    gets(out);\n}\n"
       "void Caller()\n{\n    char line[LINE_MAX_LEN];\n    ReadTo(line);\n}\n")
re_ = full("e1", {"Inc/e.h": H_E, "Src/e.cpp": S_E}, answer=lambda u: "HOLD: [범위밖] m_pOld 와 Proc 의 선언을 헤더에서 확인해야 한다", compat_llm=3, platform="x64")
q0 = re_["prompts"][0] if re_["prompts"] else ""
ref = q0.split("[참고: 선언]")[-1].split("[API 명세]")[0]
check("E1. [참고: 선언]의 멤버·전역 줄에 선언 위치(파일:줄)와 다른 파일인지가 붙음",
      "m_pOld: WNDPROC m_pOld;" in ref and "선언 Inc/e.h:7. 다른 파일이라 이 조각에서 고칠 수 없다" in ref and "(멤버)  (멤버)" not in ref)
check("E2. 대상 줄이 많아도 뒤 대상 줄의 선언이 빠지지 않음: gets 의 버퍼(m_szLine, g_szBuf)의 선언과 배열 크기 값(128)",
      "m_szLine: char m_szLine[LINE_MAX_LEN];" in ref and "m_szLine 의 배열 크기 [LINE_MAX_LEN] = 128" in ref and "g_szBuf 의 배열 크기 [LINE_MAX_LEN] = 128" in ref)
check("E3. 대상 줄이 포인터 인자(out)를 쓰면 그 함수를 부르는 곳과 넘긴 버퍼의 선언·크기를 처음 물음에 줌",
      "함수 ReadTo 의 인자 out 가 가리키는 버퍼" in ref and "부르는 곳 Src/e.cpp:23: ReadTo(line);" in ref
      and "인자 out <- line : 선언 char line[LINE_MAX_LEN] : 배열 크기 [LINE_MAX_LEN] = 128" in ref)
api = q0.split("[API 명세]")[-1].split("[코드 조각]")[0] if "[API 명세]" in q0 else ""
check("E4. [API 명세]는 대상 줄의 호출과 그 대체 함수만(조각의 다른 호출의 명세를 붙이지 않음)",
      "GetWindowLongPtr(HWND" in api and "gets_s(char* buffer" in api and "strcpy_s" not in api and "inet_" not in api)
q1 = next((p for p in re_["prompts"] if "[근거 찾기: 도구가 코드에서 찾은 근거]" in p), "")
ev = q1.split("[근거 찾기: 도구가 코드에서 찾은 근거]")[-1].split("[코드 조각]")[0]
check("E5. 근거 찾기: 클래스 안의 멤버 함수 선언(Proc)은 '찾지 못함'이 아니고, 지침·API 명세가 설명한 SDK 이름(GetWindowLong, GWL_WNDPROC)도 '찾지 못함'에 넣지 않음",
      q1 and "static LRESULT CALLBACK Proc(HWND, UINT, WPARAM, LPARAM);" in ev
      and not re.search(r"\[찾지 못함\][^\n]*(?:Proc|GetWindowLong|SetWindowLong|GWL_WNDPROC|GWL_USERDATA)", ev))

# 본문 없는 함수 선언 찾기(프로토타입, 멤버 함수 선언)
ctx = V._make_ctx(V._selftest_ns(os.path.join(work, "e6"), os.path.join(work, "e1_pkg"), url, to_cpp="c++17", server_config=sp, no_llm=True, platform="x64"))
try:
    V.run_pipeline(ctx, [s for s, _n in V.STAGES][:2])
    snip = V.find_symbol_snippet(ctx, "Proc", "Src/e.cpp") or ""
    snip2 = V.find_symbol_snippet(ctx, "NoSuchFn", "Src/e.cpp") or ""
    d = V.get_doc(ctx, "Src/e.cpp")
    r_m = V.lookup_decl(ctx, "Src/e.cpp", d.struct, d.text.index("m_szLine"), "m_szLine")
    r_g = V.lookup_decl(ctx, "Src/e.cpp", d.struct, d.text.index("gets(g_szBuf)"), "g_szBuf")
finally:
    ctx.store.close()
    V._SINK.close()
check("E6. 본문 없는 함수 선언(클래스의 멤버 함수 선언)을 정의 찾기가 돌려줌: 파일:줄, 클래스, '본문은 패키지에 없다'",
      snip.startswith("// Inc/e.h:11") and "클래스 CDlg 의 멤버 함수" in snip and "static LRESULT CALLBACK Proc(HWND, UINT, WPARAM, LPARAM);" in snip and snip2 == "")
check("E7. 선언 조회가 멤버·전역의 선언 파일과 줄을 함께 돌려줌", (r_m or {}).get("rel") == "Inc/e.h" and (r_m or {}).get("line") == 8
      and (r_g or {}).get("rel") == "Src/e.cpp" and (r_g or {}).get("line") == 3)

check("판 0.21.0 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 21, 0))
srv.shutdown()
bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("  [%s] %s" % ("통과" if ok else "실패", n))
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
