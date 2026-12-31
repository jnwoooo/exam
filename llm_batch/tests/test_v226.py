"""0.22.6: run 옵션 예시 두 파일(run_options.example.jsonc, run_options.min.json)의 기본값과 설명(문서 146).
사용: python test_v226.py <vupdate.py 가 있는 폴더> <작업 폴더>

적어 둔 기본값이 실제 동작과 같은지, 예시가 서버 설정을 덮지 않는지, 없앤 옵션이 남아 있지 않은지 본다.
PowerShell 은 쓰지 않는다(Invoke-VupdateJson.ps1 의 바꾸기를 같은 규칙으로 흉내 낸다).
"""
import contextlib, io, json, os, re, shutil, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, ok):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(ok)))


def to_args(obj):
    """Invoke-VupdateJson.ps1 과 같은 바꾸기: _ 로 시작하는 키·null·"" 는 건너뛰고, 켬/끔은 true 일 때만, 배열은 여러 번"""
    pre, run_ = [], []
    for k, v in obj.items():
        if k.startswith("_") or v is None or v == "":
            continue
        dst = pre if k == "console-encoding" else run_
        if k in ("dry-run", "no-compile", "no-llm"):
            dst += ["--" + k] if v is True else []
        elif isinstance(v, list):
            for x in v:
                dst += ["--" + k, str(x)]
        else:
            dst += ["--" + k, ("true" if v else "false") if isinstance(v, bool) else str(v)]
    return pre + ["run"] + run_


def parsed(obj):
    """옵션 묶음을 (환경값, 실행 옵션)으로"""
    ns = V.build_parser().parse_args(to_args(obj))
    return V.build_env(ns), V.collect_opts(ns), ns


with contextlib.redirect_stdout(io.StringIO()):
    V.cmd_options_example(type("A", (), {"out": work})())
full = io.open(os.path.join(work, "run_options.example.jsonc"), encoding="utf-8").read()
mini = json.load(io.open(os.path.join(work, "run_options.min.json"), encoding="utf-8"))
body = json.loads("\n".join(l for l in full.split("\n") if not re.match(r"^\s*//", l)))   # PS1 처럼 // 로 시작하는 줄만 뺀다
acts = dict(V._run_actions())
doc, cur = {}, []                                              # 옵션 -> 그 위의 설명 줄
for l in full.split("\n"):
    m = re.match(r'^  "([^"]+)":', l)
    if m:
        doc[m.group(1)], cur = "\n".join(cur), []
    elif l.startswith("  //"):
        cur.append(l)
dflt = {k: (re.search(r"\[기본\] (.*)", t) or [None, ""])[1] for k, t in doc.items()}

# 1. 목록
check("1. 전체 예시의 옵션이 run 의 옵션과 정확히 같음(빠짐·없앤 옵션 없음)", sorted(body) == sorted(acts))
check("1. 설명 표(_OPT_DOCS)에 없앤 옵션이 없고 설명이 없는 옵션도 없음", sorted(r[0] for _g, rows in V._OPT_DOCS for r in rows) == sorted(acts) and "===== 그 밖 =====" not in full)
check("1. 모든 옵션에 [기본]이 있음", all(dflt.values()) and len(dflt) == len(acts))
check("1. 최소 예시의 키가 모두 지금 있는 옵션", all(k in acts for k in mini if not k.startswith("_")))
for k, a in acts.items():
    if getattr(a, "choices", None):
        got = re.search(r"\[값\] (.*)", doc[k])
        check("1. --%s 의 [값]이 명령줄이 받는 값과 같음" % k, got and got.group(1).split(", ") == [str(c) for c in a.choices])

# 2. 기본값
must = {k: body[k] for k in ("package", "from-vs", "to-vs")}
e0, o0, _n = parsed(must)                                      # 꼭 필요한 것만 준 실행: 진짜 기본값
e1, o1, n1 = parsed(dict(body, **{"to-os": None, "ask": None}))   # 예시 값(to-os, ask)을 뺀 전체 예시
check("2. 전체 예시를 그대로 준 것과 꼭 필요한 셋만 준 것의 환경값·실행 옵션이 같음(적어 둔 값 = 실제 기본값)", e0 == e1 and o0 == o1)
check("2. platform, scope, compat-llm 의 [기본]이 실제 값과 같음", (dflt["platform"], dflt["scope"], dflt["compat-llm"]) == (e0["platform"], e0["scope"], str(o0["compat_llm"])))
check("2. to-cpp 의 기본은 c++14, 준수 모드의 기본은 off", e0["cpp_standard"] == "c++14" and dflt["to-cpp"].startswith("c++14") and e0["conformance"] == "off" and dflt["conformance"].startswith("off"))
check("2. c++20 이상이면 준수 모드가 on(설명과 같음)", parsed(dict(must, **{"to-cpp": "c++20", "conformance": "off"}))[0]["conformance"] == "on")
ship = os.path.join(vdir, "config", "server.json")
cfg = V.load_server_config(ship if os.path.isfile(ship) else None)
for k, sec, key in (("fix-level", "limits", "fix_level"), ("build-error-files", "limits", "build_error_files"), ("compile-check", "limits", "compile_check"), ("post-check", "limits", "post_check"),
                    ("ask-match", "limits", "ask_match_level"), ("max-parallel", "llm", "max_parallel"), ("hold-evidence-rounds", "llm", "hold_evidence_rounds")):
    check("2. %s: 값은 비어 있고 [기본]이 배포된 server.json 의 %s.%s 와 같음" % (k, sec, key), body[k] is None and dflt[k].startswith(json.dumps(cfg[sec][key]) + " (server.json 의 %s.%s." % (sec, key)))
_e, om, nm = parsed(mini)
check("3. 최소 예시가 실행 옵션으로 읽히고 server.json 이 정하는 옵션을 덮지 않음", om["build_error_files"] is None and om["hold_evidence_rounds"] is None and om["fix_level"] is None and nm.ask == mini["ask"])

# 3. 설명
check("3. 재처리에서 바꿀 수 있는 옵션 목록이 코드(RETRY_OPTS_OK)와 같음",
      {k.replace("-", "_") for k in V._RETRY_RUN_OPTS} - {"llm_endpoint"} == {k for k in V.RETRY_OPTS_OK if k in {a.dest for a in acts.values()}}
      and all(k in doc["retry"] and "--" + k in acts["retry"].help for k in V._RETRY_RUN_OPTS))
check("3. compat-llm 2 의 보안 함수 변환은 scope 가 warn 이상일 때만이라고 적음(규칙 단계와 같음)",
      "scope 가 warn 이상일 때만" in doc["compat-llm"] and V.LEVEL_CODE_SCOPE[V.rule_level(next(r for r in V.load_rules(None) if r["id"] == "R-T2-CRT-SECURE-LOCAL"))] == "warn")
check("3. 설명에 판 이력 표시((0.16.1) 등)가 없고 낱말 중간에서 잘린 줄이 없음(한 줄 200자 이하)", not re.search(r"\(0\.\d+\.\d+", "\n".join(doc.values())) and max(map(len, full.split("\n"))) <= 200)
check("3. 설명이 가리키는 예시 파일이 있음", all(os.path.isfile(os.path.join(vdir, *p.split("/"))) for p in re.findall(r"config/(?:requests/)?EXAMPLE\w*\.json", full) for p in [p]))
dep = os.path.join(vdir, "config")
check("4. 배포된 두 파일이 생성 결과와 같음", all(io.open(os.path.join(dep, f), encoding="utf-8").read() == io.open(os.path.join(work, f), encoding="utf-8").read()
                                             for f in ("run_options.example.jsonc", "run_options.min.json")))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("  [%s] %s" % ("통과" if ok else "실패", n))
print("결과: %d/%d 통과" % (len(checks) - len(bad), len(checks)))
sys.exit(1 if bad else 0)
