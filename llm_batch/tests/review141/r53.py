# 53: F5 주제를 원래 요청문(구조 분석이 필요한 요청)으로 재처리. 모의 sLLM 은 사례 시험(study13)의 답을 쓴다
import sys, os, json, threading
sys.argv = ["x", "/home/claude/build/v090/work", "/tmp/rv/o53r", "t", "/tmp/p13/a13/Mes", "2013"]
src = open("/tmp/rv/s13.py", encoding="utf-8").read().split("\nmock = Mock()")[0]
exec(compile(src, "s13", "exec"))
V = sys.modules["vupdate"]
base, tid, comment = sys.argv_base if False else (os.environ["BASE"], os.environ["TID"], Q["Q1"])
mock = Mock()
t = open(os.path.join(base, "out", "retry_list.md"), encoding="utf-8").read().split("### ")
t = [p.replace("- 다시: \n", "- 다시: 예\n", 1).replace("- 코멘트: \n", "- 코멘트: %s\n" % comment, 1) if p.startswith(tid) else p for p in t]
lst = "/tmp/rv/l53.md"; open(lst, "w", encoding="utf-8").write("### ".join(t))
ctx = V._make_ctx(V._selftest_ns("/tmp/rv/w53", None, mock.url, retry=base, retry_list=lst, package=None, from_vs=None, to_vs=None))
try: code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
finally:
    st = ctx.store
    rows = st.q("SELECT rule_id, status, substr(title,1,60) t, substr(note,1,140) n FROM issues WHERE rule_id LIKE 'ASK-1%'")
    print("재처리 ASK-1 이슈", len(rows)); [print(" ", dict(r)) for r in rows[:6]]
    st.close(); V._SINK.close()
os.system("grep -h '구조 분석' %s/logs/run.log | cut -c1-240" % ctx.run_dir)
os._exit(0)
