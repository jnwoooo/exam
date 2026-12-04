"""0.16.20: 2026-12-04 일반 프로그램(실제 공개 코드) 시험에서 찾은 오수정을 시험한다. 문서 91.
  MSVC 가 컴파일하지 않는 분기(#ifdef __unix, #ifndef _WIN32 등)와 다른 플랫폼용으로 보이는 분기(같은 사슬의 다른 분기가 Windows 용,
  MSVC 에 없는 POSIX 헤더를 include)에서는 MSVC 이름(_close, _isatty, strcpy_s 등)으로 자동 변경하지 않는다.
  재현 입력은 pugixml 0.9(tests/test_document.cpp)와 Lua 5.1.1(luaconf.h)의 분기 꼴을 줄인 것이다.
사용: python test_v1620.py <vupdate.py 가 있는 폴더> <작업 폴더>"""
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


E = V.build_env(argparse.Namespace(from_vs="2008", to_vs="2022", to_cpp="c++17", scope="all"))
E["compat"] = 3


def hits(rid, src, rel="t.cpp"):
    """규칙의 탐지 결과 [(after 또는 None, 보류 사유)]"""
    d = V.make_doc(rel, src.encode("utf-8"))
    keep = V._pkg_docs
    V._pkg_docs = lambda doc: [d]
    try:
        return [(h.get("after"), h.get("hold") or "") for h in sorted(V.rule_hits(R[rid], d, E), key=lambda h: h["start"])]
    finally:
        V._pkg_docs = keep


check("판 0.16.20 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 20))
PUGI = ("#include <stdio.h>\n#include <io.h>\nvoid f(const char* path, int fd)\n{\n    unlink(path);\n#ifdef __unix\n    close(fd);\n#endif\n"
        "#if !defined(_WIN32)\n    close(fd);\n#endif\n#ifndef _MSC_VER\n    close(fd);\n#endif\n}\n")
h1 = hits("R-T1-CRT-NONSTDC-EXT", PUGI)
check("1: pugixml 꼴: #ifdef __unix·#if !defined(_WIN32)·#ifndef _MSC_VER 안의 close(fd) 는 _close 로 바꾸지 않고, 밖의 unlink 만 _unlink",
      [a for a, _w in h1] == ["_unlink"])
LUA = ("#include <stdio.h>\n#include <io.h>\n#if defined(LUA_USE_ISATTY)\n#define lua_stdin_is_tty()\tisatty(0)\n"
       "#elif defined(LUA_WIN)\n#define lua_stdin_is_tty()\t_isatty(_fileno(stdin))\n#else\n#define lua_stdin_is_tty()\t1\n#endif\n"
       "#if defined(LUA_USE_MKSTEMP)\n#include <unistd.h>\n#define lua_tmpnam(b,e) { e = mkstemp(b); if (e != -1) close(e); }\n#endif\n")
h2 = hits("R-T1-CRT-NONSTDC-EXT", LUA, "luaconf.h")
check("2: Lua 꼴: 같은 사슬에 Windows 분기(#elif defined(LUA_WIN))가 있는 분기, unistd.h 를 include 하는 분기의 isatty·close 는 바꾸지 않고 보류",
      [a for a, _w in h2] == [None, None] and "Windows" in h2[0][1] and "unistd.h" in h2[1][1])
h3 = hits("R-T2-CRT-SECURE-LOCAL", "#include <string.h>\nvoid f()\n{\n    char b[32];\n#ifndef WIN32\n    strcpy(b, \"posix\");\n#else\n"
          "    strcpy(b, \"win\");\n#endif\n}\n")
check("3: #ifndef WIN32 쪽 strcpy 는 보류(MSVC 이름 strcpy_s 로 바꾸지 않음), #else(Windows) 쪽만 strcpy_s",
      [a for a, _w in h3] == [None, 'strcpy_s(b, sizeof(b), "win")'] or [a for a, _w in h3] == [None, "strcpy_s(b, 32, \"win\")"]
      or (h3[0][0] is None and h3[1][0] and h3[1][0].startswith("strcpy_s(b")))
CTL = ("#include <stdio.h>\n#include <io.h>\nvoid f(int fd)\n{\n#ifdef _DEBUG\n    close(fd);\n#endif\n#if WINVER >= 0x0600\n    close(fd);\n#else\n"
       "    close(fd);\n#endif\n#if _MSC_VER >= 1400\n    close(fd);\n#else\n    close(fd);\n#endif\n#if defined(__GNUC__) || defined(__clang__)\n    close(fd);\n#endif\n}\n")
check("4: 대조: #ifdef _DEBUG, WINVER·_MSC_VER 판 비교의 양쪽, __clang__ 이 섞인 분기(clang-cl 일 수 있음)는 전처럼 바꿈",
      [a for a, _w in hits("R-T1-CRT-NONSTDC-EXT", CTL)] == ["_close"] * 6)
d = V.make_doc("t.cpp", b"#if defined(__linux__)\n#ifdef X\nint a;\n#endif\n#else\nint b;\n#endif\n")
check("5: 죽은 분기 안의 중첩 분기도 죽은 범위로, #else 쪽은 살아 있음", hasattr(V, "_msvc_dead_spans") and [d.code[a:b].strip().splitlines()[0] for a, b in V._msvc_dead_spans(d)] == ["#ifdef X"])

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
