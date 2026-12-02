"""0.15.5: 수정 블록 정리, 겹친 수정 후보와 재판정, 최종 결과 기준 판정, 인코딩 판별 불가 파일, 요청 작업의 실패 처리 재료(문서 66).
사용: python test_v155.py <vupdate.py 가 있는 폴더> <작업 폴더>
모의 sLLM(이 파일의 Mock)을 쓴다. 컴파일 검사는 하지 않는다(--no-compile)."""
import json, os, re, shutil, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    checks.append((name, bool(cond)))


class Mock:
    """answer(user) 가 돌려주는 글로 답한다"""

    def __init__(self, answer):
        self.prompts, outer = [], self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, obj):
                b = json.dumps(obj).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                self._send({"data": [{"id": "mock"}]})

            def do_POST(self):
                user = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["messages"][-1]["content"]
                outer.prompts.append(user)
                self._send({"choices": [{"message": {"content": answer(user)}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


def blk(a, b):
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (a, b)


def intents(*instr, names=("fopen",)):
    return json.dumps({"intents": [{"type": "modify", "instruction": x, "names": list(names), "words": [], "construct": "any", "files": []}
                                   for x in instr]}, ensure_ascii=False)


def make_pkg(name, files):
    root = os.path.join(work, name)
    for rel, data in files.items():
        if isinstance(data, str):
            data = data.replace("\n", "\r\n").encode("cp949")
        V.write_bytes(os.path.join(root, *rel.split("/")), data)
    return root


def run(tag, pkg, mock, ask, limits=None):
    over = {}
    if limits:
        p = os.path.join(work, tag + "_server.json")
        open(p, "w", encoding="utf-8").write(json.dumps({"limits": limits}))
        over["server_config"] = p
    ctx = V._make_ctx(V._selftest_ns(os.path.join(work, tag), pkg, mock.url, from_vs="2008", no_compile=True, max_parallel=1, ask=ask, **over))
    try:
        V.run_pipeline(ctx, [s for s, _n in V.STAGES])
        st = ctx.store
        res = {"issues": [dict(r) for r in st.q("SELECT * FROM issues ORDER BY id")],
               "edits": [dict(r) for r in st.q("SELECT * FROM edits ORDER BY id")], "rd": ctx.run_dir}
    finally:
        ctx.store.close()
        V._SINK.close()
    rd = res["rd"]
    rdf = lambda *p: open(os.path.join(rd, *p), encoding="utf-8", errors="replace").read() if os.path.isfile(os.path.join(rd, *p)) else ""
    res["log"], res["report"], res["manual"] = rdf("logs", "run.log"), rdf("out", "report.md"), rdf("out", "manual_review.md")
    res["conflicts"], res["unsearched"] = rdf("out", "conflicts.md"), rdf("out", "ask_unsearched.md")

    def out(rel):
        p = os.path.join(rd, "out", "changed", *rel.split("/"))
        return open(p, "rb").read().decode("cp949").replace("\r\n", "\n") if os.path.isfile(p) else ""
    res["out"] = out
    res["prompts"] = [p for p in mock.prompts if "[코드 조각]" in p]
    mock.srv.shutdown()
    return res


# ================================================================ 단위
base = "a\nb\nc\nd\n"
check("줄 단위 합치기: 서로 다른 줄을 고친 두 후보는 합침", V._merge_line_cands(base, ["a\nX\nb\nc\nd\n", "a\nb\nc\nY\n"]) == "a\nX\nb\nc\nY\n")
check("줄 단위 합치기: 같은 자리에 다른 줄을 넣거나 같은 줄을 다르게 고치면 합치지 않음",
      V._merge_line_cands(base, ["a\nX\nb\nc\nd\n", "a\nZ\nb\nc\nd\n"]) is None and V._merge_line_cands(base, ["a\nB1\nc\nd\n", "a\nB2\nc\nd\n"]) is None)
check("줄 단위 합치기: 같은 변경은 하나로", V._merge_line_cands(base, ["a\nX\nb\nc\nd\n", "a\nX\nb\nc\nd\n"]) == "a\nX\nb\nc\nd\n")
e1, e2 = {"start": 5, "end": 9, "after": "x"}, {"start": 5, "end": 9, "after": "x"}
check("같은 블록은 하나로, 범위 겹침(같은 자리에 넣는 두 수정 포함)", V._dedupe_edits([e1, e2])[1] == 1
      and V._span_hit({"start": 3, "end": 3}, {"start": 3, "end": 3}) and not V._span_hit({"start": 0, "end": 3}, {"start": 3, "end": 6}))
bad = "// 깨짐 ".encode("cp949") + b"\xff\xfe" + "\nint f();\n".encode("cp949")
lo = V.decode_lossy(bad)
dk = V.make_doc("x.cpp", bad)
check("판별 불가 파일: 깨진 바이트를 바꿔 읽고 줄을 알려 줌, 고칠 수 없음(roundtrip 거짓)",
      lo is not None and lo[3] == [1] and dk.ok and dk.lossy and not dk.roundtrip and "int f();" in dk.text)
check("판별 불가 파일: NUL 이 많으면 이진 파일로 보고 읽지 않음", V.decode_lossy(b"\x00" * 50 + b"abc") is None and not V.make_doc("y.cpp", b"\x00" * 50 + b"abc").ok)
tk = {"is_ask": True, "fail_ref": {"allowed": ["return -1;"], "hold": "", "ret": "int"}}
eb = lambda a: {"before": "    fp = fopen(p, \"r\");", "after": "    fp = fopen(p, \"r\");\n" + a}
check("실패 처리 검사: 주석뿐인 분기, 함수에 없는 반환값은 받지 않고, 쓰는 값은 받음",
      "주석뿐" in "".join(V._fail_check(tk, eb("    if (fp == NULL) {\n        // 예외 던지기\n    }")))
      and "실패 처리에 없다" in "".join(V._fail_check(tk, eb("    if (fp == NULL)\n        return FALSE;")))
      and V._fail_check(tk, eb("    if (fp == NULL)\n        return(-1);")) == [])
tk2 = {"is_ask": True, "fail_ref": {"allowed": [], "hold": "대상 줄 앞에서 연 자원(buf(malloc))이 있고", "ret": "int"}}
check("실패 처리 검사: 근거가 없으면 보류 사유", V._fail_check(tk2, eb("    if (fp == NULL)\n        return -1;"))[0].startswith("보류(실패 처리 근거 없음)"))

# ================================================================ 1. 같은 줄의 두 요청(의미 분석 2개): 겹친 블록 -> 구체적인 되묻기 -> 한 블록. 짧은 함수는 전체를 조각으로
FILL = "".join("    n += 1;\n" for _ in range(50))
SRC1 = ("#include <stdio.h>\nint Load(const char* path)\n{\n    FILE* fp;\n    int n = 0;\n    if (path == NULL)\n        return -1;\n" + FILL +
        "    fp = fopen(path, \"r\");\n    fclose(fp);\n    return n;\n}\n")
FO = '    fp = fopen(path, "r");'
GOOD = FO + "\n    if (fp == NULL)\n        return -1;"


def ans1(user):
    if "[요청 원문]" in user:
        return intents("fopen 결과가 NULL 인지 검사한다", "fopen 이 실패하면 처리한다")
    if "[이전 응답이 기각된 이유]" in user and "함께 반영" in user:
        return blk(FO, GOOD)
    return blk(FO, GOOD) + "\n" + blk(FO, FO + "\n    if (fp == NULL) {\n        // 예외 던지기\n    }")


r1 = run("p1", make_pkg("P1", {"Src/A.cpp": SRC1}), Mock(ans1), ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
p0 = r1["prompts"][0] if r1["prompts"] else ""
check("처음 지침: 같은 줄에 서로 다른 요청 두 개가 걸려 한 블록으로 쓰라고 안내", "서로 다른 요청이 함께 걸린 곳(58줄)" in p0)
check("[참고: 이 함수의 실패 처리]: 반환형 int, 실패 분기의 return -1(1번), 쓸 수 있는 처리", "[참고: 이 함수의 실패 처리]" in p0
      and "반환형 int" in p0 and "`return -1;`(1번)" in p0 and "다음 중 하나만 쓴다: `return -1;`" in p0)
check("짧은 함수(60줄)는 함수 전체와 앞뒤 줄을 합친 범위(2줄부터)를 조각으로(앞뒤 40줄만이면 함수 머리가 빠짐)",
      re.search(r"파일 Src/A\.cpp, 원본 2~6[12]줄", p0) is not None)
check("겹친 블록: 응답 전체를 버리지 않고 겹친 줄과 그 줄의 요청을 알려 다시 물음",
      len(r1["prompts"]) >= 2 and "블록 1, 2 이(가) 같은 58~58줄을 서로 다르게 고친다" in r1["prompts"][1] and "[ASK-1-1]" in r1["prompts"][1])
check("다시 받은 한 블록을 넣음(두 요청 모두 수정됨)", GOOD + "\n    fclose(fp);" in r1["out"]("Src/A.cpp")
      and all(i["status"] == "fixed" for i in r1["issues"] if i["rule_id"].startswith("ASK-1-")))

# ================================================================ 2. 실패 처리 검사의 되묻기: 주석뿐 -> 없는 반환값 -> 쓰는 값
SRC2 = "#include <stdio.h>\nint Load(const char* path)\n{\n    FILE* fp;\n    if (path == NULL)\n        return -1;\n    fp = fopen(path, \"r\");\n    fclose(fp);\n    return 0;\n}\n"


def ans2(user):
    if "[요청 원문]" in user:
        return intents("fopen 뒤에 NULL 처리를 넣는다")
    if "실패 처리에 없다" in user:
        return blk(FO, GOOD)
    if "주석뿐" in user:
        return blk(FO, FO + "\n    if (fp == NULL)\n        return FALSE;")
    return blk(FO, FO + "\n    if (fp == NULL) {\n        // 익셉션 던지기\n    }")


r2 = run("p2", make_pkg("P2", {"Src/A.cpp": SRC2}), Mock(ans2), ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
check("주석만 넣은 분기는 받지 않고 '주석뿐'으로 다시 물음", len(r2["prompts"]) >= 2 and "새 분기의 본문이 비었거나 주석뿐" in r2["prompts"][1])
check("함수에 없는 반환값(return FALSE)은 받지 않고 쓸 수 있는 값을 알려 다시 물음",
      len(r2["prompts"]) >= 3 and "`return FALSE;` 은(는) 이 함수의 실패 처리에 없다. 쓸 수 있는 처리: `return -1;`" in r2["prompts"][2])
check("세 번째 답(return -1)을 넣음", GOOD in r2["out"]("Src/A.cpp"))

# ================================================================ 3. 열린 자원: 정리 경로가 없으면 HOLD, 있으면 goto 만
SRC3 = ("#include <stdio.h>\n#include <stdlib.h>\nint Save(const char* path)\n{\n    char* buf = (char*)malloc(100);\n    FILE* fp;\n"
        "    if (path == NULL)\n        return -1;\n    fp = fopen(path, \"w\");\n    fclose(fp);\n    free(buf);\n    return 0;\n}\n")
SRC3B = ("#include <stdio.h>\n#include <stdlib.h>\nint Save2(const char* path)\n{\n    char* buf = (char*)malloc(100);\n    FILE* fp = NULL;\n"
         "    if (buf == NULL)\n        goto cleanup;\n    fp = fopen(path, \"w\");\n    fclose(fp);\ncleanup:\n    free(buf);\n    return 0;\n}\n")
FW = '    fp = fopen(path, "w");'


def ans3(user):
    if "[요청 원문]" in user:
        return intents("fopen 뒤에 NULL 처리를 넣는다")
    if "Save2" in user:
        return blk(FW, FW + "\n    if (fp == NULL)\n        goto cleanup;")
    if "HOLD: 사유 를 쓴다" in user:
        return "HOLD: 열린 자원 buf 를 정리할 경로가 없음"
    return blk(FW, FW + "\n    if (fp == NULL)\n        return -1;")


r3 = run("p3", make_pkg("P3", {"Src/A.cpp": SRC3, "Src/B.cpp": SRC3B}), Mock(ans3), ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
pa = next((p for p in r3["prompts"] if "Save(" in p), "")
pb = next((p for p in r3["prompts"] if "Save2" in p), "")
check("열린 자원(buf, malloc)이 있고 정리 경로가 없으면 [참고]가 HOLD 를 지시", "buf(malloc, 5줄)" in pa and "정리 경로(goto 라벨)가 없다" in pa)
ia = [i for i in r3["issues"] if i["path"] == "Src/A.cpp" and i["rule_id"].startswith("ASK-")]
check("모델의 HOLD: 고치지 않고 보류(수동 검토)", ia and ia[0]["status"] == "manual" and (ia[0]["note"] or "").startswith("보류(근거 부족, 모델 판단)")
      and not r3["out"]("Src/A.cpp"))
check("정리 경로가 있으면 goto 만 쓸 수 있고(return 은 아님) 그 수정을 받음",
      "다음 중 하나만 쓴다: `goto cleanup;`" in pb and "goto cleanup;" in r3["out"]("Src/B.cpp").split("fopen")[1])

# ================================================================ 4. 마지막 차례까지 겹침 -> 후보 -> sLLM 재판정(SELECT B, COVERS A)
FA = FO + "\n    if (fp == NULL)\n        return -1;"
FB = FO + "\n    if (!fp)\n        return -1;"


def ans4(pick):
    def ans(user):
        if "[요청 원문]" in user:
            return intents("fopen 결과가 NULL 인지 검사한다", "fopen 이 실패하면 처리한다")
        if "[후보 A]" in user:
            return pick
        return blk(FO, FA) + "\n" + blk(FO, FB)
    return ans


m4 = Mock(ans4("SELECT: B\nCOVERS: A"))
r4 = run("p4", make_pkg("P4", {"Src/A.cpp": SRC2}), m4, ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
check("마지막 차례에도 겹치면 앞 블록을 받고 나머지는 후보로 둠", "처음 상태 candidate" in r4["conflicts"] and "겹친 수정 후보 1개" in r4["log"])
check("재판정 물음: 원문과 후보 A/B 와 각 요청", any("[후보 A]" in p and "[후보 B]" in p and "[원문]" in p for p in m4.prompts))
check("sLLM 이 B 를 고르고 A 의 요청도 이룬다고 답함: B 를 넣고 두 요청 모두 수정됨, conflicts.md 에 기록",
      FB in r4["out"]("Src/A.cpp") and "== NULL" not in r4["out"]("Src/A.cpp").split("fopen")[1]
      and all(i["status"] == "fixed" for i in r4["issues"] if i["rule_id"].startswith("ASK-1-"))
      and "sLLM 이 고름: 후보 B (함께 이룸: A)" in r4["conflicts"] and "겹친 수정" in r4["report"])
r5 = run("p5", make_pkg("P5", {"Src/A.cpp": SRC2}), Mock(ans4("HOLD: 모름")), ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
check("재판정이 보류면 앞 후보(먼저 받은 수정)를 남김", FA in r5["out"]("Src/A.cpp") and "앞 후보를 남김" in r5["conflicts"])
MERGED = FO + "\n    if (fp == NULL || ferror(fp))\n        return -1;"
r6 = run("p6", make_pkg("P6", {"Src/A.cpp": SRC2}), Mock(ans4(blk(FO, MERGED))), ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
check("재판정이 합친 블록을 쓰면 그것으로 바꿈", MERGED in r6["out"]("Src/A.cpp") and "sLLM 이 합침" in r6["conflicts"])

# ================================================================ 5. 부분 수용: 받은 블록은 두고 걸린 블록만 다시 묻기
SRC7 = ("#include <stdio.h>\nint Two(const char* a, const char* b)\n{\n    FILE* fp;\n    FILE* fq;\n    if (a == NULL)\n        return -1;\n"
        "    fp = fopen(a, \"r\");\n    fclose(fp);\n    fq = fopen(b, \"r\");\n    fclose(fq);\n    return 0;\n}\n")
P1L, P2L = '    fp = fopen(a, "r");', '    fq = fopen(b, "r");'
G1, G2 = P1L + "\n    if (fp == NULL)\n        return -1;", P2L + "\n    if (fq == NULL)\n        return -1;"


def ans7(user):
    if "[요청 원문]" in user:
        return intents("fopen 뒤에 NULL 처리를 넣는다")
    if "받아 두었다" in user:
        return blk(P2L, G2)
    return blk(P1L, G1) + "\n" + blk("    fq = fopen(b, \"rb\");", G2)


r7 = run("p7", make_pkg("P7", {"Src/A.cpp": SRC7}), Mock(ans7), ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
check("걸린 블록(SEARCH 불일치)만 다시 묻고 받은 블록은 알려 줌",
      len(r7["prompts"]) >= 2 and "블록 2: SEARCH 가 코드 조각의 원문과 일치하지 않음" in r7["prompts"][1] and "블록 1(8~8줄)은 받아 두었다" in r7["prompts"][1])
check("받아 둔 블록과 다시 받은 블록을 함께 넣음", G1 in r7["out"]("Src/A.cpp") and G2 in r7["out"]("Src/A.cpp"))

# ================================================================ 6. 최종 결과 기준 판정
SRC8 = ("#include <stdio.h>\nint Two(const char* a, const char* b)\n{\n    FILE* fp;\n    FILE* fq;\n    if (a == NULL)\n        return -1;\n"
        "    fp = fopen(a, \"r\");\n    fclose(fp);\n    fp = 0;\n    fp = 0;\n    fq = fopen(b, \"r\");\n    fclose(fq);\n    return 0;\n}\n")
SPAN = '    fp = fopen(a, "r");\n    fclose(fp);\n    fp = 0;\n    fp = 0;\n    fq = fopen(b, "r");'


def ans8(user):
    if "[요청 원문]" in user:
        return intents("fopen 뒤에 NULL 처리를 넣는다")
    return blk(SPAN, SPAN.replace("    fclose(fp);", "    if (fp == NULL)\n        return -1;\n    fclose(fp);", 1))


r8 = run("p8", make_pkg("P8", {"Src/A.cpp": SRC8}), Mock(ans8), ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
i8 = {i["line"]: i for i in r8["issues"] if i["rule_id"].startswith("ASK-")}
check("블록 범위 안이었지만 바뀌지 않은 요청 줄(12줄)은 수정됨이 아니라 수동 검토로",
      i8.get(8, {}).get("status") == "fixed" and i8.get(12, {}).get("status") == "manual" and (i8[12]["note"] or "").startswith("최종 결과 확인"))
SRC9 = ("#include <stdio.h>\nint Two(const char* a, const char* b)\n{\n    FILE* fp;\n    FILE* fq;\n    if (a == NULL)\n        return -1;\n"
        "    fp = fopen(a, \"r\");\n    fq = fopen(b, \"r\");\n    fclose(fp);\n    fclose(fq);\n    return 0;\n}\n")
Q1, Q2 = '    fp = fopen(a, "r");', '    fq = fopen(b, "r");'


def ans9(user):
    if "[요청 원문]" in user:
        return intents("fopen 뒤에 NULL 처리를 넣는다")
    if "[수정 대상 줄]" in user and re.search(r"\[수정 대상 줄\][^\n]*\n- \d+번째 줄 \[ASK-1-1\]: fq", user):
        return blk(Q2, Q2 + "\n    if (fq == NULL) {\n        // 처리\n    }")          # 이 작업은 끝내 받지 못한다
    return blk(Q1, Q1 + "\n    if (fp == NULL)\n        return -1;")


r9 = run("p9", make_pkg("P9", {"Src/A.cpp": SRC9}), Mock(ans9), ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"], limits={"task_max_targets": 1})
i9 = {i["line"]: i for i in r9["issues"] if i["rule_id"].startswith("ASK-")}
check("작업이 실패한 줄(9줄)인데 다른 작업의 수정이 바로 앞에 줄을 넣음: 수동 검토는 그대로, '다른 수정으로 처리된 것으로 보임(확인)'",
      i9.get(9, {}).get("status") == "manual" and (i9[9]["note"] or "").startswith("다른 수정으로 처리된 것으로 보임(확인)")
      and "## 다른 수정으로 처리된 것으로 보이는 곳(확인만, 1건)" in r9["manual"])

# ================================================================ 7. 인코딩 판별 불가 파일: 찾고 보고만, 검색하지 못한 파일
SRC10B = "// 깨진 주석 ".encode("cp949") + b"\xff\xfe" + ("\r\n#include <stdio.h>\r\nvoid G(void)\r\n{\r\n    FILE* fp = fopen(\"x\", \"r\");\r\n}\r\n").encode("cp949")


def ans10(user):
    if "[요청 원문]" in user:
        return intents("fopen 뒤에 NULL 처리를 넣는다")
    return blk(FO, GOOD)


r10 = run("p10", make_pkg("P10", {"Src/A.cpp": SRC2, "Src/B.cpp": SRC10B, "Src/C.cpp": b"\x00" * 300 + b"fopen(x);"}), Mock(ans10),
          ["fopen 뒤에 NULL 처리가 없으면 넣어 주세요"])
ib = [i for i in r10["issues"] if i["path"] == "Src/B.cpp" and i["rule_id"].startswith("ASK-")]
check("판별 불가 파일(B.cpp)의 대상도 찾아 수동 검토로(고치지 않음)", ib and ib[0]["status"] == "manual" and ib[0]["note"].startswith("찾은 곳(고치지 않음): 인코딩 판별 불가")
      and not r10["out"]("Src/B.cpp") and GOOD in r10["out"]("Src/A.cpp"))
check("보고서 3절에 바꿔 읽은 파일과 깨진 줄, 읽지 않은 파일 수", "깨진 바이트를 바꿔 읽은 파일 1개" in r10["report"] and "- Src/B.cpp: 줄 1" in r10["report"]
      and "NUL 이 많아 읽지 않은 소스 1개" in r10["report"])
check("요청 검색에서 빠진 파일(C.cpp)과 까닭을 ask_unsearched.md 에", "Src/C.cpp" in r10["unsearched"] and "이진 파일" in r10["unsearched"])

bad_ = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("[%s] %s" % ("통과" if ok else "실패", n))
print("합계: %d개 중 %d개 통과" % (len(checks), len(checks) - len(bad_)))
sys.exit(1 if bad_ else 0)
