"""0.15.0: 실행 옵션 정리(문서 60).
  --fix-level(1|2|3, 기본 3)이 영향도·보안 함수 추적·정의 없이 수정을 함께 정한다
  --to-cpp / --from-cpp(--cpp-standard 를 바꾼 것과 원본 언어 표준)
  --ask 하나(글 하나 또는 목록). --ask-file 과 요청 파일의 asks 는 없앴다
  --exclude, --compile-parallel 을 없앴다(컴파일 검사는 하나씩)
  실행 옵션은 실행 폴더의 run.json 의 options 에 둔다. --retry 는 그 폴더의 run.json 을 읽는다
사용: python test_v150.py <vupdate.py 가 있는 폴더> <작업 폴더>
옛 시험과 달리 vtest_shim 을 쓰지 않는다(새 기본값 그대로 돌린다)."""
import argparse, json, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW221 = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 1)   # (0.22.1) 종료 코드 1 의 뜻이 넓어지고(확인할 수정, 쓰이는 백업 이름 파일), 요청 대상의 미수정은 수동 검토, gets 는 지침의 꼴만 받는다
GETS_FIX = "gets_s(%s, _countof(%s));" if NEW221 else "fgets(%s, sizeof(%s), stdin);"   # (0.22.1) gets 규칙의 대상은 지침의 꼴만 받는다(모의 답의 꼴)

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))


def make_pkg(name, files):
    pkg = os.path.join(work, name)
    for rel, text in files:
        V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))
    return pkg


def cli(*args, out=None):
    """vupdate.py 를 따로 띄운다. 결과 폴더의 바탕은 시험 전용 환경변수로 준다"""
    en = dict(os.environ)
    en.pop("VUPDATE_LLM_ENDPOINT", None)
    if out:
        en["VUPDATE_TEST_OUT"] = out
    p = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "--console-encoding", "utf-8"] + list(args),
                       capture_output=True, env=en, cwd=work)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


class Mock:
    """모의 sLLM. busy 가 켜져 있으면 수정 요청에 503 을 낸다. 켜져 있지 않으면 gets(x) 를 고친다(0.22.1 부터 gets_s 꼴, 그 앞은 fgets)"""

    def __init__(self):
        self.busy, self.prompts, outer = True, [], self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, obj):
                b = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                self._send(200, {"data": [{"id": "mock"}, {"id": V.DEFAULT_SERVER["llm"]["model"]}]})

            def do_POST(self):
                user = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["messages"][-1]["content"]
                if user == getattr(V, "LLM_PING_USER", None):   # (0.19.5) 연결 확인의 짧은 채팅(생성 확인): 세지 않고 답한다
                    return self._send(200, {"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 5, "completion_tokens": 1}})
                outer.prompts.append(user)
                if outer.busy:
                    self._send(503, {"error": {"message": "server busy"}})
                    return
                code = user.split("[코드]", 1)[-1] if "[코드]" in user else user
                out = []
                for ln in code.split("\n"):
                    m = re.match(r"^(\s*)gets\((\w+)\);\s*$", ln)
                    if m:
                        out.append("<<<<<<< SEARCH\n%s\n=======\n%s%s\n>>>>>>> REPLACE" % (ln, m.group(1), GETS_FIX % (m.group(2), m.group(2))))
                body = "\n".join(out) or "NO_CHANGE"
                self._send(200, {"choices": [{"message": {"content": body}, "finish_reason": "stop"}],
                                 "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


class C:
    """getter 시험용 ctx"""

    def __init__(self, opts=None, limits=None):
        self.opts, self.cfg = dict(opts or {}), {"limits": dict(limits or {})}


# ---------------------------------------------------------------- 1. --fix-level
lv = {n: V.fix_level_values(n) for n in (1, 2, 3)}
on = lambda d: sorted(k for k, v in d["scrt_track"].items() if v)
check("단계의 값: 1 limit·추적 없음·정의 없이 수정 안 함, 2 limit·global·elem2d·안 함, 3 propagate·모두·함",
      (lv[1]["impact"], on(lv[1]), lv[1]["force_fix"]) == ("limit", [], False)
      and (lv[2]["impact"], on(lv[2]), lv[2]["force_fix"]) == ("limit", ["elem2d", "global"], False)
      and (lv[3]["impact"], on(lv[3]), lv[3]["force_fix"]) == ("propagate", sorted(V.SCRT_TRACK), True))
c0 = C()
check("기본은 3(명령줄도 설정도 없을 때)", V.fix_level_of(c0) == 3 and V.impact_mode(c0) == "propagate" and V.force_fix_on(c0)
      and V.scrt_track(c0) == frozenset(V.SCRT_TRACK) and V.DEFAULT_SERVER["limits"].get("fix_level") == 3
      and not any(k in V.DEFAULT_SERVER["limits"] for k in ("impact_mode", "force_fix", "scrt_track", "compile_parallel")))
c1 = C(limits={"fix_level": 1})
check("설정 limits.fix_level 1 이면 1 의 값", V.fix_level_of(c1) == 1 and V.impact_mode(c1) == "limit" and not V.force_fix_on(c1) and not V.scrt_track(c1))
c2 = C(limits={"fix_level": 1, "impact_mode": "report"})
check("설정 파일에 따로 적은 키(limits.impact_mode)는 단계의 값보다 앞섬", V.impact_mode(c2) == "report" and not V.force_fix_on(c2))
o2 = V.collect_opts(V._selftest_ns(work, work, "", fix_level="2"))
c3 = C(opts=o2, limits={"fix_level": 1, "impact_mode": "report"})
check("명령줄 --fix-level 2 가 설정보다 앞섬(영향도 limit, 추적 global·elem2d)",
      o2["fix_level"] == 2 and V.impact_mode(c3) == "limit" and V.scrt_track(c3) == frozenset({"global", "elem2d"}) and not V.force_fix_on(c3))
o_none = V.collect_opts(V._selftest_ns(work, work, ""))
check("--fix-level 을 주지 않으면 opts 에 값을 넣지 않음(설정과 기본값을 따름)",
      o_none["fix_level"] is None and o_none["impact"] is None and o_none["force_fix"] is None and o_none["scrt_track"] is None)
again = V.collect_opts(V._selftest_ns(work, work, ""), o2)
again3 = V.collect_opts(V._selftest_ns(work, work, "", fix_level="3"), o2)
check("재처리: 다시 주지 않으면 기준 실행의 값, 다시 주면 그 값", again["fix_level"] == 2 and again["impact"] == "limit"
      and again3["fix_level"] == 3 and again3["impact"] == "propagate" and again3["force_fix"] is True)
code, text = cli("run", "--package", work, "--from-vs", "2008", "--to-vs", "2022", "--fix-level", "4")
check("--fix-level 은 1, 2, 3 만 받음", code == 2 and "fix-level" in text)
check("보류 안내: 위험도 낮은 종류는 --fix-level 2 이상, 나머지는 --fix-level 3",
      "--fix-level 2 이상, 위험도 낮음" in V._scrt_track_hint("global") and "--fix-level 3, 위험도 중간" in V._scrt_track_hint("member")
      and "--fix-level 3, 위험도 높음" in V._scrt_track_hint("param"))
check("재처리 목록의 F6 표시와 안내가 새 문구와 맞음",
      V.RETRY_F6_MARK == (("영향도 limit", "impact"), ("--fix-level 3 이면 이 이름에", "force_fix")) and "fix_level" in V.RETRY_OPTS_OK
      and "compile_parallel" not in V.RETRY_OPTS_OK)

# ---------------------------------------------------------------- 2. --to-cpp / --from-cpp
B = lambda **kw: V.build_env(argparse.Namespace(**dict({"from_vs": "2008", "to_vs": "2022"}, **kw)))
e0 = B()
e1 = B(from_vs="2017", from_cpp="c++17", to_cpp="c++20")
e2 = B(from_vs="2015")
check("--to-cpp 가 대상 표준(기본 c++14), 원본 VS 가 2015 이상이면 --from-cpp 기본 c++14, 2013 이전이면 없음",
      e0["cpp_standard"] == "c++14" and e0["from_std"] is None and e2["from_std"] == "c++14" and e1["cpp_standard"] == "c++20" and e1["from_std"] == "c++17")
errs = []
for kw in ({"from_cpp": "c++17"}, {"from_vs": "2017", "from_cpp": "c++20", "to_cpp": "c++17"}, {"from_vs": "2017", "from_cpp": "c++99"}):
    try:
        B(**kw)
        errs.append("")
    except V.UserInputError as e:
        errs.append(str(e))
check("입력 오류: VS2013 이전 원본에 --from-cpp, 원본보다 낮은 대상, 모르는 값",
      "VS2015 부터" in errs[0] and "보다 낮습니다" in errs[1] and "--from-cpp" in errs[2])
tr1 = next(r for r in V.RULES if r["id"] == "R-T1-TR1-NAMESPACE")
check("c++17 규칙: 대상 c++17 이상이면 켜지고, 원본이 이미 c++17 이면 꺼짐(이유를 보임)",
      V.rule_state(tr1, B(from_vs="2015", to_cpp="c++17"))[0] and not V.rule_state(tr1, e1)[0] and "원본도 이미" in V.rule_state(tr1, e1)[1])
check("환경 요약: 원본과 대상이 다르면 'c++17 -> c++20'", "C++ 언어 표준: c++17 -> c++20" in V.env_summary_lines(e1)
      and "C++ 언어 표준: c++14" in V.env_summary_lines(e0))
code, text = cli("rules", "--from-vs", "2017", "--to-vs", "2022", "--from-cpp", "c++17", "--to-cpp", "c++20")
code2, text2 = cli("run", "--package", work, "--from-vs", "2008", "--to-vs", "2022", "--cpp-standard", "c++17")
check("rules 명령이 --from-cpp/--to-cpp 를 받고, --cpp-standard 는 없앤 옵션", code == 0 and "원본도 이미" in text and code2 == 2 and "--cpp-standard" in text2)

# ---------------------------------------------------------------- 3. --ask 하나, 없앤 옵션
r1 = V.load_request(argparse.Namespace(request=None, ask="글 하나"))
r2 = V.load_request(argparse.Namespace(request=None, ask=["첫째", "둘째"]))
check("--ask: 글 하나(JSON 의 \"ask\": \"…\")와 목록 모두 받음", [a["text"] for a in r1["asks_raw"]] == ["글 하나"] and [a["text"] for a in r2["asks_raw"]] == ["첫째", "둘째"])
req = os.path.join(work, "req_asks.json")
V.write_bytes(req, json.dumps({"asks": ["옛 요청문"]}, ensure_ascii=False).encode("utf-8"))
try:
    V.load_request(argparse.Namespace(request=req, ask=None))
    msg = ""
except V.UserInputError as e:
    msg = str(e)
check("요청 파일의 asks 는 없앴다: 알리고 멈춤(--ask 로 주라는 안내)", "asks" in msg and "--ask" in msg)
ex = V.load_request(argparse.Namespace(request=os.path.join(vdir, "config", "requests", "EXAMPLE.json"), ask=None))
check("config/requests/EXAMPLE.json 은 그대로 읽힘(asks 없음, 구조 변환 3건, 공통 요청 1건)", len(ex["features"]) == 3 and len(ex["common"]) == 1)
gone = {}
for opt, val in (("--ask-file", "x.txt"), ("--exclude", "Src/*"), ("--compile-parallel", "4"), ("--impact", "limit"),
                 ("--scrt-track", "all"), ("--force-fix", "true"), ("--out", work), ("--db-compat", "3")):
    c_, t_ = cli("run", "--package", work, "--from-vs", "2008", "--to-vs", "2022", opt, val)
    gone[opt] = c_ == 2 and opt in t_
check("없앤 옵션(--ask-file, --exclude, --compile-parallel, --impact, --scrt-track, --force-fix, --out, --db-compat)은 모르는 옵션", all(gone.values()))
if not all(gone.values()):
    print("남은 옵션:", [k for k, v in gone.items() if not v])
check("컴파일 검사는 하나씩, 설정의 compile_parallel 도 쓰지 않음", V.compile_workers(type("X", (), {"cfg": {"limits": {"compile_parallel": 8}}})()) == 1)
check("결과 폴더의 바탕: 시험 전용 환경변수가 없으면 도구 폴더의 out",
      V.out_root(argparse.Namespace()) == os.path.join(V.app_dir(), "out") if not os.environ.get("VUPDATE_TEST_OUT") else True)

# ---------------------------------------------------------------- 4. run.json 의 options 와 재처리
SRC = "#include <stdio.h>\nvoid ReadA(void)\n{\n    char a[16];\n    gets(a);\n}\n"
pkg = make_pkg("V150", (("Src/A.cpp", SRC),))
cfg = os.path.join(work, "server.json")
V.write_bytes(cfg, json.dumps({"llm": {"busy_retries": 0}}).encode("utf-8"))
m = Mock()
outb = os.path.join(work, "runs")
code1, t1 = cli("run", "--package", pkg, "--from-vs", "2008", "--to-vs", "2022", "--compat-llm", "3", "--no-compile",
                "--llm-endpoint", m.url, "--server-config", cfg, "--ask", "gets 를 fgets 로 바꾼다", out=outb)
runs = sorted(os.path.join(b, d) for b, ds, _f in os.walk(outb) for d in ds if re.match(r"^\d{8}_\d{6}", d))
base = runs[-1] if runs else ""
info = json.load(open(os.path.join(base, "run.json"), encoding="utf-8")) if base else {}
o = info.get("options") or {}
check("run.json 의 options: 이번 run 옵션 전체(옵션: 값). out/run_options.json 은 만들지 않음",
      code1 == 4 and o.get("package") == pkg and o.get("from-vs") == "2008" and o.get("ask") == ["gets 를 fgets 로 바꾼다"]
      and o.get("fix-level") is None and not os.path.isfile(os.path.join(base, "out", "run_options.json"))
      and len([k for k in o if not k.startswith("_")]) == len(V._run_actions()))
rep_ = open(os.path.join(base, "out", "report.md"), encoding="utf-8").read() if base else ""
check("보고서에 수정 단계(기본 3)가 적힘", "수정 단계: 3 적극(기본) (영향도 propagate, 보안 함수 보류 조건 추적 global, elem2d, member, pointer, param, 정의 없이 수정 예)" in rep_)
lst = os.path.join(base, "out", "retry_list.md")
if os.path.isfile(lst):
    txt = open(lst, encoding="utf-8").read().replace("- 다시: \n", "- 다시: 예\n")
    open(lst, "w", encoding="utf-8").write(txt)
m.busy = False
code2, t2 = cli("run", "--retry", base, "--fix-level", "1", "--llm-endpoint", m.url, "--package", "D:/다른곳", out=outb)
r_dir = base + "_r1"
info2 = json.load(open(os.path.join(r_dir, "run.json"), encoding="utf-8")) if os.path.isfile(os.path.join(r_dir, "run.json")) else {}
o2_ = info2.get("options") or {}
ch = os.path.join(r_dir, "out", "changed", "Src", "A.cpp")
fixed = open(ch, "rb").read().decode("cp949") if os.path.isfile(ch) else ""
check("재처리: 넘긴 실행 폴더의 run.json 에서 패키지와 옵션을 읽고(--package 는 쓰지 않는다고 알림), 다시 준 --fix-level 은 바뀜",
      code2 in ((1, 4) if NEW221 else (0, 1)) and info2.get("package") == pkg and (info2.get("opts") or {}).get("fix_level") == 1   # (0.22.1) 분석 호출이 실패한 요청이 남아 있으면 4
      and (info2.get("opts") or {}).get("impact") == "limit" and "--package 를 쓰지 않습니다" in t2 and (GETS_FIX % ("a", "a")) in fixed)
check("재처리의 run.json options: 기준 실행의 옵션에 이번에 준 값을 덮어씀(다시 돌릴 수 있는 꼴)",
      o2_.get("from-vs") == "2008" and o2_.get("ask") == ["gets 를 fgets 로 바꾼다"] and o2_.get("fix-level") == "1" and o2_.get("retry") == base)
m.srv.shutdown()

# ---------------------------------------------------------------- 5. 설정과 PowerShell
ps = open(os.path.join(vdir, "Invoke-VersionUpdate.ps1"), "rb").read()
pj = open(os.path.join(vdir, "Invoke-VupdateJson.ps1"), "rb").read()
check("Invoke-VersionUpdate.ps1: -FixLevel, -ToCpp, -FromCpp 가 있고 없앤 매개변수(-AskFile, -Impact, -ForceFix, -ScrtTrack, -CompileParallel, -RetryList, -Exclude, -CppStandard)는 없음. BOM, CRLF",
      all(x in ps for x in (b"$FixLevel", b"$ToCpp", b"$FromCpp", b'"--fix-level"', b'"--to-cpp"', b'"--from-cpp"'))
      and not any(x in ps for x in (b"AskFile", b"$Impact", b"ForceFix", b"ScrtTrack", b"CompileParallel", b"RetryList", b"Exclude", b"CppStandard"))
      and ps[:3] == b"\xef\xbb\xbf" and ps.count(b"\r\n") == ps.count(b"\n"))
check("Invoke-VupdateJson.ps1: run.json 을 주면 options 만 읽음. BOM, CRLF", b'-contains "options"' in pj and pj[:3] == b"\xef\xbb\xbf" and pj.count(b"\r\n") == pj.count(b"\n"))
sj = json.load(open(os.path.join(vdir, "config", "server.json"), encoding="utf-8"))
check("config: server.json 에 fix_level, compile_parallel 없음. EXAMPLE_asks.txt 없앰",
      sj["limits"].get("fix_level") == 3 and "compile_parallel" not in sj["limits"] and not os.path.isfile(os.path.join(vdir, "config", "EXAMPLE_asks.txt")))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
