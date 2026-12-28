"""0.22.3: 언어 표준 c++latest 를 받되 c++23 기준으로 처리하고 경고한다(문서 143).
사용: python test_v223.py <vupdate.py 가 있는 폴더> <작업 폴더>
sLLM 과 컴파일러는 쓰지 않는다(환경값, 규칙 고르기, 실행 한 번의 문구만 본다). 실제 cl 로는 확인하지 않는다.
"""
import argparse, os, shutil, subprocess, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 도구 폴더, 작업 폴더
sys.path.insert(0, vdir)                                                  # 그 폴더의 vupdate 를 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                                   # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                               # (이름, 결과)


def check(name, cond):
    """검사 하나를 적는다"""
    checks.append((name, bool(cond)))


def env(**kw):
    """명령줄 값으로 만든 환경값"""
    base = {"from_vs": "2008", "to_vs": "2022", "scope": "all"}           # 기본 전환
    base.update(kw)
    return V.build_env(argparse.Namespace(**base))


def err(**kw):
    """입력 오류의 글(오류가 없으면 빈 글)"""
    try:
        env(**kw)
        return ""
    except V.UserInputError as e:
        return str(e)


def on(e):
    """켜지는 규칙 ID 의 집합"""
    return {r["id"] for r in V.RULES if V.rule_state(r, e)[0]}


def notes(e):
    """환경 요약에서 c++latest 를 알리는 줄"""
    return [x for x in V.env_summary_lines(e) if "c++latest 는 컴파일러 판마다" in x]


check("L1. c++latest 를 그대로 받음(대상 VS2015~2026)", all(not err(to_vs=v, to_cpp="c++latest") for v in ("2015", "2017", "2019", "2022", "2026")))
lt = env(to_cpp="c++latest")                                              # VS2008 -> VS2022, c++latest
check("L2. 환경 요약에 '대상 … c++23 기준'이라는 주의가 한 줄 나옴",
      len(notes(lt)) == 1 and "대상 언어 표준" in notes(lt)[0] and "c++23 기준" in notes(lt)[0])
check("L3. c++latest 를 주지 않으면 그 주의가 없음",
      not notes(env()) and not notes(env(to_cpp="c++20")) and not notes(env(to_cpp="c++23preview")) and not notes(env(to_vs="2026", to_cpp="c++23")))
both = env(from_vs="2019", to_vs="2022", from_cpp="c++latest", to_cpp="c++latest")   # 원본과 대상이 모두 c++latest
check("L4. 원본과 대상이 모두 c++latest 면 한 줄에 '원본·대상'으로", len(notes(both)) == 1 and "원본·대상" in notes(both)[0])
check("R1. c++latest 의 순위가 c++23 과 같음", V.std_rank("c++latest") == V.std_rank("c++23") == V.std_rank("c++23preview"))
check("R2. VS2026: c++latest 와 c++23 에서 켜지는 규칙이 같음", on(env(to_vs="2026", to_cpp="c++latest")) == on(env(to_vs="2026", to_cpp="c++23")))
check("R3. VS2022: c++latest 와 c++23preview 에서 켜지는 규칙이 같음", on(lt) == on(env(to_cpp="c++23preview")))
check("R4. 원본 c++latest -> 대상 c++23 을 받음. 대상이 c++20 이면 전처럼 입력 오류",
      not err(from_vs="2022", to_vs="2026", from_cpp="c++latest", to_cpp="c++23") and "보다 낮습니다" in err(from_vs="2022", to_vs="2026", from_cpp="c++latest", to_cpp="c++20"))
check("K1. 환경값의 표준은 c++latest 그대로(컴파일 옵션 /std: 의 값)", lt["cpp_standard"] == "c++latest")
check("K2. 준수 모드: 대상 VS2017 은 켜지 않고 VS2019 부터 켬",
      env(to_vs="2017", to_cpp="c++latest")["conformance"] == "off" and env(to_vs="2019", to_cpp="c++latest")["conformance"] == "on")
check("K3. VS2022 에 c++23 을 직접 주면 전처럼 입력 오류", "MSVC 14.52 부터" in err(to_vs="2022", to_cpp="c++23"))
pkg = os.path.join(work, "P")                                             # 작은 패키지
V.write_text(os.path.join(pkg, "a.cpp"), "#include <memory>\nvoid f(){ std::auto_ptr<int> p(new int(1)); }\n")
en = dict(os.environ, VUPDATE_TEST_OUT=os.path.join(work, "out"))         # 결과 폴더는 작업 폴더 아래
r = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "--console-encoding", "utf-8", "run", "--package", pkg, "--from-vs", "2008",
                    "--to-vs", "2022", "--to-cpp", "c++latest", "--no-llm", "--no-compile"], capture_output=True, env=en, cwd=work)
log = (r.stdout + r.stderr).decode("utf-8", "replace")                    # 실행 로그
rep = ""                                                                  # report.md 의 글
for b, _d, fs in os.walk(os.path.join(work, "out")):
    if "report.md" in fs:
        rep = open(os.path.join(b, "report.md"), encoding="utf-8-sig").read()
check("E1. 실행이 정상으로 끝나고 로그와 report.md 에 'c++23 기준' 주의가 나옴",
      r.returncode in (0, 1) and "c++23 기준으로 규칙을 고른다" in log and "c++23 기준으로 규칙을 고른다" in rep)

n_ok = sum(1 for _n, ok in checks if ok)
for name, ok in checks:
    print("%s %s" % ("통과" if ok else "실패", name))
print("합계 %d, 통과 %d, 실패 %d" % (len(checks), n_ok, len(checks) - n_ok))
sys.exit(0 if n_ok == len(checks) else 1)
