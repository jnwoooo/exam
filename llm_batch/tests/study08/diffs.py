import json, os, sys, difflib, glob
tag = sys.argv[1]
r = json.load(open("out/%s.json" % tag, encoding="utf-8"))
ch = os.path.join(r["run"], "out", "changed")
for p in sorted(glob.glob(ch + "/**/*.*", recursive=True)):
    rel = os.path.relpath(p, ch)
    a = open(os.path.join("pkg", rel), "rb").read().decode("cp949").replace("\r\n", "\n").split("\n")
    b = open(p, "rb").read().decode("cp949").replace("\r\n", "\n").split("\n")
    d = [l for l in difflib.unified_diff(a, b, lineterm="", n=0) if not l.startswith(("---", "+++"))]
    if d:
        print("##", rel)
        print("\n".join(d))
print("== 수동 검토")
for i in r["issues"]:
    if i["status"] == "manual":
        print(" %s:%s [%s] %s | %s" % (i["path"], i["line"], i["rule_id"], i["title"][:50], (i["note"] or "")[:150]))
print("== 검증", sorted({(v["level"], v["result"][:3]) for v in r["verif"]}))
