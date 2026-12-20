"""(0.15.0) 시험 보조: vupdate 의 --out 을 없앴다(결과는 도구 폴더의 out). 시험은 실행마다 다른 폴더에 결과를 두어야 하므로,
subprocess 로 vupdate.py 의 run·preflight·llmcheck 를 부를 때 --out 값을 시험 전용 환경변수 VUPDATE_TEST_OUT 으로 옮긴다."""
import os
import subprocess

_RUN = subprocess.run
_CMDS = ("run", "preflight", "llmcheck")

# (0.22.1) gets 계열을 고친 sLLM 수정은 지침의 꼴 gets_s(이름, _countof(이름))만 받는다(_gets_form_check).
# 그 앞에 만든 시험은 gets 를 fgets(이름, sizeof(이름), stdin) 로 바꾸는 답을 '정상 수정'으로 쓰고, 그 변형(포인터의 sizeof, 새 이름, 다시 선언)으로
# 다른 받는 쪽 검사를 본다. 그 시험들은 꼴 검사를 끄고 돈다(같은 프로세스와 subprocess 모두 이 환경변수를 본다). 꼴 검사 자체는 test_v221 이 본다.
os.environ.setdefault("VUPDATE_GETS_FORM", "0")


def _run(cmd, *a, **k):
    # (0.16.2) --compat-llm 의 기본이 1 에서 3 으로 바뀌었다. 그 앞에 만든 시험은 옛 기본(1)으로 돌린다(run, rules 에 값을 주지 않았을 때)
    if isinstance(cmd, (list, tuple)) and any(str(x).endswith("vupdate.py") for x in cmd) and any(c in cmd for c in ("run", "rules")) \
            and not any(str(x).startswith("--compat-llm") for x in cmd) and "--retry" not in cmd and "--help" not in cmd:
        cmd = list(cmd) + ["--compat-llm", "1"]
    if isinstance(cmd, (list, tuple)) and any(str(x).endswith("vupdate.py") for x in cmd) and "--out" in cmd \
            and any(c in cmd for c in _CMDS) and "options-example" not in cmd:
        cmd = list(cmd)
        i = cmd.index("--out")
        out = cmd[i + 1]
        del cmd[i:i + 2]
        env = dict(k.get("env") or os.environ)
        env["VUPDATE_TEST_OUT"] = os.path.abspath(os.path.join(k.get("cwd") or ".", out))
        k["env"] = env
    return _RUN(cmd, *a, **k)


subprocess.run = _run


# (0.15.0) --impact, --force-fix, --scrt-track 을 --fix-level 하나로 묶었다(기본 3).
# 그 앞에 만든 시험은 옛 기본값(영향도 report, 정의 없이 수정 안 함, 보안 함수 추적 없음)과 옛 인자(impact=, force_fix=, scrt_track=)로
# 짜여 있다. 같은 프로세스에서 부르는 _make_ctx 를 감싸, --fix-level 을 주지 않은 시험은 옛 값으로 돌린다(run.json 에도 적어 재처리가 이어받는다).
# 단계별 동작 자체는 test_v150 이 본다.
try:
    import vupdate as _V
except ImportError:
    _V = None


def _legacy(ctx, args):
    ctx.cfg["limits"]["build_error_files"] = 0                  # (0.16.4) 옛 시험은 원본 컴파일 오류의 sLLM 처리(B안) 없이 돈다(test_v164 가 본다)
    ctx.cfg["limits"]["sx_match"] = "layout"                   # (0.17.0) 옛 시험은 배치 일치만으로 구조체를 고르던 동작으로 돈다(관계 근거 요구는 test_v170 가 본다)
    ctx.cfg["limits"]["llm_gate"] = False                       # (0.17.2) 옛 시험은 sLLM 주소 없이 돌며 sLLM 대상을 수동 검토로 보내던 동작을 본다(연결 확인은 test_v172 가 본다)
    if getattr(args, "compat_llm", None) is None and not getattr(args, "retry", None):   # (0.16.2) 옛 시험은 옛 기본(--compat-llm 1)으로
        ctx.opts["compat_llm"] = 1
        ctx.env["compat"] = 1
    if getattr(args, "fix_level", None) is not None:
        return
    retry = getattr(args, "retry", None)
    vals = {}
    for k in ("impact", "force_fix", "scrt_track"):
        v = getattr(args, k, None)
        if v is not None:
            vals[k] = v
        elif not retry:
            vals[k] = {"impact": "report", "force_fix": "false", "scrt_track": "none"}[k]
    if not vals:
        return
    if "force_fix" in vals:
        vals["force_fix"] = str(vals["force_fix"]).lower() == "true"
    if "scrt_track" in vals and not isinstance(vals["scrt_track"], dict):
        vals["scrt_track"] = _V.parse_scrt_track(vals["scrt_track"])
    ctx.opts.update(vals)
    if not retry:                                              # (0.15.2) 옛 시험은 2단계 규칙이 지역 배열만 바꾸던 때의 흐름(sLLM 경로)을 본다
        ctx.cfg["limits"]["scrt_rule_judge"] = False
    p = ctx.p("run.json")
    if os.path.isfile(p):
        import json
        info = json.load(open(p, encoding="utf-8"))
        info["opts"] = ctx.opts
        open(p, "w", encoding="utf-8").write(json.dumps(info, ensure_ascii=False, indent=2))


if _V is not None and not getattr(_V, "_vtest_legacy", False):
    _ORIG_MAKE = _V._make_ctx

    def _make_ctx(args, need_env=True):
        ctx = _ORIG_MAKE(args, need_env)
        _legacy(ctx, args)
        return ctx

    _V._make_ctx = _make_ctx
    _V._vtest_legacy = True


# (0.15.0) 호출 예산(--max-calls)을 없앴다. 예산으로 멈춘 뒤의 재처리를 보던 옛 시험은 max_calls=N 을 넘긴다.
# 그 실행에서는 N 번째 뒤의 sLLM 호출을 '서버가 계속 바쁨'으로 돌려 같은 상황(남은 작업이 대기, 종료 코드 4)을 만든다.
_BUDGET = {"left": None}
if _V is not None and not getattr(_V, "_vtest_budget", False):
    _ORIG_CHAT = _V.llm_chat
    _ORIG_MAKE2 = _V._make_ctx

    def _chat(llm_cfg, system, user):
        import threading
        with _LOCK:
            if _BUDGET["left"] is not None:
                if _BUDGET["left"] <= 0:
                    return False, "과부하 응답이 계속됨", 0, {"kind": "busy"}
                _BUDGET["left"] -= 1
        return _ORIG_CHAT(llm_cfg, system, user)

    def _make_ctx2(args, need_env=True):
        mc = getattr(args, "max_calls", None)
        _BUDGET["left"] = int(mc) if mc and not getattr(args, "retry", None) else None
        # (0.15.0) --retry-list 를 없앴다(목록은 늘 기준 실행의 out/retry_list.md). 옛 시험이 따로 고친 목록을 주면
        # 기준 실행의 목록 자리에 잠시 넣어 읽게 하고 원래 목록으로 되돌린다(같은 기준으로 여러 번 시험한다)
        rl, base = getattr(args, "retry_list", None), getattr(args, "retry", None)
        if not (rl and base):
            return _ORIG_MAKE2(args, need_env)
        dst = os.path.join(os.path.abspath(base), "out", "retry_list.md")
        keep = open(dst, "rb").read() if os.path.isfile(dst) else None
        if os.path.abspath(rl) != os.path.abspath(dst):
            if os.path.isfile(rl):
                open(dst, "wb").write(open(rl, "rb").read())
            elif os.path.isfile(dst):
                os.remove(dst)
        try:
            return _ORIG_MAKE2(args, need_env)
        finally:
            if keep is not None:
                open(dst, "wb").write(keep)

    import threading as _th
    _LOCK = _th.Lock()
    _V.llm_chat = _chat
    _V._make_ctx = _make_ctx2
    _V._vtest_budget = True
