"""0.16.22: 2026-12-04 원본 컴파일 오류 수집 상한(build_error_files)의 기본값 3000 과 run 옵션 --build-error-files 를 시험한다. 문서 93.
사용: python test_v1622.py <vupdate.py 가 있는 폴더> <작업 폴더>"""
import argparse, json, os, shutil, subprocess, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


class Ctx:
    """build_error_files_limit 이 보는 것만 가진 실행 묶음"""
    def __init__(self, opts, limits):
        self.opts, self.cfg = opts, {"limits": limits}


def opts_of(argv):
    """명령줄을 run 옵션 묶음(collect_opts)으로"""
    a = V.build_parser().parse_args(["run", "--package", work] + argv)
    return V.collect_opts(a)


check("판 0.16.22 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 22))
check("1: 기본 한도(DEFAULT_SERVER.limits.build_error_files)가 3000", V.DEFAULT_SERVER["limits"]["build_error_files"] == 3000)
check("1: 옵션을 주지 않으면 설정 값(기본 3000), 설정에 없으면 3000",
      V.build_error_files_limit(Ctx(opts_of([]), dict(V.DEFAULT_SERVER["limits"]))) == 3000
      and V.build_error_files_limit(Ctx(opts_of([]), {})) == 3000
      and V.build_error_files_limit(Ctx(opts_of([]), {"build_error_files": 500})) == 500)
check("2: --build-error-files N 이 설정보다 앞서고 0 이면 하지 않음",
      V.build_error_files_limit(Ctx(opts_of(["--build-error-files", "120"]), {"build_error_files": 500})) == 120
      and V.build_error_files_limit(Ctx(opts_of(["--build-error-files", "0"]), {"build_error_files": 500})) == 0)
bad = []
for v in ("-1", "abc"):
    try:
        opts_of(["--build-error-files", v])
    except V.UserInputError:
        bad.append(v)
check("2: 음수·숫자가 아닌 값은 입력 오류", bad == ["-1", "abc"])
out = os.path.join(work, "opt")
subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "options-example", "--out", out], capture_output=True)
full = open(os.path.join(out, "run_options.example.jsonc"), encoding="utf-8").read()
mini = json.load(open(os.path.join(out, "run_options.min.json"), encoding="utf-8"))
body = json.loads("\n".join(l for l in full.splitlines() if not l.strip().startswith("//")))
check("3: 전체 예시에 build-error-files 의 기본값 3000 이 적혀 있고 값은 비어 있음(0.22.6: 적으면 server.json 의 값을 덮는다)",
      "build-error-files" in body and body["build-error-files"] is None and "[기본] 3000 (server.json 의 limits.build_error_files" in full and "build-error-files" not in mini)
cfg = os.path.join(vdir, "config")
if os.path.isfile(os.path.join(cfg, "run_options.example.jsonc")):
    check("3: 배포된 config/run_options.example.jsonc, run_options.min.json 이 이 판의 생성 결과와 같고 server.json 에 build_error_files 3000",
          open(os.path.join(cfg, "run_options.example.jsonc"), encoding="utf-8").read() == full
          and json.load(open(os.path.join(cfg, "run_options.min.json"), encoding="utf-8")) == mini
          and json.load(open(os.path.join(cfg, "server.json"), encoding="utf-8"))["limits"].get("build_error_files") == 3000)
ns = argparse.Namespace(**dict(vars(V.build_parser().parse_args(["run", "--package", work, "--build-error-files", "77"]))))
check("3: 실행 폴더의 run.json 에 남는 옵션(run_options_of)에 build-error-files 가 들어감", V.run_options_of(ns).get("build-error-files") == "77")

for name, ok_ in checks:
    print("[%s] %s" % ("통과" if ok_ else "실패", name))
print("합계: %d개 중 %d개 통과" % (len(checks), sum(1 for _n, ok_ in checks if ok_)))
sys.exit(0 if all(ok_ for _n, ok_ in checks) else 1)
