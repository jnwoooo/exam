# 50: limit 모드에서 묶여 빠진 요청(F4)을 propagate 로 바꿔 재처리하려 하면
import sys, os
sys.argv = ["x", "/home/claude/build/v090/work", "/tmp/rv/w50"]
exec(compile(open("/tmp/v141_helpers.py", encoding="utf-8").read(), "h", "exec"))
LOGH = "#pragma once\nvoid LogLine(const char* pMsg);\n"
LOGC = '#include <stdio.h>\n#include "Log.h"\nvoid LogLine(const char* pMsg)\n{\n    puts(pMsg);\n}\n'
TOOLC = '#include "Log.h"\nint ToolMain()\n{\n    LogLine("t");\n    return 0;\n}\n'
K = {"type": "modify", "instruction": "LogLine 에 int nLine 인자를 추가한다", "names": ["LogLine"], "words": [], "construct": "any", "files": ["Src/Log.h", "Src/Log.cpp"]}
ans = ans_factory(K, [(r"LogLine\(const char\* pMsg\)", "LogLine(const char* pMsg, int nLine)")], [(r'LogLine\("t"\)', 'LogLine("t", __LINE__)')])
pkg = make_pkg("P50", (("Src/Log.h", LOGH), ("Src/Log.cpp", LOGC), ("Src/Tool.cpp", TOOLC)))
m = Mock(ans)
b = run("base", pkg, m, ask=["LogLine 에 int nLine 인자를 추가해 주세요"], impact="limit")
tp, lst = topics(b)
print("기준(limit) 주제:", tp)
print("기준 Log.h 바뀜:", changed(b, "Src/Log.h"))
tid = list(tp)[0]
r = retry("r1", b["run"], m, retry_list=mark(b["run"], {tid: ("예", "호출하는 곳도 함께 고친다")}, path=os.path.join(work, "l.md")), impact="propagate")
m.close()
print("재처리 경고:", [l[l.find("]")+1:][:150] for l in r["log"].splitlines() if "impact" in l.lower() and "WARN" in l][:3])
tp2, _ = topics(r)
print("재처리 뒤 주제:", tp2, "Log.h 바뀜:", changed(r, "Src/Log.h"))
os._exit(0)
