"""기준 판 이후 바뀐 함수를 문서에 표시한다: 손으로 쓴 설명의 함수 링크와, 생성 구역(전체 함수 목록)을 지금 코드에 맞춘다.
사용: python tools/mkchangemd.py <기준 판 vupdate.py> <vupdate.py> <문서.md> [<문서.md> …]
  - 상태 표시: 🆕 기준 판에 없던 함수, ✏️ 코드가 바뀐 함수(설명 글·주석 빼고 구문이 다름), 📝 설명 글·주석만 바뀐 함수, 표시 없음 = 그대로.
  - 문서의 '[`이름`](…vupdate.py#L줄)' 링크는 지금 줄 번호로, 링크 앞 상태 표시는 지금 상태로 다시 적는다.
  - '<!-- 생성:시작 -->' 과 '<!-- 생성:끝 -->' 사이는 구역별·단계별 바뀐 수와 전체 함수 목록으로 다시 만든다.
  - 함수 설명과 쓰는 단계는 tools/mkfuncmd.py 의 계산을 그대로 쓴다(function.md 와 같은 글).
기준 판 파일은 git 에서 꺼낸다(예: git show vupdate-v0.16.24:llm_batch/vupdate.py > /tmp/base.py). 코드를 고친 뒤 다시 돌린다.
이름을 못 찾으면 그 링크를 알리고 1 로 끝난다."""
import ast, collections, os, re, runpy, sys, tempfile

base_py, py = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 기준 판 코드, 지금 코드
docs = sys.argv[3:]                                                # 고칠 문서들

# ---- 함수 설명·쓰는 단계: mkfuncmd.py 를 돌려 계산 결과(전역 값)를 받는다(그 문서는 임시 파일에 쓰고 버린다)
tmp = tempfile.NamedTemporaryFile(suffix=".md", delete=False)      # mkfuncmd 가 쓸 임시 문서
tmp.close()
argv0 = sys.argv                                                   # 이 도구의 인자를 잠시 보관
sys.argv = [os.path.join(os.path.dirname(__file__), "mkfuncmd.py"), py, tmp.name]   # mkfuncmd 의 인자
_stdout = sys.stdout                                               # mkfuncmd 의 결과 한 줄은 숨긴다
sys.stdout = open(os.devnull, "w")
try:
    G = runpy.run_path(sys.argv[0])                                # mkfuncmd 의 전역 값(FN, CL, SEC, desc, sec_of, use_text, USE, ROOT …)
finally:
    sys.stdout.close()
    sys.stdout, sys.argv = _stdout, argv0                          # 되돌린다
    os.unlink(tmp.name)                                            # 임시 문서 지우기
FN, CL, SEC, desc, sec_of, use_text, USE, ROOT = (G[k] for k in ("FN", "CL", "SEC", "desc", "sec_of", "use_text", "USE", "ROOT"))
NODES = dict(list(FN.items()) + list(CL.items()))                  # 지금 판의 최상위 함수·클래스
src = open(py, encoding="utf-8").read()                            # 지금 코드
L = src.split("\n")                                                # 지금 코드의 줄

# ---- 기준 판
bsrc = open(base_py, encoding="utf-8").read()                      # 기준 판 코드
BT = ast.parse(bsrc)                                               # 기준 판 구문 트리
BN = {n.name: n for n in BT.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}   # 기준 판 최상위 함수·클래스
m_ = re.search(r'^VERSION = "([^"]+)"', bsrc, re.M)                # 기준 판 번호
BASE_V = m_.group(1) if m_ else "기준"
m_ = re.search(r'^VERSION = "([^"]+)"', src, re.M)                 # 지금 판 번호
NOW_V = m_.group(1) if m_ else "지금"
BV = tuple(int(x) for x in BASE_V.split(".")) if re.match(r"^\d+(\.\d+)*$", BASE_V) else (0,)


def code_dump(node):
    """설명 글(docstring)을 뺀 구문 덤프: 주석·설명만 바뀐 것과 코드가 바뀐 것을 가른다"""
    node = ast.parse(ast.unparse(node)).body[0]                    # 사본(원본 트리는 건드리지 않는다)
    for n in ast.walk(node):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            b0 = n.body[0]
            if isinstance(b0, ast.Expr) and isinstance(getattr(b0, "value", None), ast.Constant) and isinstance(b0.value.value, str):
                n.body = n.body[1:] or [ast.Pass()]                # 설명 글 빼기
    return ast.dump(node, include_attributes=False)


def seg(text, node):
    """함수의 원문(줄 번호를 빼고 견주려고 본문 글만)"""
    return ast.get_source_segment(text, node) or ""


STATUS = {}                                                        # 이름 -> 🆕/✏️/📝/""
for name, node in NODES.items():
    if name not in BN:
        STATUS[name] = "🆕"
    elif code_dump(node) != code_dump(BN[name]):
        STATUS[name] = "✏️"
    elif seg(src, node) != seg(bsrc, BN[name]):
        STATUS[name] = "📝"
    else:
        STATUS[name] = ""
GONE = [n for n in BN if n not in NODES]                           # 없어진 함수


def tags(name):
    """함수 원문의 판 표시 가운데 기준 판보다 뒤의 것(그 함수를 바꾼 판)"""
    vs = set()
    for v in re.findall(r"\((0\.\d+\.\d+)", seg(src, NODES[name])):
        t = tuple(int(x) for x in v.split("."))
        if t > BV:
            vs.add(t)
    return ", ".join("%d.%d.%d" % t for t in sorted(vs))


def icon_cnt(names):
    """이름들의 상태별 수"""
    c = collections.Counter(STATUS[n] for n in names)
    return c["🆕"], c["✏️"], c["📝"]


def build(rel):
    """생성 구역의 글(rel: 문서 기준 코드 경로)"""
    by_sec = collections.defaultdict(list)                         # 구역 번호 -> 이름들(줄 순서)
    for name, node in sorted(NODES.items(), key=lambda kv: kv[1].lineno):
        by_sec[sec_of(node.lineno)].append(name)
    new_, chg_, doc_ = icon_cnt(NODES)
    O = ["", "기준 판 %s 과 지금 판 %s 의 최상위 함수·클래스를 견줬다: 모두 %d 개 — 🆕 새 함수 %d, ✏️ 코드 바뀜 %d, 📝 설명·주석만 바뀜 %d, 그대로 %d, 없어짐 %d."
         % (BASE_V, NOW_V, len(NODES), new_, chg_, doc_, len(NODES) - new_ - chg_ - doc_, len(GONE)), ""]
    O += ["### 구역별 바뀐 수", "", "| 구역 | 함수 | 🆕 | ✏️ | 📝 |", "|---|---:|---:|---:|---:|"]
    for k, (a, t) in enumerate(SEC):
        if by_sec.get(k):
            n_, c_, d_ = icon_cnt(by_sec[k])
            mark = "**" if (n_ or c_) else ""
            O.append("| %s[%s](#c%02d)%s | %d | %s | %s | %s |" % (mark, t, k, mark, len(by_sec[k]), n_ or "", c_ or "", d_ or ""))
    O += ["", "### 단계별 바뀐 수", "",
          "단계 함수에서 호출을 따라가 닿는 함수 가운데 바뀐 것의 수다(한 함수가 여러 단계에서 쓰이면 단계마다 센다).", "",
          "| 단계 | 단계 함수 | 하는 일 | 닿는 함수 | 🆕 | ✏️ |", "|---|---|---|---:|---:|---:|"]
    for tag, f in ROOT:
        reach = [n for n in NODES if tag in USE.get(n, set())]
        n_, c_, _d = icon_cnt(reach)
        O.append("| %s | %s[`%s`](%s#L%d) | %s | %d | %s | %s |" % (tag, (STATUS[f] + " ") if STATUS[f] else "", f, rel, NODES[f].lineno, desc(f, NODES[f]),
                                                                   len(reach), n_ or "", c_ or ""))
    O += ["", "### 전체 함수", "",
          "구역마다 펼쳐 본다. 바뀐 함수가 있는 구역은 펼쳐 두었다. '판' 은 그 함수 안의 판 표시 가운데 %s 보다 뒤의 것이다." % BASE_V]
    for k, (a, t) in enumerate(SEC):
        names = by_sec.get(k)
        if not names:
            continue
        n_, c_, d_ = icon_cnt(names)
        cnt = " · ".join(x for x in ("🆕 %d" % n_ if n_ else "", "✏️ %d" % c_ if c_ else "", "📝 %d" % d_ if d_ else "") if x) or "바뀜 없음"
        O += ["", '<a id="c%02d"></a>' % k, "", "<details%s><summary><b>%s</b> — %d 개 (%s)</summary>" % (" open" if (n_ or c_) else "", t, len(names), cnt), "",
              "| 상태 | 줄 | 함수 | 하는 일 | 쓰는 단계 | 판 |", "|:---:|---:|---|---|---|---|"]
        for name in names:
            node = NODES[name]
            O.append("| %s | [%d](%s#L%d) | %s`%s` | %s | %s | %s |" % (STATUS[name], node.lineno, rel, node.lineno, "클래스 " if name in CL else "",
                                                                    name, desc(name, node), use_text(name), tags(name)))
        O += ["", "</details>"]
    if GONE:
        O += ["", "### 없어진 함수", "", "| 기준 판 줄 | 함수 | 기준 판에서 하던 일 |", "|---:|---|---|"]
        for name in GONE:
            d = ast.get_docstring(BN[name]) or ""
            O.append("| %d | `%s` | %s |" % (BN[name].lineno, name, G["clean"](d) if d else "—"))
    return "\n".join(O) + "\n"


LINK = re.compile(r"(?:(🆕|✏️|📝) )?\[`([A-Za-z_]\w*)`\]\(([^)#\s]*vupdate\.py)#L\d+\)")   # [상태 ][`이름`](경로#L줄)
GEN = re.compile(r"(<!-- 생성:시작 -->\n).*?(<!-- 생성:끝 -->)", re.S)   # 생성 구역
names_all = {}                                                     # 링크로 쓸 수 있는 이름 -> 줄(함수·클래스·상수)
for n in ast.parse(src).body:
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        names_all[n.name] = n.lineno
    elif isinstance(n, ast.Assign):
        for t in n.targets:
            for x in (t.elts if isinstance(t, ast.Tuple) else [t]):
                if isinstance(x, ast.Name):
                    names_all.setdefault(x.id, n.lineno)
bad = 0                                                            # 못 찾은 링크 수
for md in docs:
    rel = os.path.relpath(py, os.path.dirname(os.path.abspath(md))).replace(os.sep, "/")   # 문서 기준 코드 경로
    text = open(md, encoding="utf-8").read()

    def fix(m):
        """링크 하나: 지금 줄과 상태로"""
        global bad
        name = m.group(2)
        if name not in names_all:
            bad += 1
            print("%s: 코드에 없는 이름 %s" % (md, name))
            return m.group(0)
        st = STATUS.get(name, "")                                  # 상수는 상태 표시 없음
        return "%s[`%s`](%s#L%d)" % ((st + " ") if st else "", name, rel, names_all[name])

    parts = GEN.split(text)                                        # [앞, 시작 표시, (옛 생성), 끝 표시, 뒤] 꼴(생성 구역이 없으면 [전체])
    if len(parts) == 4:
        head, start, end, tail = parts
        text = LINK.sub(fix, head) + start + build(rel) + end + LINK.sub(fix, tail)
    else:
        text = LINK.sub(fix, text)
    open(md, "w", encoding="utf-8", newline="\n").write(text)
    n_, c_, d_ = icon_cnt(NODES)
    print("%s: 기준 %s -> %s, 함수 %d(🆕 %d, ✏️ %d, 📝 %d, 없어짐 %d), 생성 구역 %s" % (md, BASE_V, NOW_V, len(NODES), n_, c_, d_, len(GONE),
                                                                     "다시 만듦" if len(parts) == 4 else "없음"))
sys.exit(1 if bad else 0)
