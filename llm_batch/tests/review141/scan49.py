# 49: 재처리 후보(실패한 곳)가 살아 있는 기준 수정의 범위 한가운데 있는 경우가 실제 실행 결과에 있는지 센다
import sqlite3, glob, os, sys
LIVE = ("accepted", "applied", "verified")
def shift(pos, edits):
    d = 0
    for e in edits:
        if e[1] <= pos: d += len(e[2]) - (e[1] - e[0])
        elif e[0] < pos: return None
        else: break
    return pos + d
runs, cands, inside = 0, 0, []
for db in glob.glob(sys.argv[1] + "/**/state.db", recursive=True):
    if "_r" in os.path.basename(os.path.dirname(db)): continue
    try:
        c = sqlite3.connect(db)
        rows = c.execute("SELECT id,path,line,start,status,source,rule_id FROM issues WHERE llm=1 AND status IN ('manual','pending') AND source IN ('rule','request')").fetchall()
    except Exception:
        continue
    runs += 1
    for iid, path, line, start, stt, src, rid in rows:
        cands += 1
        e0 = c.execute("SELECT start,end,after FROM edits WHERE path=? AND base='snapshot' AND status IN (?,?,?) ORDER BY start,end,id", (path,) + LIVE).fetchall()
        p = shift(start or 0, e0)
        if p is None: continue
        for s, e, nid in c.execute("SELECT start,end,id FROM edits WHERE path=? AND base='post_rule' AND status IN (?,?,?)", (path,) + LIVE):
            if s < p < e: inside.append((db.replace(sys.argv[1], "")[:70], path, line, rid, stt, nid))
print("실행", runs, "실패한 곳", cands, "기준 수정 범위 안", len(inside))
for x in inside[:10]: print(" ", x)
