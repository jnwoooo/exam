# 여러 실행의 결과(수정, 이슈, 물음 묶음)가 같은지 본다. 사용: cmp.py <폴더> <꼬리표 앞글자>
import json, glob, os, re, sys, difflib
d0, pre = sys.argv[1], sys.argv[2]
def load(t):
    d = json.load(open("%s/%s.json" % (d0, t)))
    ps = sorted(re.sub(r"\s+", " ", open(f, encoding="utf-8").read()) for f in glob.glob(os.path.join(d["run"], "logs", "llm", "task*_prompt.txt")))
    e = [(x['path'], x['before'], x['after'], x['status']) for x in d['edits']]
    i = [(x['path'], x['line'], x['rule_id'], x['status'], x['note']) for x in d['issues']]
    return d, ps, e, i
for mode in ("-", "propagate"):
    tags = sorted(os.path.basename(p)[:-5] for p in glob.glob("%s/%s*_%s.json" % (d0, pre, mode)))
    b = load(tags[0]); print("== %s %s calls %d" % (pre, mode, b[0]["llm_calls"]))
    for t in tags[1:]:
        x = load(t)
        print(" ", t, "calls", x[0]["llm_calls"], "edits", x[2] == b[2], "issues", x[3] == b[3], "prompts", x[1] == b[1], len(x[1]), len(b[1]))
        if x[1] != b[1]:
            only = [p for p in x[1] if p not in b[1]]
            oth = [p for p in b[1] if p not in x[1]]
            if only and oth:
                sm = difflib.SequenceMatcher(None, oth[0], only[0])
                for op in [o for o in sm.get_opcodes() if o[0] != "equal"][:3]:
                    print("     차이:", repr(oth[0][max(0,op[1]-60):op[2]+60])[:300], "\n        ->", repr(only[0][max(0,op[3]-60):op[4]+60])[:300])
