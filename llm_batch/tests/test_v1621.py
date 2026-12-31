"""0.16.21: 2026-12-04 표준 헤더 누락 보고의 Windows min·max 매크로 오판과 실행 옵션 예시를 시험한다. 문서 92.
사용: python test_v1621.py <vupdate.py 가 있는 폴더> <작업 폴더>"""
import argparse, json, os, shutil, subprocess, sys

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


def need(src):
    """표준 헤더 누락 보고(R-T3-STD-HEADER-NEED, -BREAK)의 이름 목록"""
    d = V.make_doc("t.cpp", src.encode("utf-8"))
    return [h["detail"].split(" ")[0] for rid in ("R-T3-STD-HEADER-NEED", "R-T3-STD-HEADER-BREAK") for h in V.rule_hits(R[rid], d, E)]


check("판 0.16.21 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 21))
check("1: windows.h 를 include 하고 using namespace std 인 파일의 min(a, b), max(a, b) 는 Windows 매크로라 <algorithm> 누락으로 보고하지 않음",
      need("#include <windows.h>\nusing namespace std;\nint f(int a, int b) { return min(a, b) + max(a, b); }\n") == [])
check("1: MFC(afxwin.h)도 같음",
      need("#include <afxwin.h>\nusing namespace std;\nint f(int a, int b) { return min(a, b); }\n") == [])
check("1: 대조: #define NOMINMAX 가 있거나 Windows 헤더가 없으면 std::min 이라 보고",
      need("#define NOMINMAX\n#include <windows.h>\nusing namespace std;\nint f(int a, int b) { return min(a, b); }\n") == ["min(using"]
      and need("#include <vector>\nusing namespace std;\nint f(int a, int b) { return min(a, b); }\n") == ["min(using"])
check("1: 대조: windows.h 가 있어도 다른 표준 이름(sort)은 보고",
      need("#include <windows.h>\n#include <vector>\nusing namespace std;\nvoid f(vector<int>& v) { sort(v.begin(), v.end()); int m = min(1, 2); }\n") == ["sort(using"])
out = os.path.join(work, "opt")
subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "options-example", "--out", out], capture_output=True)
full = open(os.path.join(out, "run_options.example.jsonc"), encoding="utf-8").read()
mini = json.load(open(os.path.join(out, "run_options.min.json"), encoding="utf-8"))
body = json.loads("\n".join(l for l in full.splitlines() if not l.strip().startswith("//")))
flat = "".join(l[len("  //   "):] if l.startswith("  //   ") else "\n" for l in full.splitlines())   # 110 자로 나눈 설명을 잇는다
keys = [max(a.option_strings, key=len).lstrip("-") for _k, a in V._run_actions()]
check("2: options-example 이 이 판의 모든 run 옵션을 담고(JSONC 로 읽힘) 판 번호가 맞음",
      sorted(body) == sorted(keys) and full.startswith("// vupdate %s 의 run 옵션 전체 예시" % V.VERSION))   # (0.22.6) 차례는 묶음별이다
check("2: 최소 예시에 to-os 를 넣음(없으면 WINVER 는 수동 검토), 설명에 0.16.16~ 의 보류 동작이 있음",
      mini.get("to-os") == "Windows 10" and "주지 않으면 값을 추정해 올리지 않고 수동 검토" in flat and "Release|x64" in flat)
cfg = os.path.join(vdir, "config")
if os.path.isdir(cfg) and os.path.isfile(os.path.join(cfg, "run_options.example.jsonc")):
    check("2: 배포된 config/run_options.example.jsonc, run_options.min.json 이 이 판의 생성 결과와 같음",
          open(os.path.join(cfg, "run_options.example.jsonc"), encoding="utf-8").read() == full
          and json.load(open(os.path.join(cfg, "run_options.min.json"), encoding="utf-8")) == mini)

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
