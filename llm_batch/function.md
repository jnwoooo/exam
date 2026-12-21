# vupdate.py 함수 목록

| 항목 | 내용 |
|---|---|
| 대상 | `vupdate.py` (36564 줄) — 최상위 함수 1031 개, 클래스 10 개 |
| 줄 | 누르면 그 함수의 `def` 줄로 간다(GitHub·VS Code) |
| 하는 일 | 함수 설명의 첫 문장(판 표시는 뺌) |
| 쓰는 단계 | 그 단계 함수에서 호출을 따라가 닿는 단계. **굵게** = 단계 함수 자신, 공통 = S 단계 8 개 이상, 명령 = run 밖의 명령(llmcheck·selftest 등)만, 적재 시 = 모듈을 읽을 때(규칙 표·로거), — (호출 없음) = vupdate.py 안에서 부르는 곳이 없음(시험 코드만 쓰는 것 포함. 정리 후보) |
| 다시 만들기 | 코드를 고친 뒤 `python tools/mkfuncmd.py vupdate.py <이 파일>` |

실행은 S0→S9 한 번씩이다. 함수는 처음 필요한 단계의 구역에 놓였고 뒤 단계가 다시 부르기도 하므로, '쓰는 단계'가 구역과 다를 수 있다(예: 컴파일 함수는 S8 구역에 있지만 S2·S6·S9 도 쓴다).

## 구역 목차

- [M01 공통 — 상수, 로그, 작은 유틸](#s01) — 14 개, 140 줄부터
- [M02 설정 — 버전 대응표, 프로필/요청사항/서버 설정](#s02) — 27 개, 404 줄부터
- [M03 저장소 — 실행 상태 DB](#s03) — 1 개, 1201 줄부터
- [M04 어휘분석 — 인코딩 판별, 주석/문자열 마스킹, 함수 경계, 초기화 목록](#s04) — 17 개, 1292 줄부터
- [M04 구조분석 — 블록, 제어문 범위, 문장 경계, 선언 찾기, 초기화 목록의 모양 (0.8.0)](#s05) — 19 개, 1633 줄부터
- [M05 규칙 — 규칙 카탈로그와 탐지](#s06) — 168 개, 2128 줄부터
- [M06 sLLM연결 — 토큰 추정과 보정, HTTP 호출, 오류 분류](#s07) — 13 개, 8041 줄부터
- [M07 컴파일 — Visual Studio 찾기, cl /Zs 호출](#s08) — 33 개, 8356 줄부터
- [실행 문맥 — 단계 함수들이 공유하는 값 묶음](#s09) — 2 개, 9556 줄부터
- [S0 준비 — 환경 점검과 원본 스냅샷](#s10) — 23 개, 9608 줄부터
- [S1 인벤토리 — 파일 조사](#s11) — 3 개, 10288 줄부터
- [S2 탐지 — 규칙 스캔](#s12) — 28 개, 10521 줄부터
- [S3 설정흡수 — 코드 변경 없이 해결할 항목 정리](#s13) — 1 개, 11876 줄부터
- [S4 규칙적용 — T1/T2 규칙 -> 수정 레코드](#s14) — 3 개, 11907 줄부터
- [S5 영향분석 — 요청문의 의미 분석, 대상 찾기, 배열·표 -> 구조체, 헤더 의존 관계](#s15) — 216 개, 11978 줄부터
- [수정 레코드 공용 함수 — S6, S7, S8 이 같이 쓴다](#s16) — 10 개, 20319 줄부터
- [S6 sLLM수정 — T3 이슈를 조각으로 잘라 sLLM 에 보내고 수정 블록을 검사한다](#s17) — 314 개, 20609 줄부터
- [S7 병합 — 수정 레코드를 적용해 결과 파일을 만든다](#s18) — 3 개, 30956 줄부터
- [S8 검증 — 결과 파일 검증과 되돌림](#s19) — 33 개, 31044 줄부터
- [S9 산출 — diff, 보고서, 매니페스트, 수동 검토 목록](#s20) — 18 개, 31997 줄부터
- [M10b 재처리 — (0.14.0) 끝난 실행의 실패만 다시 처리한다(--retry)](#s21) — 32 개, 33090 줄부터
- [M10 실행기 — 단계 순서 실행, 재개, 오류 처리](#s22) — 8 개, 33917 줄부터
- [M12 컴파일 환경 점검 — compile-check (0.22.0. 138_추가_0.22.0.md)](#s23) — 21 개, 34238 줄부터
- [M12 부가명령 — 서버 점검(llmcheck)](#s24) — 4 개, 35020 줄부터
- [M11 명령줄 — run / preflight / status / rules / selftest (llmcheck, compile-check 는 M12)](#s25) — 20 개, 35234 줄부터
- [M13 사용 예 — 옵션별 사용 예(vupdate examples)](#s26) — 10 개, 36099 줄부터

<a id="s01"></a>
## M01 공통 — 상수, 로그, 작은 유틸

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [158](vupdate.py#L158) | 클래스 `UserInputError` | 입력(경로, 프로필, 버전 값) 오류 | 시작·S0·S1·S2·S5·S6·S8·S9·완료 |
| [162](vupdate.py#L162) | 클래스 `_Sink` | 로그 출력 대상(콘솔 + 파일) | 적재 시 |
| [216](vupdate.py#L216) | 클래스 `_CaseSink` | 실제 시험 뒤 사람이 확인할 사례만 모으는 파일(logs/review_cases.log) | 적재 시 |
| [267](vupdate.py#L267) | 클래스 `_TraceSink` | 체크포인트 기록(logs/trace.log)과 끝 요약의 재료 | 적재 시 |
| [307](vupdate.py#L307) | `_tv` | 추적 줄의 값: 줄바꿈을 보이게, 길면 자른다 | 공통 |
| [314](vupdate.py#L314) | `_qh` | 물음 글의 짧은 지문(sLLM 호출 줄과 작업 판정 줄을 잇는다) | S5·S6·완료 |
| [319](vupdate.py#L319) | 클래스 `Log` | 구획별 로거 | 적재 시 |
| [366](vupdate.py#L366) | `app_dir` | exe(또는 이 .py)가 놓인 폴더. config/ 를 여기서 찾는다 | 시작·S1·S6·완료 |
| [373](vupdate.py#L373) | `sha256_bytes` | 바이트의 SHA-256 | 시작·S0·S1·S5·S6·S8 |
| [377](vupdate.py#L377) | `read_bytes` | 파일을 바이트로 읽기 | 공통 |
| [382](vupdate.py#L382) | `write_bytes` | 바이트를 파일로 쓰기(폴더 만듦) | 시작·S0·S6·S7·S8·S9 |
| [388](vupdate.py#L388) | `write_text` | 글을 UTF-8 파일로 쓰기 | 시작·S0·S1·S2·S5·S6·S8·S9·완료 |
| [394](vupdate.py#L394) | `norm_rel` | DB와 보고서에 쓰는 상대 경로 표기(구분자는 항상 /) | S0·S1·S2·S5·S6·S8·S9·완료 |
| [399](vupdate.py#L399) | `md_escape` | 마크다운 표 칸에 넣을 글로 바꾸기(| 등) | S0·S1·S2·S5·S6·S9·완료 |

<a id="s02"></a>
## M02 설정 — 버전 대응표, 프로필/요청사항/서버 설정

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [528](vupdate.py#L528) | `strip_json_comments` | JSON 글에서 // 주석(줄 전체, 값 뒤)을 지우고, 주석으로 뺀 항목 때문에 } ] 바로 앞에 남는 쉼표를 지운다 | 시작·S1·완료 |
| [581](vupdate.py#L581) | `load_json` | JSON 파일 읽기. comments 면 // 주석을 빼고 읽는다 | 시작 |
| [594](vupdate.py#L594) | `find_config` | 설정 파일 찾기 | 시작 |
| [604](vupdate.py#L604) | `deep_merge` | 설정 사전을 깊게 합치기 | 시작 |
| [614](vupdate.py#L614) | `load_server_config` | config/server.json 을 읽어 기본값(DEFAULT_SERVER)과 합치기 | 시작 |
| [632](vupdate.py#L632) | `_parse_vs` | VS 판 글(2008, 17 등)을 VS 연도로 | 시작 |
| [649](vupdate.py#L649) | `_env_text` | 옵션 값을 환경값 글로 | 시작 |
| [653](vupdate.py#L653) | `env_axis_text` | 원본/대상 값을 한 줄로: 'Windows 7 -> Windows 11', 대상만 있으면 'Windows 11', 원본만 있으면 'Windows 7 (대상 미지정)' | 시작·S0·S2·S5·S6·S8·S9·완료 |
| [667](vupdate.py#L667) | `msvc_text` | 환경값의 MSVC 판 글('14.44(컴파일러)' 꼴 | 시작·S0·S2·S8·S9·완료 |
| [673](vupdate.py#L673) | `msvc_before` | 대상 MSVC 판을 알고, 그것이 MSVC_POINTS[key] 의 판보다 앞인가(같은 VS 연도일 때만 본다) | 시작·S0·S2·S8·S9·완료 |
| [680](vupdate.py#L680) | `msvc_crossed` | 같은 VS 연도 안의 업데이트 전환(--from-msvc -> --to-msvc)이 MSVC_POINTS[key] 의 판을 넘는가 (예: VS2026 14.50 -> 14.51 은 remove… | 시작·S0·S2·S8·S9·완료 |
| [689](vupdate.py#L689) | `parse_msvc` | --to-msvc 값(14.50, 14.51 …)을 끝 두 자리 수로 | 시작 |
| [709](vupdate.py#L709) | `check_msvc_std` | 대상 MSVC 판을 알 때 언어 표준을 다시 확인한다 | 시작·S0 |
| [726](vupdate.py#L726) | `_std_supported` | VS 가 그 언어 표준 옵션(/std:)을 가지는가 | 시작 |
| [737](vupdate.py#L737) | `build_env` | 명령줄 인자로 환경값을 만든다 | 시작 |
| [865](vupdate.py#L865) | `std_text` | 언어 표준을 한 줄로 | 시작·S5·S6·S9 |
| [873](vupdate.py#L873) | `env_summary_lines` | 환경값을 사람이 읽는 줄 목록으로 | S5·S6·S9 |
| [892](vupdate.py#L892) | `_load_request_file` | 요청 파일(--request) 읽기 | 시작 |
| [968](vupdate.py#L968) | `resolve_llm_auth` | sLLM 키와 머리말 설정을 확인해 cfg["llm"] 에 넣는다 | 시작 |
| [992](vupdate.py#L992) | `llm_auth_text` | 로그에 적을 키 설정(키 글자는 적지 않는다) | 시작 |
| [1007](vupdate.py#L1007) | `load_exceptions` | 예외 파일을 읽는다(요구사항 C11 프로젝트별 예외, J4 고유 매크로) | 시작 |
| [1043](vupdate.py#L1043) | `exc_skip` | 탐지 지점이 예외 파일의 skip 항목에 걸리면 True | S2 |
| [1061](vupdate.py#L1061) | `load_request` | 요청사항 전체를 읽는다 | 시작 |
| [1086](vupdate.py#L1086) | `default_caller` | 호출자 표시의 기본값: PC 이름\계정 | 시작 |
| [1103](vupdate.py#L1103) | `_split_patterns` | --only 값(여러 번 주거나 쉼표로 이어 준 것)을 패턴 목록으로 만든다 | 시작 |
| [1114](vupdate.py#L1114) | `in_scope` | 처리 범위에 드는 파일인가 | S1·S5·S6 |
| [1127](vupdate.py#L1127) | `collect_opts` | 실행 옵션 묶음(ctx.opts)을 만든다 | 시작 |

<a id="s03"></a>
## M03 저장소 — 실행 상태 DB

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [1246](vupdate.py#L1246) | 클래스 `Store` | 실행 상태 DB(state.db) 읽기·쓰기 | 시작 |

<a id="s04"></a>
## M04 어휘분석 — 인코딩 판별, 주석/문자열 마스킹, 함수 경계, 초기화 목록

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [1308](vupdate.py#L1308) | `classify` | 파일 종류 판별(소스·프로젝트·글·이진) | S0 |
| [1321](vupdate.py#L1321) | `decode_bytes` | 바이트를 글자로 | 공통 |
| [1352](vupdate.py#L1352) | `decode_lossy` | 판별하지 못한 파일을 찾기·보고용으로 읽는다 | 공통 |
| [1376](vupdate.py#L1376) | `_short_lines` | 줄 번호 목록을 짧은 글로 | 공통 |
| [1381](vupdate.py#L1381) | `normalize_eol` | 줄끝이 전부 CRLF 인 파일만 LF 로 바꿔 작업한다 | 공통 |
| [1398](vupdate.py#L1398) | `_blank` | 범위를 같은 길이의 공백으로(줄바꿈 유지) | 공통 |
| [1402](vupdate.py#L1402) | `mask_code` | 주석 전체와 문자열/문자 상수의 내용을 공백으로 바꾼다 | 공통 |
| [1421](vupdate.py#L1421) | `mask_preprocessor` | 전처리 지시문 줄을 공백으로 바꾼다(괄호 짝 분석용) | 공통 |
| [1436](vupdate.py#L1436) | `_func_name` | '{' 앞의 글에서 함수 이름과 그 위치를 찾는다 | 공통 |
| [1469](vupdate.py#L1469) | `analyze_structure` | 괄호 짝으로 함수와 초기화 목록의 범위를 찾는다 | 공통 |
| [1513](vupdate.py#L1513) | 클래스 `Doc` | 파일 하나의 분석 결과. text : 작업 본문(줄끝이 전부 CRLF 면 LF 로 바꾼 것) | 공통 |
| [1552](vupdate.py#L1552) | `encode_work` | 작업 본문을 원본과 같은 인코딩/BOM/줄끝의 바이트로 되돌린다 | 공통 |
| [1561](vupdate.py#L1561) | `set_brace_macros` | 문법을 바꾸는 프로젝트 고유 매크로를 정한다(예외 파일의 brace_macros) | 시작 |
| [1568](vupdate.py#L1568) | `_apply_brace_macros` | 고유 매크로를 같은 길이의 괄호나 공백으로 바꾼 사본을 돌려준다 | 공통 |
| [1584](vupdate.py#L1584) | `make_doc` | 파일 바이트를 Doc(인코딩·줄끝·마스킹·함수 경계)으로 분석 | 공통 |
| [1616](vupdate.py#L1616) | `balance_of` | 괄호 종류별 (여는 수 - 닫는 수)와 #if/#endif 차이 | S6·S8 |
| [1625](vupdate.py#L1625) | `pp_balance_of` | #if/#endif 균형 값 | S8 |

<a id="s05"></a>
## M04 구조분석 — 블록, 제어문 범위, 문장 경계, 선언 찾기, 초기화 목록의 모양 (0.8.0)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [1657](vupdate.py#L1657) | `block_tree` | 중괄호 블록의 목록을 만든다(여는 위치 순서) | 공통 |
| [1733](vupdate.py#L1733) | `block_at` | pos 를 포함하는 가장 안쪽 블록의 번호(없으면 -1). kinds 를 주면 그 종류인 가장 안쪽 블록을 찾는다 | S2·S5·S6·S7·S8·S9 |
| [1751](vupdate.py#L1751) | `func_at` | pos 를 본문에 품은 함수(Doc.funcs 의 항목) | — (호출 없음) |
| [1759](vupdate.py#L1759) | `_match_fwd` | pos 의 여는 괄호 o 와 짝이 되는 닫는 괄호 c 의 위치(없으면 -1). limit 글자 안에서만 찾는다 | S2·S5·S6·S8·S9 |
| [1777](vupdate.py#L1777) | `_stmt_end` | pos 에서 시작하는 문장 하나의 끝 위치(끝 문자 다음) | S5 |
| [1814](vupdate.py#L1814) | `_ctrl_end` | pos 에서 시작하는 제어문의 (조건 괄호 끝, 문장 끝) | S5 |
| [1829](vupdate.py#L1829) | `ctrl_ranges` | 제어문의 범위 목록 | S5 |
| [1852](vupdate.py#L1852) | `is_stmt_start` | pos(줄의 시작)가 문장이 시작할 수 있는 자리인가: 그 앞의 마지막 코드 문자가 ; { } 이거나 파일의 처음이다 | — (호출 없음) |
| [1860](vupdate.py#L1860) | `stmt_start_of` | pos 를 품은 문장이 시작하는 위치(첫 코드 문자) | S2·S5·S6·S8·S9 |
| [1879](vupdate.py#L1879) | `decl_regex` | 문장 하나가 name 을 선언하는지 보는 정규식 | S2·S5·S6·S7·S8·S9 |
| [1888](vupdate.py#L1888) | `_decl_before` | 선언 글에서 name 이 선언자로 나온 자리 앞의 글. name 은 대소문자까지 같은 한 낱말로만 찾는다 (요청문의 --ask-match 1단계와 같은 기준 | S2·S5·S6·S8·S9 |
| [1897](vupdate.py#L1897) | `_decl_info` | 선언 문장에서 배열·포인터 여부를 읽어 결과 dict 를 만든다 | S2·S5·S6·S8·S9 |
| [1907](vupdate.py#L1907) | `find_decl` | pos 에서 쓰인 name 의 선언을 함수 안에서 찾는다 | S2·S5·S6·S8·S9 |
| [1968](vupdate.py#L1968) | `_paren_open_back` | close 위치의 ')' 와 짝인 '(' 의 위치(뒤에서 앞으로) | S2·S5·S6·S8·S9 |
| [1984](vupdate.py#L1984) | `_block_head` | brace 위치의 '{' 앞 머리글의 시작과, 그 머리가 함수(또는 함수 같은 것: 생성자 초기화 목록, 람다 등)인가. '{' 앞이 ')' 면 짝인 '(' 를 찾아 그 앞 낱말을 본다: if… | S2·S5·S6·S8·S9 |
| [2013](vupdate.py#L2013) | `init_shape` | 초기화 목록( = { ... } )의 모양을 센다 | S5 |
| [2060](vupdate.py#L2060) | `const_value` | 정수 상수식의 값을 구한다 | S2·S5·S6·S8·S9 |
| [2117](vupdate.py#L2117) | `comment_spans` | 주석의 (시작, 끝) 목록. mask_code 와 같은 토큰 규칙을 쓴다 | S2·S5·S8·S9 |
| [2122](vupdate.py#L2122) | `word_parts` | 식별자를 낱말로 쪼갠다(소문자). writeCertVerifLog -> [write, cert, verif, log], WR_EVT_LOG -> [wr, evt, log] | S5 |

<a id="s06"></a>
## M05 규칙 — 규칙 카탈로그와 탐지

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [2155](vupdate.py#L2155) | `_strip_targs` | 한정자 글에서 템플릿 인자와 공백을 뺀다(UI::W<T, X<Y>> -> UI::W) | S2·S8·S9 |
| [2166](vupdate.py#L2166) | `_skip_targs` | code[i] 가 '<' 일 때 짝 '>' 다음 자리(괄호·꺾쇠가 겹쳐도). ';' 를 만나거나 짝이 없으면 -1 | S2·S8·S9 |
| [2198](vupdate.py#L2198) | `_param_close` | code[o] 가 인자 목록의 '(' 일 때 짝 ')' 자리. _paren_close 와 달리 인자 안의 중괄호({} 기본 인자, Foo f = Foo{1})를 짝으로 건너뛴다 | S2·S8·S9 |
| [2225](vupdate.py#L2225) | `_targ_kind` | 클래스 밖 정의의 한정자(qual_raw, 예: CW<T>, CW<int>)가 주 템플릿의 멤버인가 특수화의 것인가 | S2·S8·S9 |
| [2257](vupdate.py#L2257) | `_spec_spans` | 클래스 특수화(전체·부분)의 본문 [('{', '}')]: class CW<int> { … }, struct It<T*> : … { … }. _class_spans 는 이름 뒤에 템플릿 인자가… | S2·S8·S9 |
| [3028](vupdate.py#L3028) | `_rx` | 정규식 컴파일(캐시) | S2·S6·S8·S9 |
| [3034](vupdate.py#L3034) | `std_rank` | C++ 표준 글을 순위 숫자로 | 시작·S0·S2·S8·S9·완료 |
| [3042](vupdate.py#L3042) | `mssql_ver` | DB 글을 SQL Server 판(2008, 2008.5=2008R2, 2012 … 2025)으로 | 시작·S0·S2·S8·S9·완료 |
| [3054](vupdate.py#L3054) | `_mssql_txt` | SQL Server 판 번호를 이름으로 | 시작·S0·S2·S8·S9·완료 |
| [3084](vupdate.py#L3084) | `rule_level` | 규칙의 빌드 영향 단계(0 환경, 1~5) | 시작·S0·S2·S8·S9·완료 |
| [3111](vupdate.py#L3111) | `rule_risk` | 규칙의 리스크 | S9 |
| [3123](vupdate.py#L3123) | `env_scope` | 환경값의 처리 범위. 0.15 모양의 환경값(policy.deprecated_warnings)은 fix -> all, suppress -> build 로 읽는다(내부 시험용) | 시작·S0·S2·S5·S6·S7·S8·S9·완료 |
| [3131](vupdate.py#L3131) | `rule_state` | 규칙이 이 환경값에서 켜지는지와 그 이유 | 시작·S0·S2·S8·S9·완료 |
| [3226](vupdate.py#L3226) | `rule_active` | 규칙이 이 환경에서 켜지는가(rule_state 의 참/거짓) | — (호출 없음) |
| [3230](vupdate.py#L3230) | `rule_when_text` | 규칙의 발동 조건을 한 줄로 적는다(규칙 목록과 보고서용) | 명령 |
| [3267](vupdate.py#L3267) | `rule_det_missing` | 규칙이 등록되지 않은 검출기를 쓰는가(외부 규칙 파일의 detector 이름 오류) | 시작·S0·S2·S8·S9·완료 |
| [3273](vupdate.py#L3273) | `load_rules` | 내장 규칙 + (있으면) 외부 규칙 파일 | 시작 |
| [3509](vupdate.py#L3509) | `run_rule_tests` | 규칙에 붙은 시험 예를 돌린다 | 명령 |
| [3539](vupdate.py#L3539) | `_apply_action` | 규칙 action(rename·sub 등)을 탐지 자리에 적용해 after 만들기 | S2·S8·S9 |
| [3554](vupdate.py#L3554) | `_prev_line` | pos 가 있는 줄의 바로 윗줄(빈 줄은 건너뜀)의 내용 | S2·S8·S9 |
| [3566](vupdate.py#L3566) | `_is_msc_guard` | _MSC_VER 비교 가드인가 | S2·S8·S9 |
| [3574](vupdate.py#L3574) | `_pkg_udl_macros` | 패키지에서 사용자 정의 리터럴 연산자로 선언한 접미사(operator"" _tag)와 #define 한 이름(실행마다 한 번) | S2·S8·S9 |
| [3587](vupdate.py#L3587) | `_det_literal_ident` | 문자열 리터럴 뒤에 붙은 매크로("abc"PFX)에 공백을 넣는다(C++11 부터 붙여 쓰면 리터럴 접미사로 읽는다) | S2·S8·S9 |
| [3627](vupdate.py#L3627) | `_not_fn_algorithm` | code[a:c+1] 의 std::not1(…)/not2(…) 가 표준 알고리즘(not1 은 단항 술어, not2 는 이항 술어를 받는 것) 호출의 인자 하나로 바로 쓰이는가 | S2·S8·S9 |
| [3662](vupdate.py#L3662) | `_unevaluated_ctx` | pos 를 둘러싼 괄호 가운데 미평가 문맥(decltype(…), sizeof(…), noexcept(…), typeid(…) 등)이 있으면 그 이름 | S2·S8·S9 |
| [3695](vupdate.py#L3695) | `_det_auto_storage` | 저장 클래스로 쓴 auto(auto int n = 0;)를 지운다 | S2·S8·S9 |
| [3732](vupdate.py#L3732) | `_det_uncaught_exc` | std::uncaught_exception() -> (std::uncaught_exceptions() > 0) | S2·S8·S9 |
| [3748](vupdate.py#L3748) | `_pkg_local_std` | 패키지에서 std 라는 이름을 새로 정한 곳(클래스·구조체·공용체·열거형·이름공간 별칭) | S2·S8·S9 |
| [3759](vupdate.py#L3759) | `_det_not_fn` | C++17 사용 중단·C++20 제거: std::not1(p), std::not2(p). std::not_fn 으로 바꾸면 인자를 그대로 넘겨(perfect forwarding) const 성… | S2·S8·S9 |
| [3802](vupdate.py#L3802) | `_pkg_user_make_pair` | 패키지가 make_pair 를 (템플릿) 함수로 선언·정의하는가: 'make_pair(' 바로 앞이 형식 이름·'>'·'*'·'&' 인 곳(호출 앞은 =, (, ,, return, ::) | S2·S8·S9 |
| [3818](vupdate.py#L3818) | `_std_name_ok` | 한정하지 않은 name 이 std::name 인가: 이 파일에 using namespace std; 나 using std::name; 이 있고 패키지에 같은 이름의 선언이 없을 때만 | S2·S8·S9 |
| [3827](vupdate.py#L3827) | `_pkg_ns_aliases` | 패키지의 이름공간 별칭: {별칭: {가리키는 이름(공백 없이)}} | S2·S8·S9 |
| [3838](vupdate.py#L3838) | `_std_qual_kind` | 이름 앞 한정자 q 가 std 인가 | S2·S8·S9 |
| [3856](vupdate.py#L3856) | `_det_make_pair_targs` | make_pair 의 명시적 템플릿 인자 | S2·S8·S9 |
| [3905](vupdate.py#L3905) | `_pkg_typedefs` | 패키지의 typedef·using 별칭: {이름: [(파일, 원래 형식 글)]} | S2·S8·S9 |
| [3921](vupdate.py#L3921) | `_type_ptr_kind` | 형식 글 ty 가 포인터인가 | S2·S8·S9 |
| [3948](vupdate.py#L3948) | `_det_make_pair_null` | make_pair 인자의 NULL | S2·S8·S9 |
| [3994](vupdate.py#L3994) | `_pkg_snprintf_ret_used` | 패키지에서 snprintf·vsnprintf 호출의 반환값을 쓰는 곳(없으면 '') | S2·S8·S9 |
| [4012](vupdate.py#L4012) | `_det_snprintf_macro` | #define snprintf _snprintf 를 옛 컴파일러 전용으로 가둔다(VS2015 부터 표준 snprintf 가 있다). _snprintf 는 잘리면 -1 을 돌려주고 끝에 0 을… | S2·S8·S9 |
| [4036](vupdate.py#L4036) | `_det_stdint_typedef` | 탐지: stdint 형식을 직접 typedef 한 곳 | S2·S8·S9 |
| [4058](vupdate.py#L4058) | `_det_narrowing_char_init` | 탐지: char 배열 초기화의 좁히기 변환 | S2·S8·S9 |
| [4076](vupdate.py#L4076) | `_det_guarded_decl` | rule['pattern'] 에 맞는 선언 중 아직 '_MSC_VER' 가드로 감싸지 않은 것 | S2·S8·S9 |
| [4094](vupdate.py#L4094) | `_det_guard_macro` | 이름이 rule['names'] 인 매크로 정의(역슬래시로 이어지는 줄 포함)를 '_MSC_VER < rule[msc_ver]' 가드로 감싼다 | S2·S8·S9 |
| [4115](vupdate.py#L4115) | `winver_for_os` | 대상 OS 이름에서 WINVER 값을 정한다 | 시작·S2·S6·S8·S9 |
| [4126](vupdate.py#L4126) | `_det_winver_old` | WINVER, _WIN32_WINNT 정의 중 0x0501 미만인 것 | S2·S8·S9 |
| [4159](vupdate.py#L4159) | `_det_dyn_except_spec` | 함수 선언 뒤의 throw(형식). 'if (조건) throw (값);' 같은 throw 식은 제외한다 | S2·S8·S9 |
| [4190](vupdate.py#L4190) | `_pp_num` | 전처리 숫자 글을 정수로 | S2·S8·S9 |
| [4194](vupdate.py#L4194) | `_pp_tokens` | #if 식을 낱말로 | S2·S8·S9 |
| [4219](vupdate.py#L4219) | `_pp_eval` | #if 식을 _MSC_VER = msc 로 계산한다(세 값 논리) | S2·S8·S9 |
| [4338](vupdate.py#L4338) | `_msc_outcomes` | 그 VS 의 _MSC_VER 구간(VERSION_MAP 의 msc_ver ~ msc_max)에서 식이 가질 수 있는 결과의 집합(1 참, 0 거짓, None 다른 매크로에 달림) msvc: 대… | S2·S8·S9 |
| [4356](vupdate.py#L4356) | `_msc_txt` | _MSC_VER 값을 VS 이름으로 | S2·S8·S9 |
| [4366](vupdate.py#L4366) | `_msc_range` | _MSC_VER 비교식이 참인 범위 | S2·S8·S9 |
| [4372](vupdate.py#L4372) | `_det_msc_ver_branch` | _MSC_VER 로 가르는 #if/#elif 가운데 원본 VS 와 대상 VS 에서 결과가 다른 것. docs/67 M1 | S2·S8·S9 |
| [4442](vupdate.py#L4442) | `_std_break_on` | 이 (헤더, 이름) 이 이번 판 전환에서 빌드가 깨지는 경우인가(원본이 그 판 앞이고 대상이 그 판 이상) | S2·S8·S9 |
| [4454](vupdate.py#L4454) | `_win_minmax_macro` | 이 파일에서 한정하지 않은 min( max( 가 Windows SDK 의 min·max 매크로일 수 있는가. windows.h 계열·MFC(afx*)·ATL(atl*) 헤더가 이 파일이나 in… | S2·S8·S9 |
| [4477](vupdate.py#L4477) | `_det_std_header_need` | 파일이 표준 이름(std::sort 등)을 쓰는데, 이 파일과 include 로 닿는 패키지 헤더 어디에도 그 표준 헤더가 없다 | S2·S8·S9 |
| [4537](vupdate.py#L4537) | `_incl_seen` | 이 파일과 include 로 닿는 패키지 헤더가 include 하는 헤더 이름(소문자, 경로 없이) | S2·S8·S9 |
| [4555](vupdate.py#L4555) | `_pkg_declared` | names 가운데 패키지(검사 단계 밖에서는 이 파일)에 함수로 선언·정의된 이름 | S2·S8·S9 |
| [4606](vupdate.py#L4606) | `_posix_owners` | 패키지에 있는 POSIX 이름과 같은 이름이 어디에 속하는가 | S2·S8·S9 |
| [4660](vupdate.py#L4660) | `_encl_classes` | pos 의 코드가 속한 클래스 이름들: 감싼 함수 정의의 한정자(Outer::Inner::f 의 Outer, Inner)와 감싼 클래스 본문. bases({클래스: 기반 클래스 집합})를 주면… | S2·S8·S9 |
| [4691](vupdate.py#L4691) | `_det_posix_rename` | 0.16.1 에 더한 POSIX 이름(_NONSTDC_NEW) 호출. mode fix: 바꿀 수 있는 호출(그 이름을 선언하는 CRT 헤더를 include 하고, 패키지에 같은 이름의 선언·정… | S2·S8·S9 |
| [4735](vupdate.py#L4735) | `_det_old_call` | 옛 꼴 호출. mode swprintf: swprintf/vswprintf 의 둘째 인자가 문자열(크기 인자가 없는 옛 꼴), mode wcstok: wcstok 의 인자가 2개 | S2·S8·S9 |
| [4762](vupdate.py#L4762) | `_det_trigraph` | 3문자 조합 | S2·S8·S9 |
| [4795](vupdate.py#L4795) | `_kw_callish_decl` | 'kw(' 꼴인데 키워드가 아니라 함수 이름으로 쓴 곳인가: 앞이 형식 이름(또는 * &)이고, 짝이 되는 ')' 뒤가 '{' 나 ';' 다 | S2·S8·S9 |
| [4817](vupdate.py#L4817) | `_det_keyword_name` | 새 키워드를 이름으로 쓴 곳: 선언(앞이 형식 이름·*·&, 뒤가 ; = ( [ , )) 과 멤버 접근(. -> :: 뒤). docs/67 M4 | S2·S8·S9 |
| [4861](vupdate.py#L4861) | `_det_u8_literal` | u8 접두어가 붙은 문자열(u8"…", u8R"…")과 문자 상수(u8'…'). docs/67 M3 | S2·S8·S9 |
| [4883](vupdate.py#L4883) | `_body_after` | i 에서 지정자(const, override, final, noexcept(…), throw(…))를 건너뛴 다음이 '{' 면 (본문 시작, 끝), 아니면 None | S2·S8·S9 |
| [4900](vupdate.py#L4900) | `_det_throw_in_nothrow` | 예외가 나가면 프로그램이 끝나게 된 함수의 본문에 throw 가 있는 곳. docs/67 M6, M7. mode dtor : 소멸자(VS2015 부터 암시적 noexcept). noexcept… | S2·S8·S9 |
| [4937](vupdate.py#L4937) | `_det_str_replace` | 문자열 리터럴 안의 글을 바꾸는 기계적 규칙. strings 의 group(기본 0)을 repl 로 바꾼다 | S2·S8·S9 |
| [4958](vupdate.py#L4958) | `_det_tech` | 코드가 쓰는 제품(DB 접근 기술, HMI 구성 요소)을 알아내는 탐지 함수 | S2·S8·S9 |
| [5025](vupdate.py#L5025) | `_paren_close` | s[op] 의 여는 괄호와 짝이 되는 닫는 괄호의 위치 | S2·S6·S8·S9 |
| [5044](vupdate.py#L5044) | `_split_top` | s[a:b] 를 맨 바깥의 쉼표에서 나눈다 | S2·S6·S8·S9 |
| [5061](vupdate.py#L5061) | `_c_literals` | text 가 문자열 리터럴(하나, 또는 공백으로 이어 쓴 여럿)이면 그 안의 글을 목록으로 돌려준다 | S2·S5·S6·S8·S9 |
| [5069](vupdate.py#L5069) | `_ch_bytes` | 문자열 상수 안의 글자 하나가 실행 파일에서 차지하는 바이트 수(lo 면 하한, 아니면 상한) | S2·S5·S6·S8·S9 |
| [5087](vupdate.py#L5087) | `_lit_cstr` | 문자열 상수의 글 목록을 C 문자열로 읽을 때의 글(처음 나오는 NUL 글자 \0, \x00 앞까지). "ab\0cd" 는 strcpy 에서 2글자다 | S2·S6·S8·S9 |
| [5110](vupdate.py#L5110) | `_lit_min_len` | 문자열 리터럴이 차지하는 바이트 수의 하한(NUL 제외). fmt 면 printf 형식으로 읽어 출력의 최소 길이를 센다 | S2·S5·S6·S8·S9 |
| [5160](vupdate.py#L5160) | `_lit_max_len` | 문자열 리터럴이 쓸 수 있는 바이트 수의 상한(NUL 제외). fmt 면 printf 형식으로 읽어 출력의 최대 길이를 센다 | S2·S6·S8·S9 |
| [5253](vupdate.py#L5253) | `_arg_clean` | 판정에 쓰는 인자 글: 줄 끝 역슬래시 이음을 붙이고 주석을 지운다(문자열과 글자 상수 안은 그대로) | S2·S6·S8·S9 |
| [5280](vupdate.py#L5280) | `_str_macro_bytes` | #define NAME "글" 의 바이트(+NUL) | S2·S6·S8·S9 |
| [5314](vupdate.py#L5314) | `_expr_scan` | 식 글 a 를 훑으며 (자리, 글자, 괄호 깊이)를 낸다 | S2·S6·S8·S9 |
| [5336](vupdate.py#L5336) | `_unparen` | 식 전체를 감싼 바깥 괄호를 벗긴다: ("abc") -> "abc", ((x)) -> x | S2·S6·S8·S9 |
| [5347](vupdate.py#L5347) | `_tern_parts` | 조건식 c ? x : y 의 (x, y) 글 | S2·S6·S8·S9 |
| [5368](vupdate.py#L5368) | `_scrt_need` | 보안 CRT 호출이 목적지에 쓸 바이트 수(NUL 제외)의 (하한, 상한, 상한을 모르는 까닭). name 은 옛 이름이나 _s 이름. arg_texts 는 목적지 다음의 인자 글(크기 인자는… | S2·S6·S8·S9 |
| [5445](vupdate.py#L5445) | `_scrt_cur_len` | pos 의 strcat 앞에서 지역 char 배열 dest 에 든 글의 길이 | S2·S6·S8·S9 |
| [5558](vupdate.py#L5558) | `_scrt_overlap` | 보안 CRT 호출의 목적지 버퍼가 원본 인자에도 포인터로 들어가는가(strcpy(s, s + 1), sprintf(s, "%s", s), strcat(s, s)) | S2·S6·S8·S9 |
| [5585](vupdate.py#L5585) | `_scrt_init_bytes` | 크기를 적지 않은 지역 char 배열(char a[] = "글";)의 바이트 | S2·S6·S8·S9 |
| [5613](vupdate.py#L5613) | `_scrt_args` | 호출 m 의 (함수 이름, 인자 범위 목록) | S2·S8·S9 |
| [5622](vupdate.py#L5622) | `_is_plain_stmt` | pos 에서 시작하는 호출이 문장의 처음에 있는가(반환값을 쓰지 않는다). if (..), else, for (..), while (..), do, case 값:, 이름표: 뒤는 문장의 처음으… | S2·S6·S8·S9 |
| [5656](vupdate.py#L5656) | `_scrt_undefs` | 패키지에서 #undef 한 이름의 집합(한 번 만든다). #undef 뒤에 다시 정의한 이름은 쓰는 자리의 값을 정할 수 없다 | S2·S6·S8·S9 |
| [5672](vupdate.py#L5672) | `_scrt_name_value` | 배열 크기 식에 나온 이름 하나의 정수 값(확실할 때만) | S2·S6·S8·S9 |
| [5715](vupdate.py#L5715) | `_scrt_cached_value` | _scrt_name_value 의 실행별 캐시(순환을 따라가는 중의 결과는 담지 않는다) | S2·S6·S8·S9 |
| [5726](vupdate.py#L5726) | `_scrt_values` | 배열 크기 식에 나온 이름의 값을 찾는다 | S2·S6·S8·S9 |
| [5739](vupdate.py#L5739) | `_scrt_raw_re` | 버퍼를 바이트 단위로 쓰는 함수의 호출을 찾는 정규식 | S2·S6·S8·S9 |
| [5757](vupdate.py#L5757) | `_scrt_size` | 배열 선언의 크기 식을 정수로 만든다 | S2·S6·S8·S9 |
| [5788](vupdate.py#L5788) | `_scrt_site` | 보안 CRT 경고에 걸린 호출 하나(m)를 기계적으로 바꿀 수 있는지 판정한다 | S2·S8·S9 |
| [5871](vupdate.py#L5871) | `_fix_level_need` | 추적 종류 cat 을 따라가는 가장 낮은 --fix-level | S6·S9 |
| [5876](vupdate.py#L5876) | `_scrt_site_judge` | 2단계 규칙의 목적지가 지역 char 1차원 배열이 아닐 때, 받는 쪽 검사(_scrt_judge)와 같은 판정으로 증명되는지 본다 | S2·S8·S9 |
| [5909](vupdate.py#L5909) | `_name_decl_use` | st[s:e] 의 이름이 그 이름을 새로 정하는(가리는) 자리인지 | S2·S6·S8·S9 |
| [5987](vupdate.py#L5987) | `_pkg_fmacros_of` | 문서들에서 #define 한 함수 꼴 매크로 이름(#define NAME( …) | S2·S8·S9 |
| [5995](vupdate.py#L5995) | `_pkg_crt_redefs` | 패키지에서 C 이름을 다시 정한 곳: {이름: [(파일, 사유)]} | S2·S8·S9 |
| [6018](vupdate.py#L6018) | `_crt_visible` | 파일 rel 의 선언이 doc 에서 보일 수 있는가: 같은 파일, 헤더(include 를 다 풀지 못할 수 있어 모든 헤더), include 로 닿는 파일 | S2·S8·S9 |
| [6031](vupdate.py#L6031) | `_crt_target_unsure` | 이 파일의 호출 name(…) 이 CRT 함수인지 확실하지 않은 사유('' 면 확실) | S2·S8·S9 |
| [6057](vupdate.py#L6057) | `_det_scrt_local` | 지역 char 배열에 쓰는 strcpy / strcat / sprintf 호출을 찾아 보안 CRT 함수로 바꾸는 수정을 만든다 | S2·S8·S9 |
| [6126](vupdate.py#L6126) | `_det_crt_rest` | 보안 CRT 경고(C4996)에 걸린 호출 전부 | S2·S8·S9 |
| [6153](vupdate.py#L6153) | `_det_scrt_w` | R-T3-CRT-SECURE-W: 보안 CRT 경고가 남는 호출(수동 검토 목록). 2단계 규칙(R-T2-CRT-SECURE-LOCAL)이 켜져 있으면 그것이 바꾸는 호출은 뺀다 | S2·S8·S9 |
| [6170](vupdate.py#L6170) | `_scrt_small_note` | 원래 코드의 넘침이 의심되는 줄의 보류 글(2단계 규칙과 3단계 탐지가 같은 글을 쓴다) | S2·S8·S9 |
| [6178](vupdate.py#L6178) | `_scrt_overlap_note` | 목적지가 원본 인자에도 들어가는 줄의 보류 글 | S2·S8·S9 |
| [6184](vupdate.py#L6184) | `_crt_rest_hold` | 남은 보안 CRT 경고 줄 가운데 길이 때문에 바꿀 수 없음을 이미 아는 줄. sLLM 에 보내지 않고 보류로 남긴다 | S2·S8·S9 |
| [6213](vupdate.py#L6213) | `_det_windowlong` | SetWindowLong/GetWindowLong(·ClassLong) 계열 호출 | S2·S8·S9 |
| [6228](vupdate.py#L6228) | `_det_winsock_rest` | 사용 중단된 Winsock 주소 변환 함수(inet_addr, inet_ntoa) | S2·S8·S9 |
| [6244](vupdate.py#L6244) | `_det_pow_int` | pow(2, n) 처럼 첫 인자가 정수 상수(접미사 없음)인 호출: 2 -> 2.0 | S2·S8·S9 |
| [6272](vupdate.py#L6272) | `_det_abs_double` | abs() 에 실수(float, double 로 선언한 이름이나 소수점이 있는 상수)를 넘기는 호출 | S2·S8·S9 |
| [6299](vupdate.py#L6299) | `_pkg_docs` | 패키지의 소스 문서들(검사 단계 밖에서는 이 파일만) | S2·S8·S9 |
| [6313](vupdate.py#L6313) | 클래스 `_PkgDocs` | 패키지의 소스 문서를 한 번에 하나씩 읽어 주는 묶음 | S2·S8·S9 |
| [6332](vupdate.py#L6332) | `_pkg_key` | 패키지 캐시의 열쇠 | S2·S8·S9 |
| [6348](vupdate.py#L6348) | `_pkg_cached` | 패키지 전체에서 한 번만 모으는 값(실행마다 캐시) | S2·S8·S9 |
| [6360](vupdate.py#L6360) | `_struct_bodies` | struct/class 이름과 본문({} 안) 목록 | S2·S8·S9 |
| [6371](vupdate.py#L6371) | `_brace_close` | code[o] 가 '{' 일 때 짝이 되는 '}' 의 위치(없으면 -1) | S2·S8·S9 |
| [6385](vupdate.py#L6385) | `_det_time_t_struct_io` | time_t 멤버가 있는 구조체를 sizeof 로 통째로 파일·통신·메모리에 쓰고 읽는 곳 | S2·S8·S9 |
| [6403](vupdate.py#L6403) | `_det_mfc_on_message` | ON_MESSAGE, ON_REGISTERED_MESSAGE, ON_THREAD_MESSAGE 에 이은 처리 함수의 선언이 LRESULT f(WPARAM, LPARAM) 꼴이 아닌 곳 (VS2… | S2·S8·S9 |
| [6427](vupdate.py#L6427) | `_det_opeq_nonconst` | C++20: const 가 없는 멤버 operator==(인자 하나) | S2·S8·S9 |
| [6451](vupdate.py#L6451) | `_det_cxx20_aggregate` | C++20: 생성자를 사용자가 선언한(= default, = delete 라도) 구조체는 집합체가 아니다 | S2·S8·S9 |
| [6481](vupdate.py#L6481) | `_det_ptr_trunc_var` | x64: 이 파일에서 포인터로 선언한 변수·인자를 32비트 정수로 캐스팅하는 곳 | S2·S8·S9 |
| [6507](vupdate.py#L6507) | `_ptr_trunc_hits` | 블록 안에서 그 이름들을 32비트 정수로 캐스팅하는 곳 | S2·S8·S9 |
| [6525](vupdate.py#L6525) | `_det_printf_size` | x64: printf 계열의 %d, %u, %x, %ld 에 크기 값(sizeof, strlen, .size() 등. size_t 64비트)이나 포인터를 넘기는 곳. %Iu / %zu, 포인터… | S2·S8·S9 |
| [6562](vupdate.py#L6562) | `_det_dyn_except_remove` | C++17: 함수 선언·정의 뒤의 throw(형식) 를 지운다(MSVC 는 이 지정을 무시해 왔다 | S2·S8·S9 |
| [6608](vupdate.py#L6608) | `_param_adjust_unsure` | 형식 글 a 를 함수 매개변수로 쓸 때 조정(맨 바깥 const·volatile 제거, 배열·함수 -> 포인터)이 일어나지 않음을 증명하지 못한 사유('' 면 증명) | S2·S8·S9 |
| [6649](vupdate.py#L6649) | `_pkg_class_names` | 패키지에서 정의한 클래스·구조체·공용체·열거형 이름(본문 { 가 있는 것) | S2·S8·S9 |
| [6659](vupdate.py#L6659) | `_det_result_of` | C++17 사용 중단, C++20 제거: std::result_of<F(A, B)> -> std::invoke_result<F, A, B> (result_of_t 도) | S2·S8·S9 |
| [6703](vupdate.py#L6703) | `_top_level` | 본문에서 중괄호 안(중첩 클래스, 함수 본문)을 공백으로 지운 글(그 클래스의 직접 멤버만 남는다) | S2·S8·S9 |
| [6718](vupdate.py#L6718) | `_iter_name_used` | 글이 std::iterator 에서 물려받은 이름(iterator)이나 std::iterator 를 쓰는가 | S2·S8·S9 |
| [6740](vupdate.py#L6740) | `_iter_blank_bases` | 기반 목록의 std::iterator<…>(class X : public std::iterator<…>)와 전처리 줄을 지운 글 | S2·S8·S9 |
| [6757](vupdate.py#L6757) | `_iter_qual_iterator` | 글 t 에서 클래스 이름(또는 별칭, alt) 뒤에 공백·템플릿 인자(람다·중괄호 식 포함)를 건너 '::' 로 이어지는 한정 이름에 iterator 가 있으면(I::iterator, I<…>… | S2·S8·S9 |
| [6789](vupdate.py#L6789) | `_iter_qual_unsure` | 글 t 에서 클래스 이름(alt)…:: 멤버(…) 꼴을 풀어, 한정자·멤버 이름·인자 목록·정의의 뒤를 다 풀지 못한 곳이 있으면 그 사유 | S2·S8·S9 |
| [6847](vupdate.py#L6847) | `_iter_index` | 패키지 전체에서 std::iterator 상속에 기대는 곳(실행마다 한 번 모음) | S2·S8·S9 |
| [6922](vupdate.py#L6922) | `_iter_used_elsewhere` | std::iterator 를 상속한 클래스 cls 의 기반 형식에 기대는 곳이 있는가(패키지 전체) | S2·S8·S9 |
| [6934](vupdate.py#L6934) | `_det_iterator_base` | C++17 사용 중단(STL4015): std::iterator 를 상속한 클래스(그것만 상속할 때)를 형식 정의 5줄로 바꾼다 | S2·S8·S9 |
| [7036](vupdate.py#L7036) | `_split_str` | 글을 맨 바깥의 쉼표에서 나눈 조각 목록 | S2·S8·S9 |
| [7041](vupdate.py#L7041) | `_hits_overlap` | 탐지가 주어진 범위들과 겹치는가 | S2·S8·S9 |
| [7045](vupdate.py#L7045) | `_rule_if_active` | 이번 실행에서 켜진 규칙이면 그 규칙(헤더 전처리가 고친 사본 포함), 아니면 None | S2·S8·S9 |
| [7055](vupdate.py#L7055) | `_minus_fixed` | 규칙의 'minus' 에 적은 고치는 규칙이 켜져 있으면, 그 규칙이 바꾸는 곳과 겹치는 탐지를 뺀다(수동 검토 목록에 고친 곳이 남지 않게) | S2·S8·S9 |
| [7081](vupdate.py#L7081) | `_class_spans` | 클래스 정의: [(이름, 기반 클래스 이름들, 본문 시작 '{', 본문 끝 '}')] | S2·S8·S9 |
| [7093](vupdate.py#L7093) | `_scope_spans` | 이름공간과 클래스의 범위: [(종류, 이름, '{', '}')] | S2·S8·S9 |
| [7106](vupdate.py#L7106) | `_scope_at` | pos 를 감싼 이름공간·클래스 이름(바깥부터) | S2·S8·S9 |
| [7111](vupdate.py#L7111) | `_qual_candidates` | scope 안에서 쓴 이름 name 이 가리킬 수 있는 정규화된 이름들(안쪽 범위부터) | S2·S8·S9 |
| [7119](vupdate.py#L7119) | `_mfc_classes` | 패키지에서 MFC 기반 클래스(CWnd 등)를 직접 또는 거쳐 상속했거나 메시지 맵(afx_msg, DECLARE_MESSAGE_MAP)을 가진 클래스 | S2·S8·S9 |
| [7157](vupdate.py#L7157) | `_mfc_resolve` | pos 에서 쓴 클래스 이름 written 을 정규화된 이름으로 풀어 MFC 인가 | S2·S8·S9 |
| [7177](vupdate.py#L7177) | `_def_scan` | code[k] 가 인자 목록의 닫는 ')' 일 때, 그 뒤를 읽어 함수 정의인지 가린다 | S2·S8·S9 |
| [7320](vupdate.py#L7320) | `_def_body_open` | code[k] 가 인자 목록의 닫는 ')' 일 때, 함수 정의면 본문의 '{' 자리, 아니면 -1. _def_scan 으로(정의로 보이면 unsure 도) | — (호출 없음) |
| [7326](vupdate.py#L7326) | `_def_body_spans` | 함수 정의의 본문들(catch 본문, 초기화 목록 포함) | — (호출 없음) |
| [7338](vupdate.py#L7338) | `_mfc_resolve_q` | pos 에서 쓴 클래스 이름 written 이 가리키는 패키지 클래스의 정규화된 이름 | S2·S8·S9 |
| [7358](vupdate.py#L7358) | `_mfc_arity` | name_at 의 함수 이름 뒤 인자 목록의 인자들(글) | S2·S8·S9 |
| [7367](vupdate.py#L7367) | `_mfc_handler_sig` | 메시지 처리 함수의 꼴인가. head: 문장 앞에서 이름 앞까지의 글(반환형이 든 곳) | S2·S8·S9 |
| [7385](vupdate.py#L7385) | `_mfc_sites` | 패키지 전체의 처리 함수 name 의 선언·정의 자리(실행마다 한 번 모음) | S2·S8·S9 |
| [7449](vupdate.py#L7449) | `_mfc_static_decl` | 클래스 cls 의 본문에 name 의 static 선언(인자 수가 같은 것)이 있는가 | S2·S8·S9 |
| [7458](vupdate.py#L7458) | `_mfc_pair_ok` | 클래스 cls 의 처리 함수 name 의 선언(클래스 본문)과 정의(Class::name)를 패키지에서 모두 찾아, 모두 규칙의 꼴(pats)에 걸리고 정의의 'Class::' 를 cls 로… | S2·S8·S9 |
| [7500](vupdate.py#L7500) | `_det_mfc_sig` | MFC 처리 함수의 시그니처 변경(OnNcHitTest, OnTimer, OnActivateApp) | S2·S8·S9 |
| [7563](vupdate.py#L7563) | `_lib_vs` | _MSC_VER 네 자리 -> VS 제품 연도 | S1 |
| [7591](vupdate.py#L7591) | `_msvc_dead_spans` | MSVC(cl)로 컴파일하면 확실히 빠지는 전처리 분기의 글 범위 [(시작, 끝)]. #ifdef __unix, #if defined(__GNUC__), #ifndef _WIN32, #ifnd… | S2·S8·S9 |
| [7644](vupdate.py#L7644) | `_win_test` | 조건이 Windows 플랫폼을 시험하는가: 'pos'(Windows 일 때 참), 'neg'(Windows 가 아닐 때 참), ''(시험하지 않음). defined(_WIN32), #ifdef… | S2·S8·S9 |
| [7669](vupdate.py#L7669) | `_platform_branch_spans` | Windows 가 아닌 플랫폼을 위한 분기로 보이는 범위 [(시작, 끝, 사유)]. #if/#elif/#else 사슬에서 ① 그 분기의 조건이 Windows 가 아님을 시험하거나(#ifndef… | S2·S8·S9 |
| [7719](vupdate.py#L7719) | `_drop_dead_fixes` | MSVC 로 컴파일하지 않는 분기(#ifdef __unix 등) 안의 자동 수정은 하지 않는다 | S2·S8·S9 |
| [7742](vupdate.py#L7742) | `rule_hits` | 규칙 하나를 파일 하나에 적용한 결과 | S2·S8·S9 |
| [7748](vupdate.py#L7748) | `_rule_hits_raw` | 규칙 하나의 탐지(검출기·정규식·action) 원본 결과 | S2·S8·S9 |
| [7960](vupdate.py#L7960) | `_db_llm_rules` | DB 의 sLLM 규칙과 그 수동 짝. --compat-llm 3 이면 sLLM 에(지침), 그보다 낮으면 수동 목록에 올린다 | 적재 시 |
| [7991](vupdate.py#L7991) | `_scope_twins` | 범위 단계별 쌍둥이 규칙 만들기 | 적재 시 |
| [8015](vupdate.py#L8015) | `coverage_rows` | 커버리지 표를 줄 목록으로 만든다 | 명령 |
| [8032](vupdate.py#L8032) | `coverage_summary` | 처리 방식별 건수 | S9 |

<a id="s07"></a>
## M06 sLLM연결 — 토큰 추정과 보정, HTTP 호출, 오류 분류

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [8058](vupdate.py#L8058) | `est_tokens` | 토큰 수 추정(보정 전) | S6 |
| [8064](vupdate.py#L8064) | `count_tokens` | 프롬프트 크기 판단에 쓰는 토큰 수 | S6 |
| [8070](vupdate.py#L8070) | `overhead_tokens` | 요청마다 py 가 보낸 본문 말고 더 드는 입력 토큰(서버가 덧붙이는 공통 프롬프트, 대화 틀) | S6 |
| [8076](vupdate.py#L8076) | `fits_limit` | 입력이 need 토큰(count_tokens 값)인 요청이 한도 안에 드는가 | S6 |
| [8081](vupdate.py#L8081) | `_refit_tokens` | 모아 둔 표본으로 (비율, 고정분)을 다시 구한다 | S6 |
| [8108](vupdate.py#L8108) | `learn_tokens` | 서버가 알려 준 실제 입력 토큰 수(actual)로 추정식을 보정한다 | S6 |
| [8136](vupdate.py#L8136) | `classify_llm_error` | 오류 응답을 분류한다 | S5·S6·완료 |
| [8156](vupdate.py#L8156) | `_llm_headers` | sLLM HTTP 요청 머리 | S5·S6·완료 |
| [8189](vupdate.py#L8189) | `llm_probe` | 서버에 모델 목록을 물어 토큰 한도를 받아 온다(vLLM 은 /models 응답에 max_model_len 을 준다) | S6 |
| [8214](vupdate.py#L8214) | `llm_connect_state` | sLLM 접속 점검 | 완료 |
| [8270](vupdate.py#L8270) | `llm_connect_check` | sLLM 에 실제로 닿고 생성하는지 짧게 확인한다 | — (호출 없음) |
| [8277](vupdate.py#L8277) | `llm_chat` | sLLM 한 번 호출 | S5·S6·완료 |
| [8341](vupdate.py#L8341) | `_trace_llm` | C20: sLLM 호출 한 번. q 는 물음의 지문(작업 판정 줄 C22 의 q 와 같다) | S5·S6·완료 |

<a id="s08"></a>
## M07 컴파일 — Visual Studio 찾기, cl /Zs 호출

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [8367](vupdate.py#L8367) | `_ver_key` | '10.0.19041.0' 같은 판 이름을 견줄 수 있는 값으로 | S0 |
| [8372](vupdate.py#L8372) | `resolve_sdk` | 직접 지정한 Windows SDK 폴더에서 헤더 폴더들을 찾는다(--sdk-path 또는 환경변수 VUPDATE_SDK_PATH) | S0 |
| [8412](vupdate.py#L8412) | `find_tools` | 컴파일러, Windows SDK, MFC 의 설치 여부를 파일 존재로 확인한다 | S0 |
| [8483](vupdate.py#L8483) | `get_vs_env` | 컴파일러를 부를 때 쓸 환경변수 | S0·S1·S2·S6·S8·S9·완료 |
| [8526](vupdate.py#L8526) | `run_cl_syntax` | cl /Zs 로 파일 하나를 검사한다 | S0·S2·S6·S8·S9·완료 |
| [8567](vupdate.py#L8567) | `_xml_unent` | XML 속성 값의 문자 참조를 푼다(&quot; &amp; &lt; &gt; &apos; &#10; &#x0D;) | S1 |
| [8574](vupdate.py#L8574) | `_xml_attrs` | 속성 글에서 {이름: 문자 참조를 푼 값} | S1 |
| [8584](vupdate.py#L8584) | `parse_vcproj` | VS2008 .vcproj 에서 구성별 설정과 소스 목록을 뽑는다(정규식 기반) | S1 |
| [8633](vupdate.py#L8633) | `_vcx_tag` | vcxproj XML 태그 이름(이름공간 제거) | S1 |
| [8640](vupdate.py#L8640) | `parse_vcxproj` | VS2010 이후의 .vcxproj 에서 구성별 설정과 소스 목록을 뽑는다(정규식 기반) | S1 |
| [8734](vupdate.py#L8734) | `_decode_text` | 속성 시트 같은 글 파일의 바이트를 글로(utf-8, utf-16, cp949 순서) | S1·S2·S6·S8·S9 |
| [8740](vupdate.py#L8740) | `_read_any` | 패키지 기준 경로(패키지 밖이면 | S1·S2·S6·S8·S9 |
| [8755](vupdate.py#L8755) | `_inc_expand` | include 폴더 글 하나를 패키지 기준 폴더(들)로 푼다 | S1 |
| [8792](vupdate.py#L8792) | `_read_sheet` | 속성 시트(.vsprops, .props) 하나의 include 폴더 글과 사용자 매크로 | S1 |
| [8831](vupdate.py#L8831) | `_sheet_props` | 속성 시트 하나(가져오는 시트 포함)의 구조체 정렬(/Zp)과 포함 디렉터리(IncludePath) | S1 |
| [8889](vupdate.py#L8889) | `_include_path_eval` | IncludePath 값을 차례대로 평가한다 | S1 |
| [8910](vupdate.py#L8910) | `_sheet_cands` | 속성 시트를 가리키는 글(ref)의 패키지 기준 경로 후보(first_dir 기준 먼저) | S1 |
| [8924](vupdate.py#L8924) | `_sln_dirs` | 프로젝트 파일(소문자 패키지 기준 경로) -> 그 프로젝트를 싣는 .sln 의 폴더 목록 | S1 |
| [8941](vupdate.py#L8941) | `resolve_project_includes` | 프로젝트마다 구성의 include 폴더를 패키지 기준 폴더(inc_rel)와 패키지 밖의 절대 폴더(inc_abs)로 푼다 | S1 |
| [8989](vupdate.py#L8989) | `_cfg_sheet_props` | 구성 c 의 구조체 정렬(zp_eff, zp_src)과 IncludePath 폴더(ip_rel, ip_abs)를 정한다 | S1 |
| [9035](vupdate.py#L9035) | `_cfg_plat` | 구성 이름(Release\|x64)의 플랫폼 부분(소문자) | S1·S2·S6·S8·S9·완료 |
| [9041](vupdate.py#L9041) | `pick_config` | 검사에 쓸 구성 하나를 고른다(Release\|Win32 우선). platform(--platform x64 / x86): 그 플랫폼의 구성(Release -> Debug -> 그 플랫폼의 아… | S1·S2·S6·S8·S9·완료 |
| [9062](vupdate.py#L9062) | `config_guess_note` | 요청 플랫폼의 구성이 없어 다른 플랫폼의 구성으로 검사할 때의 설명('' 면 맞는 구성) | S2·S6·S8·S9 |
| [9070](vupdate.py#L9070) | `config_arch` | 컴파일러의 대상 아키텍처. --platform x64/x86 이면 그것, keep 이면 고른 구성의 플랫폼(x64 구성만 있으면 x64) | S2·S6·S8·S9·완료 |
| [9098](vupdate.py#L9098) | `_project_checks_more` | D안: 없어진 옵션(/Gm, /YX, /Op, /G5 …, 링커 /OPT:NOWIN98), 출력 파일 이름이 프로젝트 이름과 다름(MSB8012), 빌드 이벤트의 $(InputName) 등,… | S1 |
| [9137](vupdate.py#L9137) | `_target_rt_vs` | 대상 VS 의 런타임 판(2015 이상은 하나: 2015) | S1 |
| [9142](vupdate.py#L9142) | `redist_checks` | 패키지 안의 옛 Visual C++ 재배포 파일과 그것을 부르는 설치 스크립트 | S1 |
| [9185](vupdate.py#L9185) | `_dumpbin_run` | dumpbin 한 번(같은 개발자 환경) | S1 |
| [9206](vupdate.py#L9206) | `lib_facts` | dumpbin /directives, /symbols 의 출력에서 .lib 의 성질을 읽는다 | S1 |
| [9250](vupdate.py#L9250) | `_lib_users` | 패키지의 .lib 경로(소문자) -> 그것을 링크하는 (프로젝트, 구성) | S1 |
| [9332](vupdate.py#L9332) | `lib_checks` | C안: 패키지의 미리 빌드된 .lib 를 dumpbin 으로 본다(Windows, 개발자 환경) | S1 |
| [9421](vupdate.py#L9421) | `project_checks` | 프로젝트 파일(.vcproj)의 설정 가운데 버전 전환에서 문제가 되는 것을 찾는다(소스가 아니라 설정의 문제). env: 환경값 | S1 |
| [9470](vupdate.py#L9470) | `cl_flags_for` | 프로젝트 구성에서 cl 옵션을 만든다 | S2·S6·S8·S9·완료 |

<a id="s09"></a>
## 실행 문맥 — 단계 함수들이 공유하는 값 묶음

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [9558](vupdate.py#L9558) | 클래스 `Ctx` | 실행 한 번의 문맥 | 시작 |
| [9594](vupdate.py#L9594) | `get_doc` | 스냅샷의 파일을 읽어 분석한 Doc | 공통 |

<a id="s10"></a>
## S0 준비 — 환경 점검과 원본 스냅샷

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [9617](vupdate.py#L9617) | `smoke_test_compiler` | 03_확인사항 4.4: math.h 를 쓰는 두 줄짜리 소스를 실제로 검사해 본다 | S0 |
| [9639](vupdate.py#L9639) | `cl_banner` | cl 을 인자 없이 실행해 판 줄(Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 …)을 얻는다 | S0 |
| [9654](vupdate.py#L9654) | `detect_msvc` | 컴파일러가 있으면 그 판(19.xx -> MSVC 14.xx)을 읽어 환경값에 넣는다 | S0 |
| [9677](vupdate.py#L9677) | `decide_grade` | 환경 등급 | S0 |
| [9716](vupdate.py#L9716) | `_bk_date_ok` | 숫자 6자리(YYMMDD)나 8자리 이상(YYYYMMDD...)이 날짜로 읽히는가 | S0 |
| [9723](vupdate.py#L9723) | `_bk_date4_ok` | 숫자 4자리가 연도(1990~2099)나 월일(MMDD)로 읽히는가 | S0 |
| [9733](vupdate.py#L9733) | `_bk_norm` | 견줄 꼴: 소문자, 공백·'_'·'-' 를 뺀다 | S0 |
| [9738](vupdate.py#L9738) | `_bk_sib_norm` | 같은 폴더 이름들의 견줄 꼴 -> 원래 이름(소문자) | S0 |
| [9753](vupdate.py#L9753) | `_bk_strips` | 이름 끝(또는 이름 안)의 약한 표시를 하나 뗀 이름들: [(남은 이름, 뗀 표시, 이것만으로 백업 표시가 되는가)] | S0 |
| [9784](vupdate.py#L9784) | `_bk_chain` | 약한 표시를 차례로 떼어(최대 4번) 같은 폴더의 이름과 견준다 | S0 |
| [9806](vupdate.py#L9806) | `_bk_safe_rel` | 풀리지 않는 바이트가 든 경로(리눅스에서 다른 인코딩의 파일 이름)를 읽을 수 있는 글로: 바이트를 CP949 로 풀고 안 되면 대체 문자 | S0 |
| [9818](vupdate.py#L9818) | `backup_reason` | 이름이 백업으로 보이면 그 까닭을, 아니면 빈 글을 돌려준다 | S0 |
| [9854](vupdate.py#L9854) | `_bk_project_refs` | 프로젝트 파일(또는 솔루션)이 참조하는 파일의 경로들(패키지 기준, 소문자) | S0 |
| [9872](vupdate.py#L9872) | `_bk_write_report` | 백업으로 보여 뺀 것의 목록을 out/backup_excluded.md 에 쓴다 | S0 |
| [9902](vupdate.py#L9902) | `_strip_angles` | 맨 안쪽부터 <…> 를 지운다(템플릿 인자) | S0 |
| [9912](vupdate.py#L9912) | `_deprecated_decl_name` | 사용 중단 표시가 붙은 선언의 이름. before: 표시 앞의 글, decl: 표시 뒤부터 ';' 또는 '{' 앞까지(표시를 지운 글). - 클래스 머리(struct [[deprecated]]… | S0 |
| [9948](vupdate.py#L9948) | `parse_deprecations` | 전처리한 글에서 사용 중단 표시(__declspec(deprecated("…")), [[deprecated("…")]])가 붙은 이름을 모은다(docs/69 와 같은 방법) | S0 |
| [9974](vupdate.py#L9974) | `_depscan_supported` | 헤더 전처리를 할 수 있는 환경인가(시험이 바꿔 끼운다) | S0 |
| [9979](vupdate.py#L9979) | `_depscan_run` | cl /E 한 번 | S0 |
| [9986](vupdate.py#L9986) | `_depscan_tu` | 헤더 묶음을 전처리한다 | S0 |
| [10013](vupdate.py#L10013) | `_depscan_apply` | 헤더 전처리로 모은 이름의 탐지 패턴(pats: 규칙 ID -> 덧붙일 패턴)을 규칙 사전에 넣는다 | S0·완료 |
| [10030](vupdate.py#L10030) | `scan_deprecations` | 안 B(docs/69): 이 PC 의 컴파일러로 CRT·SDK 헤더를 전처리(cl /E)해 사용 중단 표시를 모으고, 내장 목록에 없는 이름을 설정 안내 규칙(R-T0-CRT-SECURE, R… | S0 |
| [10109](vupdate.py#L10109) | `s0_prepare` | S0 준비: 도구 찾기·시험 컴파일·등급·스냅샷 | **S0** |

<a id="s11"></a>
## S1 인벤토리 — 파일 조사

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [10307](vupdate.py#L10307) | `classify_headers` | include 된 헤더를 출처별로 나눈다(03_확인사항 4.7) | S1 |
| [10343](vupdate.py#L10343) | `write_preflight_report` | 환경 점검 보고서. 03_확인사항.md 의 4절(확인 절차)과 5.3(대체 수단)을 자동으로 채운 것이다 | S1 |
| [10417](vupdate.py#L10417) | `s1_inventory` | S1 인벤토리: 인코딩·함수·include·프로젝트 조사 | **S1** |

<a id="s12"></a>
## S2 탐지 — 규칙 스캔

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [10561](vupdate.py#L10561) | `_pkg_rel` | 진단의 파일 경로를 패키지 기준 경로(패키지에 있는 대소문자 그대로)로 | S2·완료 |
| [10571](vupdate.py#L10571) | `_diag_msg_key` | 진단 메시지를 견줄 꼴로(공백 정리) | S2·S9 |
| [10576](vupdate.py#L10576) | `hold_evidence_rounds` | 근거 부족(HOLD) 답에 근거를 찾아 다시 묻는 횟수 | S6·S9 |
| [10587](vupdate.py#L10587) | `build_error_files_limit` | 원본 컴파일 오류를 모으는 번역 단위 수의 상한 | S2·S9 |
| [10602](vupdate.py#L10602) | `_build_type_defs` | 형식 이름 name 의 정의가 패키지 어디에 있는가 | S2 |
| [10624](vupdate.py#L10624) | `_build_cascade` | 번역 단위 tu 의 진단(나온 차례대로)에서 선행 타입 오류(C2061 '형식')와 그 뒤의 후속 진단을 묶는다 | S2 |
| [10711](vupdate.py#L10711) | `build_error_scan` | B안: 원본 번역 단위를 대상 설정으로 컴파일해(cl /Zs) 오류를 모은다(--compat-llm 3 이고 컴파일러가 있을 때, R-T3-BUILD-ERR 이 켜졌을 때) | S2 |
| [10892](vupdate.py#L10892) | `_undecl_member_def` | C2039('이름': '클래스'의 멤버가 아님)가 '클래스에 선언이 없는 멤버의 클래스 밖 정의' 줄에서 났는지 보고 나눈다 | S2 |
| [10968](vupdate.py#L10968) | `_local_del_note` | 로컬 삭제 후보(선언·쓰는 곳이 없는 빈 멤버 정의, C2039)인데 고쳐지지 않고 수동 검토로 남은 이슈의 메모 끝에 도구가 확인한 사실을 붙인다 | S9 |
| [10981](vupdate.py#L10981) | `_stub_delete_check` | 로컬 삭제 후보(선언·쓰는 곳이 없는 빈 멤버 정의, C2039)를 덮은 블록의 검사 | S6 |
| [11005](vupdate.py#L11005) | `dup_def_policy` | 같은 함수 중복 정의(C2084)의 처리 정책: remove(본문까지 같고 확실하면 .cpp 의 정의를 지운다 | S2 |
| [11012](vupdate.py#L11012) | `_pp_open_conds` | text 의 pos 를 감싼 조건부 컴파일 구간의 여는 지시문들(바깥부터) | S2 |
| [11035](vupdate.py#L11035) | `_dup_body_same` | 헤더의 인라인 정의와 .cpp 의 정의가 본문까지 같은가(인자 목록 뒤의 const·초기화 목록·본문을 주석과 공백을 빼고 글자 그대로 견준다) | S2 |
| [11081](vupdate.py#L11081) | `_dup_body_check` | C2084(함수에 이미 본문이 있음)가 '헤더의 인라인 정의 + .cpp 의 정의' 로 같은 함수인지 확인한다 | S2 |
| [11165](vupdate.py#L11165) | `build_error_recheck` | R-T3-BUILD-ERR 로 고친 것을 결과본(work/merged)으로 다시 컴파일해 같은 오류가 남았는지 본다 | S9 |
| [11401](vupdate.py#L11401) | `_be_adopt_unverified` | 오류 줄을 직접 고치지 않은 수정이 맡은 컴파일 오류 이슈(ids) 가운데 '고침'으로 적힌 것을 수동 검토로 돌린다 | S9 |
| [11417](vupdate.py#L11417) | `build_error_gone_recheck` | 컴파일 오류 이슈 가운데 'sLLM 이 그 줄을 고치지 않아' 수동 검토로 남은 것을 결과본으로 다시 컴파일해 본다 | S9 |
| [11513](vupdate.py#L11513) | `_revert_ineffective` | 고친 뒤에도 같은 오류가 같은 자리에 남은 이슈(sure_ids)만 고친 수정을 되돌린다 | S9 |
| [11580](vupdate.py#L11580) | `_orig_to_merged_ranges` | 원본(패키지)의 줄 번호 -> 결과본(work/merged)에서 그 줄이 된 줄들의 집합(1부터) | S9 |
| [11599](vupdate.py#L11599) | `_line_map_sets` | 줄 목록 a(원본) -> b(결과본)의 대응 | S6·S8·S9 |
| [11623](vupdate.py#L11623) | `_recheck_by_location` | 고친 뒤 남은 진단(remain: 이 번역 단위의 같은 (파일, 코드))을 원본 자리로 되짚는다 | S9 |
| [11670](vupdate.py#L11670) | `_pkg_rel_merged` | 재확인 진단의 파일을 패키지 기준 경로로(결과본 또는 원본 아래) | S9 |
| [11681](vupdate.py#L11681) | `_merged_lines` | 결과본(없으면 원본)의 줄 목록 | S9 |
| [11698](vupdate.py#L11698) | `_c4430_omitted` | C4430 이 난 줄이 실제로 형식을 생략한 선언인가(예전 컴파일러가 int 로 보던 꼴) | S2·S8·S9 |
| [11722](vupdate.py#L11722) | `_det_build_error` | build_error_scan 이 모은 이 파일의 오류 줄 | S2·S8·S9 |
| [11786](vupdate.py#L11786) | `_skip_marks` | 소스에 적어 둔 예외 표식을 찾는다(요구사항 C11 의 줄 단위 예외). '// vupdate:skip' 은 그 줄, '// vupdate:skip-next' 는 다음 줄의 탐지를 뺀다 | S2 |
| [11799](vupdate.py#L11799) | `_hit_skipped` | vupdate:skip 표시로 건너뛸 탐지인가 | S2 |
| [11810](vupdate.py#L11810) | `s2_detect` | S2 탐지: 켜진 규칙으로 이슈 만들기 | **S2** |

<a id="s13"></a>
## S3 설정흡수 — 코드 변경 없이 해결할 항목 정리

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [11883](vupdate.py#L11883) | `s3_absorb` | S3 설정흡수: T0 이슈를 프로젝트 설정으로 | **S3** |

<a id="s14"></a>
## S4 규칙적용 — T1/T2 규칙 -> 수정 레코드

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [11914](vupdate.py#L11914) | `s4_apply_rules` | S4 규칙적용: T1·T2 이슈를 수정 기록으로 | **S4** |
| [11945](vupdate.py#L11945) | `_build_errors_of` | 원본 컴파일 오류(build_error_scan 의 결과) | S4·S6·S9 |
| [11956](vupdate.py#L11956) | `_apply_dup_removals` | 본문까지 같은 중복 정의(C2084)의 제거를 규칙 수정 레코드로 만든다 | S4 |

<a id="s15"></a>
## S5 영향분석 — 요청문의 의미 분석, 대상 찾기, 배열·표 -> 구조체, 헤더 의존 관계

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [12001](vupdate.py#L12001) | `_c_int` | C 의 정수 상수 글 하나의 값. 0x | S2·S5·S6·S8·S9 |
| [12014](vupdate.py#L12014) | `_to_int` | 글을 정수로(못 하면 None) | S2·S5·S6·S8·S9 |
| [12019](vupdate.py#L12019) | `_resolve_names` | 매크로나 열거형 이름의 정수 값을 패키지에서 찾는다(#define 이름 값, enum 의 항목) | S5 |
| [12103](vupdate.py#L12103) | `_sx_split` | s[a:b] 를 맨 바깥 쉼표로 나눈 (시작, 끝) 목록 | S2·S5·S6·S8·S9 |
| [12119](vupdate.py#L12119) | `_sx_trim` | 구조 분석 글 다듬기 | S5·S6·S8 |
| [12127](vupdate.py#L12127) | `_sx_base_size` | 타입 글의 크기(바이트) | S2·S5·S6·S8·S9 |
| [12147](vupdate.py#L12147) | `_sx_parse_decl` | 선언 문장 하나(세미콜론 제외)를 읽는다 | S2·S5·S6·S8·S9 |
| [12184](vupdate.py#L12184) | `_sx_consts` | 패키지의 정수 상수(#define 이름 값, enum 항목) | S2·S5·S6·S8·S9 |
| [12216](vupdate.py#L12216) | `_strip_comments` | 주석만 공백으로 바꾼 글(문자열과 문자 상수는 그대로 둔다) | S2·S5·S6·S8·S9 |
| [12228](vupdate.py#L12228) | `_sx_defines` | 패키지의 #define 표(한 번 만든다) | S5·S6 |
| [12265](vupdate.py#L12265) | `_sx_char_value` | 문자 상수('A', '\n', '\x20', '\040')의 값 | S5 |
| [12282](vupdate.py#L12282) | `_sx_unparen` | 식 전체를 감싼 바깥 괄호를 벗긴다 | S5 |
| [12292](vupdate.py#L12292) | `_sx_fill_value` | 채우는 값의 글이 상수이면 그 값(정수)을, 상수인지 확인하지 못하면 None 을 돌려준다 | S5 |
| [12329](vupdate.py#L12329) | `_sx_macro_expand` | 문장 하나(세미콜론 제외)가 함수 꼴 매크로의 호출 하나이면 (매크로 이름, 펼친 글)을 돌려준다 | S5 |
| [12382](vupdate.py#L12382) | `_sx_fill_parse` | text(문장 하나, 세미콜론 제외)가 target 전체를 값 하나로 채우는 호출이면 (함수 이름, 값의 글, 길이의 글)을 돌려준다 | S5 |
| [12413](vupdate.py#L12413) | `_sx_len_whole` | 길이의 글이 대상 전체의 크기인가. sizeof(대상) 꼴이거나, 값이 대상의 바이트 수(total)와 같은 상수식이면 참이다 | S5 |
| [12429](vupdate.py#L12429) | `_sx_macro_stmt` | 세미콜론 없이 줄마다 쓴 매크로 호출(본문이 문장을 끝내는 매크로)을 문장 하나로 떼어 낸다 | S5 |
| [12448](vupdate.py#L12448) | `_sx_fill_text` | 채우는 문장 x(배열 x["name"] 을 채운다)를 target 을 채우는 문장으로 다시 쓴다 | S5 |
| [12474](vupdate.py#L12474) | `_inc_table` | 패키지 안의 파일과 include 글의 표(한 번 만든다) | S1·S2·S5·S6·S8·S9·완료 |
| [12488](vupdate.py#L12488) | `_dir_near` | 두 폴더 경로가 앞에서부터 같은 단계의 수 | S2·S5·S6·S8·S9 |
| [12498](vupdate.py#L12498) | `_project_of` | 패키지의 파일 -> 그 파일을 실은 프로젝트 파일 | S2·S5·S6·S8·S9 |
| [12524](vupdate.py#L12524) | `_projects_all` | 패키지의 파일 -> 그 파일을 실은 프로젝트 파일 모두(실은 순서). _project_of 는 그 가운데 첫 프로젝트다 | S1·S2·S6·S8·S9·완료 |
| [12550](vupdate.py#L12550) | `_inc_dirs` | rel 을 싣고 있는 프로젝트 파일의 추가 include 폴더(AdditionalIncludeDirectories)를 패키지 기준 경로의 목록으로 돌려준다 | S2·S5·S6·S8·S9 |
| [12559](vupdate.py#L12559) | `_proj_inc_dirs` | 프로젝트 pf 의 include 폴더(패키지 기준) | S2·S5·S6·S8·S9 |
| [12588](vupdate.py#L12588) | `_cfg_own_dirs` | 구성 하나의 include 폴더(패키지 기준) | S1 |
| [12607](vupdate.py#L12607) | `_inc_tu_walk` | 번역 단위 tu 를 컴파일러(MSVC)처럼 따라간다 | S1 |
| [12647](vupdate.py#L12647) | `_inc_autoadd` | 프로젝트 자체 헤더 폴더를 찾는다 | S1 |
| [12799](vupdate.py#L12799) | `_inc_resolve` | #include 에 적힌 글을 패키지의 파일로 푼다 | S2·S5·S6·S8·S9 |
| [12831](vupdate.py#L12831) | `_inc_reach` | rel 이 직접 또는 다른 헤더를 거쳐 include 하는 패키지 안의 파일 | S2·S5·S6·S8·S9 |
| [12861](vupdate.py#L12861) | `_inc_incomplete` | rel 의 include 를 다 풀지 못한 사유 목록(비면 다 풀었다). #include 매크로의 값을 패키지에서 찾지 못한 것 | S6·S8 |
| [12867](vupdate.py#L12867) | `_pick_by_file` | 같은 이름의 정의가 든 파일들(rels) 가운데 파일 rel 에서 보이는 것을 고른다 | S2·S5·S6·S8·S9 |
| [12890](vupdate.py#L12890) | `_sx_packs` | #pragma pack 의 흐름 | S2·S5·S6·S8·S9 |
| [12919](vupdate.py#L12919) | `_sx_members` | 구조체·클래스 본문의 멤버 선언을 읽는다 | S2·S5·S6·S8·S9 |
| [12986](vupdate.py#L12986) | `_prod` | 정수들의 곱(빈 목록은 1) | S5·S6 |
| [12994](vupdate.py#L12994) | `_sx_shape_size` | 멤버 배열의 모양 {(바탕 크기, (차원...))} 에서 첨자 k 개를 붙인 칸의 크기 | S5·S6 |
| [13002](vupdate.py#L13002) | `_sx_node_path` | 구조체 e 의 필드 경로(칸 첨자 포함)의 노드 | S5·S6 |
| [13028](vupdate.py#L13028) | `_sx_path_size` | 구조체 e 의 필드 경로 path(칸 첨자 포함 가능)의 크기 | S5·S6 |
| [13052](vupdate.py#L13052) | `_sx_first_dim` | 배열 선언의 첫 차원(칸 수) | S2·S5·S6·S8·S9 |
| [13058](vupdate.py#L13058) | `_sx_layout_mem` | 멤버 목록의 배치를 계산한다 | S2·S5·S6·S8·S9 |
| [13141](vupdate.py#L13141) | `_sx_layout` | 구조체 하나의 멤버 위치를 계산한다 | S2·S5·S6·S8·S9 |
| [13167](vupdate.py#L13167) | `_sx_sig` | 배치의 지문(크기와 필드의 위치·길이) | S2·S5·S6·S8·S9 |
| [13172](vupdate.py#L13172) | `_sx_resolve` | 파일 rel 에서 이름 name 이 가리키는 구조체 정의를 고른다 | S2·S5·S6·S8·S9 |
| [13204](vupdate.py#L13204) | `_sx_view` | 파일 rel 에서 본 구조체 표(파일마다 한 번 만든다) | S5·S6·S9 |
| [13234](vupdate.py#L13234) | `_sx_structs` | 패키지의 구조체 표(한 번 만든다) | S2·S5·S6·S8·S9 |
| [13333](vupdate.py#L13333) | `_sx_macro_words` | 매크로 본문에 나오는 이름들(그 매크로의 인자 이름은 뺀다) | S5 |
| [13361](vupdate.py#L13361) | `_case36` | 인자 있는 매크로를 펼쳐 커서 값을 센 자리를 확인 사례로 남긴다 | S5·S6 |
| [13381](vupdate.py#L13381) | `_sx_outer_decl` | 지역 변수가 아닌 이름(메서드가 속한 클래스의 멤버, 파일 범위 변수)의 선언: {"type", "dims", "ptr", "kind", "text"} 또는 None. lookup_decl(o… | S5 |
| [13406](vupdate.py#L13406) | `_sx_sizeof_norm` | sizeof(inner) 를 파일 범위에서 컴파일로 확인할 수 있는 식으로 | S5 |
| [13465](vupdate.py#L13465) | `_sx_cur_check_expr` | 커서 근거 식 ex 를 배치 검사(파일 범위 컴파일)에 넣을 꼴로 | S5 |
| [13487](vupdate.py#L13487) | `_sx_split_top` | t 를 맨 바깥(괄호 밖)의 op(&& 또는 \|\|)로 나눈 조각 목록 | S5·S6 |
| [13506](vupdate.py#L13506) | `_sx_split_and` | 반복 조건을 && 로 나눈 조각 | S5·S6 |
| [13511](vupdate.py#L13511) | `_sx_split_or` | 검사 조건을 \|\| 로 나눈 조각 | S5·S6 |
| [13528](vupdate.py#L13528) | `_ask_cursor_scope` | 요청 원문에서 커서 위치 치환 정책을 문장·절별로 읽는다 | S5 |
| [13592](vupdate.py#L13592) | `_ask_clause_cuts` | 문장 하나를 절로 나눌 자리(정렬한 위치 목록) | S5 |
| [13611](vupdate.py#L13611) | `_ask_name_resolve` | 원문의 이름 -> (대상 이름 목록, 불명확 사유) | S5 |
| [13623](vupdate.py#L13623) | `_ask_clause_targets` | 커서 정책이 있는 절 하나의 대상 | S5 |
| [13658](vupdate.py#L13658) | `_ask_policy_decide` | 한 대상(또는 공통)에 모인 절들의 정책을 하나로 | S5 |
| [13675](vupdate.py#L13675) | `_ask_attach_cursor` | 요청문에서 읽은 커서 정책(_ask_cursor_scope 의 결과)을 자동 구조 분석 요청 ft 에 붙인다 | S5 |
| [13690](vupdate.py#L13690) | `_ask_cursor_policy` | 요청문 전체의 공통 커서 정책 | — (호출 없음) |
| [13697](vupdate.py#L13697) | `_sx_accum` | 대입의 오른쪽이 누적식(name + E, E + name, name - E)이면 증분 E 의 글, 아니면 None | S5·S6 |
| [13732](vupdate.py#L13732) | `_sx_linear` | 식을 변수 var 하나에 대한 1차식 c0 + k × var 로 읽는다 | S5·S6 |
| [13804](vupdate.py#L13804) | 클래스 `_SxFn` | 함수 하나를 문장 순서대로 따라가며 전문 버퍼의 접근과 겹쳐 보기 포인터를 모은다 | S5·S6 |
| [14790](vupdate.py#L14790) | `_sx_state` | 접근 하나의 상태 키: ok(확정) / rel(반복 안의 상대 위치) / whole(버퍼 전체) / nolen(길이 모름) / nopos(위치 모름) | S5·S9 |
| [14806](vupdate.py#L14806) | `_sx_local_arrays` | 함수 안에서 선언된 지역 배열 | S5 |
| [14844](vupdate.py#L14844) | `_sx_sites` | s[a:b] 에서 배열 이름이 나온 곳을 전부 분류한다 | S5 |
| [14966](vupdate.py#L14966) | `_fn_defs` | 패키지의 함수 정의 색인 {짧은 이름: [(파일, 블록)]} | S5·S6·S8 |
| [14984](vupdate.py#L14984) | `_sx_params` | 함수 머리의 인자 이름 목록(이름을 못 읽은 인자는 빈 글) | S5·S6·S8 |
| [15008](vupdate.py#L15008) | `_back_open` | pos 앞에서 닫히지 않은 '(' 의 위치 | S5·S6·S8 |
| [15026](vupdate.py#L15026) | `_sx_len` | 길이 인자의 값(상수식, sizeof(기본 타입) 포함) | S5·S6·S8 |
| [15032](vupdate.py#L15032) | `_sx_fmt_convs` | 서식 글의 변환 목록 [(문자, 폭, 정밀도)]. %% 는 건너뛴다 | S5·S6·S8 |
| [15052](vupdate.py#L15052) | `_sx_lib_acts` | 라이브러리 호출의 인자 i 로 넘긴 포인터(+k 바이트)의 쓰임 | S5·S6·S8 |
| [15106](vupdate.py#L15106) | `_sx_expr_use` | d.struct[a:b] 가 가리키는 바이트(+k)를 그 자리의 문맥(함수 lo..hi 안)이 어떻게 쓰는지 | S5·S6·S8 |
| [15207](vupdate.py#L15207) | `_sx_call_acts` | 사용자 함수 name 의 인자 i 로 넘긴 포인터(+k): 소스가 있으면 그 인자를 따라간다 | S5·S6·S8 |
| [15248](vupdate.py#L15248) | `_call_start` | 여는 괄호 op 앞의 호출 이름의 시작 | S5·S6·S8 |
| [15258](vupdate.py#L15258) | `_sx_before` | ev 위치의 문장(0 으로 지우기, NUL 을 쓰는 쓰기)이 rd 위치의 읽기보다 먼저 늘 실행된다고 볼 수 있는가 | S5·S6·S8 |
| [15292](vupdate.py#L15292) | `_sx_judge` | 배열(필드) n 의 한 칸(cap 바이트)을 넘긴 곳들의 쓰임 [(줄, 첨자, 쓰임, 위치)] 을 판정한다 | S5·S6·S8 |
| [15339](vupdate.py#L15339) | `_sx_row_safety` | 묶음의 배열마다 한 칸(행)을 넘긴 곳의 쓰임을 따라가 판정한다 | S5 |
| [15370](vupdate.py#L15370) | `_rg_check_merged` | 병합한 결과에서 묶음 grp 의 계약을 본다: 같은 레코드·필드(var[i].이름)를 칸 안에서 쓰는가, 옛 배열 이름이 남았는가, 접근 수가 맞는가 | S6·S8 |
| [15427](vupdate.py#L15427) | `_sx_line_comment` | 문장 끝(b) 뒤, 같은 줄에 있는 주석의 글 | S5 |
| [15439](vupdate.py#L15439) | `_sx_del_span` | 문장 [a, b) 를 지울 범위 | S5 |
| [15450](vupdate.py#L15450) | `_sx_plan_group` | 묶음 하나를 '구조체의 배열'로 바꾸는 계획 | S5 |
| [15631](vupdate.py#L15631) | `_sx_groups` | 함수 하나의 지역 병렬 배열 묶음 | S5 |
| [15678](vupdate.py#L15678) | `_sx_scan` | 처리 대상 파일의 함수를 분석한다 | S5 |
| [15718](vupdate.py#L15718) | `_sx_loop_norm` | 반복 안의 접근 r 의 주소를 '시작 A + 바퀴 번호 j × 간격 B' 로 나타낸다(j 는 0부터) | S5 |
| [15755](vupdate.py#L15755) | `_sx_elem_type_text` | 구조체 e 의 배열 필드 arr_node 의 칸 크기를 캐스팅 없이 쓰는 글: sizeof(칸 타입 이름) | S5 |
| [15767](vupdate.py#L15767) | `_sx_find_cell` | 구조체 e 안에서 '시작 A, 간격 B, 길이 ln' 으로 바퀴마다 나아가는 접근이 가리키는 배열 필드의 칸과 그 안의 필드 | S5 |
| [15797](vupdate.py#L15797) | `_sx_node_inside` | 접근 r 이 구조체 e 의 필드 하나의 시작에서 시작하고 그 필드 안에서 끝나는가(예: spare[100] 의 처음 4바이트 복사) | S5 |
| [15807](vupdate.py#L15807) | `_sx_full_layout` | _sx_match 와 같은 기준의 '배치가 모두 맞음': 필드와 같은 접근이 2곳 이상(요소 접근 포함)이고 구조체 범위 안에서 어긋나는 접근이 없다 | S5 |
| [15815](vupdate.py#L15815) | `_sx_embeds` | 구조체 t 의 처음 ln 바이트가 구조체 p 의 처음 ln 바이트와 같은 배치인가(p 가 t 의 앞부분 = 헤더 등) | S5 |
| [15830](vupdate.py#L15830) | `_sx_rel_resolve` | 버퍼와 관계 근거가 있는 구조체를 모두 모아, 전체 전문과 일부 구간(헤더 복사 등)을 나눠 하나로 정한다 | S5 |
| [15883](vupdate.py#L15883) | `_sx_node_for` | 확정 행 r(위치, 길이)에 대응하는 구조체 e 의 필드 | S5 |
| [15901](vupdate.py#L15901) | `_sx_field_expr` | 필드 접근의 글 | S5 |
| [15910](vupdate.py#L15910) | `_sx_match` | 확정된 (위치, 길이)들과 배치가 맞는 기존 구조체를 고른다 | S5 |
| [15950](vupdate.py#L15950) | `_sx_sees` | 파일 rel 의 before 위치에서 구조체 e 가 보이는가 | S5 |
| [15960](vupdate.py#L15960) | `_sx_recordish` | 멤버 목록이 고정 길이 전문의 구조체로 보이는가: 글자 배열 멤버가 둘 이상이다(안쪽 정의의 것도 센다) | S5 |
| [15971](vupdate.py#L15971) | `_sx_miss_hint` | 이 파일이 include 하는 구조체 가운데 배치를 확정하지 못해 후보가 되지 못한 것을 알리는 글(없으면 빈 글). '맞는 구조체가 없음'만 적으면, 있는 구조체가 왜 후보가 아니었는지 알… | S5 |
| [15990](vupdate.py#L15990) | `_sx_body_top` | 함수 본문의 첫 줄에 선언을 넣을 (위치, 들여쓰기) | S5 |
| [16014](vupdate.py#L16014) | `_sx_ev_fields` | 식 t 안의 offsetof(T, 필드)와 sizeof(((T*)0)->필드)를 구조 분석의 배치 값(숫자)으로 바꾼다 | S5·S6 |
| [16034](vupdate.py#L16034) | `_sx_type_text` | offsetof 에 쓸 구조체 타입의 글 | S5 |
| [16051](vupdate.py#L16051) | `_std_name_clash` | 함수 정의도 본다(패키지가 같은 이름의 함수를 직접 정의했으면 겹친다) | S5·S6 |
| [16061](vupdate.py#L16061) | `_std_name_clash0` | 표준 헤더 header 를 rel 에 넣으면 rel(과 include 로 닿는 패키지 헤더)이 직접 정의한 같은 이름과 겹치는가 | S5·S6 |
| [16077](vupdate.py#L16077) | `_sx_stddef_seen` | rel 에서 offsetof 를 쓸 수 있는가(stddef.h 나 cstddef 가 이 파일 또는 include 로 닿는 패키지 헤더에 있다) | S5 |
| [16089](vupdate.py#L16089) | `_sx_include_at` | #include <stddef.h> 를 넣을 자리: before 앞에서, #if 안이 아닌 마지막 #include 줄의 다음 줄 처음 | S5·S6 |
| [16103](vupdate.py#L16103) | `_sx_plan_offset` | 숫자 위치를 구조체 이름 기준의 식으로 바꾼다 | S5 |
| [16321](vupdate.py#L16321) | `_sx_offset_verify` | 바꾼 결과를 같은 분석기로 다시 읽어, 이 버퍼의 접근표(순서, 위치, 길이, 읽기·쓰기, 호출)가 원래와 같은지 본다 | S5 |
| [16367](vupdate.py#L16367) | `_layout_probe` | 배치 검사: 병합 결과 뒤에 offsetof·sizeof 가 분석 값과 같은지 보는 줄을 붙여 컴파일만 한다(work/merged 에 임시 파일) | S8 |
| [16444](vupdate.py#L16444) | `_sx_mark_payload` | 길이를 모르는(실행 중에 정해지는) 접근 가운데 시작 위치가 상수이고 헤더(구조체 e) 밖인 것은 페이로드다 | S5 |
| [16455](vupdate.py#L16455) | `_sx_buf_rx` | 버퍼 이름(a->b, a.b 꼴 포함)을 찾는 정규식 글. -> | S5 |
| [16467](vupdate.py#L16467) | `_sx_sql_buffer` | 버퍼가 SQL 문을 조립하는 문자열 버퍼인가 | S5 |
| [16490](vupdate.py#L16490) | `_sx_owner_field` | 버퍼가 '변수->필드', '변수.필드' 꼴이고 그 변수의 선언 타입이 아는 구조체이며 그 구조체에 그 필드가 있으면 (구조체 항목, 필드 노드) | S5·S9 |
| [16507](vupdate.py#L16507) | `_sx_owner_member` | '변수->필드', '변수.필드' 꼴이고 변수의 선언 타입이 아는 구조체이며, 멤버 목록(선언)에 그 필드 경로가 있으면 (구조체 항목, 멤버, 경로) | S5 |
| [16545](vupdate.py#L16545) | `_sx_type_keep` | 도구가 선언 타입으로 '이미 구조체'임을 확인한 버퍼면 그 근거 글, 아니면 빈 글 | S5 |
| [16578](vupdate.py#L16578) | `_sx_llm_related` | sLLM 에 필드 표를 줄 후보 구조체 e 와 버퍼 buf 사이에 도구가 확인한 관계가 있는가 | S5 |
| [16610](vupdate.py#L16610) | `_sx_relation` | 버퍼 buf 와 구조체 e 사이에 코드가 보여 주는 관계의 근거 글(없으면 빈 글) | S5 |
| [16616](vupdate.py#L16616) | `_sx_relation_info` | 버퍼 buf 와 구조체 e 사이의 관계 근거 | S5 |
| [16734](vupdate.py#L16734) | `_sx_plan_buffer` | 함수 하나, 버퍼 하나의 처리 계획 | S5 |
| [17028](vupdate.py#L17028) | `_sx_map_loop` | 반복 안의 접근(시작 A + 바퀴 × B 로 증명된 것)을 구조체 e 의 배열 필드 칸으로 대응시킨다 | S5 |
| [17046](vupdate.py#L17046) | `_sx_plan_loop_only` | 반복 안의 접근만 있는 버퍼: 관계 근거(또는 요청의 struct)로 구조체를 하나 정하고, 칸으로 증명된 접근만 offsetof 식으로 바꾼다 | S5 |
| [17088](vupdate.py#L17088) | `_sx_reset_judge` | 접근 하나의 요청 종속 판정(헤더 밖, 이미 구조체의 필드, 정상 유지, 주소만 바꿈, sLLM 지정 꼴, 반복 주소 등)을 지운다 | S5 |
| [17094](vupdate.py#L17094) | `_sx_ok_keep` | 정상 유지(근거가 확정된 무변경 접근)인가: 표시가 있고 결과 글이 지금도 '그대로 둠(정상)' 일 때만 | S5 |
| [17101](vupdate.py#L17101) | `_sx_mark_part_copy` | 부분 관계의 근거인 헤더 복사(예: memcpy(&stH, buf, sizeof(HDR)), HDR 가 전문의 처음 8바이트와 같은 배치)는 여러 필드에 걸쳐 필드 하나로 바꿀 수 없지만, 관… | S5 |
| [17126](vupdate.py#L17126) | `_sx_plan_buffer_safe` | _sx_plan_buffer 를 부른다 | S5 |
| [17144](vupdate.py#L17144) | `_sx_field_table` | 확정 행으로 만든 필드 표의 글(대응하는 구조체가 없을 때 사람이 구조체를 만들 근거로 쓴다) | S5·S9 |
| [17151](vupdate.py#L17151) | `_sx_units` | 버퍼 하나를 처리할 단위들 [(f, fn, 선언 표기)] | S5 |
| [17186](vupdate.py#L17186) | `_sx_hit` | 요청의 targets 에 해당하는가. targets 가 비면 전부다 | S5 |
| [17216](vupdate.py#L17216) | `_req_conditions` | 공통 조건(요청 파일의 common, 요청문의 constraint 의도)을 기계적 변환의 후보 선별 조건으로 읽는다 | S5·S6·S8 |
| [17283](vupdate.py#L17283) | `_req_violation` | 수정 하나(before -> after)가 요청 조건을 어기는가 | S5·S8 |
| [17301](vupdate.py#L17301) | `_cond_target_why` | 조건의 이름(제외·한정)으로 이 대상을 빼야 하면 그 사유, 아니면 빈 글 | S5 |
| [17310](vupdate.py#L17310) | `_sx_cursor_policy` | 구조 분석 요청 하나의 커서 위치 치환 정책 | S5 |
| [17327](vupdate.py#L17327) | `_sx_cursor_opts` | 함수 func 의 버퍼 buf 에 쓸 계획 옵션(커서 정책만 바꾼 사본, 대상별 정책이 없으면 opts 그대로) | S5 |
| [17343](vupdate.py#L17343) | `_sx_record_access` | 요청 rid 가 계획한 접근마다 요청별 기록(by_req: 계획 글, 덧붙임 글)을 남기고 접근 집계(stat["access"])를 센다 | S5 |
| [17358](vupdate.py#L17358) | `_sx_merge_units` | 같은 이름을 선언별로 나눠 처리한 단위들(_sx_units)의 접근과 계획을 함수 단위 기록(f0, fn0)에 모은다 | S5 |
| [17371](vupdate.py#L17371) | `_sx_request` | 구조 분석 요청 하나(buffer_fields 또는 record_group)를 처리한다 | S5 |
| [17788](vupdate.py#L17788) | `_request_safe` | 요청 하나를 처리하는 함수 fn(*args) 를 부른다 | S5 |
| [17821](vupdate.py#L17821) | `_sx_final_state` | 요청 수정의 최종 상태: {파일: [(시작, 끝, 반영됨?, 상태, 메모)]} | S5·S9 |
| [17830](vupdate.py#L17830) | `_sx_row_final` | '변환' 으로 계획한 접근의 최종 결과 글 | S5·S9 |
| [17846](vupdate.py#L17846) | `_sx_row_cat` | 접근 결과 글의 갈래: 반영 / 반영 안 됨 / 정상 유지 / 불일치·보류 | S5·S9 |
| [17857](vupdate.py#L17857) | `_sx_is_llm` | 접근의 결과 글이 sLLM 에 맡긴 것인가(규칙이 확정하지 못해 맡김, 정해 준 꼴로 수정 요청) | S5·S9 |
| [17862](vupdate.py#L17862) | `_sx_access_cat` | 접근 집계의 갈래: sLLM 에 맡겼는지는 계획 글로 보고, 나머지(반영/반영 안 됨/정상 유지/불일치·보류)는 최종 글(없으면 계획 글)로 본다 | S5·S9 |
| [17869](vupdate.py#L17869) | `_sx_row_view` | 구조 분석 보고서의 접근 한 행 | S5·S9 |
| [17896](vupdate.py#L17896) | `_sx_write_scan` | 구조 분석의 결과를 out/struct_scan.md 에 쓴다 | S5·S9 |
| [18019](vupdate.py#L18019) | `_rg_final_result` | 묶음의 결과 글. final 이면 계약의 묶음 수정(edit_ids)이 남았는지 보고 반영 / 반영 안 됨을 나눈다 | S5·S9 |
| [18035](vupdate.py#L18035) | `_sx_names` | 구조 분석이 찾은 것의 이름(버퍼, 겹쳐 보는 구조체, 병렬 배열, 그것이 든 함수) | S5 |
| [18051](vupdate.py#L18051) | `_name_where` | 이름이 코드에 처음 나온 곳과 나온 횟수 | S5 |
| [18085](vupdate.py#L18085) | `_array_policy` | 배열 요청의 처리 방식. 0.9.0 부터 한 가지다(정책 키는 뺐다) | S5 |
| [18092](vupdate.py#L18092) | `_site_sub` | 이름 뒤가 옛 접근 꼴인가. 1차원은 이름[..], 2차원은 이름[..][..] 이다 | S5·S8 |
| [18110](vupdate.py#L18110) | `_count_sub` | 본문에서 옛 접근 꼴의 수를 센다(잔여 재탐지용) | S8 |
| [18115](vupdate.py#L18115) | `_bracket_end` | pos 의 '[' 와 짝이 되는 ']' 의 위치(없으면 -1) | S5 |
| [18120](vupdate.py#L18120) | `_array_decl_rx` | '타입 이름[크기]' 또는 '타입 이름[행][열]' 로 시작하는 선언(줄의 처음) | S5 |
| [18126](vupdate.py#L18126) | `_array_scan` | 배열(표)의 선언을 정하고, 이름이 나온 곳을 전부 분류한다 | S5 |
| [18290](vupdate.py#L18290) | `_array_fill_other` | 이름이 나온 곳을 전부 분류해 plan["sites"] 에 채운다(선언을 못 정했어도 건수를 보고하기 위해 항상 한다) | S5 |
| [18456](vupdate.py#L18456) | `_array_gate` | 요청을 적용할지 판정한다(원자성) | S5 |
| [18469](vupdate.py#L18469) | `_array_apply` | 분류 결과대로 이슈와 수정 레코드를 만든다 | S5 |
| [18555](vupdate.py#L18555) | `_array_sites_report` | 요청 하나의 사용처 전수 목록을 out/request_<id>_sites.md 로 쓴다(적용했든 안 했든 쓴다) | S5 |
| [18579](vupdate.py#L18579) | `_array_request` | 배열(표) -> 구조체 요청 하나를 처리한다 | S5 |
| [18659](vupdate.py#L18659) | `_contract_excerpt` | 배열 -> 구조체 계약 가운데 이 조각에 필요한 부분만 지침 글로 만든다(요구사항 B6, E3) | S6 |
| [18750](vupdate.py#L18750) | `_call_index` | 패키지에서 호출 꼴(이름 뒤에 여는 괄호)로 쓰인 이름의 색인. {이름: [횟수, 예로 쓸 줄]} | S5 |
| [18770](vupdate.py#L18770) | `_ask_model` | 분석용 호출 한 번 | S5 |
| [18794](vupdate.py#L18794) | `_json_from` | 모델의 답에서 key 를 가진 JSON 객체 하나를 꺼낸다 | S5 |
| [18807](vupdate.py#L18807) | `_str_list` | 값을 글 목록으로 | S5 |
| [18813](vupdate.py#L18813) | `_uniq` | 순서 유지 중복 제거 | S5 |
| [18821](vupdate.py#L18821) | `_ask_hints` | 요청 원문의 영문 이름 가운데 패키지에 실제로 있는 것과 그 종류 | S5 |
| [18841](vupdate.py#L18841) | `_check_intents` | 모델이 낸 JSON 을 검증해 의도 목록으로 만든다 | S5 |
| [18889](vupdate.py#L18889) | `analyze_ask` | 요청 원문 하나를 모델에 보내 의도별 묶음을 받는다 | S5 |
| [18942](vupdate.py#L18942) | `fix_level_values` | 단계 n 의 {impact, scrt_track, force_fix}. scrt_track 은 모든 종류를 담은 dict 로 | 시작·S2·S5·S6·S8·S9 |
| [18949](vupdate.py#L18949) | `fix_level_of` | 수정 단계(1~3) | 시작·S2·S5·S6·S8·S9 |
| [18960](vupdate.py#L18960) | `_fix_value` | 단계에 묶인 값 하나 | 시작·S2·S5·S6·S8·S9 |
| [18970](vupdate.py#L18970) | `_fix_desc` | 재처리 안내에 쓰는 설정 값 하나의 글 | 시작 |
| [18979](vupdate.py#L18979) | `fix_level_text` | 보고서와 로그에 적는 수정 단계 한 줄 | 시작·S9 |
| [18987](vupdate.py#L18987) | `force_fix_on` | 정의 없이 수정(--fix-level 3) | 시작·S6·S9 |
| [18993](vupdate.py#L18993) | `ask_match_level` | 요청문의 이름을 찾는 범위(1~4). --ask-match 가 있으면 그 값, 없으면 설정 limits.ask_match_level, 그것도 없으면 1 | S5·S9 |
| [19001](vupdate.py#L19001) | `_name_index` | 코드에 나오는 이름마다 [쓰인 횟수, 처음 나온 파일, 처음 나온 위치] | S5 |
| [19029](vupdate.py#L19029) | `_name_sample` | 이름이 처음 나온 줄(후보 목록에 예로 보여 준다) | S5 |
| [19042](vupdate.py#L19042) | `widen_name` | 코드에 없는 이름을 단계(level)만큼 넓혀 찾는다 | S5 |
| [19067](vupdate.py#L19067) | `expand_words` | 낱말이 '낱말 단위로' 든 이름을 고른다 | S5 |
| [19091](vupdate.py#L19091) | `check_candidates` | 낱말로 고른 후보 이름을 번호 목록으로 보내 의도에 맞는 번호를 받는다(150개씩 나눠 묻는다) | S5 |
| [19130](vupdate.py#L19130) | `_field_names` | 인덱스 상수의 이름에서 필드 이름을 만든다 | S5 |
| [19150](vupdate.py#L19150) | `_auto_array_feature` | 요청문에서 온 '배열 -> 구조체' 의도를 정형 요청(array_to_struct)으로 만든다 | S5 |
| [19202](vupdate.py#L19202) | `_ask_unresolved` | 분석하지 못했거나 대상을 찾지 못한 요청을 수동 검토 목록에 올린다 | S5 |
| [19208](vupdate.py#L19208) | `_scope_files` | 요청의 파일 범위(pats: 경로·패턴·파일 이름)에 드는 파일만 | S5 |
| [19222](vupdate.py#L19222) | `_analyze_asks` | 요청문(--ask)을 분석해 ctx.request 의 asks(대상을 찾을 의도), features(배열 요청), common(조건)에 넣는다 | S5 |
| [19438](vupdate.py#L19438) | `_is_decl_head_at` | code 의 a~b(이름) 가 함수 선언·정의의 머리인가: 앞에 타입이 있고, 괄호 뒤가 ; { : 이다(const, throw 는 건너뜀) | S5 |
| [19453](vupdate.py#L19453) | `_where_filter` | 위치 조건에 맞는 구간을 합쳐서 돌려준다 | S5 |
| [19472](vupdate.py#L19472) | `_in_spans` | 위치가 범위들 안에 있는가 | S5 |
| [19479](vupdate.py#L19479) | `_ask_unsearched` | 요청문 검색에서 빠지는 소스 파일과 까닭. out/ask_unsearched.md 에 적는다 | S5 |
| [19493](vupdate.py#L19493) | `_user_asks` | 분석이 끝난 의도(ctx.request['asks'])마다 대상 줄을 찾아 sLLM 대상 이슈로 넣는다 | S5 |
| [19619](vupdate.py#L19619) | `_safe_lines` | 기록용 함수를 부른다 | S5·S9 |
| [19631](vupdate.py#L19631) | `_ask_log_answer` | 모델의 답 원문을 실행 로그에 줄마다 남긴다 | S5 |
| [19642](vupdate.py#L19642) | `_ids_of` | '1,2,3' 꼴 ID 글을 목록으로 | S5·S6·S9 |
| [19653](vupdate.py#L19653) | `_side_call` | 수정 작업 밖의 sLLM 물음을 센다(meta llm_side_calls: {목적: {"call": 서버 호출, "cache": 캐시 재사용}}) | S5·S6·완료 |
| [19666](vupdate.py#L19666) | `_calls_of_tasks` | 작업 번호들의 (서버 호출 수, 캐시 재사용 수) | S5·S9 |
| [19678](vupdate.py#L19678) | `_llm_counts` | sLLM 의 건수를 단위별로 겹침 없이 센다 | S6·S9 |
| [19719](vupdate.py#L19719) | `_llm_count_lines` | 보고서 6절의 '대상·작업·호출' 표와 설명 줄 | S9 |
| [19741](vupdate.py#L19741) | `_tally_rows` | 이슈 행들을 세어 집계 하나로 만든다 | S5·S9 |
| [19802](vupdate.py#L19802) | `_result_stage` | 이슈 하나의 결과 단계 | S5·S6·S9 |
| [19819](vupdate.py#L19819) | `_first_at` | 비고 뒤에 붙이는 처음 위치 | S9 |
| [19825](vupdate.py#L19825) | `_tally_text` | 집계 한 줄. ask 가 참이면 요청문의 의도, 거짓이면 규칙의 처리 단계에 쓰는 꼴이다 | S5·S9 |
| [19840](vupdate.py#L19840) | `_ask_tally` | 요청문의 의도 하나(iid)에서 나온 이슈를 센다 | S5·S9 |
| [19848](vupdate.py#L19848) | `_stage_tally` | 환경 호환성 규칙의 이슈를 처리 단계별로 센다 | S9 |
| [19866](vupdate.py#L19866) | `_risk_report_lines` | 리스크별 집계: 낮음(규칙 자동), 중간(sLLM, 검증), 높음(수동), 설정 | S9 |
| [19885](vupdate.py#L19885) | `_level_report_lines` | 빌드 영향 단계별 집계: 단계마다 켜진 규칙, 처리 범위 밖으로 꺼진 규칙, 탐지, 고침, 설정 안내, 수동 검토 | S9 |
| [19909](vupdate.py#L19909) | `_stage_extra` | 단계 집계에 붙이는 설명 줄: 지금 단계, 보안 CRT 경고 줄 가운데 코드가 그대로 남은 줄 수(설정으로 경고만 끈 것) | S9 |
| [19943](vupdate.py#L19943) | `_log_tallies` | 처리 단계별 집계와 요청문의 의도별 집계를 실행 로그에 적는다(S9) | S9 |
| [19983](vupdate.py#L19983) | `_tally_total` | 집계 여러 행의 합: 대상(곳)은 더하고, 작업·호출은 작업 번호의 합집합으로 겹침 없이 센다 | S5·S9 |
| [19995](vupdate.py#L19995) | `_stage_table` | 처리 단계별 표. '보낸 것(작업/호출)' 한 칸에 섞어 적던 대상·작업·호출을 세 칸으로 나누고, 겹침 없는 합계 행을 붙인다 | S9 |
| [20009](vupdate.py#L20009) | `_stage_report_lines` | 보고서 4절에 붙이는 처리 단계별 집계 | S9 |
| [20035](vupdate.py#L20035) | `_left_row` | 이슈 행이 미수정(또는 대상 없음)인가. _tally_rows 의 미수정 판정과 같다 | S9 |
| [20047](vupdate.py#L20047) | `write_unchanged_list` | 미수정·대상 없음의 곳마다의 전체 목록(out/unchanged_list.md) | S9 |
| [20072](vupdate.py#L20072) | `_ask_trace_report_lines` | 보고서에 붙이는 요청문 처리 추적: 요청문 -> 의도 -> 대상과 수정 요청의 건수 | S9 |
| [20112](vupdate.py#L20112) | `_write_ask_trace` | out/ask_trace.md: 요청 원문, 의미 분석의 답 원문, 해석된 의도, 의도별 처리 경로와 건수, 미수정 비고, sLLM 작업 목록 | S5·S9 |
| [20178](vupdate.py#L20178) | `_write_ask_plan` | 요청문 분석의 결과를 out/ask_plan.json 에 적는다 | S5 |
| [20222](vupdate.py#L20222) | `compat_level_of` | --compat-llm 의 값을 단계(1, 2, 3)로 만든다 | 시작·S5·S6·S9·완료 |
| [20237](vupdate.py#L20237) | `compat_level` | --compat-llm 값(1~3) | S5·S6·S9·완료 |
| [20244](vupdate.py#L20244) | `_soft_issue` | 고치지 않아도 되는 대상인가(모델이 판단해 그대로 둘 수 있다) | S6 |
| [20256](vupdate.py#L20256) | `_mark_unchanged` | sLLM 이 고치지 않았거나(failed=False) 고치려다 실패한(failed=True) 지점의 처리 | S6 |
| [20273](vupdate.py#L20273) | `s5_impact` | S5 영향분석: 요청문 분석·대상 찾기·헤더 의존 관계 | **S5** |

<a id="s16"></a>
## 수정 레코드 공용 함수 — S6, S7, S8 이 같이 쓴다

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [20326](vupdate.py#L20326) | `live_edits` | 파일의 살아 있는 수정 기록 목록 | S6·S7·S8·S9 |
| [20331](vupdate.py#L20331) | `apply_edits` | 겹치지 않는 수정 레코드를 본문에 적용한다 | S6·S7·S8·S9 |
| [20348](vupdate.py#L20348) | `shift_pos` | 스냅샷 본문의 위치를 규칙 수정 반영 후 본문의 위치로 옮긴다 | S6·S9 |
| [20361](vupdate.py#L20361) | `reject_edits` | 수정 레코드를 기각하고, 연결된 이슈를 수동 검토로 돌린다 | S6·S7·S8 |
| [20375](vupdate.py#L20375) | `_reject_edits_body` | 수정 기록 기각(본체) | S6·S7·S8 |
| [20397](vupdate.py#L20397) | `_request_rollback` | 요청 하나에서 나온 수정(규칙 적용분과 sLLM 수정분)을 전부 기각한다 | S7 |
| [20414](vupdate.py#L20414) | `_requests_finalize` | 병합(S7) 앞에서 부른다 | S7 |
| [20457](vupdate.py#L20457) | `_rg_contract_check` | 병렬 배열 묶음(record_group) 요청의 최종 계약 검사(병합·검증 뒤) | S8 |
| [20517](vupdate.py#L20517) | `_req_cond_final` | 최종 편집 검토: 요청 조건(no_cast, no_local)을 어긴 수정이 결과에 남았는가 | S8 |
| [20559](vupdate.py#L20559) | `_requests_check` | 검증(S8) 끝에서 부른다 | S8 |

<a id="s17"></a>
## S6 sLLM수정 — T3 이슈를 조각으로 잘라 sLLM 에 보내고 수정 블록을 검사한다

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [20639](vupdate.py#L20639) | `_hold_norm` | 'HOLD[갈래]: 사유', 'HOLD(갈래): 사유' 를 'HOLD: [갈래] 사유' 로 맞춘다(_HOLD_RE 가 읽도록) | S6 |
| [20679](vupdate.py#L20679) | `_load_prompt` | sLLM 지시문 파일 읽기 | S6 |
| [20688](vupdate.py#L20688) | `build_view` | text[a:b] 에서 큰 초기화 목록을 자리표시자로 바꾼 '보기'를 만든다 | S6 |
| [20713](vupdate.py#L20713) | `view_to_text` | sLLM 조각 보기를 본문 글로 | S6 |
| [20720](vupdate.py#L20720) | `_fuzzy_find` | 줄 끝 공백 차이만 무시하고 찾는다 | S6 |
| [20741](vupdate.py#L20741) | `_line_starts` | 줄마다 시작 위치 | S2·S6·S8·S9 |
| [20745](vupdate.py#L20745) | `_trim_same_lines` | 수정(before -> after)의 앞뒤에서 같은 줄을 떼어 낸다 | S6 |
| [20760](vupdate.py#L20760) | `_alt_bad` | 겹친 수정 후보로 남길 블록의 검사(받는 블록과 같은 검사) | S6 |
| [20772](vupdate.py#L20772) | `_blocks_to_edits` | 블록 목록을 수정 목록으로 | S6 |
| [20793](vupdate.py#L20793) | `_trim_edit` | 수정의 앞뒤에서 바뀌지 않은 줄을 빼 실제로 바뀐 범위만 남긴다(뜻은 같다) | S6 |
| [20809](vupdate.py#L20809) | `_hold_by_target` | HOLD 문장마다 그 문장이 가리키는 대상 이슈 번호 집합 | S6 |
| [20843](vupdate.py#L20843) | `_hold_split` | HOLD 사유를 대상 이슈마다 나눈다 | S6 |
| [20854](vupdate.py#L20854) | `_hold_msg` | 대상 하나의 보류 메모(머리 + 사유 + 근거 찾기 결과) | S6 |
| [20864](vupdate.py#L20864) | `_followup_ok` | 이어 묻는 작업을 만들어도 되는가 | S6 |
| [20884](vupdate.py#L20884) | `_hold_followup` | 블록과 HOLD 가 함께 온 답: 받은 블록은 두고, 블록이 없는 대상(left)만 같은 조각으로 다시 묻는 작업을 만든다 | S6 |
| [20928](vupdate.py#L20928) | `_span_hit` | 두 수정의 범위가 겹치는가(같은 자리에 넣는 두 수정, 다른 수정의 안에 넣는 수정도 겹침으로 본다) | S6 |
| [20939](vupdate.py#L20939) | `_dedupe_edits` | 같은 자리를 같은 글로 바꾸는 수정은 하나만 남긴다 | S6 |
| [20952](vupdate.py#L20952) | `_line_bounds` | [a, b) 를 줄 단위로 넓힌다(시작은 줄 머리, 끝은 그 줄의 줄바꿈 다음) | S6 |
| [20959](vupdate.py#L20959) | `_merge_line_cands` | 같은 원문(base)을 고친 후보 글들(fulls)을 줄 단위로 합친다 | S6 |
| [20996](vupdate.py#L20996) | `_merge_overlaps` | 한 응답 안의 겹친 블록을 줄 단위로 합친다 | S6 |
| [21037](vupdate.py#L21037) | `_coupled_edits` | 걸린 블록(others 의 글)과 새 이름을 함께 쓰는 블록 | S6 |
| [21048](vupdate.py#L21048) | `_block_feedback` | 되묻기 안내: 걸린 블록의 사유, 겹친 블록의 줄과 그 줄의 요청, 받아 둔 블록 | S6 |
| [21072](vupdate.py#L21072) | `check_block` | 수정 블록 하나의 수용 검사 | S6 |
| [21153](vupdate.py#L21153) | `_symbol_hits` | 이름의 정의(#define, typedef, struct·class·union·enum)가 있는 (파일, 위치) 목록 | S2·S6 |
| [21173](vupdate.py#L21173) | `_proto_hits` | 본문 없는 함수 선언(헤더의 프로토타입, 클래스 안의 멤버 함수 선언)이 있는 곳. [(파일, 선언 시작, 선언 끝, 클래스 이름 또는 "")] 함수 표(functions)는 본문이 있는 정의… | S2·S6·S8·S9 |
| [21230](vupdate.py#L21230) | `_proto_snippet` | 본문 없는 함수 선언의 글(// 파일:줄 머리 + 선언문) | S6 |
| [21258](vupdate.py#L21258) | `_sx_type_snippet` | 구조 분석이 찾은 구조체·공용체·클래스 정의(typedef struct {필드} 이름; 꼴 포함)의 전문 | S6 |
| [21316](vupdate.py#L21316) | `find_symbol_snippet` | NEED_CONTEXT 로 요청된 심볼의 정의를 찾아 앞부분을 돌려준다(없으면 빈 문자열) | S6 |
| [21372](vupdate.py#L21372) | `_fixable_why` | 다시 물으면 고칠 수 있는 기각 사유인가(인자 순서, 크기 인자, 인자의 수, 형식 등) | S6 |
| [21377](vupdate.py#L21377) | `_llm_log_name` | sLLM 물음·답 로그의 파일 이름 | S6 |
| [21386](vupdate.py#L21386) | `write_llm_index` | out/llm_index.md: sLLM 호출마다 대상 파일·줄·규칙·판정·로그 파일·받은 수정을 한 줄로. diff 의 줄에서 그 수정을 만든 물음을 찾는다 | S9 |
| [21426](vupdate.py#L21426) | `_need_decl_snippet` | 모델이 요청한 이름이 변수면 묻는 자리에서 보이는 선언을 준다(지역·인자·멤버·전역) | S6 |
| [21479](vupdate.py#L21479) | `_fn_param_names` | 함수 정의 머리(functions 의 한 행)의 인자 이름 목록(차례대로, 이름 없는 인자는 빈 글) | S6 |
| [21494](vupdate.py#L21494) | `_fn_param_range` | 함수 정의 머리의 인자 수 범위 (최소, 최대) | S6 |
| [21508](vupdate.py#L21508) | `_caller_sites` | 함수 fname 을 부르는 곳(패키지의 소스, 함수 본문 안의 호출만, 최대 limit 곳) | S6 |
| [21570](vupdate.py#L21570) | `_caller_rows` | 함수 fname 을 부르는 곳 하나(site: _caller_sites 의 항목)의 근거 줄과 요약. used: [(인자 번호, 인자 이름)] | S6 |
| [21600](vupdate.py#L21600) | `_hold_evidence` | sLLM 이 근거 부족(HOLD)으로 답한 작업에 붙일 근거를 코드에서 찾는다 | S6 |
| [21769](vupdate.py#L21769) | `_ev_budget_tok` | 근거 찾기 글에 쓸 토큰 | S6 |
| [21782](vupdate.py#L21782) | `_param_types` | 함수 머리 글의 인자 형식 목록(이름·기본값을 뺀 꼴) | S2·S6 |
| [21803](vupdate.py#L21803) | `_ref_recheck` | 작업의 [참고: 선언]에 든 함수 참고를 대상 줄의 호출마다 _call_ref 로 다시 고른다 | S6 |
| [21840](vupdate.py#L21840) | `_task_fns` | 작업의 대상 이슈(대상 줄)가 속한 함수들(나온 차례, 중복 없음) | S6 |
| [21871](vupdate.py#L21871) | `_issue_err_code` | 원본 컴파일 오류 이슈(R-T3-BUILD-ERR)의 첫 오류 코드 | S6 |
| [21882](vupdate.py#L21882) | `_iid` | 대상 항목의 이슈 번호(이슈 행·dict 가 아니거나 번호가 없으면 None) | S6 |
| [21890](vupdate.py#L21890) | `_target_pairs` | 대상 이슈 번호 -> 그 대상 줄이 속한 함수의 선언·구현 대조 정보(_decl_impl_info) | S6 |
| [21917](vupdate.py#L21917) | `_decl_in_prompt` | 대조 정보의 선언 글이 이 작업의 물음(조각, 참고, 추가 정의, 물음 전문)에 실제로 들어갔는가 | S6 |
| [21926](vupdate.py#L21926) | `_ev_path_check` | 대상 이슈 하나에 현재 파일(이 작업)에서 고칠 길이 없는지 도구가 판정한다 | S6 |
| [21960](vupdate.py#L21960) | `_ev_field_where` | 대상 줄에서 obj->fld, obj.fld 로 쓴 필드의 선언 위치 사실(한 줄). obj 의 선언에서 형식 이름을 읽고, 그 형식의 정의가 패키지에 하나일 때만(같은 이름의 정의가 여럿이면… | S6 |
| [21998](vupdate.py#L21998) | `_ev_name_where` | HOLD 사유에 나온 이름(대상 줄·조각에도 나오는 것)의 선언이 어디에 있는지 도구가 확인한 사실 목록. '범위 밖' 이라는 모델의 말을 선언 위치로 뒷받침하거나(다른 파일의 멤버·전역) 반… | S6 |
| [22051](vupdate.py#L22051) | `_pair_mark` | 선언·구현 대조 글(_decl_impl_pair)에 읽기 전용·편집 가능을 붙인다 | S6 |
| [22078](vupdate.py#L22078) | `_sig_parts` | 함수 선언부 글(본문 앞까지)을 반환형·인자 형식·const/volatile·참조 한정자(&, &&)·noexcept 로 나눈다(선언·구현 비교 전용). _param_types 는 그대로 두고… | S2·S6 |
| [22109](vupdate.py#L22109) | `_sig_diffs` | 두 선언부(_sig_parts)의 다른 부분 목록 | S2·S6 |
| [22117](vupdate.py#L22117) | `_decl_impl_info` | 메서드 f(Class::method)의 선언·구현 대조를 대상별 정보로 돌려준다(글은 _decl_impl_pair 가 이것으로 만든다) | S6 |
| [22175](vupdate.py#L22175) | `_class_method_decls` | 클래스 정의 e(_sx_structs 의 항목) 바로 안에서 이름이 m 인 멤버 함수의 선언·인라인 정의. [(줄, 선언 글, _sig_parts, 본문이 있는가)] 선언 글은 세미콜론이나 여… | S2·S6 |
| [22199](vupdate.py#L22199) | `_ool_head` | 클래스 밖 정의의 글에서 머리(반환형부터 여는 중괄호 앞까지 | S6 |
| [22212](vupdate.py#L22212) | `_out_of_line_impl_matches_decl` | 현재 파일의 클래스 밖 정의(Class::method)의 머리를 고친 결과가 기존 클래스 선언과 정확히 일치하는가 | S6 |
| [22278](vupdate.py#L22278) | `_decl_impl_pair` | 메서드 f(Class::method)의 클래스 안 선언 줄과 구현 머리를 나란히 적은 근거 글 | S6 |
| [22302](vupdate.py#L22302) | `_ev_counter` | 근거 찾기 통계(asked 다시 물음, none 찾은 근거 없음, fixed 그 뒤 고침, still 그 뒤에도 보류, nochg_hold NO_CHANGE 를 보류로 읽음) | S6 |
| [22314](vupdate.py#L22314) | `_reject_evidence` | 수정 블록을 기각해 다시 물을 때, 기각 사유에 나온 이름의 정의·값 가운데 아직 주지 않은 것을 [추가 정의]에 붙인다 | S6 |
| [22348](vupdate.py#L22348) | `_extra_add` | [추가 정의]에 글을 붙이고 구획(어떤 이름을 다루는가, 어디서 왔는가)으로도 남긴다 | S6 |
| [22355](vupdate.py#L22355) | `_ev_item_names` | 근거 항목이 다루는 이름 | S6 |
| [22366](vupdate.py#L22366) | `_inherit_task` | 다시 계획한 작업(nt)에 옛 작업(t)이 확보한 추가 정의·근거와 탐색 이력을 옮긴다 | S6 |
| [22401](vupdate.py#L22401) | `_fit_extra` | [추가 정의]에 붙일 글이 이 작업의 남는 송신 토큰을 넘으면 줄 경계에서 자르고 몇 줄을 뺐는지 적는다 | S6 |
| [22415](vupdate.py#L22415) | `_hold_evidence_round` | 근거 부족(HOLD) 답을 받았을 때: 근거를 찾아 다시 물으면 True | S6 |
| [22504](vupdate.py#L22504) | `_ok_strip` | 정상 사유를 뺀 나머지 글 | S6 |
| [22514](vupdate.py#L22514) | `_ev_hold_kind` | 보류 사유의 갈래. need: 정의·선언이 더 필요(근거를 더 찾을 일), modify: 선언·헤더 자체를 고쳐야 함(작업 범위 밖일 수 있음), "": 그 밖. 1) 모델이 붙인 갈래([근거… | S6 |
| [22536](vupdate.py#L22536) | `_ev_other_given` | 처음 물음의 참고에 다른 파일(헤더)에 있는 선언을 선언·구현 대조로 이미 주었는가. ctx 를 주면 대상과 잇는다: 대상 이슈(iid, 없으면 대상 가운데 하나라도)가 속한 함수 -> 그 선… | — (호출 없음) |
| [22548](vupdate.py#L22548) | `_ev_unprovided` | 보류 사유에 나온 이름 가운데 코드에 정의가 있는데 아직 다 주지 않은 것(정의 본문의 줄이 하나라도 빠짐) | S6 |
| [22569](vupdate.py#L22569) | `_hold_kind_of` | 작업의 보류 갈래: 마지막 근거 찾기에서 나눈 갈래, 없으면 응답을 받을 때 원래 사유로 나눈 갈래(hold_kind), 없으면 사유로 다시 나눔 | S6 |
| [22578](vupdate.py#L22578) | `_hold_body` | 보류 메모의 본문 | S6 |
| [22584](vupdate.py#L22584) | `_hold_head` | 모델 보류 메모의 머리 | S6 |
| [22592](vupdate.py#L22592) | `_hold_ev_note` | 보류 메모에 덧붙일 근거 찾기 결과(사람이 볼 근거 요약). iid 를 주면 그 대상의 확인 사실만 적는다 | S6 |
| [22613](vupdate.py#L22613) | `_mark_manual` | 이슈를 수동 검토로 표시 | S6 |
| [22622](vupdate.py#L22622) | `_sx_anon_text` | 이름 없는 구조체를 가리키는 글: 파일:줄(필드 몇 개) | S5 |
| [22628](vupdate.py#L22628) | `_sx_anon_log` | 이름이 없어 뺀 구조체를 실행 로그에 한 번만 적는다(같은 자리, 같은 구조체, 같은 까닭은 다시 적지 않는다) | S5 |
| [22639](vupdate.py#L22639) | `_decl_line` | find_decl 이 돌려준 선언 위치의 줄 | S5·S6·S9 |
| [22646](vupdate.py#L22646) | `_sx_llm_ref` | sLLM 에 맡기는 접근 하나의 참고 자료: {"known": 도구가 아는 위치·길이, "ref": [(줄, 글)] 앞선 계산(버퍼 선언, 커서를 정하고 올린 문장)} | S5 |
| [22682](vupdate.py#L22682) | `_sx_llm_cands` | sLLM 에 필드 표를 줄 구조체 후보(많아야 4개) | S5·S6 |
| [22712](vupdate.py#L22712) | `_sx_fix_guidance` | 대응을 확인했지만 규칙이 식의 꼴 때문에 바꾸지 못한 접근을 sLLM 에 맡길 때의 지침 | S6 |
| [22728](vupdate.py#L22728) | `_sx_rows_at` | 본문 text 에서 line 을 품은 함수를 구조 분석으로 읽어 버퍼 buf 의 접근 목록을 돌려준다 | S6 |
| [22745](vupdate.py#L22745) | `_sx_llm_check` | 전문 버퍼의 접근을 sLLM 에 맡긴 작업의 답을 받기 전에 본다 | S6 |
| [22842](vupdate.py#L22842) | `_sx_llm_guidance` | 전문 버퍼의 남은 자리(위치나 길이를 규칙이 확정하지 못한 접근)를 sLLM 에 맡길 때의 지침 | S6 |
| [22913](vupdate.py#L22913) | `_sizeof_pointer_check` | 보안 CRT 함수(_s)의 크기 인자로 sizeof(이름)이나 _countof(이름)을 새로 썼는데 그 이름이 배열이 아니면 기각 사유를 돌려준다 | S6 |
| [22958](vupdate.py#L22958) | `_scrt_policy` | 보안 CRT 이름 하나의 처리 정책 | S2·S6·S8·S9 |
| [22970](vupdate.py#L22970) | `_scrt_unsup_line` | 지원 밖 함수의 근거·명세 문구(같은 글) | S6 |
| [23074](vupdate.py#L23074) | `_os_winnt` | 대상 OS(--to-os)의 _WIN32_WINNT 값 | S6 |
| [23090](vupdate.py#L23090) | `_api_cond` | 함수의 사용 조건 | S6 |
| [23123](vupdate.py#L23123) | `_api_names` | 글에 나오는 호출(이름 + 여는 괄호)과 auto_ptr 같은 형식 이름 | S6 |
| [23132](vupdate.py#L23132) | `_api_spec_block` | [API 명세]: first(대상 줄)에 나오는 함수와 그 대체 함수, 자리가 남으면 rest(조각)의 것 | S6 |
| [23162](vupdate.py#L23162) | `_api_arg_check` | 받는 쪽: 새로 쓴 호출이 명세의 인자 수와 버퍼·크기 인자의 자리를 따르는지 본다 | S6 |
| [23217](vupdate.py#L23217) | `parse_scrt_track` | 추적 종류의 글을 {종류: bool} 로. all, none, 종류, 종류=true\|false 를 쉼표로 잇는다(설정 파일의 limits.scrt_track 이 글일 때) | 시작·S2·S6·S8·S9 |
| [23236](vupdate.py#L23236) | `scrt_track` | 켠 추적 종류의 집합. --fix-level 이 정한다: 1 없음, 2 global·elem2d, 3 모두 | 시작·S2·S6·S8·S9 |
| [23250](vupdate.py#L23250) | `_scrt_track_hint` | 보류 사유 끝에 붙이는 추적 안내 | S2·S6·S8·S9 |
| [23258](vupdate.py#L23258) | `_idx_safe` | 첨자 식이 값을 바꾸지 않는가(++, --, =, 함수 호출이 없다) | S2·S6·S8·S9 |
| [23263](vupdate.py#L23263) | `_scrt_rawrx` | mode 별 바이트 단위 함수의 정규식. dest: 버퍼를 바이트로 쓰거나 견주는 함수, src: 버퍼를 끝에 0 없이 채울 수 있는 함수 | S2·S6·S8·S9 |
| [23279](vupdate.py#L23279) | `_scrt_lit_copy` | 바이트 단위 호출 rm(괄호 닫힘 rc)이 names 의 버퍼(목적지 인자가 이름 그대로)에 문자열 리터럴을 NUL 까지 복사하는가 | S2·S6·S8·S9 |
| [23304](vupdate.py#L23304) | `_scrt_raw_hit` | s[lo:hi] 의 바이트 단위 호출 가운데 인자에 names 의 이름이 든 것의 함수 이름(없으면 "") text(s 와 같은 자리의 원문)를 주면 문자열 리터럴을 NUL 까지 버퍼에 복사하… | S2·S6·S8·S9 |
| [23332](vupdate.py#L23332) | `_files_mentioning` | rels 가운데 글자 word 가 든 파일(스냅샷의 바이트에서 찾는다 | S2·S6·S8·S9 |
| [23358](vupdate.py#L23358) | `_scrt_src_files` | 보안 CRT 판정에 쓸 소스 파일 목록 | S2·S6·S8·S9 |
| [23362](vupdate.py#L23362) | `_scrt_raw_pkg` | 패키지 전체에서 names 가 바이트 단위 호출의 인자에 쓰이는 첫 곳 (파일, 함수) 또는 None | S2·S6·S8·S9 |
| [23381](vupdate.py#L23381) | `_decl_type` | 선언 글에서 name 의 타입 이름(한정자와 struct·class 를 뺀 마지막 낱말) | S2·S6·S8·S9 |
| [23392](vupdate.py#L23392) | `_scrt_type_raw` | (member) 패키지 어디서든 타입 tname(또는 그 필드 fld)이 바이트 단위로 쓰이는 첫 곳 (파일, 함수, 글) 또는 None. sizeof(타입), 필드 접근(.fld, ->fld… | S2·S6·S8·S9 |
| [23434](vupdate.py#L23434) | `_scrt_moves` | 포인터 p 를 옮기거나(p++, p += n) 주소를 넘기는(&p) 곳의 글(없으면 "") | S2·S6·S8·S9 |
| [23440](vupdate.py#L23440) | `_scrt_buf` | 보안 함수의 목적지(mode dest) 또는 원본(mode src) 식 하나가 크기를 아는 char 버퍼인가 | S2·S6·S8·S9 |
| [23624](vupdate.py#L23624) | `_scrt_offset` | buf + n, &buf[n]: 기준 배열 buf(이름 하나로 판정 | S2·S6·S8·S9 |
| [23653](vupdate.py#L23653) | `_scrt_nodecl` | 선언을 찾지 못한 이름의 까닭 | S2·S6·S8·S9 |
| [23664](vupdate.py#L23664) | `_scrt_alias` | (pointer) 지역 포인터 p 가 가리키는 버퍼의 크기 | S2·S6·S8·S9 |
| [23725](vupdate.py#L23725) | `_scrt_fn_external` | 함수(short, 클래스 cls 의 멤버면 cls)를 패키지 밖에서 부를 수 있다는 표지가 선언 쪽에 있는가 | S2·S6·S8·S9 |
| [23760](vupdate.py#L23760) | `_scrt_param` | (param) 함수 인자 p 의 버퍼 크기: 패키지에서 그 함수를 부르는 곳을 모두 찾아, 그 자리에 넘기는 버퍼의 크기를 따라간다 | S2·S6·S8·S9 |
| [23862](vupdate.py#L23862) | `_scrt_src_bytes` | 원본 식의 바이트(그 안의 문자열은 바이트-1 자까지) | S2·S6·S8·S9 |
| [23874](vupdate.py#L23874) | `_char_arr_bytes` | 그 자리에서 보이는 name 이 크기를 아는 char 1차원 배열이면 그 바이트(지역·멤버·전역 | — (호출 없음) |
| [23891](vupdate.py#L23891) | `_scrt_judge` | 보안 CRT 호출 하나(옛 호출이든 sLLM 이 바꾼 호출이든)를 바꿔도 동작이 같다고 증명되는가. [근거](물음)와 받는 쪽 검사(_scrt_llm_proof)가 이 함수 하나로 판정한다(지… | S2·S6·S8·S9 |
| [23978](vupdate.py#L23978) | `d_text_slice` | 근거에 보일 원문(가리지 않은 본문). aux 에 원문이 없으면 가린 본문 | S2·S6·S8·S9 |
| [23984](vupdate.py#L23984) | `_scrt_evidence` | [근거: 보안 함수로 바꿀 수 있는지] 보안 CRT 대상 줄마다 목적지·원본·형식의 최대 길이·뒤의 쓰임과 도구의 판정 | S6 |
| [24105](vupdate.py#L24105) | `_scrt_ev_assign` | 보안 CRT 이슈 하나에 판정을 적는다 | S6 |
| [24127](vupdate.py#L24127) | `_scrt_llm_proof` | sLLM 이 쓴 보안 CRT 호출 하나가 동작이 같다고 증명되는가 | S6 |
| [24159](vupdate.py#L24159) | `_is_hold_reason` | 안전성을 증명하지 못해(또는 검사를 하지 못해) 받지 않은 사유인가 | S6 |
| [24168](vupdate.py#L24168) | `_drop_why_by_issue` | 뺀 블록의 사유를 그 블록이 덮는 이슈마다 나눈다(작업 전체의 사유를 모으지 않는다) | S6 |
| [24183](vupdate.py#L24183) | `_hold_note` | 보류한 이슈의 사유 글 | S6 |
| [24192](vupdate.py#L24192) | `_secure_convert_check` | 3단계(R-T3-CRT-SECURE-REST)의 작업에서 sLLM 이 새로 쓴 보안 CRT 호출이 도구가 확인할 수 있는 꼴인지 본다 | S6 |
| [24281](vupdate.py#L24281) | `_gets_calls` | 글 안의 gets 계열 호출 목록 [(함수 이름, 인자 글 목록 또는 None)] | S6 |
| [24295](vupdate.py#L24295) | `_char_array_len` | name 의 선언이 요소 1바이트·차원 하나짜리 배열로 확인되면 그 요소 수, 아니면 None(포인터, 함수 인자, 넓은 글자, 2차원, 값을 정하지 못한 차원) | S6 |
| [24314](vupdate.py#L24314) | `_buf_size_check` | 새로 쓴 호출의 크기 인자가 버퍼 인자의 선언 크기보다 큰 것(증명되는 넘침)을 받지 않는다 | S6 |
| [24373](vupdate.py#L24373) | `_head_fn_name` | 함수 머리 글에서 함수 이름(인자 목록의 여는 괄호 바로 앞 이름 | S6 |
| [24388](vupdate.py#L24388) | `_caller_buf_min` | 물음에 실린 '부르는 곳 근거'(_caller_rows 의 줄)에서 함수 fn 의 인자 name 에 넘긴 버퍼의 가장 작은 크기 | S6 |
| [24421](vupdate.py#L24421) | `_gets_form_check` | gets 계열(gets, _getws, _getts)을 고친 블록이 그 규칙(R-T3-GETS-REMOVED)의 지침이 정한 꼴인지 본다 | S6 |
| [24511](vupdate.py#L24511) | `_code_norm` | 견주기용 코드 글: 주석과 줄 이음을 지우고, 문자열·글자 상수 밖의 공백을 없앤다(상수 안의 글은 그대로) | S2·S6 |
| [24517](vupdate.py#L24517) | `_scrt_unconvert` | 글 안의 보안 CRT 호출 X_s(…, 목적지, 크기, …)을 옛 꼴 X(…, 목적지, …)로 되돌린 글(크기 인자를 빼고 이름의 _s 를 뗀다) | S6 |
| [24540](vupdate.py#L24540) | `_del_ok_text` | '지우라는 지침인가'를 볼 글 | S6 |
| [24560](vupdate.py#L24560) | `_be_same_fn` | 수정 블록이 덮지 않은 컴파일 오류 이슈 가운데, 같은 함수 본문 안에 받은 수정이 있는 것의 번호 목록 | S6 |
| [24580](vupdate.py#L24580) | `_scope_check` | 받은 블록이 지침의 범위를 넘는지 본다 | S6 |
| [24640](vupdate.py#L24640) | `_soft_side` | 요청문(ASK) 이슈 가운데 '대상 줄만 고친다'로 볼 수 있는 것: 호출·이름을 바꾸는 단순 수정 의도 | S6 |
| [24648](vupdate.py#L24648) | `_stmt_lines` | line 을 품은 문장이 걸친 줄 번호들(위로는 앞 문장의 끝 ; { } : 다음 줄부터, 아래로는 ; { } 로 끝나는 줄까지 | S6 |
| [24670](vupdate.py#L24670) | `_edit_side_lines` | 받은 수정이 [수정 대상 줄]이 아닌 줄의 글도 바꿨는가 | S6 |
| [24687](vupdate.py#L24687) | `_blocked_header_lines` | 컴파일 검사를 막은 헤더(원본의 C1083)의 이름과 분류 | S9 |
| [24737](vupdate.py#L24737) | `_inc_where` | rel 이 직접 또는 헤더를 거쳐 base 이름의 헤더를 include 하는 첫 자리(파일:줄) | S9 |
| [24753](vupdate.py#L24753) | `_proj_label` | 파일을 실은 프로젝트 | S9 |
| [24762](vupdate.py#L24762) | `_seen_rel` | 컴파일 기록의 경로를 패키지 기준으로(스냅샷, 작업 폴더, 원본 패키지) | S9 |
| [24775](vupdate.py#L24775) | `_inc_line_of` | include 글 hn 이 파일 f 의 몇째 줄인가(모르면 0) | S9 |
| [24785](vupdate.py#L24785) | `_inc_chain_text` | include 경로 사슬을 글로 | S9 |
| [24792](vupdate.py#L24792) | `_inc_auto_lines` | 보고서 2절: 자동으로 더한 프로젝트 자체 헤더 폴더(번역 단위·구성별)와 실제로 고른 헤더(원본/수정본), 프로젝트마다 다른 같은 이름 헤더, 정하지 못한 헤더, 프로젝트 설정 보완 제안,… | S9 |
| [24866](vupdate.py#L24866) | `_l3_unverified` | 컴파일 검사를 할 수 있는 환경에서 마지막 컴파일 검사(L3)가 미수행인 변경 파일 [(파일, 사유)] | S9·완료 |
| [24878](vupdate.py#L24878) | `_guarantee_lines` | 보고서 2절의 보장 범위 | S9 |
| [24919](vupdate.py#L24919) | `_ask_of` | 이슈의 규칙 ID 가 요청 의도면 그 의도(dict), 아니면 None | S6 |
| [24924](vupdate.py#L24924) | `_task_iface` | 작업의 요청 의도가 선언을 바꾸는가: change / keep / ""(요청이 아니거나 모름·섞임) | S6 |
| [24931](vupdate.py#L24931) | `_ask_iface_conflict` | 선언을 바꾸는 요청(iface=change)이 기본 설정(영향도 검사)과 부딪히는가 | S5 |
| [24975](vupdate.py#L24975) | `_ask_iface_guidance` | 요청 분석의 iface 에 따른 지침 한 줄(요청 작업의 지침 끝에 붙인다) | S6 |
| [24986](vupdate.py#L24986) | `_request_guidance` | 규칙 카탈로그에 없는 ID 의 이슈에 붙일 수정 지침 | S6 |
| [25032](vupdate.py#L25032) | `_common_guidance` | 요청 파일의 공통 요청(common)을 [수정 지침] 뒤에 붙일 줄 목록으로 만든다 | S6 |
| [25065](vupdate.py#L25065) | `_const_index` | 패키지의 정수 상수 후보 색인(한 번 만든다) | S2·S6·S8·S9 |
| [25103](vupdate.py#L25103) | `_const_eval` | 정수 상수식 expr 의 값을 파일 rel 에서 보이는 #define·열거형으로 계산한다 | S6 |
| [25149](vupdate.py#L25149) | `_const_steps_text` | 값 계산에 쓴 정의 목록의 글: 'BUFF_SIZE = (HDR_LEN + BODY_LEN) Inc/conf.h:5, HDR_LEN = 16 Inc/conf.h:3' | S6 |
| [25160](vupdate.py#L25160) | `_const_ref` | 참고·근거에 넣는 상수 값 한 줄 | S6 |
| [25175](vupdate.py#L25175) | `_decl_dims` | 선언 글의 배열 차원 식 목록(초기값 앞까지). 'char sz[A][B + 1] = ...' -> ['A', 'B + 1'] | S6 |
| [25181](vupdate.py#L25181) | `_def_span` | 파일 rel 에서 위치 pos(정의가 시작하는 줄 안)의 정의 하나를 정확한 범위로 돌려준다 | S6 |
| [25205](vupdate.py#L25205) | `_cap_lines` | 글이 cap 글자를 넘으면 줄 경계에서 자르고 몇 줄 가운데 몇 줄을 넣었는지 적는다(앞부분을 정의 전체처럼 주지 않는다) | S6 |
| [25219](vupdate.py#L25219) | `_sx_layout_note` | 구조체 정의 항목 e 의 묶음(#pragma pack)과 배치 한 줄 | S6 |
| [25241](vupdate.py#L25241) | `_sx_entry_at` | 파일 rel 의 line 줄에서 시작하는 구조체 정의 항목(구조 분석의 것) | S6 |
| [25253](vupdate.py#L25253) | `_macro_ref_lines` | 매크로 이름 하나의 참고 줄: 객체 꼴이면 값(계산한 정의와 그 파일:줄), 값이 정수가 아니면 #define 원문(이어진 줄까지) | S6 |
| [25277](vupdate.py#L25277) | `_room_tokens` | 한 요청에서 지금 물음(used_tok, count_tokens 값) 말고 더 넣을 수 있는 입력 토큰. fits_limit 과 같은 계산(여유 10%, 출력 상한, 서버 몫) | S6 |
| [25284](vupdate.py#L25284) | `_tok_chars` | 토큰 수를 근거 글의 글자 수로 바꾼다 | S6 |
| [25289](vupdate.py#L25289) | `ref_budget_auto` | 처음 물음의 [참고: 선언] 상한을 송신 토큰 여유로 정하는가(limits.ref_budget: auto 기본, fixed 면 ref_chars 그대로) | S6 |
| [25294](vupdate.py#L25294) | `_snippet_cached` | find_symbol_snippet 의 결과를 이름별로 기억해 둔다(같은 이름을 작업마다 다시 찾지 않게) | S6 |
| [25309](vupdate.py#L25309) | `_global_index` | 파일 범위(어느 블록에도 들지 않은 자리)의 변수 선언 색인. {이름: [(파일, 선언 글, 배열인가, 포인터인가, 줄)]} 처음 필요할 때 한 번 만든다 | S2·S5·S6·S8·S9 |
| [25339](vupdate.py#L25339) | `_class_index` | 이름 있는 구조체·클래스 본문의 위치. {이름: [(파일, 여는 위치, 닫는 위치)]} | S2·S5·S6·S8·S9 |
| [25362](vupdate.py#L25362) | `lookup_decl` | 이름의 선언을 찾는다: 지역 -> 인자 -> (함수가 Class::method 면) 클래스 멤버 -> 파일 범위 | S2·S5·S6·S8·S9 |
| [25403](vupdate.py#L25403) | `_decl_where` | [참고: 선언]의 변수·멤버 줄 끝에 붙이는 갈래와 선언 위치 | S6 |
| [25425](vupdate.py#L25425) | `_decl_refs` | 대상 줄에 쓰인 이름의 선언 가운데 조각(a~b) 밖에 있는 것을 [참고: 선언]의 줄 목록으로 만든다 | S6 |
| [25599](vupdate.py#L25599) | `_ns_chain` | 파일 rel 의 위치 pos 를 감싼 이름공간 이름들(바깥 -> 안) | S6 |
| [25615](vupdate.py#L25615) | `_fn_full_scope` | 함수 정의 r(functions 표의 행)의 전체 소속: 감싼 이름공간 + 이름의 한정자. 'A::C::ping' 이면 'A::C', 자유 함수는 이름공간(없으면 '') | S6 |
| [25621](vupdate.py#L25621) | `_resolve_class` | 형식 글(예: 'A::C*', 'const Node&', 'C')이 가리키는 클래스·구조체 정의 하나 | S6 |
| [25656](vupdate.py#L25656) | `_member_type` | 구조체·클래스 정의 e 의 멤버 name 의 형식 글(이름 없는 공용체·구조체 안도 본다) | S6 |
| [25669](vupdate.py#L25669) | `_call_target` | 호출 name( 의 꼴: 한정자, 객체, 인자 수, 감싼 함수 | S6 |
| [25722](vupdate.py#L25722) | `_call_ref` | 호출 name( 의 참고로 붙일 함수 정의 하나를 고른다 | S6 |
| [25828](vupdate.py#L25828) | `_enclosing_refs` | 대상 위치를 감싼 제어문 가운데 머리 줄이 조각보다 위에 있는 것을 [참고: 감싼 구문]의 줄 목록으로 만든다(안쪽 3개까지) | S6 |
| [25842](vupdate.py#L25842) | `_snap_big` | 조각의 시작이나 끝이 큰 초기화 목록 안에 떨어지면, 그 목록이 속한 문장의 처음(선언 머리)과 끝(;)까지 넓힌다 | S6 |
| [25856](vupdate.py#L25856) | `_issue_coupled` | 이 이슈가 '결합 수정'인가 | S6 |
| [25884](vupdate.py#L25884) | `_norm_ret` | return/goto 문을 비교할 꼴로(빈칸 하나, return(X) -> return X) | S6 |
| [25893](vupdate.py#L25893) | `_fail_ref` | 요청(ASK) 작업에 붙이는 [참고: 이 함수의 실패 처리] | S6 |
| [25980](vupdate.py#L25980) | `_fail_check` | 요청(ASK) 작업의 받는 쪽 검사 | S6 |
| [26004](vupdate.py#L26004) | `_make_task` | 본문 text1 의 la~lb 줄을 조각으로 하는 작업 하나를 만든다 | S6 |
| [26110](vupdate.py#L26110) | `_function_head` | 분할 조각에 참고로 붙일 함수 앞부분(지역 변수 선언이 모여 있는 곳) | S6 |
| [26126](vupdate.py#L26126) | `plan_chunks` | 분할 순차: 한 번에 보낼 수 없는 구간을 문장 경계에서 나눠 조각 작업 목록을 만든다(나눌 수 없으면 None) | S6 |
| [26226](vupdate.py#L26226) | `_group_ledger` | 분할 순차: 앞 조각에서 수용된 수정을 '원문 => 바뀐 내용' 목록으로 요약한다(글자 수 제한) | S6 |
| [26248](vupdate.py#L26248) | `_est_out` | 이 작업의 응답(수정 블록)이 차지할 토큰 수의 추정 | S6 |
| [26253](vupdate.py#L26253) | `_register_tasks` | 작업 목록을 tasks 표에 넣고 번호를 붙인다 | S6 |
| [26282](vupdate.py#L26282) | `_scrt_prejudge` | R-T3-CRT-SECURE-REST 줄을 보내기 전에 [근거]와 같은 판정을 한다 | S6 |
| [26319](vupdate.py#L26319) | `plan_tasks` | T3(llm) 이슈를 파일별로 모아, 가까운 것끼리 한 작업으로 묶고 프롬프트에 넣을 조각을 만든다 | S6 |
| [26465](vupdate.py#L26465) | `_task_end_why` | sLLM 작업이 끝난 까닭(다시 묻지 않은 까닭)을 갈래로 세어 둔다 | S6 |
| [26504](vupdate.py#L26504) | `_ask_rej_report` | 보고서 줄: 기본 설정과 부딪혀 기각한 사용자 요청(보내기 전 기각 + 받는 쪽에서 기각 + 선언 유지 요청으로 풀 수 없음) | S9 |
| [26515](vupdate.py#L26515) | `_task_end_report` | 보고서 줄: sLLM 작업이 끝난 까닭별 작업 수(그중 1차 물음에서 끝난 수) | S9 |
| [26525](vupdate.py#L26525) | `_hold_ev_report` | 보고서 한 줄: 근거 부족(HOLD) 답의 근거 찾기 결과와 NO_CHANGE 를 보류로 읽은 수 | S9 |
| [26540](vupdate.py#L26540) | `_task_prompt` | sLLM 작업 하나의 요청 글 만들기 | S6 |
| [26565](vupdate.py#L26565) | `_replan` | 토큰 한도에 걸린 작업을 더 작게 다시 만든다 | S6 |
| [26629](vupdate.py#L26629) | `_explain_no_calls` | 수정 요청을 한 건도 보내지 않을 때 그 이유를 모아 로그와 보고서에 낸다(조용히 끝나지 않게 한다) | S6 |
| [26702](vupdate.py#L26702) | `impact_mode` | 영향도(report, limit, propagate). --fix-level 이 정한다: 1·2 limit, 3 propagate | 시작·S5·S6·S9 |
| [26709](vupdate.py#L26709) | `post_check_on` | --post-check 의 값 | S6 |
| [26720](vupdate.py#L26720) | `_tok_norm` | 주석과 공백을 무시한 토큰열 | S6 |
| [26725](vupdate.py#L26725) | `_scope_block` | namespace, extern "C" 블록인가(그 안은 파일 범위로 본다) | S6 |
| [26730](vupdate.py#L26730) | `_decl_name` | 선언의 글에서 이름을 뽑는다 | S6 |
| [26748](vupdate.py#L26748) | `_diff_span` | 수정(text[start:end] -> after)에서 실제로 다른 글의 범위(text 기준) | S6 |
| [26763](vupdate.py#L26763) | `_iface_change` | 수정 하나(text[start:end] -> after)가 인터페이스(다른 곳에서 이름으로 쓰는 선언)를 바꾸는지 본다 | S6 |
| [26843](vupdate.py#L26843) | `_fn_spans` | 파일 rel 의 함수 범위 [(서명 시작, 본문 시작, 끝, 이름)] | S2·S6 |
| [26854](vupdate.py#L26854) | `_name_sites` | 이름(짧은 이름)이 나오는 모든 곳(스냅샷 기준). [{"rel", "pos", "line", "kind": use/def/decl, "call", "member", "fn", "scope"}… | S2·S6 |
| [26889](vupdate.py#L26889) | `_shadowed` | 쓰인 곳 s 에서 이름이 그 함수의 지역 변수나 인자를 가리키는가 | S6 |
| [26900](vupdate.py#L26900) | `_writable` | 도구가 고칠 수 있는 파일인가(같은 바이트로 다시 쓸 수 있는 소스이고, 제외·백업이 아니다) | S5·S6 |
| [26912](vupdate.py#L26912) | `_out_of_scope` | --only 로 정한 처리 범위 밖인가 | S6 |
| [26917](vupdate.py#L26917) | `_export_names` | 패키지 밖에서 쓸 수 있다고 표시된 이름: .def 파일의 EXPORTS, 예외 파일의 exports | S6 |
| [26944](vupdate.py#L26944) | `_includers` | 헤더 -> 그 헤더에 include 로 닿는 소스(.c, .cpp 등 헤더가 아닌 파일)의 집합 | S6·S8 |
| [26958](vupdate.py#L26958) | `_file_projects` | 파일 rel 이 들어가는 링크 단위(프로젝트 파일)의 집합 | S6·S8 |
| [26981](vupdate.py#L26981) | `_def_is_static` | 함수 정의(functions 표의 한 줄)의 머리에 static 이 있는가 | S6 |
| [26991](vupdate.py#L26991) | `_fn_scope` | 바뀐 자유 함수가 닿는 범위로 영향받는 곳과 같은 이름의 정의를 가른다 | S6 |
| [27061](vupdate.py#L27061) | `_fgrp_note` | propagate: 요청(ASK-…)이 바꾼 함수 머리를 (요청, 이름)으로 모은다 | S6 |
| [27084](vupdate.py#L27084) | `_fgrp_settle` | propagate: 한 요청이 같은 이름 함수의 머리를 여러 곳(다른 파일의 static, 다른 프로젝트, 선언과 정의)에서 바꿨는데 그 가운데 하나라도 들어가지 못했으면, 그 요청의 그 이름… | S6 |
| [27134](vupdate.py#L27134) | `_param_kind` | 인자 타입의 종류: num(정수·실수), str(문자열을 받음), vptr(void*), ptr(그 밖의 포인터), None(모름: 참조, 클래스, 모르는 typedef) | S6 |
| [27150](vupdate.py#L27150) | `_var_kind` | find_decl 이 찾은 변수 선언의 종류: num, cstr(char 포인터·배열), ptr(그 밖의 포인터·배열), str(CString 등), None(모름) | S6 |
| [27170](vupdate.py#L27170) | `_arg_kind` | typeof(이름) 이 있으면 맨 이름 하나인 인자는 그 변수의 선언으로 종류를 정한다(C-12) | S6 |
| [27180](vupdate.py#L27180) | `_arg_kind0` | 호출 인자 글 하나의 종류: str(문자열 리터럴), zero(0, NULL, nullptr), num(그 밖의 수 리터럴, sizeof, __LINE__), addr(&이름), None(모름) | S6 |
| [27194](vupdate.py#L27194) | `_kind_ok` | 인자 종류 ak 를 인자 타입 종류 pk 에 넘길 수 있는가(모르면 된다고 본다) | S6 |
| [27213](vupdate.py#L27213) | `_call_args` | 호출 글 f(a, b) 의 인자 글 목록 | S6 |
| [27223](vupdate.py#L27223) | `_kind_bind` | 호출(인자 n 개)이 묶일 수 있는 선언들 | S6 |
| [27242](vupdate.py#L27242) | `_scope_na_reason` | 범위 확인 답에서 '해당 없음'의 이유 | S6 |
| [27249](vupdate.py#L27249) | `_scope_ask_max` | 요청문 하나의 sLLM 호출 상한 | S6 |
| [27256](vupdate.py#L27256) | `_scope_key` | 같은 이름 함수의 범위 열쇠: static 이면 ("file", 경로), 그 밖은 ("proj", 프로젝트 집합) | S6 |
| [27264](vupdate.py#L27264) | `_scope_missing` | 요청(ASK-…)이 대상으로 잡은 같은 이름 함수의 선언·정의 줄 가운데, 그 범위에서 머리를 바꾼 작업이 없는 것 | S6 |
| [27303](vupdate.py#L27303) | `_scope_ask` | (A1 다, propagate) _scope_missing 의 범위를 그 작업에 전용 물음으로 한 번 더 보낸다 | S6 |
| [27347](vupdate.py#L27347) | `_scope_reask` | 범위 확인 물음의 답이 애매한(머리를 바꾸지도, NOT_APPLICABLE 줄을 쓰지도 않은) 작업에 형식만 한 번 더 묻는다 | S6 |
| [27371](vupdate.py#L27371) | `_scope_settle` | (A1 다) 범위 확인 물음의 답을 정리한다(_fgrp_settle 앞) | S6 |
| [27398](vupdate.py#L27398) | `_scope_report_lines` | impact.md 에 붙일 '같은 요청의 다른 범위' 절(report·limit 은 묻지 않고 적기만 한다) | S6 |
| [27416](vupdate.py#L27416) | `_impact_eval` | 인터페이스 변경 하나의 영향받는 곳과 막을 사유 | S6 |
| [27484](vupdate.py#L27484) | `_impact_record` | out/impact.md 에 낼 한 줄을 모은다 | S6 |
| [27498](vupdate.py#L27498) | `_virtual_named` | 패키지 어디에선가 이름 short 가 가상 함수로 선언됐는가(virtual ... short( 또는 short(...) override) | S5·S6 |
| [27517](vupdate.py#L27517) | `_hard_iface` | 컴파일로 잡히지 않고 동작이 바뀔 수 있는 함수 머리 변경의 사유(없으면 "") | S6 |
| [27534](vupdate.py#L27534) | `_impact_on_accept` | sLLM 수정 블록들의 인터페이스 변경을 보고 모드에 따라 판정한다 | S6 |
| [27631](vupdate.py#L27631) | `_func_sig` | 함수 선언의 꼴(이름, 인자의 타입 목록) | S6 |
| [27652](vupdate.py#L27652) | `_impact_scope_bad` | 전파 작업(영향받는 곳을 고치는 작업)의 수정 블록 가운데 영향받는 줄에 닿지 않는 것 | S6 |
| [27667](vupdate.py#L27667) | `_impact_commit` | 받은 수정의 전파를 예약한다(수용이 정해진 뒤에 부른다) | S6 |
| [27686](vupdate.py#L27686) | `_cset_of` | 작업 t 의 변경 묶음 번호 | S6 |
| [27695](vupdate.py#L27695) | `_impact_static` | 규칙·요청사항 수정의 인터페이스 변경(보고만) | S6 |
| [27713](vupdate.py#L27713) | `_impact_plan` | 전파 예약(ctx._prop_queue)을 영향받는 곳의 이슈로 만들고 작업으로 계획한다 | S6 |
| [27815](vupdate.py#L27815) | `_reject_task_edits` | 작업 tid 의 살아 있는 sLLM 수정을 모두 기각한다(held 면 대기로 둔 것도) | S6 |
| [27830](vupdate.py#L27830) | `_reopen_task` | 작업 t 를 다시 물을 수 있게 연다: 받은 수정은 빼고(새 답으로 바꾼다), 이슈는 open, 작업은 retry, 시도 수와 받은 글은 비운다 | S6 |
| [27842](vupdate.py#L27842) | `_name_rx` | 이름들 가운데 하나가 낱말로 든 글을 찾는 정규식(없으면 None) | S6 |
| [27848](vupdate.py#L27848) | `_drop_named` | 작업 tid 의 살아 있는 sLLM 수정 가운데 이름(names)을 건드린 것만 되돌린다 | S6 |
| [27862](vupdate.py#L27862) | `_cset_fail` | 변경 묶음 하나를 실패로 하고 그 묶음의 수정을 되돌린다 | S6 |
| [27891](vupdate.py#L27891) | `_cset_settle` | 작업이 끝난 변경 묶음을 정리한다 | S6 |
| [27911](vupdate.py#L27911) | `_merged_spans` | 병합 본문과, 살아 있는 수정마다 병합 본문에서의 범위 | S6·S8 |
| [27948](vupdate.py#L27948) | `_header_includers` | 헤더 rel 을 직접 또는 다른 헤더를 거쳐 include 하는 소스 파일을 가까운 것부터 n 개(깊이 -> 같은 폴더 -> 경로 순). n 이 None 이면 모두 | S6·S8 |
| [27967](vupdate.py#L27967) | `_diag_rel` | 컴파일러가 낸 진단의 파일 경로를 패키지 안 경로로 바꾼다 | S6·S8 |
| [27979](vupdate.py#L27979) | `_quoted_names` | 오류 글이 따옴표로 가리키는 이름들(함수, 변수, 타입) | S6·S8 |
| [27987](vupdate.py#L27987) | `_precheck_units` | 컴파일할 소스와, 그 소스로 확인하는 파일 | S6 |
| [28004](vupdate.py#L28004) | `_precheck_compile` | 병합 결과를 work/precheck 에 쓰고 컴파일해 새 오류를 모은다 | S6 |
| [28059](vupdate.py#L28059) | `_attach_errors` | 오류(줄, 글)마다 원인 후보 수정을 찾는다 | S6·S8 |
| [28077](vupdate.py#L28077) | `_isolate` | 오류의 원인을 가린다 | S6·S8 |
| [28132](vupdate.py#L28132) | `_attach_all` | 컴파일 오류를 그 오류를 낸 수정에 붙인다 | S6·S8 |
| [28183](vupdate.py#L28183) | `_review_chunks` | 재검토할 수정을 가까운 것끼리 묶는다 | S6 |
| [28199](vupdate.py#L28199) | `_edit_guide` | 재검토 물음에 붙일 수정의 지침(한 줄) | S6 |
| [28213](vupdate.py#L28213) | `_post_review` | sLLM 재검토(빌드로 확인할 수 없는 파일) | S6 |
| [28286](vupdate.py#L28286) | `_post_keep_rest` | 재시도 뒤에도 검사에 걸린 작업: 걸린 수정(원인)과, 그것이 건드린 '머리가 바뀐 함수'의 같은 작업 수정만 뺀다 | S6 |
| [28320](vupdate.py#L28320) | `_rg_groups_by_edit` | 수정 id -> (계약 id, 묶음 열쇠, 묶음) | S6 |
| [28332](vupdate.py#L28332) | `_rg_exclude` | 묶음 g 의 수정(선언, 초기화, 사용처)을 함께 반영에서 뺀다 | S6·S8 |
| [28354](vupdate.py#L28354) | `_rg_post_flag` | 사후 검토가 묶음의 수정을 지적함: 병합한 결과로 그 묶음의 쓰임을 더 깊이(따라가는 깊이 2배) 따라가 코드로 위험(칸보다 더 읽거나 씀, NUL 근거 없는 문자열 읽기, 포인터 보관)이 확… | S6 |
| [28383](vupdate.py#L28383) | `_post_check` | 수정 뒤 검사(고정 로직) | S6 |
| [28521](vupdate.py#L28521) | `_s6_next` | sLLM 단계의 한 차례가 끝난 뒤: 변경 묶음을 정리하고, 전파할 것이 있으면 전파 작업을, 없으면 수정 뒤 검사의 재시도 작업을 돌려준다 | S6 |
| [28538](vupdate.py#L28538) | `_impact_hold` | 병합 단계의 처음에 부른다: 전파가 대기로 남은 변경 묶음의 수정을 이번 결과에서 다시 뺀다(병합 단계가 held 를 되살리므로) | S7 |
| [28545](vupdate.py#L28545) | `_impact_reset` | sLLM 단계에 들어올 때 영향도와 수정 뒤 검사의 상태를 비운다 | S6 |
| [28565](vupdate.py#L28565) | `_impact_finish` | sLLM 단계의 끝: 규칙 수정의 영향을 보태고, 수정마다 확인 수준을 적고, out/impact.md 와 요약을 낸다 | S6 |
| [28653](vupdate.py#L28653) | `_impact_report_lines` | 보고서에 붙일 영향도와 수정 뒤 검사의 요약 | S9 |
| [28688](vupdate.py#L28688) | `_cf_task` | 수정 레코드를 만든 작업(이번 단계의 작업 표에서) | S6 |
| [28694](vupdate.py#L28694) | `_cf_ids` | 겹친 수정 묶음의 수정 ID | S6 |
| [28698](vupdate.py#L28698) | `_cf_groups` | 같은 줄을 고친 수정의 묶음(규칙 수정 반영 본문 기준의 살아 있는 수정과 후보) | S6 |
| [28711](vupdate.py#L28711) | `_cf_reqs` | 후보를 만든 요청(이슈의 규칙/요청과 제목) | S6 |
| [28720](vupdate.py#L28720) | `_cf_open` | 겹친 수정 묶음을 수동 검토로 열기 | S6 |
| [28725](vupdate.py#L28725) | `_cf_ask` | 후보를 sLLM 에 다시 고르게 한다 | S6 |
| [28766](vupdate.py#L28766) | `_conflict_rejudge` | S6 끝: 같은 줄을 서로 다르게 고친 수정(다른 작업의 수정, 같은 작업의 겹친 수정 후보)을 후보 A/B/C 로 묶어 정한다 | S6 |
| [28894](vupdate.py#L28894) | `_conflict_rejudge_safe` | 재판정이 오류로 멈추면 후보를 모두 빼고(먼저 받은 수정이 남는다) 경고만 남긴다 | S6 |
| [28904](vupdate.py#L28904) | `_conflict_report_lines` | 보고서의 겹친 수정 절 | S9 |
| [28912](vupdate.py#L28912) | `s6_llm` | S6 sLLM수정: 규칙이 못 고친 이슈만 sLLM 에 묻고 답을 검사 | **S6** |
| [28966](vupdate.py#L28966) | `_new_names` | rel 의 살아 있는 수정이 새로 쓰게 된 바깥 이름(함수 호출, 선언의 타입) | S6 |
| [28996](vupdate.py#L28996) | `_inc_has` | rel(과 include 로 닿는 패키지 파일)에 hdr 의 include 가 이미 있는가(<cstring> 같은 C++ 이름도 본다) | S6 |
| [29013](vupdate.py#L29013) | `_auto_inc_llm` | 표에 없는 새 이름의 헤더를 sLLM 에 묻는다(파일 하나에 한 번) | S6 |
| [29039](vupdate.py#L29039) | `_auto_includes` | sLLM 단계의 끝: 수정이 새로 쓰게 된 이름의 선언이 그 파일에서 보이지 않으면 표준 C 헤더를 include 한다 | S6 |
| [29118](vupdate.py#L29118) | `_auto_include_prune` | 자동으로 넣은 include 가운데 그것을 필요로 한 수정이 모두 빠진 것을 뺀다 | S8 |
| [29133](vupdate.py#L29133) | `_auto_include_lines` | 보고서에 붙일 자동 include 의 요약 | S9 |
| [29153](vupdate.py#L29153) | `_s6_finalize` | S6 의 모든 요청이 끝난 뒤의 정리 | S6 |
| [29189](vupdate.py#L29189) | `_s6_core` | keep: 앞 차례의 작업과 수정을 그대로 두고, 지금 열린 이슈(고른 주제의 곳)만 새 작업으로 보낸다 | S6 |
| [29216](vupdate.py#L29216) | `_mark_rule_covered` | 규칙 수정이 이미 바꾼 범위 안의 sLLM 대상 이슈를 '규칙 수정 범위에 포함됨'으로 닫는다 | S6 |
| [29230](vupdate.py#L29230) | `_s6_core_send` | _s6_core 의 본체: 열린 이슈로 작업을 만들어 보내고 받는다 | S6 |
| [29672](vupdate.py#L29672) | `_unused_new_decl` | 수정한 글(마스킹)에서 n 을 선언만 하고 쓰지 않는가 | S6 |
| [29686](vupdate.py#L29686) | `_decl_names` | 마스킹한 코드 조각에서 선언된 이름을 뽑는다 | S6·S7 |
| [29702](vupdate.py#L29702) | `_code_names` | 패키지의 소스 코드에 실제로 나오는 이름 전부(주석과 문자열 안은 뺀다) | S5·S6·S8 |
| [29716](vupdate.py#L29716) | `_package_names` | 새 이름 검사에서 '아는 이름'으로 칠 것: 코드의 이름, 규칙 지침에 나오는 이름, 공통 요청에 나오는 이름 | S6 |
| [29746](vupdate.py#L29746) | `_unknown_secure_names` | 수정에 새로 생긴 '_s 로 끝나는 함수 호출' 가운데 조각, 패키지, C 런타임 어디에도 없는 이름을 찾는다 | S6 |
| [29766](vupdate.py#L29766) | `_edit_grade` | 수정 하나가 미치는 범위의 등급(요구사항 E2). 1: 함수 본문 안, 2: 파일 안(static 선언·static 함수 머리), 3: 파일 밖에 영향 | S6 |
| [29776](vupdate.py#L29776) | `_edit_checks` | 수정 블록들의 추가 검사 | S6 |
| [29846](vupdate.py#L29846) | `_dup_decl_check` | 병합(S7) 직전에 부른다 | S7 |
| [29910](vupdate.py#L29910) | `_forced_hits` | _forced_check 의 꼴이 나온 곳 | S6 |
| [29924](vupdate.py#L29924) | `_forced_check` | 정의 없이 다시 물은 작업(--force-fix true)의 수정 블록 가운데, 정의를 모르는 이름에 크기·필드·캐스팅을 새로 붙인 것을 찾는다 | S6 |
| [29946](vupdate.py#L29946) | `_overload_table` | 패키지의 자유 함수(클래스 밖) 선언·정의를 이름마다 모은다: {이름: [(최소 인자 수, 최대 인자 수, 선언 글, 파일, 줄, 인자 타입)]} | S6 |
| [29968](vupdate.py#L29968) | `_ovl_ptype` | 인자 선언 하나의 타입(기본값과 이름을 뗀 글) | S6·S8 |
| [29978](vupdate.py#L29978) | `_calls_of` | text 안의 자유 함수 호출 name(...) 들의 (인자 수, 호출 글) | S6 |
| [29996](vupdate.py#L29996) | `_req_says` | 작업 t 의 요청(ASK-…)의 원문에 바뀐 뒤의 호출 꼴이 그대로(띄어쓰기는 보지 않음) 있는가 | S6 |
| [30010](vupdate.py#L30010) | `_overload_check` | sLLM 이 고친 호출의 인자 수가 바뀌어 다른 겹지정(또는 기본 인자 범위가 다른 선언)에 묶이는지 본다 | S6 |
| [30082](vupdate.py#L30082) | `_case39` | 겹지정 '확인 필요'의 인자가 멤버·전역 변수라 종류를 정하지 않은 자리를 확인 사례로 남긴다 | S6 |
| [30114](vupdate.py#L30114) | `_overload_note` | 겹지정 항목을 보고서용으로 모은다(같은 자리·같은 결과는 한 번) | S6 |
| [30128](vupdate.py#L30128) | `_overload_report_lines` | 보고서의 오버로드 절 | S9 |
| [30149](vupdate.py#L30149) | `_decl_types_in` | 수정 글(text)에 든 name 의 선언·정의 머리들의 인자 타입 목록(정의의 { 가 다음 줄에 있어도 찾는다) | S6·S8 |
| [30159](vupdate.py#L30159) | `_same_fn_scope` | 파일 rel 의 호출이 수정 e 가 바꾼 함수를 부를 수 있는가. static 정의는 그 파일 안, 그 밖은 같은 프로젝트(링크 단위) | S6 |
| [30168](vupdate.py#L30168) | `_decl_head_ok` | _DECL_RX 의 찾음 m 이 선언·정의의 머리인가(앞에 타입이 있다) | S6·S8 |
| [30174](vupdate.py#L30174) | `_decl_rows` | 문서 d 의 자유 함수(클래스 밖) 선언·정의: [(이름, 최소 인자 수, 최대 인자 수, 인자 타입, 선언 글, 줄, 인자 미지정)] | S6 |
| [30215](vupdate.py#L30215) | `_arity_settle` | 인자 수 정합 검사 | S6 |
| [30339](vupdate.py#L30339) | `_impact_site_ok` | 영향받는 곳에 이미 들어간 다른 수정이 바뀐 선언에 맞는가(함수: 그 수정 안의 호출이 모두 새 선언의 인자 수에 맞다) | S6 |
| [30362](vupdate.py#L30362) | `_hold_keep_rejected` | 수정 블록과 HOLD 가 함께 온 답인데 블록이 받아들여지지 않았다: 그 HOLD 를 대상별로 보존한다 | S6 |
| [30416](vupdate.py#L30416) | `_handle_response` | 응답 하나를 처리한다(_handle_response_core) | S6 |
| [30430](vupdate.py#L30430) | `_handle_response_core` | 응답 하나를 처리한다 | S6 |

<a id="s18"></a>
## S7 병합 — 수정 레코드를 적용해 결과 파일을 만든다

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [30964](vupdate.py#L30964) | `build_merged` | 파일 하나의 병합 결과 본문을 만든다(파일은 쓰지 않는다) | S6·S7·S8·S9 |
| [30979](vupdate.py#L30979) | `write_merged` | 병합 본문을 파일로 쓴다 | S6·S7·S8·S9 |
| [30997](vupdate.py#L30997) | `s7_merge` | S7 병합: 수정 기록을 합쳐 결과 파일 쓰기 | **S7** |

<a id="s19"></a>
## S8 검증 — 결과 파일 검증과 되돌림

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [31057](vupdate.py#L31057) | `verify_static` | L0~L2 검사: 괄호·#if 균형, 새 include, 자동 치환 재탐지 | S8 |
| [31098](vupdate.py#L31098) | `_compile_flags` | rel 이 속한(또는 가장 가까운) 프로젝트의 구성에서 cl 옵션을 만든다 | S2·S6·S8·S9 |
| [31129](vupdate.py#L31129) | `compile_workers` | 컴파일 검사 동시 수 | S6·S8 |
| [31134](vupdate.py#L31134) | `_compile_plan` | rel 의 컴파일 검사에 쓸 값을 모은다 | S2·S6·S8·S9 |
| [31164](vupdate.py#L31164) | `_plan_tu` | 컴파일하는 파일이 번역 단위면 그 경로 | S2·S6·S8·S9 |
| [31170](vupdate.py#L31170) | `_compile_run` | L3: 병합 결과와 스냅샷을 각각 cl /Zs 로 검사해 새로 생긴 오류만 본다 | S6·S8 |
| [31189](vupdate.py#L31189) | `_cc_load` | 같은 입력의 컴파일 결과 기록(compile_cache.json) | 시작 |
| [31201](vupdate.py#L31201) | `_cc_save` | 컴파일 결과 캐시 저장 | 완료 |
| [31214](vupdate.py#L31214) | `_cc_file` | 파일의 해시와 include 글 목록(파일 시각과 크기가 같으면 다시 읽지 않는다) | S6·S8 |
| [31235](vupdate.py#L31235) | `_cc_key` | 컴파일 한 번의 입력 키: 도구, 대상, 옵션(실행 폴더 경로는 뺌), 소스와 include 로 닿는 패키지 파일의 내용 | S6·S8 |
| [31279](vupdate.py#L31279) | `_cc_get` | 컴파일 결과 캐시 읽기 | S6·S8 |
| [31288](vupdate.py#L31288) | `_trace_cl` | C31: 컴파일 한 번(기록을 다시 썼는지, 진단 건수와 앞 3개) | S6·S8 |
| [31301](vupdate.py#L31301) | `_cc_rel_diags` | 진단의 파일 경로를 컴파일 폴더 기준(<ROOT>/…)으로 바꾼다 | S6·S8 |
| [31316](vupdate.py#L31316) | `_cc_abs_diags` | 기록의 <ROOT>/… 경로를 지금 컴파일 폴더의 경로로 되돌린다 | S6·S8 |
| [31328](vupdate.py#L31328) | `_cc_put` | 컴파일 결과 캐시에 넣기 | S6·S8 |
| [31344](vupdate.py#L31344) | `_inc_seen_note` | /showIncludes 의 기록에서 자동으로 더한 헤더를 실제로 어디에서 골랐는지 적는다 | S6·S8 |
| [31365](vupdate.py#L31365) | `_compile_run1` | 프로젝트 하나의 설정(cfg, pdir)으로 원본과 수정본을 컴파일해 새 오류를 본다 | S6·S8 |
| [31472](vupdate.py#L31472) | `_diag_loc_map` | 진단 비교용 줄 대응 {수정 전 줄: 수정 뒤 줄 집합}(_line_map_sets) | S6·S8 |
| [31488](vupdate.py#L31488) | `_diag_line_map` | 수정 전(root_a)과 수정 뒤(root_b)의 같은 파일에서 줄 번호의 대응 {전: 뒤} | — (호출 없음) |
| [31505](vupdate.py#L31505) | `verify_compile` | 파일 하나의 컴파일 검사(주 스레드용) | — (호출 없음) |
| [31510](vupdate.py#L31510) | `_precompile` | 변경 파일의 컴파일 검사를 미리 병렬로 돌려 둔다 | S8 |
| [31532](vupdate.py#L31532) | `_rebase_post_rule` | rel 의 스냅샷 기준 수정 가운데 일부가 빠졌을 때(old_e0: 빠지기 전의 스냅샷 기준 수정들), post_rule 기준 수정(sLLM)의 위치를 새 기준으로 옮긴다 | S8 |
| [31572](vupdate.py#L31572) | `_s8_iface_names` | 이번 실행의 sLLM·요청사항 수정이 머리(선언·정의)를 바꾼 이름 | S6·S8 |
| [31586](vupdate.py#L31586) | `_s8_drop` | 검증 단계에서 수정을 뺀다(H-30) | S8 |
| [31641](vupdate.py#L31641) | `_s8_compile` | 검증의 컴파일 검사 | S8 |
| [31712](vupdate.py#L31712) | `_s8_causes` | 새 컴파일 오류의 원인 수정 | S8 |
| [31728](vupdate.py#L31728) | `_layout_drop_ids` | 배치 검사에서 불합격한 구조체의 offsetof 치환 수정 | S8 |
| [31748](vupdate.py#L31748) | `_s8_file` | 파일 하나의 검증 | S8 |
| [31859](vupdate.py#L31859) | `s8_verify` | S8 검증: 바뀐 파일마다 L0~L3 검사, 걸린 수정 빼고 다시 검사 | **S8** |
| [31905](vupdate.py#L31905) | `_live_edit_map` | 반영 중인 수정 번호 -> 파일 | S8 |
| [31910](vupdate.py#L31910) | `_s8_final_conditions` | 최종 조건 검사와 다시 검증 | S8 |
| [31943](vupdate.py#L31943) | `_requests_check_reset` | 계약 검사(_requests_check)를 다시 하기 전에 앞 결과(E4 검증 기록, 그 검사가 남긴 수동 검토, 계약의 어긋남 표시)를 지운다 | S8 |
| [31957](vupdate.py#L31957) | `_s8_reverify` | 최종 조건 검사가 바꾼 파일만 다시 검증한다(헤더면 그 헤더를 include 하는 소스도) | S8 |

<a id="s20"></a>
## S9 산출 — diff, 보고서, 매니페스트, 수동 검토 목록

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [32006](vupdate.py#L32006) | `_table` | 마크다운 표 만들기 | S0·S1·S2·S5·S6·S9·완료 |
| [32012](vupdate.py#L32012) | `prompt_version` | 프롬프트의 판(요구사항 B7) | S9 |
| [32021](vupdate.py#L32021) | `_struct_outcome_lines` | 보고서: 배열 -> 구조체 요청의 성과를 실제로 반영한 수정 레코드로 구분해 센다 | S9 |
| [32137](vupdate.py#L32137) | `_extra_report_lines` | 보고서 7절 뒤에 붙는 부분: 변경 계약(E3, E4, E6), 빌드 로그에서 넣은 이슈(F8), 예외로 건너뛴 탐지(C11), 규칙 후보(C12) | S9 |
| [32276](vupdate.py#L32276) | `_scrt_cause_lines` | 보고서: 3단계 보안 CRT 줄(R-T3-CRT-SECURE-REST) 가운데 바꾸지 않은 줄의 원인 표 | S9 |
| [32317](vupdate.py#L32317) | `_issue_final_recheck` | 최종 병합 결과로 이슈의 표시를 다시 본다 | S9 |
| [32392](vupdate.py#L32392) | `_line_map` | 줄 목록 al -> bl 의 차이에서 al 의 줄(1부터) 집합 lines 가 bl 의 어느 줄로 가는가 | S9 |
| [32413](vupdate.py#L32413) | `_fixed_rule_recheck` | sLLM 수정으로 '고침'이 된 규칙 이슈를 최종 반영 본문에서 원래 규칙으로 다시 탐지한다 | S9 |
| [32485](vupdate.py#L32485) | `_manual_rule_recheck` | 규칙이 만든 일반 수동 검토 이슈를 최종 반영 본문에서 원래 규칙으로 다시 탐지한다 | S9 |
| [32588](vupdate.py#L32588) | `_lossy_report_lines` | 보고서 3절: 인코딩을 판별하지 못한 파일(바꿔 읽어 찾기·보고만 한 것, 읽지 않은 것) | S9 |
| [32627](vupdate.py#L32627) | `_call_fail_note` | 메모가 'sLLM 호출 실패로 답을 받지 못함'인가 | 시작·S9 |
| [32634](vupdate.py#L32634) | `_call_fail_count` | sLLM 호출 실패로 답을 받지 못해 수동 검토에 남은 이슈의 수 | S9·완료 |
| [32648](vupdate.py#L32648) | `_bk_used_unfixed` | 이름이 백업 같아 탐지·수정하지 않았지만 쓰이고 있는 소스 [(경로, 쓰이는 까닭)] | S9·완료 |
| [32658](vupdate.py#L32658) | `_hold_group` | 수동 검토·보류 이슈 한 줄의 갈래 번호(_HOLD_GROUPS) | S9 |
| [32681](vupdate.py#L32681) | `_summary_data` | 요약에 쓰는 수. report.md 의 '한눈에' 와 summary.md 가 같은 값을 쓴다 | S9 |
| [32709](vupdate.py#L32709) | `_summary_glance` | '한눈에' 표와 '지금 할 일'(줄 목록) | S9 |
| [32762](vupdate.py#L32762) | `_summary_lines` | out/summary.md 의 줄 | S9 |
| [32805](vupdate.py#L32805) | `s9_report` | S9 산출: 최종 재판정·diff·보고서·목록 | **S9** |

<a id="s21"></a>
## M10b 재처리 — (0.14.0) 끝난 실행의 실패만 다시 처리한다(--retry)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [33119](vupdate.py#L33119) | `_retry_site_key` | 이슈 하나(곳)의 키 | S6·S9 |
| [33124](vupdate.py#L33124) | `_retry_classify` | 실패한 이슈의 구분(F1~F5) | S9·완료 |
| [33146](vupdate.py#L33146) | `_retry_topic_key` | 재처리 주제 묶음 키 | S9·완료 |
| [33155](vupdate.py#L33155) | `_retry_topics` | 지금 상태의 실패를 주제로 묶는다 | S9 |
| [33223](vupdate.py#L33223) | `_retry_ident_index` | 패키지 파일의 이름(낱말) -> 처음 나온 곳 '경로:줄' | S9 |
| [33245](vupdate.py#L33245) | `_retry_name_hint` | F5 '모델이 낸 이름이 코드에 없음' | S9 |
| [33275](vupdate.py#L33275) | `_retry_list_text` | out/retry_list.md 의 글 | S9 |
| [33333](vupdate.py#L33333) | `_retry_parse` | 고친 목록을 읽는다 | 시작 |
| [33386](vupdate.py#L33386) | `_retry_ro_meta` | 기준 실행 DB 의 meta 읽기(읽기 전용) | 시작 |
| [33395](vupdate.py#L33395) | `_retry_open_base` | 기준 실행이 재처리할 수 있는 실행인지 보고(끝남, 같은 판, 탐지만 한 실행이 아님), 목록을 읽는다 | 시작 |
| [33442](vupdate.py#L33442) | `_retry_warn_ignored` | 재처리에서 무시되는 옵션 경고 | 시작 |
| [33449](vupdate.py#L33449) | `_retry_new_dir` | 기준 폴더 옆에 새 폴더(이름_r1, _r2 …)를 만든다 | 시작 |
| [33462](vupdate.py#L33462) | `_retry_push` | 51: 재처리가 끝나면 기준 폴더의 스냅샷을 지운다 | 완료 |
| [33481](vupdate.py#L33481) | `_retry_orig_files` | 기준 실행이 스냅샷에 복사한 파일(해시를 적어 둔 것): [(경로, 해시)] | 시작 |
| [33490](vupdate.py#L33490) | `_retry_orig_diff` | 원본 패키지의 파일이 기준 실행 때와 다른 것(없어짐 포함)의 경로 목록 | 시작 |
| [33503](vupdate.py#L33503) | `_retry_copy_base` | 기준 실행의 스냅샷, 상태(state.db), 컴파일 기록을 새 폴더로 복사한다 | 시작 |
| [33522](vupdate.py#L33522) | `_retry_site_why` | 그 곳의 지난번 실패 사유(곳마다 따로 | 시작 |
| [33529](vupdate.py#L33529) | `_retry_prepare` | 재처리 실행의 준비: 원본이 바뀌었는지 보고, 고른 주제를 다시 열고, 코멘트(곳마다)와 막을 실패를 meta 에 적는다 | 시작 |
| [33594](vupdate.py#L33594) | `_retry_s5` | 재처리의 S5: 기준 실행의 요청 분석 결과(의도, 조건, 배열 요청)를 다시 싣는다 | S5 |
| [33663](vupdate.py#L33663) | `_retry_s6_setup` | S6 의 처음: 재처리 차례 B 면 지금 이슈 번호로 코멘트(곳마다)를 맞춘다(재처리의 S5 가 F5 요청의 이슈를 다시 만들어 번호가 바뀔 수 있다) | S6 |
| [33675](vupdate.py#L33675) | `_retry_phase_b` | 재처리의 sLLM 단계를 준비한다 | S6 |
| [33707](vupdate.py#L33707) | `_view_spans` | 조각에 반영한 기준 실행의 수정들이 고친 뒤 본문에서 차지하는 범위 [(시작, 끝)] | S6 |
| [33717](vupdate.py#L33717) | `_view_pos_in` | 규칙 수정 반영 본문의 위치 -> 고친 뒤 본문의 위치 | S6 |
| [33732](vupdate.py#L33732) | `_task_target_spans` | 작업의 [수정 대상 줄]이 고친 뒤 본문에서 차지하는 범위 [(시작, 끝)] | S6 |
| [33738](vupdate.py#L33738) | `_retry_replace` | 재처리 수정 new_id 가 기준 수정 old_ids 를 덮어 합쳤다 | S6 |
| [33754](vupdate.py#L33754) | `_retry_restore` | 빠진 수정이 덮었던 기준 수정을 되살린다(상태, 사유, 그 수정의 이슈 상태) | S6·S7·S8 |
| [33773](vupdate.py#L33773) | `_view_unshift` | 고친 뒤 본문의 위치 -> 규칙 수정 반영 본문의 위치 | S6 |
| [33788](vupdate.py#L33788) | `_retry_view_edits` | 재처리 차례 B 에서 조각에 반영할 기준 실행의 수정(규칙 수정 반영 본문 기준, 살아 있는 것, 겹치지 않고 글이 맞는 것) | S6 |
| [33801](vupdate.py#L33801) | `_task_vline` | 작업 조각 안의 줄 번호(물음의 [수정 대상 줄]과 같은 셈) | S6 |
| [33811](vupdate.py#L33811) | `_retry_view_diff` | 이 조각 안에서 기준 실행이 바꾼 줄(전→후) | S6 |
| [33833](vupdate.py#L33833) | `_retry_note` | 재처리 차례 B 의 물음에 붙이는 글: 조각이 고친 뒤의 모습이라는 것, 이미 바꾼 줄(diff 함께), 코멘트, 그 곳의 실패 사유 | S6 |
| [33871](vupdate.py#L33871) | `_retry_write` | S9: 실패 주제 목록(meta retry_topics, out/retry_list.md)을 쓰고, 재처리 실행이면 고른 주제의 결과를 보고서 줄로 돌려준다 | S9 |

<a id="s22"></a>
## M10 실행기 — 단계 순서 실행, 재개, 오류 처리

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [33926](vupdate.py#L33926) | `_finish_cleanup` | 끝난 실행의 snapshot(원본 사본)과 work(컴파일 검사용 전체 사본)를 지운다 | 완료 |
| [33947](vupdate.py#L33947) | `_trace_counts` | 상태 DB 의 건수(이슈·수정 상태별, 작업, sLLM 호출) | 완료 |
| [33958](vupdate.py#L33958) | `_trace_env` | C00: 실행 환경 | 완료 |
| [33982](vupdate.py#L33982) | `_trace_finish` | C99: 끝 요약. logs/trace_summary.md 와 logs/db/*.csv(상태 DB 의 표)를 쓴다 | 완료 |
| [33992](vupdate.py#L33992) | `_trace_dump_db` | 상태 DB 의 표를 CSV 로(Windows 에서 sqlite 없이 Excel 로 열 수 있게 UTF-8 BOM) | 완료 |
| [34010](vupdate.py#L34010) | `_trace_summary` | trace_summary.md: 실제 시험 뒤 먼저 볼 것을 한 장에 | 완료 |
| [34075](vupdate.py#L34075) | `_llm_gate` | --compat-llm 3 이고 sLLM 을 쓰는 실행이면 단계를 돌기 전에 sLLM 연결을 확인한다 | 완료 |
| [34107](vupdate.py#L34107) | `run_pipeline` | S0~S9 를 차례로 돈다 | **완료** |

<a id="s23"></a>
## M12 컴파일 환경 점검 — compile-check (0.22.0. 138_추가_0.22.0.md)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [34268](vupdate.py#L34268) | `include_dirs_path` | include 폴더 설정 파일의 경로: 도구 폴더의 config/include_dirs.json | S1·완료 |
| [34273](vupdate.py#L34273) | `_incdirs_fix_paths` | 설정 글의 문자열 안에 적은 역슬래시를 / 로 바꾼다("D:\Inc", "D:\\Inc" 모두 "D:/Inc") | S1·완료 |
| [34306](vupdate.py#L34306) | `json_lenient` | 사람이 고치는 설정 글을 너그럽게 읽을 꼴로 바꾼다: // 주석과 } ] 앞의 쉼표를 지우고(strip_json_comments), 줄 끝에 쉼표를 빠뜨린 항목(문자열·] ·} 로 끝난 줄 다… | S1·완료 |
| [34313](vupdate.py#L34313) | `incdirs_read` | include 폴더 설정을 읽는다 | S1·완료 |
| [34369](vupdate.py#L34369) | `_incdirs_scan` | 설정 글을 훑어 문자열과 구조 글자의 자리를 모은다(주석은 건너뛴다) | 완료 |
| [34404](vupdate.py#L34404) | `_incdirs_node` | toks[k] 에서 시작하는 값 하나를 읽는다 | 완료 |
| [34437](vupdate.py#L34437) | `_incdirs_tree` | 설정 글의 구조(맨 바깥 값의 노드) | 완료 |
| [34445](vupdate.py#L34445) | `_incdirs_find` | 객체 노드에서 키(대소문자·역슬래시 무시)가 같고 종류가 want('o', 'a')인 값의 노드 | 완료 |
| [34453](vupdate.py#L34453) | `_incdirs_insert` | 객체·배열 노드의 닫는 괄호 앞에 줄들을 끼운 글을 돌려준다 | 완료 |
| [34468](vupdate.py#L34468) | `incdirs_update` | include 폴더 설정 파일을 그 자리에서 고친다(없으면 만든다). projects: 패키지의 프로젝트 파일 목록 | 완료 |
| [34528](vupdate.py#L34528) | `compile_check_on` | run 을 시작할 때 컴파일 환경 점검을 하는가 | 완료 |
| [34539](vupdate.py#L34539) | `compile_check_precheck` | 컴파일 환경 점검을 하는 실행이 단계를 돌기 전에 보는 것 | 완료 |
| [34547](vupdate.py#L34547) | `_cc_norm` | 경로를 견줄 꼴로( | 완료 |
| [34552](vupdate.py#L34552) | `_cc_line` | 파일의 no 번째 줄(원본을 직접 읽는다 | 완료 |
| [34562](vupdate.py#L34562) | `_cc_classify` | 헤더를 못 찾은 진단(C1083) 하나를 가린다 | 완료 |
| [34632](vupdate.py#L34632) | `compile_check` | 컴파일 환경 점검 | 완료 |
| [34837](vupdate.py#L34837) | `_cc_orig_lines` | 설정 파일의 프로젝트 구역에 적는 '원본 설정' 주석 줄([vupdate 원본 설정] …) | 완료 |
| [34887](vupdate.py#L34887) | `_cc_todo` | 컴파일 환경 점검 뒤에 할 일(위에서부터) | S9·완료 |
| [34920](vupdate.py#L34920) | `_cc_summary_lines` | 요약 보고서(summary.md)에 넣는 컴파일 환경 점검의 줄 | S9·완료 |
| [34942](vupdate.py#L34942) | `_cc_finish` | 컴파일 환경 점검의 끝: 결과를 저장소와 out/compile_check.md 에 적고 로그로 안내한다 | 완료 |
| [35001](vupdate.py#L35001) | `cmd_compile_check` | 명령 compile-check: 코드를 고치지 않고 컴파일 환경 점검만 한다(S0, S1, 점검). sLLM 을 쓰지 않는다 | 명령 |

<a id="s24"></a>
## M12 부가명령 — 서버 점검(llmcheck)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [35029](vupdate.py#L35029) | `read_log_text` | 빌드 로그를 읽는다 | — (호출 없음) |
| [35070](vupdate.py#L35070) | `_check_filler` | 추정 토큰 수가 대략 n_tokens 인 채움 본문(코드 모양) | 명령 |
| [35076](vupdate.py#L35076) | `run_llmcheck` | 서버 점검 | 명령 |
| [35194](vupdate.py#L35194) | `cmd_llmcheck` | 명령 llmcheck: sLLM 서버 점검 | 명령 |

<a id="s25"></a>
## M11 명령줄 — run / preflight / status / rules / selftest (llmcheck, compile-check 는 M12)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [35247](vupdate.py#L35247) | `out_root` | 실행 폴더를 만들 바탕: 도구(vupdate.py, exe)가 있는 폴더의 out. args.out 은 자체 시험만 쓴다 | 시작 |
| [35252](vupdate.py#L35252) | `_make_ctx` | run/preflight 공통: 실행 폴더를 만들고 ctx 를 채운다 | **시작** |
| [35393](vupdate.py#L35393) | `reselect_rules` | 실행 중에 정해지는 환경값(컴파일 검사 가능 여부 cl_ok, 대상 MSVC 판)으로 켜질 규칙을 다시 고른다 | S0·완료 |
| [35412](vupdate.py#L35412) | `cmd_run` | 명령 run: 실행(단계 계획 → run_pipeline) | 명령 |
| [35426](vupdate.py#L35426) | `cmd_preflight` | 명령 preflight: S0·S1 만 | 명령 |
| [35441](vupdate.py#L35441) | `cmd_status` | 명령 status: 실행 상태 보기 | 명령 |
| [35467](vupdate.py#L35467) | `cmd_rules` | 규칙 목록. --from-vs/--to-vs 를 주면 그 환경값에서 켜지는지와 꺼진 이유도 보여 준다 | 명령 |
| [35516](vupdate.py#L35516) | `_selftest_make_package` | selftest 용 작은 패키지 만들기 | 명령 |
| [35579](vupdate.py#L35579) | `_selftest_mock_server` | 모의 sLLM 서버. typedef 줄은 가드로 감싸고, SetWindowLong 줄은 Ptr 판으로 바꾸는 수정 블록을 돌려준다 | 명령 |
| [35680](vupdate.py#L35680) | `_new_run_dir` | 새 실행 폴더를 만든다 | 시작 |
| [35694](vupdate.py#L35694) | `_selftest_ns` | 자체 시험용 실행 인자 | 명령 |
| [35707](vupdate.py#L35707) | `_selftest_llm_defaults` | 자체 시험은 PC 의 config/server.json 값에 흔들리지 않도록 관련 설정을 고정한다 | 명령 |
| [35716](vupdate.py#L35716) | `_selftest_chunk` | 분할 순차 시험: 토큰 한도를 일부러 작게 잡아, 한 구간이 여러 조각으로 나뉘어 순서대로 처리되는지 본다 | 명령 |
| [35758](vupdate.py#L35758) | `_selftest_rules` | 규칙 선택 시험: 버전 구간에 따라 켜지는 규칙이 달라지는지, 처리 범위(--only)가 지켜지는지 본다 | 명령 |
| [35790](vupdate.py#L35790) | `_selftest_limit` | 토큰 한도 시험: 서버의 실제 한도가 설정보다 작고, 서버가 세는 토큰 수가 py 의 추정보다 많은 상황을 만든다 | 명령 |
| [35830](vupdate.py#L35830) | `_selftest_busy_trunc` | 과부하 응답과 잘린 응답 시험: 429 뒤에는 기다렸다 다시 보내고, 응답이 출력 상한에서 잘리면 같은 요청을 반복하지 않고 수정 지점을 나눠 다시 보내는지 본다 | 명령 |
| [35856](vupdate.py#L35856) | `_selftest_v050` | 0.5.0 에서 더한 것의 시험: .vcxproj, 예외 파일과 소스의 표식, 원본 쪽 언어 표준, 고유 매크로 | 명령 |
| [35925](vupdate.py#L35925) | `_selftest_v090` | 0.9.0 의 시험: 요청문(--ask)을 sLLM 이 의도별로 나누고, 도구가 그 결과로 대상을 찾아 의도별로 수정 요청을 보낸다 | 명령 |
| [35962](vupdate.py#L35962) | `_selftest_v040` | 0.4.0 에서 더한 것의 시험: 새 규칙, 공통 요청, 프로젝트 점검, 고치지 않은 지점의 처리, 서버 점검(llmcheck) | 명령 |
| [36028](vupdate.py#L36028) | `cmd_selftest` | 명령 selftest: 자체 시험 | 명령 |

<a id="s26"></a>
## M13 사용 예 — 옵션별 사용 예(vupdate examples)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [36212](vupdate.py#L36212) | `_ex_show` | 자리표시를 예시 경로로 바꾼다 | 명령 |
| [36219](vupdate.py#L36219) | `_ex_full` | 표의 명령을 전체 명령으로 만든다(자리표시는 그대로 둔다) | — (호출 없음) |
| [36224](vupdate.py#L36224) | `usage_text` | 옵션별 사용 예를 글로 만든다 | 명령 |
| [36253](vupdate.py#L36253) | `_run_actions` | run 명령의 옵션 [(키, argparse action)] | 시작 |
| [36267](vupdate.py#L36267) | `_opt_kind` | 옵션의 꼴: flag(켬/끔), list(여러 번 줄 수 있음), value | 시작 |
| [36276](vupdate.py#L36276) | `run_options_of` | 이번 실행의 run 옵션 전체를 {옵션: 값} 으로 | 시작 |
| [36304](vupdate.py#L36304) | `cmd_options_example` | 모든 run 옵션을 설명 주석과 함께 담은 예시와 최소 예시를 만든다 | 명령 |
| [36338](vupdate.py#L36338) | `cmd_examples` | 명령 examples: 옵션별 사용 예 | 명령 |
| [36343](vupdate.py#L36343) | `build_parser` | 명령줄 인자 정의 | 명령 |
| [36533](vupdate.py#L36533) | `main` | 진입점: 인자 해석 → 명령 실행 | 명령 |
