"""function.md 를 만든다: vupdate.py 의 최상위 함수·클래스를 코드 구역별로, 줄 링크·하는 일·쓰는 단계와 함께.
사용: python tools/mkfuncmd.py <vupdate.py> <쓸 파일(docs/function.md)>
하는 일은 docstring 첫 문장(없으면 def 바로 위 주석, 그것도 없으면 아래 NOTE)에서 가져온다.
쓰는 단계는 각 단계 함수(s0_prepare~s9_report)에서 호출을 따라가 닿는 함수에 붙인다. 코드를 고치면 다시 돌린다."""
import ast, collections, os, re, sys

py, out = os.path.abspath(sys.argv[1]), sys.argv[2]               # 코드 파일, 쓸 문서
src = open(py, encoding="utf-8").read()                            # 코드 전체
L = src.split("\n")                                                # 줄 목록(0부터)
T = ast.parse(src)                                                 # 구문 트리
FN = {n.name: n for n in T.body if isinstance(n, ast.FunctionDef)}  # 최상위 함수
CL = {n.name: n for n in T.body if isinstance(n, ast.ClassDef)}    # 최상위 클래스
REL = os.path.relpath(py, os.path.dirname(os.path.abspath(out))).replace(os.sep, "/")  # 문서 기준 코드 경로

# docstring 도 위 주석도 없는 함수의 설명(손으로 적음)
NOTE = {
    "sha256_bytes": "바이트의 SHA-256", "read_bytes": "파일을 바이트로 읽기", "write_bytes": "바이트를 파일로 쓰기(폴더 만듦)",
    "write_text": "글을 UTF-8 파일로 쓰기", "md_escape": "마크다운 표 칸에 넣을 글로 바꾸기(| 등)",
    "load_json": "JSON(주석 허용) 파일 읽기", "deep_merge": "설정 사전을 깊게 합치기",
    "load_server_config": "config/server.json 을 읽어 기본값(DEFAULT_SERVER)과 합치기",
    "_parse_vs": "VS 판 글(2008, 17 등)을 VS 연도로", "_env_text": "옵션 값을 환경값 글로",
    "classify": "파일 종류 판별(소스·프로젝트·글·이진)", "_short_lines": "줄 번호 목록을 짧은 글로",
    "_blank": "범위를 같은 길이의 공백으로(줄바꿈 유지)", "make_doc": "파일 바이트를 Doc(인코딩·줄끝·마스킹·함수 경계)으로 분석",
    "pp_balance_of": "#if/#endif 균형 값", "_rx": "정규식 컴파일(캐시)", "std_rank": "C++ 표준 글을 순위 숫자로",
    "_mssql_txt": "SQL Server 판 번호를 이름으로", "rule_active": "규칙이 이 환경에서 켜지는가(rule_state 의 참/거짓)",
    "_apply_action": "규칙 action(rename·sub 등)을 탐지 자리에 적용해 after 만들기",
    "_is_msc_guard": "_MSC_VER 비교 가드인가", "_det_stdint_typedef": "탐지: stdint 형식을 직접 typedef 한 곳",
    "_det_narrowing_char_init": "탐지: char 배열 초기화의 좁히기 변환", "_pp_num": "전처리 숫자 글을 정수로",
    "_msc_txt": "_MSC_VER 값을 VS 이름으로", "_msc_range": "_MSC_VER 비교식이 참인 범위",
    "_hits_overlap": "탐지가 주어진 범위들과 겹치는가", "_rule_hits_raw": "규칙 하나의 탐지(검출기·정규식·action) 원본 결과",
    "_scope_twins": "범위 단계별 쌍둥이 규칙 만들기", "_llm_headers": "sLLM HTTP 요청 머리",
    "_vcx_tag": "vcxproj XML 태그 이름(이름공간 제거)", "s0_prepare": "S0 준비: 도구 찾기·시험 컴파일·등급·스냅샷",
    "s1_inventory": "S1 인벤토리: 인코딩·함수·include·프로젝트 조사", "_hit_skipped": "vupdate:skip 표시로 건너뛸 탐지인가",
    "s2_detect": "S2 탐지: 켜진 규칙으로 이슈 만들기", "s3_absorb": "S3 설정흡수: T0 이슈를 프로젝트 설정으로",
    "s4_apply_rules": "S4 규칙적용: T1·T2 이슈를 수정 기록으로", "_to_int": "글을 정수로(못 하면 None)",
    "_sx_trim": "구조 분석 글 다듬기", "_str_list": "값을 글 목록으로", "_uniq": "순서 유지 중복 제거",
    "_in_spans": "위치가 범위들 안에 있는가", "_ids_of": "'1,2,3' 꼴 ID 글을 목록으로",
    "compat_level": "--compat-llm 값(1~3)", "s5_impact": "S5 영향분석: 요청문 분석·대상 찾기·헤더 의존 관계",
    "live_edits": "파일의 살아 있는 수정 기록 목록", "_reject_edits_body": "수정 기록 기각(본체)",
    "_load_prompt": "sLLM 지시문 파일 읽기", "view_to_text": "sLLM 조각 보기를 본문 글로",
    "_line_starts": "줄마다 시작 위치", "_mark_manual": "이슈를 수동 검토로 표시",
    "_scrt_src_files": "보안 CRT 판정에 쓸 소스 파일 목록", "_inc_chain_text": "include 경로 사슬을 글로",
    "_task_prompt": "sLLM 작업 하나의 요청 글 만들기", "_scope_ask_max": "요청문 하나의 sLLM 호출 상한",
    "_cf_ids": "겹친 수정 묶음의 수정 ID", "_cf_open": "겹친 수정 묶음을 수동 검토로 열기",
    "_conflict_report_lines": "보고서의 겹친 수정 절", "_overload_report_lines": "보고서의 오버로드 절",
    "s7_merge": "S7 병합: 수정 기록을 합쳐 결과 파일 쓰기", "_cc_save": "컴파일 결과 캐시 저장",
    "_cc_get": "컴파일 결과 캐시 읽기", "_cc_put": "컴파일 결과 캐시에 넣기", "_table": "마크다운 표 만들기",
    "s9_report": "S9 산출: 최종 재판정·diff·보고서·목록", "_retry_topic_key": "재처리 주제 묶음 키",
    "_retry_ro_meta": "기준 실행 DB 의 meta 읽기(읽기 전용)", "_retry_warn_ignored": "재처리에서 무시되는 옵션 경고",
    "cmd_llmcheck": "명령 llmcheck: sLLM 서버 점검", "cmd_run": "명령 run: 실행(단계 계획 → run_pipeline)",
    "cmd_preflight": "명령 preflight: S0·S1 만", "cmd_status": "명령 status: 실행 상태 보기",
    "_selftest_make_package": "selftest 용 작은 패키지 만들기", "cmd_selftest": "명령 selftest: 자체 시험",
    "cmd_examples": "명령 examples: 옵션별 사용 예", "build_parser": "명령줄 인자 정의", "main": "진입점: 인자 해석 → 명령 실행",
    "Store": "실행 상태 DB(state.db) 읽기·쓰기",
}

# 코드 구역: '# ====' 바로 다음 줄의 '# [이름]  설명'
SEC = []                                                           # (줄, 제목)
for i, l in enumerate(L):                                          # 모든 줄
    m = re.match(r"# \[([^\]]+)\]\s*(.*)", l)                     # 구역 머리
    if m and i and L[i - 1].startswith("# ===="):                  # 바로 위가 구분선일 때만
        SEC.append((i + 1, "%s — %s" % (m.group(1), m.group(2).strip()) if m.group(2).strip() else m.group(1)))
SEC.insert(0, (1, "머리 — 가져오기, 판 정보"))                     # 첫 구역 앞부분


def sec_of(line):                                                  # 줄이 속한 구역 번호
    k = 0                                                          # 기본: 첫 구역
    for j, (a, _t) in enumerate(SEC):                              # 구역 시작 줄을 차례로
        if a <= line:                                              # 이 구역이 시작했으면
            k = j                                                  # 이 구역
    return k


def clean(s):                                                      # 설명 글을 한 줄로 다듬기
    s = re.sub(r"\(0\.\d+\.\d+[^)]*\)\s*", "", s)                 # (0.16.6) 같은 판 표시 빼기
    s = re.sub(r"^\s*\d+[.)]\s+", "", s)                           # 앞 번호(1. 2) 등) 빼기
    s = " ".join(s.split())                                        # 공백 정리
    s = re.split(r"(?<=[다음함임됨])\.\s|\.\s(?=[가-힣A-Z(])|돌려주는 값", s)[0].strip()  # 첫 문장만
    s = s.rstrip(". ").replace("|", "\\|")                         # 끝 마침표, 표 구분자
    return s if len(s) <= 110 else s[:107].rstrip() + "…"          # 너무 길면 자르기


MORE = {"verify_static": "L0~L2 검사: 괄호·#if 균형, 새 include, 자동 치환 재탐지",   # docstring 이 너무 짧은 것
        "s8_verify": "S8 검증: 바뀐 파일마다 L0~L3 검사, 걸린 수정 빼고 다시 검사",
        "s6_llm": "S6 sLLM수정: 규칙이 못 고친 이슈만 sLLM 에 묻고 답을 검사"}


def desc(name, node):                                              # 함수·클래스의 하는 일
    if name in MORE:                                               # 손으로 보탠 설명이 먼저
        return MORE[name]
    d = ast.get_docstring(node)                                    # docstring
    if d and clean(d):                                             # 있으면 첫 문장
        return clean(d)
    if name in NOTE:                                               # 손으로 적은 설명
        return NOTE[name]
    j, cm = node.lineno - 2, []                                    # def 바로 위 주석
    while j >= 0 and L[j].startswith("#") and not L[j].startswith("# ==="):  # 주석 줄을 거슬러
        cm.insert(0, L[j].lstrip("# ").strip())                    # 모으기
        j -= 1
    return clean(" ".join(cm)) if cm else "—"                      # 없으면 표시만


# 호출 그래프: 함수 본문에서 이름으로 가리키는 다른 최상위 함수(인자로 넘기는 것 포함)
EDGE = collections.defaultdict(set)                                # 함수 -> 부르는 함수들
for name, node in list(FN.items()) + list(CL.items()):             # 함수와 클래스(메서드 포함)
    for c in ast.walk(node):                                       # 본문 전체
        if isinstance(c, ast.Name) and c.id != name and (c.id in FN or c.id in CL):  # 다른 함수·클래스 이름
            EDGE[name].add(c.id)                                   # 간선
for c in ast.walk(T):                                              # 검출기 표(_DETECTORS)는 _rule_hits_raw 가 부른다
    if isinstance(c, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_DETECTORS" for t in c.targets):
        EDGE["_rule_hits_raw"] |= {x.id for x in ast.walk(c.value) if isinstance(x, ast.Name) and x.id in FN}
    if isinstance(c, ast.Assign) and any(isinstance(t, ast.Subscript) and getattr(t.value, "id", "") == "_DETECTORS" for t in c.targets):
        EDGE["_rule_hits_raw"] |= {x.id for x in ast.walk(c.value) if isinstance(x, ast.Name) and x.id in FN}

ROOT = [("시작", "_make_ctx")] + [("S%d" % i, f) for i, f in enumerate(
    ["s0_prepare", "s1_inventory", "s2_detect", "s3_absorb", "s4_apply_rules",
     "s5_impact", "s6_llm", "s7_merge", "s8_verify", "s9_report"])] + [("완료", "run_pipeline")]
ORDER = [r[0] for r in ROOT]                                       # 단계 표시 순서
BLOCK = {"main", "build_parser"} | {f for f in FN if f.startswith("cmd_")}  # run 실행 중에 부르지 않는 명령 함수
USE = collections.defaultdict(set)                                 # 함수 -> 쓰는 단계
for tag, f in ROOT:                                                # 단계 함수마다
    seen, todo = {f}, [f]                                          # 닿는 함수 찾기
    while todo:
        x = todo.pop()
        for y in EDGE.get(x, ()):                                  # 부르는 함수
            if y in BLOCK:                                         # 명령 정의(인자 표)로 새지 않는다
                continue
            if y not in seen and not (tag == "완료" and y in dict((b, a) for a, b in ROOT[1:-1])):  # 완료는 단계 함수 안으로 들어가지 않는다
                seen.add(y)
                todo.append(y)
    for x in seen:                                                 # 닿은 함수에 단계 표시
        USE[x].add(tag)
STAGE_OF = {f: t for t, f in ROOT}                                 # 단계 함수 자신


def reach(starts):                                                 # starts 에서 호출을 따라 닿는 함수
    seen, todo = set(starts), list(starts)
    while todo:
        for y in EDGE.get(todo.pop(), ()):
            if y not in seen:
                seen.add(y)
                todo.append(y)
    return seen


MODREF = set()                                                     # 함수 밖(모듈 적재 때) 이름으로 쓰는 것
for n in T.body:
    if not isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        MODREF |= {x.id for x in ast.walk(n) if isinstance(x, ast.Name) and (x.id in FN or x.id in CL)}
LOAD = reach(MODREF - {"main"} - set(STAGE_OF))                    # 적재 때 도는 것(규칙 표 만들기, 로거 등)
CMD = reach([f for f in FN if f.startswith("cmd_") and f != "cmd_run"] + ["main", "build_parser"])  # run 밖 명령이 쓰는 것


def use_text(name):                                                # 쓰는 단계 글
    u = USE.get(name, set())                                       # 닿은 단계
    if name in STAGE_OF:                                           # 단계 함수 자신
        return "**%s**" % STAGE_OF[name]
    if not u:                                                      # 단계에서 닿지 않음
        if name in LOAD:                                           # 모듈 적재 때
            return "적재 시"
        return "명령" if name in CMD else "— (호출 없음)"          # run 밖 명령 / 어디서도 안 부름
    s = sorted(u, key=ORDER.index)                                 # 단계 순서로
    st = [x for x in s if x.startswith("S")]                       # S 단계만
    if len(st) >= 8:                                               # 거의 모든 단계
        return "공통"
    return "·".join(s)


rows = collections.defaultdict(list)                               # 구역 -> 행
for name, node in sorted(list(FN.items()) + list(CL.items()), key=lambda kv: kv[1].lineno):
    kind = "클래스 " if name in CL else ""                         # 클래스 표시
    rows[sec_of(node.lineno)].append("| [%d](%s#L%d) | %s`%s` | %s | %s |" % (
        node.lineno, REL, node.lineno, kind, name, desc(name, node), use_text(name)))

O = ["# vupdate.py 함수 목록", "",
     "| 항목 | 내용 |", "|---|---|",
     "| 대상 | `vupdate.py` (%d 줄) — 최상위 함수 %d 개, 클래스 %d 개 |" % (len(src.splitlines()), len(FN), len(CL)),
     "| 줄 | 누르면 그 함수의 `def` 줄로 간다(GitHub·VS Code) |",
     "| 하는 일 | 함수 설명의 첫 문장(판 표시는 뺌) |",
     "| 쓰는 단계 | 그 단계 함수에서 호출을 따라가 닿는 단계. **굵게** = 단계 함수 자신, 공통 = S 단계 8 개 이상, 명령 = run 밖의 명령(llmcheck·selftest 등)만, 적재 시 = 모듈을 읽을 때(규칙 표·로거), — (호출 없음) = vupdate.py 안에서 부르는 곳이 없음(시험 코드만 쓰는 것 포함. 정리 후보) |",
     "| 다시 만들기 | 코드를 고친 뒤 `python tools/mkfuncmd.py vupdate.py <이 파일>` |", "",
     "실행은 S0→S9 한 번씩이다. 함수는 처음 필요한 단계의 구역에 놓였고 뒤 단계가 다시 부르기도 하므로, "
     "'쓰는 단계'가 구역과 다를 수 있다(예: 컴파일 함수는 S8 구역에 있지만 S2·S6·S9 도 쓴다).", "",
     "## 구역 목차", ""]
for k, (a, t) in enumerate(SEC):                                   # 목차
    if rows.get(k):
        O.append("- [%s](#%s) — %d 개, %d 줄부터" % (t, "s%02d" % k, len(rows[k]), a))
for k, (a, t) in enumerate(SEC):                                   # 구역별 표
    if not rows.get(k):
        continue
    O += ["", '<a id="s%02d"></a>' % k, "## %s" % t, "", "| 줄 | 함수 | 하는 일 | 쓰는 단계 |", "|---:|---|---|---|"] + rows[k]
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(O) + "\n")  # 쓰기
print("%s: 함수 %d, 클래스 %d, 구역 %d, 설명 없음 %d" % (out, len(FN), len(CL), len(SEC),
      sum(1 for n, v in list(FN.items()) + list(CL.items()) if desc(n, v) == "—")))
