"""flow.md 의 코드 링크([`이름`](…vupdate.py#L줄))를 지금 vupdate.py 의 줄 번호로 맞춘다.
사용: python tools/mkflowlinks.py <vupdate.py> <flow.md> [<flow.md> …]
링크 글의 이름(최상위 함수·상수)을 코드에서 찾아 줄 번호와 경로(md 파일 기준 상대 경로)를 다시 적는다.
코드를 고친 뒤 다시 돌린다. 이름을 못 찾으면 그 링크를 알리고 1 로 끝난다(문서를 고치라는 뜻)."""
import ast, os, re, sys

py = os.path.abspath(sys.argv[1])                                  # 줄 번호를 읽을 코드 파일
src = open(py, encoding="utf-8").read()                            # 코드 전체
names = {}                                                         # 이름 -> 정의가 시작하는 줄
for n in ast.parse(src).body:                                      # 최상위 문장만 본다
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)):            # 함수·클래스 정의
        names[n.name] = n.lineno                                   # def 줄
    elif isinstance(n, ast.Assign):                                # 상수(EXIT_OK, STAGES 등)
        for t in n.targets:                                        # 대입 대상마다
            for x in (t.elts if isinstance(t, ast.Tuple) else [t]):  # a, b = … 꼴도 낱낱이
                if isinstance(x, ast.Name):                        # 이름 대입만
                    names.setdefault(x.id, n.lineno)               # 처음 정의한 줄을 쓴다
LINK = re.compile(r"\[`([A-Za-z_]\w*)`\]\(([^)#\s]*vupdate\.py)#L\d+\)")  # [`이름`](경로#L줄)
bad = 0                                                            # 못 찾은 링크 수
for md in sys.argv[2:]:                                            # 고칠 문서마다
    rel = os.path.relpath(py, os.path.dirname(os.path.abspath(md))).replace(os.sep, "/")  # 문서 기준 코드 경로
    text = open(md, encoding="utf-8").read()                       # 문서 전체

    def fix(m):                                                    # 링크 하나를 지금 줄로
        global bad                                                 # 못 찾은 수를 센다
        if m.group(1) not in names:                                # 코드에 없는 이름
            bad += 1                                               # 센다
            print("%s: 코드에 없는 이름 %s" % (md, m.group(1)))      # 알린다
            return m.group(0)                                      # 그대로 둔다
        return "[`%s`](%s#L%d)" % (m.group(1), rel, names[m.group(1)])  # 경로·줄을 새로 적는다

    new, n = LINK.subn(fix, text)                                  # 모든 링크를 고친다
    if new != text:                                                # 바뀐 것이 있을 때만 쓴다
        open(md, "w", encoding="utf-8", newline="\n").write(new)   # 줄끝은 LF
    print("%s: 링크 %d개 (코드 경로 %s)" % (md, n, rel))            # 결과 한 줄
sys.exit(1 if bad else 0)                                          # 못 찾은 이름이 있으면 1
