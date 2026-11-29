# 54: --dry-run 이 요청문 분석(S5)까지 하는지
import sys, os
sys.argv = ["x", "/home/claude/build/v090/work", "/tmp/rv/o54", "t", "/tmp/p13/a13/Mes", "2013"]
src = open("/tmp/rv/s13.py", encoding="utf-8").read().split("\nmock = Mock()")[0]
exec(compile(src, "s13", "exec"))
V = sys.modules["vupdate"]
mock = Mock()
ctx = V._make_ctx(V._selftest_ns("/tmp/rv/w54", "/tmp/p13/a13/Mes", mock.url, from_vs="2013", dry_run=True, ask=[Q["Q1"], Q["Q2"]]))
code = V.run_pipeline(ctx, ["S0", "S1", "S2", "S9"])   # cmd_run 의 --dry-run 계획
print("종료", code, "단계", ctx.store.get_meta("stages_done"), "sLLM 물음", len(mock.prompts))
print("산출물", sorted(os.listdir(os.path.join(ctx.run_dir, "out"))))
ctx.store.close(); V._SINK.close(); os._exit(0)
