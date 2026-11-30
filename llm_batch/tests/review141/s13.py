"""VS2012·2013 시험 패키지로 판 하나를 돌린다. 사용: python study13.py <vupdate.py 폴더> <결과 폴더> <꼬리표> <패키지> <원본 VS> [impact 또는 -] [nocl] [cursor] [keep] [noq5]
모델은 '이상적인 모의 sLLM'(물음을 규칙대로 읽어 그럴듯하게 고친다), 컴파일러는 cl 대신 g++ -fsyntax-only(+대용 헤더)."""
import json, os, re, shutil, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
vdir, outdir, tag = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
pkg_arg, from_vs = os.path.abspath(sys.argv[4]), sys.argv[5]
impact = sys.argv[6] if len(sys.argv) > 6 else ""
nocl = "nocl" in sys.argv[7:]
cursor = "cursor" in sys.argv[7:]
keep = "keep" in sys.argv[7:]
noq5 = "noq5" in sys.argv[7:]
sys.path.insert(0, vdir)
import vupdate as V
HERE = "/home/claude/build/v090/work/tests/study13"
SHIM = os.path.join(HERE, "..", "study08", "shim.h")
Q = {
    "Q1": "환경 업그레이드에 필요한 소스 호환성 수정과 디플리케이트 함수의 호환 대체를 수행해주세요, data를 배열이나 숫자 위치로 읽고쓰는 부분은 기존 구조체와 필드 접근을 사용하도록 개선해주세요.",
    "Q2": "Calc 함수에 int nMode 인자를 추가하고, 호출하는 곳은 0을 넘기도록 맞춰 주세요.",
    "Q3": "MakeKey 함수에 버퍼 크기 인자(size_t nSize)를 추가하고 호출하는 곳도 맞춰 주세요.",
    "Q4": "WriteLog 호출에 __LINE__ 인자를 추가해 주세요.",
    "Q5": "LogLine 함수에 int nLine 인자를 추가하고, 호출하는 곳은 __LINE__ 을 넘기도록 맞춰 주세요.",
}
INTENTS = {
    "Q1": [{"type": "compat", "instruction": "VS2022 환경 업그레이드에 필요한 소스 호환성 수정과 사용 중단(deprecated) 함수의 호환 대체를 한다", "names": [], "words": [], "construct": "any", "files": []},
           {"type": "array_to_struct", "instruction": "data 를 배열이나 숫자 위치로 읽고 쓰는 부분을 기존 구조체와 필드 접근을 사용하도록 고친다", "names": [], "words": [], "construct": "any", "files": []}],
    "Q2": [{"type": "modify", "instruction": "Calc 함수에 int nMode 인자를 추가하고, 호출하는 곳은 0을 넘기도록 맞춘다", "names": ["Calc"], "words": [], "construct": "any", "files": []}],
    "Q3": [{"type": "modify", "instruction": "MakeKey 함수에 버퍼 크기 인자(size_t nSize)를 추가하고 호출하는 곳도 맞춘다", "names": ["MakeKey"], "words": [], "construct": "any", "files": []}],
    "Q4": [{"type": "modify", "instruction": "WriteLog 호출에 __LINE__ 인자를 추가한다", "names": ["WriteLog"], "words": [], "construct": "call", "files": []}],
    "Q5": [{"type": "modify", "instruction": "LogLine 함수에 int nLine 인자를 추가하고, 호출하는 곳은 __LINE__ 을 넘기도록 맞춘다", "names": ["LogLine"], "words": [], "construct": "any", "files": []}],
}


def block(search, replace):
    return "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE" % (search, replace)


def args_end(s, i):
    """s[i] 가 '(' 일 때 짝이 되는 ')' 의 위치"""
    d = 0
    for k in range(i, len(s)):
        if s[k] == "(":
            d += 1
        elif s[k] == ")":
            d -= 1
            if d == 0:
                return k
    return -1


def add_arg(line, name, make):
    """name( ... ) 호출마다 make(인자 글) 로 인자를 더한다. 정의·선언(앞에 타입)은 건드리지 않는다"""
    out, i = "", 0
    for m in re.finditer(r"(?<![\w.>])%s\s*\(" % re.escape(name), line):
        if m.start() < i:
            continue
        pre = line[:m.start()].rstrip()
        if re.search(r"(?:\bint|\bvoid|\bstatic|\bchar|\*)\s*$", pre) and not re.search(r"[=(,]\s*$", pre):
            continue                                              # 정의·선언
        op = m.end() - 1
        cl = args_end(line, op)
        if cl < 0:
            continue
        inner = line[op + 1:cl]
        out += line[i:op + 1] + make(inner) + ")"
        i = cl + 1
    return out + line[i:]


def fix_line(line, rid, guide):
    g = guide
    if rid.endswith("-FIX"):
        for m in re.finditer(r"`([^`]+)` : 버퍼 (\w+) 의 위치 \d+, 길이 \S+ = \S+\. 위치를 나타내는 식 -> (offsetof\([^)]*\)(?: \+ \d+)?)", g):
            if " ".join(line.split()) == m.group(1):
                buf, rep = m.group(2), m.group(3)
                mm = re.search(r"\b%s\s*\+\s*" % re.escape(buf), line)
                if mm:
                    j, d = mm.end(), 0
                    for k in range(j, len(line)):
                        if line[k] == "(":
                            d += 1
                        elif line[k] == ")":
                            if d == 0:
                                break
                            d -= 1
                        elif line[k] == "," and d == 0:
                            break
                    return line[:j] + rep + line[k:]
        return line
    if rid.startswith("R-T3-CRT") or "보안 함수" in g:
        def sec(name, newname):
            def mk(inner):
                a0 = inner.split(",")[0].strip()
                if re.match(r"^[A-Za-z_]\w*$", a0):
                    return "%s, sizeof(%s),%s" % (a0, a0, inner[len(inner.split(",")[0]) + 1:] if "," in inner else "")
                return None
            return mk
        for name in ("strcpy", "strcat", "sprintf"):
            def mk(inner, name=name):
                parts = inner.split(",", 1)
                a0 = parts[0].strip()
                if not re.match(r"^[A-Za-z_]\w*$", a0) or len(parts) < 2:
                    raise ValueError
                return "%s, sizeof(%s),%s" % (a0, a0, parts[1])
            try:
                new = add_arg(line, name, mk)
            except ValueError:
                continue
            if new != line:
                line = re.sub(r"\b%s\s*\(" % name, name + "_s(", new, count=1)
        return line
    if "Calc" in g and "nMode" in g:
        if re.search(r"\bstatic int Calc\(int v\)", line):
            return line.replace("Calc(int v)", "Calc(int v, int nMode)")
        return add_arg(line, "Calc", lambda a: a + ", 0")
    if "MakeKey" in g and ("nSize" in g or "size_t" in g):
        if "MakeKey(char* pOut)" in line:
            return line.replace("MakeKey(char* pOut)", "MakeKey(char* pOut, size_t nSize)")
        hm = re.search(r"\bint MakeKey\((char\* pOut, [^)]*)\)", line)
        if hm and SCOPE_Q[0]:                                  # (0.11.4) 같은 요청의 다른 범위 물음: 이상적인 모델은 이 범위의 MakeKey 에도 크기 인자를 더한다
            return line.replace(hm.group(0), "int MakeKey(%s, size_t nSize)" % hm.group(1))
        return add_arg(line, "MakeKey", lambda a: "%s, sizeof(%s)" % (a, a.split(",")[0].strip()))
    if "LogLine" in g and "nLine" in g:
        if re.search(r"\bvoid LogLine\(const char\* pMsg\)", line):
            return line.replace("LogLine(const char* pMsg)", "LogLine(const char* pMsg, int nLine)")
        return add_arg(line, "LogLine", lambda a: a + ", __LINE__")
    if "WriteLog" in g and "__LINE__" in g:
        return add_arg(line, "WriteLog", lambda a: "__LINE__, " + a)
    return line


SCOPE_Q = [False]


def answer(user):
    SCOPE_Q[0] = "[같은 요청의 다른 범위]" in user                # 첫 차례에는 놓치고(다른 꼴의 머리), 다시 물으면 고친다
    if "[요청 원문]" in user:
        txt = user.split("[요청 원문]")[1]
        for k, q in Q.items():
            if q[:25] in txt:
                return json.dumps({"intents": INTENTS[k]}, ensure_ascii=False)
        return json.dumps({"intents": []})
    if "[후보]" in user and '"keep"' in user:
        nums = re.findall(r"(?m)^\s*(\d+)\.", user.split("[후보]")[1])
        return json.dumps({"keep": [int(x) for x in nums]})
    if "[검토할 변경]" in user:
        return "\n".join("R%s: OK" % n for n in sorted(set(re.findall(r"\bR(\d+)\b", user)), key=int)) or "R1: OK"
    m = re.search(r"-----BEGIN CODE-----\n(.*)\n-----END CODE-----", user, re.S)
    if not m:
        return "NO_CHANGE"
    code = m.group(1).split("\n")
    gm0 = re.search(r"\n\[수정 지침\]\n(.*?)\n\[수정 대상 줄\] \(", user, re.S)
    guide = gm0.group(1) if gm0 else ""
    tg = re.findall(r"(?m)^- (\d+)번째 줄 \[([^\]]+)\]:", user)
    blocks, seen = [], set()
    for n, rids in tg:
        n = int(n)
        if n in seen or not (0 < n <= len(code)):
            continue
        line = code[n - 1]
        new = line
        for rid in [x.strip() for x in rids.split(",")]:
            gm = re.search(r"(?m)^- \[%s\] (.*)$" % re.escape(rid), guide)   # 그 줄의 지침만 본다
            new = fix_line(new, rid, gm.group(1) if gm else "")
        if new != line:
            seen.add(n)
            s, r = line, new
            if code.count(line) > 1 and n > 1:
                s, r = code[n - 2] + "\n" + line, code[n - 2] + "\n" + new
            blocks.append(block(s, r))
    return "\n".join(blocks) or "NO_CHANGE"


class Mock:
    def __init__(self):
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
                import random as _r, time as _t; _t.sleep(_r.random() * float(os.environ.get('JIT', '0')))
                user = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["messages"][-1]["content"]
                outer.prompts.append(user)
                try:
                    out = answer(user)
                except Exception as e:
                    out = "NO_CHANGE"
                    print("모의 응답 오류:", type(e).__name__, e)
                self._send({"choices": [{"message": {"content": out}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}})
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/v1" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


def gxx_cl(tools, src_abs, cwd, flags, timeout, arch="x86"):
    args = ["g++", "-fsyntax-only", "-x", "c++", "-w", "-include", SHIM]
    for f in flags:
        if f.startswith("/I"):
            args.append("-I" + f[2:].strip('"').replace("\\", "/"))
        elif f.startswith("/D"):
            args.append("-D" + f[2:])
    if os.environ.get("CLLOG"):                     # 52: 컴파일 입력(파일 글, 옵션, 닿는 헤더 글)을 적는다
        import hashlib, glob as _g
        _inc = "".join(sorted(open(f, "rb").read().decode("latin-1") for d in [os.path.dirname(src_abs)] + [a[2:] for a in args if a.startswith("-I")] for f in _g.glob(os.path.join(d, "*.h"))))
        open(os.environ["CLLOG"], "a").write("%s\t%s\n" % (os.path.basename(src_abs), hashlib.sha256((open(src_abs, "rb").read().decode("latin-1") + "|".join(args) + _inc).encode("latin-1", "replace")).hexdigest()[:12]))
    p = subprocess.run(args + [src_abs], capture_output=True, cwd=cwd, timeout=60)
    text = p.stderr.decode("utf-8", "replace")
    diags = [{"file": m.group(1), "line": int(m.group(2)), "kind": m.group(3), "code": "G%04d" % (len(m.group(4)) % 9999), "msg": m.group(4)}
             for m in re.finditer(r"(?m)^(.*?):(\d+):(?:\d+:)?\s*(fatal error|error):\s*(.*)$", text)]
    return True, diags, text


if not nocl:
    V.find_tools = lambda vs_path="", sdk_path="": {"platform": "win32(모의)", "cl_all": ["fake"], "cl_modern": "fake-cl.exe", "cl_2008": "", "sdk_math_h": "fake",
                                                      "mfc_afxwin_h": "", "vs_root": "fake", "vsdevcmd": "fake", "cl_in_path": "", "vs_path_given": vs_path}
    V.smoke_test_compiler = lambda ctx: (True, "정상(모의 컴파일러)")
    V.get_vs_env = lambda tools, arch="x86": {"PATH": os.environ.get("PATH", "")}
    V.run_cl_syntax = gxx_cl
mock = Mock()
pkg = pkg_arg
work = os.path.join(outdir, tag)
shutil.rmtree(work, ignore_errors=True)
over = dict(from_vs=from_vs, no_compile=nocl, max_parallel=int(os.environ.get("MP","2")), ask=[(os.environ.get("Q1ALT") or Q[k]) if k == "Q1" else Q[k] for k in ("Q1", "Q2", "Q3", "Q4") + (() if noq5 else ("Q5",))])
if keep:
    over["backups"] = "keep"
if os.environ.get("SCRT"):
    over["scrt_track"] = os.environ["SCRT"]
if impact and impact != "-":
    over["impact"] = impact
if cursor:                                                     # 전문 버퍼를 요청 파일로(cursor: replace), Q1 은 호환 의도만
    INTENTS["Q1"] = INTENTS["Q1"][:1]
    req = os.path.join(outdir, tag + "_req.json")
    open(req, "w", encoding="utf-8").write(json.dumps({"features": [{"id": "REQ-BUF", "type": "buffer_fields", "cursor": "replace"},
                                                                     {"id": "REQ-REC", "type": "record_group"}]}))
    over["request"] = req
if os.environ.get("FIXLV"):                                   # (0.15.0) 수정 단계
    over["fix_level"] = os.environ["FIXLV"]
if os.environ.get("CFG"):                                     # (0.15.0) 설정 파일(단계 안의 값을 따로 줄 때)
    over["server_config"] = os.environ["CFG"]
ctx = V._make_ctx(V._selftest_ns(work, pkg, mock.url, **over))
code = V.run_pipeline(ctx, [s for s, _n in V.STAGES])
st = ctx.store
res = {"version": V.VERSION, "tag": tag, "code": code, "run": ctx.run_dir, "grade": ctx.grade, "llm_calls": len(mock.prompts),
       "issues": [dict(r) for r in st.q("SELECT id, path, line, source, rule_id, status, substr(title,1,90) AS title, substr(note,1,240) AS note FROM issues ORDER BY path, line")],
       "edits": [dict(r) for r in st.q("SELECT path, origin, ref, before, after, status, substr(note,1,200) AS note FROM edits ORDER BY path, start")],
       "verif": [dict(r) for r in st.q("SELECT path, level, result, substr(detail,1,200) AS detail FROM verifications")]}
st.close()
V._SINK.close()
json.dump(res, open(os.path.join(outdir, tag + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(tag, V.VERSION, "종료", code, "등급", res["grade"], "sLLM", res["llm_calls"])
os._exit(0)
