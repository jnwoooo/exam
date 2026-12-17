# vupdate.py 함수 목록

| 항목 | 내용 |
|---|---|
| 대상 | `vupdate.py` (34857 줄) — 최상위 함수 987 개, 클래스 10 개 |
| 줄 | 누르면 그 함수의 `def` 줄로 간다(GitHub·VS Code) |
| 하는 일 | 함수 설명의 첫 문장(판 표시는 뺌) |
| 쓰는 단계 | 그 단계 함수에서 호출을 따라가 닿는 단계. **굵게** = 단계 함수 자신, 공통 = S 단계 8 개 이상, 명령 = run 밖의 명령(llmcheck·selftest 등)만, 적재 시 = 모듈을 읽을 때(규칙 표·로거), — (호출 없음) = vupdate.py 안에서 부르는 곳이 없음(시험 코드만 쓰는 것 포함. 정리 후보) |
| 다시 만들기 | 코드를 고친 뒤 `python tools/mkfuncmd.py vupdate.py <이 파일>` |

실행은 S0→S9 한 번씩이다. 함수는 처음 필요한 단계의 구역에 놓였고 뒤 단계가 다시 부르기도 하므로, '쓰는 단계'가 구역과 다를 수 있다(예: 컴파일 함수는 S8 구역에 있지만 S2·S6·S9 도 쓴다).

## 구역 목차

- [M01 공통 — 상수, 로그, 작은 유틸](#s01) — 14 개, 140 줄부터
- [M02 설정 — 버전 대응표, 프로필/요청사항/서버 설정](#s02) — 27 개, 400 줄부터
- [M03 저장소 — 실행 상태 DB](#s03) — 1 개, 1187 줄부터
- [M04 어휘분석 — 인코딩 판별, 주석/문자열 마스킹, 함수 경계, 초기화 목록](#s04) — 17 개, 1278 줄부터
- [M04 구조분석 — 블록, 제어문 범위, 문장 경계, 선언 찾기, 초기화 목록의 모양 (0.8.0)](#s05) — 19 개, 1619 줄부터
- [M05 규칙 — 규칙 카탈로그와 탐지](#s06) — 168 개, 2114 줄부터
- [M06 sLLM연결 — 토큰 추정과 보정, HTTP 호출, 오류 분류](#s07) — 13 개, 8027 줄부터
- [M07 컴파일 — Visual Studio 찾기, cl /Zs 호출](#s08) — 33 개, 8342 줄부터
- [실행 문맥 — 단계 함수들이 공유하는 값 묶음](#s09) — 2 개, 9534 줄부터
- [S0 준비 — 환경 점검과 원본 스냅샷](#s10) — 23 개, 9586 줄부터
- [S1 인벤토리 — 파일 조사](#s11) — 3 개, 10266 줄부터
- [S2 탐지 — 규칙 스캔](#s12) — 22 개, 10499 줄부터
- [S3 설정흡수 — 코드 변경 없이 해결할 항목 정리](#s13) — 1 개, 11599 줄부터
- [S4 규칙적용 — T1/T2 규칙 -> 수정 레코드](#s14) — 1 개, 11630 줄부터
- [S5 영향분석 — 요청문의 의미 분석, 대상 찾기, 배열·표 -> 구조체, 헤더 의존 관계](#s15) — 216 개, 11664 줄부터
- [수정 레코드 공용 함수 — S6, S7, S8 이 같이 쓴다](#s16) — 10 개, 19992 줄부터
- [S6 sLLM수정 — T3 이슈를 조각으로 잘라 sLLM 에 보내고 수정 블록을 검사한다](#s17) — 302 개, 20282 줄부터
- [S7 병합 — 수정 레코드를 적용해 결과 파일을 만든다](#s18) — 3 개, 30154 줄부터
- [S8 검증 — 결과 파일 검증과 되돌림](#s19) — 33 개, 30242 줄부터
- [S9 산출 — diff, 보고서, 매니페스트, 수동 검토 목록](#s20) — 15 개, 31195 줄부터
- [M10b 재처리 — (0.14.0) 끝난 실행의 실패만 다시 처리한다(--retry)](#s21) — 32 개, 32235 줄부터
- [M10 실행기 — 단계 순서 실행, 재개, 오류 처리](#s22) — 8 개, 33056 줄부터
- [M12 부가명령 — 서버 점검(llmcheck)](#s23) — 4 개, 33343 줄부터
- [M11 명령줄 — run / preflight / status / rules / selftest (llmcheck 는 M12)](#s24) — 20 개, 33557 줄부터
- [M13 사용 예 — 옵션별 사용 예(vupdate examples)](#s25) — 10 개, 34420 줄부터

<a id="s01"></a>
## M01 공통 — 상수, 로그, 작은 유틸

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [154](vupdate.py#L154) | 클래스 `UserInputError` | 입력(경로, 프로필, 버전 값) 오류 | 시작·S0·S1·S2·S5·S6·S8·S9·완료 |
| [158](vupdate.py#L158) | 클래스 `_Sink` | 로그 출력 대상(콘솔 + 파일) | 적재 시 |
| [212](vupdate.py#L212) | 클래스 `_CaseSink` | 실제 시험 뒤 사람이 확인할 사례만 모으는 파일(logs/review_cases.log) | 적재 시 |
| [263](vupdate.py#L263) | 클래스 `_TraceSink` | 체크포인트 기록(logs/trace.log)과 끝 요약의 재료 | 적재 시 |
| [303](vupdate.py#L303) | `_tv` | 추적 줄의 값: 줄바꿈을 보이게, 길면 자른다 | 공통 |
| [310](vupdate.py#L310) | `_qh` | 물음 글의 짧은 지문(sLLM 호출 줄과 작업 판정 줄을 잇는다) | S5·S6·완료 |
| [315](vupdate.py#L315) | 클래스 `Log` | 구획별 로거 | 적재 시 |
| [362](vupdate.py#L362) | `app_dir` | exe(또는 이 .py)가 놓인 폴더. config/ 를 여기서 찾는다 | 시작·S1·S6·완료 |
| [369](vupdate.py#L369) | `sha256_bytes` | 바이트의 SHA-256 | 시작·S0·S1·S5·S6·S8 |
| [373](vupdate.py#L373) | `read_bytes` | 파일을 바이트로 읽기 | 공통 |
| [378](vupdate.py#L378) | `write_bytes` | 바이트를 파일로 쓰기(폴더 만듦) | 시작·S0·S6·S7·S8·S9 |
| [384](vupdate.py#L384) | `write_text` | 글을 UTF-8 파일로 쓰기 | 시작·S0·S1·S2·S5·S6·S8·S9·완료 |
| [390](vupdate.py#L390) | `norm_rel` | DB와 보고서에 쓰는 상대 경로 표기(구분자는 항상 /) | S0·S1·S2·S5·S6·S8·S9 |
| [395](vupdate.py#L395) | `md_escape` | 마크다운 표 칸에 넣을 글로 바꾸기(| 등) | S0·S1·S2·S5·S6·S9 |

<a id="s02"></a>
## M02 설정 — 버전 대응표, 프로필/요청사항/서버 설정

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [518](vupdate.py#L518) | `strip_json_comments` | JSON 글에서 // 주석(줄 전체, 값 뒤)을 지우고, 주석으로 뺀 항목 때문에 } ] 바로 앞에 남는 쉼표를 지운다 | 시작·S1 |
| [571](vupdate.py#L571) | `load_json` | JSON 파일 읽기. comments 면 // 주석을 빼고 읽는다 | 시작·S1 |
| [584](vupdate.py#L584) | `find_config` | 설정 파일 찾기 | 시작 |
| [594](vupdate.py#L594) | `deep_merge` | 설정 사전을 깊게 합치기 | 시작 |
| [604](vupdate.py#L604) | `load_server_config` | config/server.json 을 읽어 기본값(DEFAULT_SERVER)과 합치기 | 시작 |
| [622](vupdate.py#L622) | `_parse_vs` | VS 판 글(2008, 17 등)을 VS 연도로 | 시작 |
| [639](vupdate.py#L639) | `_env_text` | 옵션 값을 환경값 글로 | 시작 |
| [643](vupdate.py#L643) | `env_axis_text` | 원본/대상 값을 한 줄로: 'Windows 7 -> Windows 11', 대상만 있으면 'Windows 11', 원본만 있으면 'Windows 7 (대상 미지정)' | 시작·S0·S2·S5·S6·S8·S9·완료 |
| [657](vupdate.py#L657) | `msvc_text` | 환경값의 MSVC 판 글('14.44(컴파일러)' 꼴 | 시작·S0·S2·S8·S9·완료 |
| [663](vupdate.py#L663) | `msvc_before` | 대상 MSVC 판을 알고, 그것이 MSVC_POINTS[key] 의 판보다 앞인가(같은 VS 연도일 때만 본다) | 시작·S0·S2·S8·S9·완료 |
| [670](vupdate.py#L670) | `msvc_crossed` | 같은 VS 연도 안의 업데이트 전환(--from-msvc -> --to-msvc)이 MSVC_POINTS[key] 의 판을 넘는가 (예: VS2026 14.50 -> 14.51 은 remove… | 시작·S0·S2·S8·S9·완료 |
| [679](vupdate.py#L679) | `parse_msvc` | --to-msvc 값(14.50, 14.51 …)을 끝 두 자리 수로 | 시작 |
| [699](vupdate.py#L699) | `check_msvc_std` | 대상 MSVC 판을 알 때 언어 표준을 다시 확인한다 | 시작·S0 |
| [716](vupdate.py#L716) | `_std_supported` | VS 가 그 언어 표준 옵션(/std:)을 가지는가 | 시작 |
| [727](vupdate.py#L727) | `build_env` | 명령줄 인자로 환경값을 만든다 | 시작 |
| [855](vupdate.py#L855) | `std_text` | 언어 표준을 한 줄로 | 시작·S5·S6·S9 |
| [863](vupdate.py#L863) | `env_summary_lines` | 환경값을 사람이 읽는 줄 목록으로 | S5·S6·S9 |
| [882](vupdate.py#L882) | `_load_request_file` | 요청 파일(--request) 읽기 | 시작 |
| [958](vupdate.py#L958) | `resolve_llm_auth` | sLLM 키와 머리말 설정을 확인해 cfg["llm"] 에 넣는다 | 시작 |
| [982](vupdate.py#L982) | `llm_auth_text` | 로그에 적을 키 설정(키 글자는 적지 않는다) | 시작 |
| [997](vupdate.py#L997) | `load_exceptions` | 예외 파일을 읽는다(요구사항 C11 프로젝트별 예외, J4 고유 매크로) | 시작 |
| [1033](vupdate.py#L1033) | `exc_skip` | 탐지 지점이 예외 파일의 skip 항목에 걸리면 True | S2 |
| [1051](vupdate.py#L1051) | `load_request` | 요청사항 전체를 읽는다 | 시작 |
| [1076](vupdate.py#L1076) | `default_caller` | 호출자 표시의 기본값: PC 이름\계정 | 시작 |
| [1093](vupdate.py#L1093) | `_split_patterns` | --only 값(여러 번 주거나 쉼표로 이어 준 것)을 패턴 목록으로 만든다 | 시작 |
| [1104](vupdate.py#L1104) | `in_scope` | 처리 범위에 드는 파일인가 | S1·S5·S6 |
| [1117](vupdate.py#L1117) | `collect_opts` | 실행 옵션 묶음(ctx.opts)을 만든다 | 시작 |

<a id="s03"></a>
## M03 저장소 — 실행 상태 DB

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [1232](vupdate.py#L1232) | 클래스 `Store` | 실행 상태 DB(state.db) 읽기·쓰기 | 시작 |

<a id="s04"></a>
## M04 어휘분석 — 인코딩 판별, 주석/문자열 마스킹, 함수 경계, 초기화 목록

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [1294](vupdate.py#L1294) | `classify` | 파일 종류 판별(소스·프로젝트·글·이진) | S0 |
| [1307](vupdate.py#L1307) | `decode_bytes` | 바이트를 글자로 | 공통 |
| [1338](vupdate.py#L1338) | `decode_lossy` | 판별하지 못한 파일을 찾기·보고용으로 읽는다 | 공통 |
| [1362](vupdate.py#L1362) | `_short_lines` | 줄 번호 목록을 짧은 글로 | 공통 |
| [1367](vupdate.py#L1367) | `normalize_eol` | 줄끝이 전부 CRLF 인 파일만 LF 로 바꿔 작업한다 | 공통 |
| [1384](vupdate.py#L1384) | `_blank` | 범위를 같은 길이의 공백으로(줄바꿈 유지) | 공통 |
| [1388](vupdate.py#L1388) | `mask_code` | 주석 전체와 문자열/문자 상수의 내용을 공백으로 바꾼다 | 공통 |
| [1407](vupdate.py#L1407) | `mask_preprocessor` | 전처리 지시문 줄을 공백으로 바꾼다(괄호 짝 분석용) | 공통 |
| [1422](vupdate.py#L1422) | `_func_name` | '{' 앞의 글에서 함수 이름과 그 위치를 찾는다 | 공통 |
| [1455](vupdate.py#L1455) | `analyze_structure` | 괄호 짝으로 함수와 초기화 목록의 범위를 찾는다 | 공통 |
| [1499](vupdate.py#L1499) | 클래스 `Doc` | 파일 하나의 분석 결과. text : 작업 본문(줄끝이 전부 CRLF 면 LF 로 바꾼 것) | 공통 |
| [1538](vupdate.py#L1538) | `encode_work` | 작업 본문을 원본과 같은 인코딩/BOM/줄끝의 바이트로 되돌린다 | 공통 |
| [1547](vupdate.py#L1547) | `set_brace_macros` | 문법을 바꾸는 프로젝트 고유 매크로를 정한다(예외 파일의 brace_macros) | 시작 |
| [1554](vupdate.py#L1554) | `_apply_brace_macros` | 고유 매크로를 같은 길이의 괄호나 공백으로 바꾼 사본을 돌려준다 | 공통 |
| [1570](vupdate.py#L1570) | `make_doc` | 파일 바이트를 Doc(인코딩·줄끝·마스킹·함수 경계)으로 분석 | 공통 |
| [1602](vupdate.py#L1602) | `balance_of` | 괄호 종류별 (여는 수 - 닫는 수)와 #if/#endif 차이 | S6·S8 |
| [1611](vupdate.py#L1611) | `pp_balance_of` | #if/#endif 균형 값 | S8 |

<a id="s05"></a>
## M04 구조분석 — 블록, 제어문 범위, 문장 경계, 선언 찾기, 초기화 목록의 모양 (0.8.0)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [1643](vupdate.py#L1643) | `block_tree` | 중괄호 블록의 목록을 만든다(여는 위치 순서) | 공통 |
| [1719](vupdate.py#L1719) | `block_at` | pos 를 포함하는 가장 안쪽 블록의 번호(없으면 -1). kinds 를 주면 그 종류인 가장 안쪽 블록을 찾는다 | S2·S5·S6·S7·S8·S9 |
| [1737](vupdate.py#L1737) | `func_at` | pos 를 본문에 품은 함수(Doc.funcs 의 항목) | — (호출 없음) |
| [1745](vupdate.py#L1745) | `_match_fwd` | pos 의 여는 괄호 o 와 짝이 되는 닫는 괄호 c 의 위치(없으면 -1). limit 글자 안에서만 찾는다 | S2·S5·S6·S8·S9 |
| [1763](vupdate.py#L1763) | `_stmt_end` | pos 에서 시작하는 문장 하나의 끝 위치(끝 문자 다음) | S5 |
| [1800](vupdate.py#L1800) | `_ctrl_end` | pos 에서 시작하는 제어문의 (조건 괄호 끝, 문장 끝) | S5 |
| [1815](vupdate.py#L1815) | `ctrl_ranges` | 제어문의 범위 목록 | S5 |
| [1838](vupdate.py#L1838) | `is_stmt_start` | pos(줄의 시작)가 문장이 시작할 수 있는 자리인가: 그 앞의 마지막 코드 문자가 ; { } 이거나 파일의 처음이다 | — (호출 없음) |
| [1846](vupdate.py#L1846) | `stmt_start_of` | pos 를 품은 문장이 시작하는 위치(첫 코드 문자) | S2·S5·S6·S8·S9 |
| [1865](vupdate.py#L1865) | `decl_regex` | 문장 하나가 name 을 선언하는지 보는 정규식 | S2·S5·S6·S7·S8·S9 |
| [1874](vupdate.py#L1874) | `_decl_before` | 선언 글에서 name 이 선언자로 나온 자리 앞의 글. name 은 대소문자까지 같은 한 낱말로만 찾는다 (요청문의 --ask-match 1단계와 같은 기준 | S2·S5·S6·S8·S9 |
| [1883](vupdate.py#L1883) | `_decl_info` | 선언 문장에서 배열·포인터 여부를 읽어 결과 dict 를 만든다 | S2·S5·S6·S8·S9 |
| [1893](vupdate.py#L1893) | `find_decl` | pos 에서 쓰인 name 의 선언을 함수 안에서 찾는다 | S2·S5·S6·S8·S9 |
| [1954](vupdate.py#L1954) | `_paren_open_back` | close 위치의 ')' 와 짝인 '(' 의 위치(뒤에서 앞으로) | S2·S5·S6·S8·S9 |
| [1970](vupdate.py#L1970) | `_block_head` | brace 위치의 '{' 앞 머리글의 시작과, 그 머리가 함수(또는 함수 같은 것: 생성자 초기화 목록, 람다 등)인가. '{' 앞이 ')' 면 짝인 '(' 를 찾아 그 앞 낱말을 본다: if… | S2·S5·S6·S8·S9 |
| [1999](vupdate.py#L1999) | `init_shape` | 초기화 목록( = { ... } )의 모양을 센다 | S5 |
| [2046](vupdate.py#L2046) | `const_value` | 정수 상수식의 값을 구한다 | S2·S5·S6·S8·S9 |
| [2103](vupdate.py#L2103) | `comment_spans` | 주석의 (시작, 끝) 목록. mask_code 와 같은 토큰 규칙을 쓴다 | S2·S5·S8·S9 |
| [2108](vupdate.py#L2108) | `word_parts` | 식별자를 낱말로 쪼갠다(소문자). writeCertVerifLog -> [write, cert, verif, log], WR_EVT_LOG -> [wr, evt, log] | S5 |

<a id="s06"></a>
## M05 규칙 — 규칙 카탈로그와 탐지

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [2141](vupdate.py#L2141) | `_strip_targs` | 한정자 글에서 템플릿 인자와 공백을 뺀다(UI::W<T, X<Y>> -> UI::W) | S2·S8·S9 |
| [2152](vupdate.py#L2152) | `_skip_targs` | code[i] 가 '<' 일 때 짝 '>' 다음 자리(괄호·꺾쇠가 겹쳐도). ';' 를 만나거나 짝이 없으면 -1 | S2·S8·S9 |
| [2184](vupdate.py#L2184) | `_param_close` | code[o] 가 인자 목록의 '(' 일 때 짝 ')' 자리. _paren_close 와 달리 인자 안의 중괄호({} 기본 인자, Foo f = Foo{1})를 짝으로 건너뛴다 | S2·S8·S9 |
| [2211](vupdate.py#L2211) | `_targ_kind` | 클래스 밖 정의의 한정자(qual_raw, 예: CW<T>, CW<int>)가 주 템플릿의 멤버인가 특수화의 것인가 | S2·S8·S9 |
| [2243](vupdate.py#L2243) | `_spec_spans` | 클래스 특수화(전체·부분)의 본문 [('{', '}')]: class CW<int> { … }, struct It<T*> : … { … }. _class_spans 는 이름 뒤에 템플릿 인자가… | S2·S8·S9 |
| [3014](vupdate.py#L3014) | `_rx` | 정규식 컴파일(캐시) | S2·S6·S8·S9 |
| [3020](vupdate.py#L3020) | `std_rank` | C++ 표준 글을 순위 숫자로 | 시작·S0·S2·S8·S9·완료 |
| [3028](vupdate.py#L3028) | `mssql_ver` | DB 글을 SQL Server 판(2008, 2008.5=2008R2, 2012 … 2025)으로 | 시작·S0·S2·S8·S9·완료 |
| [3040](vupdate.py#L3040) | `_mssql_txt` | SQL Server 판 번호를 이름으로 | 시작·S0·S2·S8·S9·완료 |
| [3070](vupdate.py#L3070) | `rule_level` | 규칙의 빌드 영향 단계(0 환경, 1~5) | 시작·S0·S2·S8·S9·완료 |
| [3097](vupdate.py#L3097) | `rule_risk` | 규칙의 리스크 | S9 |
| [3109](vupdate.py#L3109) | `env_scope` | 환경값의 처리 범위. 0.15 모양의 환경값(policy.deprecated_warnings)은 fix -> all, suppress -> build 로 읽는다(내부 시험용) | 시작·S0·S2·S5·S6·S7·S8·S9·완료 |
| [3117](vupdate.py#L3117) | `rule_state` | 규칙이 이 환경값에서 켜지는지와 그 이유 | 시작·S0·S2·S8·S9·완료 |
| [3212](vupdate.py#L3212) | `rule_active` | 규칙이 이 환경에서 켜지는가(rule_state 의 참/거짓) | — (호출 없음) |
| [3216](vupdate.py#L3216) | `rule_when_text` | 규칙의 발동 조건을 한 줄로 적는다(규칙 목록과 보고서용) | 명령 |
| [3253](vupdate.py#L3253) | `rule_det_missing` | 규칙이 등록되지 않은 검출기를 쓰는가(외부 규칙 파일의 detector 이름 오류) | 시작·S0·S2·S8·S9·완료 |
| [3259](vupdate.py#L3259) | `load_rules` | 내장 규칙 + (있으면) 외부 규칙 파일 | 시작 |
| [3495](vupdate.py#L3495) | `run_rule_tests` | 규칙에 붙은 시험 예를 돌린다 | 명령 |
| [3525](vupdate.py#L3525) | `_apply_action` | 규칙 action(rename·sub 등)을 탐지 자리에 적용해 after 만들기 | S2·S8·S9 |
| [3540](vupdate.py#L3540) | `_prev_line` | pos 가 있는 줄의 바로 윗줄(빈 줄은 건너뜀)의 내용 | S2·S8·S9 |
| [3552](vupdate.py#L3552) | `_is_msc_guard` | _MSC_VER 비교 가드인가 | S2·S8·S9 |
| [3560](vupdate.py#L3560) | `_pkg_udl_macros` | 패키지에서 사용자 정의 리터럴 연산자로 선언한 접미사(operator"" _tag)와 #define 한 이름(실행마다 한 번) | S2·S8·S9 |
| [3573](vupdate.py#L3573) | `_det_literal_ident` | 문자열 리터럴 뒤에 붙은 매크로("abc"PFX)에 공백을 넣는다(C++11 부터 붙여 쓰면 리터럴 접미사로 읽는다) | S2·S8·S9 |
| [3613](vupdate.py#L3613) | `_not_fn_algorithm` | code[a:c+1] 의 std::not1(…)/not2(…) 가 표준 알고리즘(not1 은 단항 술어, not2 는 이항 술어를 받는 것) 호출의 인자 하나로 바로 쓰이는가 | S2·S8·S9 |
| [3648](vupdate.py#L3648) | `_unevaluated_ctx` | pos 를 둘러싼 괄호 가운데 미평가 문맥(decltype(…), sizeof(…), noexcept(…), typeid(…) 등)이 있으면 그 이름 | S2·S8·S9 |
| [3681](vupdate.py#L3681) | `_det_auto_storage` | 저장 클래스로 쓴 auto(auto int n = 0;)를 지운다 | S2·S8·S9 |
| [3718](vupdate.py#L3718) | `_det_uncaught_exc` | std::uncaught_exception() -> (std::uncaught_exceptions() > 0) | S2·S8·S9 |
| [3734](vupdate.py#L3734) | `_pkg_local_std` | 패키지에서 std 라는 이름을 새로 정한 곳(클래스·구조체·공용체·열거형·이름공간 별칭) | S2·S8·S9 |
| [3745](vupdate.py#L3745) | `_det_not_fn` | C++17 사용 중단·C++20 제거: std::not1(p), std::not2(p). std::not_fn 으로 바꾸면 인자를 그대로 넘겨(perfect forwarding) const 성… | S2·S8·S9 |
| [3788](vupdate.py#L3788) | `_pkg_user_make_pair` | 패키지가 make_pair 를 (템플릿) 함수로 선언·정의하는가: 'make_pair(' 바로 앞이 형식 이름·'>'·'*'·'&' 인 곳(호출 앞은 =, (, ,, return, ::) | S2·S8·S9 |
| [3804](vupdate.py#L3804) | `_std_name_ok` | 한정하지 않은 name 이 std::name 인가: 이 파일에 using namespace std; 나 using std::name; 이 있고 패키지에 같은 이름의 선언이 없을 때만 | S2·S8·S9 |
| [3813](vupdate.py#L3813) | `_pkg_ns_aliases` | 패키지의 이름공간 별칭: {별칭: {가리키는 이름(공백 없이)}} | S2·S8·S9 |
| [3824](vupdate.py#L3824) | `_std_qual_kind` | 이름 앞 한정자 q 가 std 인가 | S2·S8·S9 |
| [3842](vupdate.py#L3842) | `_det_make_pair_targs` | make_pair 의 명시적 템플릿 인자 | S2·S8·S9 |
| [3891](vupdate.py#L3891) | `_pkg_typedefs` | 패키지의 typedef·using 별칭: {이름: [(파일, 원래 형식 글)]} | S2·S8·S9 |
| [3907](vupdate.py#L3907) | `_type_ptr_kind` | 형식 글 ty 가 포인터인가 | S2·S8·S9 |
| [3934](vupdate.py#L3934) | `_det_make_pair_null` | make_pair 인자의 NULL | S2·S8·S9 |
| [3980](vupdate.py#L3980) | `_pkg_snprintf_ret_used` | 패키지에서 snprintf·vsnprintf 호출의 반환값을 쓰는 곳(없으면 '') | S2·S8·S9 |
| [3998](vupdate.py#L3998) | `_det_snprintf_macro` | #define snprintf _snprintf 를 옛 컴파일러 전용으로 가둔다(VS2015 부터 표준 snprintf 가 있다). _snprintf 는 잘리면 -1 을 돌려주고 끝에 0 을… | S2·S8·S9 |
| [4022](vupdate.py#L4022) | `_det_stdint_typedef` | 탐지: stdint 형식을 직접 typedef 한 곳 | S2·S8·S9 |
| [4044](vupdate.py#L4044) | `_det_narrowing_char_init` | 탐지: char 배열 초기화의 좁히기 변환 | S2·S8·S9 |
| [4062](vupdate.py#L4062) | `_det_guarded_decl` | rule['pattern'] 에 맞는 선언 중 아직 '_MSC_VER' 가드로 감싸지 않은 것 | S2·S8·S9 |
| [4080](vupdate.py#L4080) | `_det_guard_macro` | 이름이 rule['names'] 인 매크로 정의(역슬래시로 이어지는 줄 포함)를 '_MSC_VER < rule[msc_ver]' 가드로 감싼다 | S2·S8·S9 |
| [4101](vupdate.py#L4101) | `winver_for_os` | 대상 OS 이름에서 WINVER 값을 정한다 | 시작·S2·S6·S8·S9 |
| [4112](vupdate.py#L4112) | `_det_winver_old` | WINVER, _WIN32_WINNT 정의 중 0x0501 미만인 것 | S2·S8·S9 |
| [4145](vupdate.py#L4145) | `_det_dyn_except_spec` | 함수 선언 뒤의 throw(형식). 'if (조건) throw (값);' 같은 throw 식은 제외한다 | S2·S8·S9 |
| [4176](vupdate.py#L4176) | `_pp_num` | 전처리 숫자 글을 정수로 | S2·S8·S9 |
| [4180](vupdate.py#L4180) | `_pp_tokens` | #if 식을 낱말로 | S2·S8·S9 |
| [4205](vupdate.py#L4205) | `_pp_eval` | #if 식을 _MSC_VER = msc 로 계산한다(세 값 논리) | S2·S8·S9 |
| [4324](vupdate.py#L4324) | `_msc_outcomes` | 그 VS 의 _MSC_VER 구간(VERSION_MAP 의 msc_ver ~ msc_max)에서 식이 가질 수 있는 결과의 집합(1 참, 0 거짓, None 다른 매크로에 달림) msvc: 대… | S2·S8·S9 |
| [4342](vupdate.py#L4342) | `_msc_txt` | _MSC_VER 값을 VS 이름으로 | S2·S8·S9 |
| [4352](vupdate.py#L4352) | `_msc_range` | _MSC_VER 비교식이 참인 범위 | S2·S8·S9 |
| [4358](vupdate.py#L4358) | `_det_msc_ver_branch` | _MSC_VER 로 가르는 #if/#elif 가운데 원본 VS 와 대상 VS 에서 결과가 다른 것. docs/67 M1 | S2·S8·S9 |
| [4428](vupdate.py#L4428) | `_std_break_on` | 이 (헤더, 이름) 이 이번 판 전환에서 빌드가 깨지는 경우인가(원본이 그 판 앞이고 대상이 그 판 이상) | S2·S8·S9 |
| [4440](vupdate.py#L4440) | `_win_minmax_macro` | 이 파일에서 한정하지 않은 min( max( 가 Windows SDK 의 min·max 매크로일 수 있는가. windows.h 계열·MFC(afx*)·ATL(atl*) 헤더가 이 파일이나 in… | S2·S8·S9 |
| [4463](vupdate.py#L4463) | `_det_std_header_need` | 파일이 표준 이름(std::sort 등)을 쓰는데, 이 파일과 include 로 닿는 패키지 헤더 어디에도 그 표준 헤더가 없다 | S2·S8·S9 |
| [4523](vupdate.py#L4523) | `_incl_seen` | 이 파일과 include 로 닿는 패키지 헤더가 include 하는 헤더 이름(소문자, 경로 없이) | S2·S8·S9 |
| [4541](vupdate.py#L4541) | `_pkg_declared` | names 가운데 패키지(검사 단계 밖에서는 이 파일)에 함수로 선언·정의된 이름 | S2·S8·S9 |
| [4592](vupdate.py#L4592) | `_posix_owners` | 패키지에 있는 POSIX 이름과 같은 이름이 어디에 속하는가 | S2·S8·S9 |
| [4646](vupdate.py#L4646) | `_encl_classes` | pos 의 코드가 속한 클래스 이름들: 감싼 함수 정의의 한정자(Outer::Inner::f 의 Outer, Inner)와 감싼 클래스 본문. bases({클래스: 기반 클래스 집합})를 주면… | S2·S8·S9 |
| [4677](vupdate.py#L4677) | `_det_posix_rename` | 0.16.1 에 더한 POSIX 이름(_NONSTDC_NEW) 호출. mode fix: 바꿀 수 있는 호출(그 이름을 선언하는 CRT 헤더를 include 하고, 패키지에 같은 이름의 선언·정… | S2·S8·S9 |
| [4721](vupdate.py#L4721) | `_det_old_call` | 옛 꼴 호출. mode swprintf: swprintf/vswprintf 의 둘째 인자가 문자열(크기 인자가 없는 옛 꼴), mode wcstok: wcstok 의 인자가 2개 | S2·S8·S9 |
| [4748](vupdate.py#L4748) | `_det_trigraph` | 3문자 조합 | S2·S8·S9 |
| [4781](vupdate.py#L4781) | `_kw_callish_decl` | 'kw(' 꼴인데 키워드가 아니라 함수 이름으로 쓴 곳인가: 앞이 형식 이름(또는 * &)이고, 짝이 되는 ')' 뒤가 '{' 나 ';' 다 | S2·S8·S9 |
| [4803](vupdate.py#L4803) | `_det_keyword_name` | 새 키워드를 이름으로 쓴 곳: 선언(앞이 형식 이름·*·&, 뒤가 ; = ( [ , )) 과 멤버 접근(. -> :: 뒤). docs/67 M4 | S2·S8·S9 |
| [4847](vupdate.py#L4847) | `_det_u8_literal` | u8 접두어가 붙은 문자열(u8"…", u8R"…")과 문자 상수(u8'…'). docs/67 M3 | S2·S8·S9 |
| [4869](vupdate.py#L4869) | `_body_after` | i 에서 지정자(const, override, final, noexcept(…), throw(…))를 건너뛴 다음이 '{' 면 (본문 시작, 끝), 아니면 None | S2·S8·S9 |
| [4886](vupdate.py#L4886) | `_det_throw_in_nothrow` | 예외가 나가면 프로그램이 끝나게 된 함수의 본문에 throw 가 있는 곳. docs/67 M6, M7. mode dtor : 소멸자(VS2015 부터 암시적 noexcept). noexcept… | S2·S8·S9 |
| [4923](vupdate.py#L4923) | `_det_str_replace` | 문자열 리터럴 안의 글을 바꾸는 기계적 규칙. strings 의 group(기본 0)을 repl 로 바꾼다 | S2·S8·S9 |
| [4944](vupdate.py#L4944) | `_det_tech` | 코드가 쓰는 제품(DB 접근 기술, HMI 구성 요소)을 알아내는 탐지 함수 | S2·S8·S9 |
| [5011](vupdate.py#L5011) | `_paren_close` | s[op] 의 여는 괄호와 짝이 되는 닫는 괄호의 위치 | S2·S6·S8·S9 |
| [5030](vupdate.py#L5030) | `_split_top` | s[a:b] 를 맨 바깥의 쉼표에서 나눈다 | S2·S6·S8·S9 |
| [5047](vupdate.py#L5047) | `_c_literals` | text 가 문자열 리터럴(하나, 또는 공백으로 이어 쓴 여럿)이면 그 안의 글을 목록으로 돌려준다 | S2·S5·S6·S8·S9 |
| [5055](vupdate.py#L5055) | `_ch_bytes` | 문자열 상수 안의 글자 하나가 실행 파일에서 차지하는 바이트 수(lo 면 하한, 아니면 상한) | S2·S5·S6·S8·S9 |
| [5073](vupdate.py#L5073) | `_lit_cstr` | 문자열 상수의 글 목록을 C 문자열로 읽을 때의 글(처음 나오는 NUL 글자 \0, \x00 앞까지). "ab\0cd" 는 strcpy 에서 2글자다 | S2·S6·S8·S9 |
| [5096](vupdate.py#L5096) | `_lit_min_len` | 문자열 리터럴이 차지하는 바이트 수의 하한(NUL 제외). fmt 면 printf 형식으로 읽어 출력의 최소 길이를 센다 | S2·S5·S6·S8·S9 |
| [5146](vupdate.py#L5146) | `_lit_max_len` | 문자열 리터럴이 쓸 수 있는 바이트 수의 상한(NUL 제외). fmt 면 printf 형식으로 읽어 출력의 최대 길이를 센다 | S2·S6·S8·S9 |
| [5239](vupdate.py#L5239) | `_arg_clean` | 판정에 쓰는 인자 글: 줄 끝 역슬래시 이음을 붙이고 주석을 지운다(문자열과 글자 상수 안은 그대로) | S2·S6·S8·S9 |
| [5266](vupdate.py#L5266) | `_str_macro_bytes` | #define NAME "글" 의 바이트(+NUL) | S2·S6·S8·S9 |
| [5300](vupdate.py#L5300) | `_expr_scan` | 식 글 a 를 훑으며 (자리, 글자, 괄호 깊이)를 낸다 | S2·S6·S8·S9 |
| [5322](vupdate.py#L5322) | `_unparen` | 식 전체를 감싼 바깥 괄호를 벗긴다: ("abc") -> "abc", ((x)) -> x | S2·S6·S8·S9 |
| [5333](vupdate.py#L5333) | `_tern_parts` | 조건식 c ? x : y 의 (x, y) 글 | S2·S6·S8·S9 |
| [5354](vupdate.py#L5354) | `_scrt_need` | 보안 CRT 호출이 목적지에 쓸 바이트 수(NUL 제외)의 (하한, 상한, 상한을 모르는 까닭). name 은 옛 이름이나 _s 이름. arg_texts 는 목적지 다음의 인자 글(크기 인자는… | S2·S6·S8·S9 |
| [5431](vupdate.py#L5431) | `_scrt_cur_len` | pos 의 strcat 앞에서 지역 char 배열 dest 에 든 글의 길이 | S2·S6·S8·S9 |
| [5544](vupdate.py#L5544) | `_scrt_overlap` | 보안 CRT 호출의 목적지 버퍼가 원본 인자에도 포인터로 들어가는가(strcpy(s, s + 1), sprintf(s, "%s", s), strcat(s, s)) | S2·S6·S8·S9 |
| [5571](vupdate.py#L5571) | `_scrt_init_bytes` | 크기를 적지 않은 지역 char 배열(char a[] = "글";)의 바이트 | S2·S6·S8·S9 |
| [5599](vupdate.py#L5599) | `_scrt_args` | 호출 m 의 (함수 이름, 인자 범위 목록) | S2·S8·S9 |
| [5608](vupdate.py#L5608) | `_is_plain_stmt` | pos 에서 시작하는 호출이 문장의 처음에 있는가(반환값을 쓰지 않는다). if (..), else, for (..), while (..), do, case 값:, 이름표: 뒤는 문장의 처음으… | S2·S6·S8·S9 |
| [5642](vupdate.py#L5642) | `_scrt_undefs` | 패키지에서 #undef 한 이름의 집합(한 번 만든다). #undef 뒤에 다시 정의한 이름은 쓰는 자리의 값을 정할 수 없다 | S2·S6·S8·S9 |
| [5658](vupdate.py#L5658) | `_scrt_name_value` | 배열 크기 식에 나온 이름 하나의 정수 값(확실할 때만) | S2·S6·S8·S9 |
| [5701](vupdate.py#L5701) | `_scrt_cached_value` | _scrt_name_value 의 실행별 캐시(순환을 따라가는 중의 결과는 담지 않는다) | S2·S6·S8·S9 |
| [5712](vupdate.py#L5712) | `_scrt_values` | 배열 크기 식에 나온 이름의 값을 찾는다 | S2·S6·S8·S9 |
| [5725](vupdate.py#L5725) | `_scrt_raw_re` | 버퍼를 바이트 단위로 쓰는 함수의 호출을 찾는 정규식 | S2·S6·S8·S9 |
| [5743](vupdate.py#L5743) | `_scrt_size` | 배열 선언의 크기 식을 정수로 만든다 | S2·S6·S8·S9 |
| [5774](vupdate.py#L5774) | `_scrt_site` | 보안 CRT 경고에 걸린 호출 하나(m)를 기계적으로 바꿀 수 있는지 판정한다 | S2·S8·S9 |
| [5857](vupdate.py#L5857) | `_fix_level_need` | 추적 종류 cat 을 따라가는 가장 낮은 --fix-level | S6·S9 |
| [5862](vupdate.py#L5862) | `_scrt_site_judge` | 2단계 규칙의 목적지가 지역 char 1차원 배열이 아닐 때, 받는 쪽 검사(_scrt_judge)와 같은 판정으로 증명되는지 본다 | S2·S8·S9 |
| [5895](vupdate.py#L5895) | `_name_decl_use` | st[s:e] 의 이름이 그 이름을 새로 정하는(가리는) 자리인지 | S2·S6·S8·S9 |
| [5973](vupdate.py#L5973) | `_pkg_fmacros_of` | 문서들에서 #define 한 함수 꼴 매크로 이름(#define NAME( …) | S2·S8·S9 |
| [5981](vupdate.py#L5981) | `_pkg_crt_redefs` | 패키지에서 C 이름을 다시 정한 곳: {이름: [(파일, 사유)]} | S2·S8·S9 |
| [6004](vupdate.py#L6004) | `_crt_visible` | 파일 rel 의 선언이 doc 에서 보일 수 있는가: 같은 파일, 헤더(include 를 다 풀지 못할 수 있어 모든 헤더), include 로 닿는 파일 | S2·S8·S9 |
| [6017](vupdate.py#L6017) | `_crt_target_unsure` | 이 파일의 호출 name(…) 이 CRT 함수인지 확실하지 않은 사유('' 면 확실) | S2·S8·S9 |
| [6043](vupdate.py#L6043) | `_det_scrt_local` | 지역 char 배열에 쓰는 strcpy / strcat / sprintf 호출을 찾아 보안 CRT 함수로 바꾸는 수정을 만든다 | S2·S8·S9 |
| [6112](vupdate.py#L6112) | `_det_crt_rest` | 보안 CRT 경고(C4996)에 걸린 호출 전부 | S2·S8·S9 |
| [6139](vupdate.py#L6139) | `_det_scrt_w` | R-T3-CRT-SECURE-W: 보안 CRT 경고가 남는 호출(수동 검토 목록). 2단계 규칙(R-T2-CRT-SECURE-LOCAL)이 켜져 있으면 그것이 바꾸는 호출은 뺀다 | S2·S8·S9 |
| [6156](vupdate.py#L6156) | `_scrt_small_note` | 원래 코드의 넘침이 의심되는 줄의 보류 글(2단계 규칙과 3단계 탐지가 같은 글을 쓴다) | S2·S8·S9 |
| [6164](vupdate.py#L6164) | `_scrt_overlap_note` | 목적지가 원본 인자에도 들어가는 줄의 보류 글 | S2·S8·S9 |
| [6170](vupdate.py#L6170) | `_crt_rest_hold` | 남은 보안 CRT 경고 줄 가운데 길이 때문에 바꿀 수 없음을 이미 아는 줄. sLLM 에 보내지 않고 보류로 남긴다 | S2·S8·S9 |
| [6199](vupdate.py#L6199) | `_det_windowlong` | SetWindowLong/GetWindowLong(·ClassLong) 계열 호출 | S2·S8·S9 |
| [6214](vupdate.py#L6214) | `_det_winsock_rest` | 사용 중단된 Winsock 주소 변환 함수(inet_addr, inet_ntoa) | S2·S8·S9 |
| [6230](vupdate.py#L6230) | `_det_pow_int` | pow(2, n) 처럼 첫 인자가 정수 상수(접미사 없음)인 호출: 2 -> 2.0 | S2·S8·S9 |
| [6258](vupdate.py#L6258) | `_det_abs_double` | abs() 에 실수(float, double 로 선언한 이름이나 소수점이 있는 상수)를 넘기는 호출 | S2·S8·S9 |
| [6285](vupdate.py#L6285) | `_pkg_docs` | 패키지의 소스 문서들(검사 단계 밖에서는 이 파일만) | S2·S8·S9 |
| [6299](vupdate.py#L6299) | 클래스 `_PkgDocs` | 패키지의 소스 문서를 한 번에 하나씩 읽어 주는 묶음 | S2·S8·S9 |
| [6318](vupdate.py#L6318) | `_pkg_key` | 패키지 캐시의 열쇠 | S2·S8·S9 |
| [6334](vupdate.py#L6334) | `_pkg_cached` | 패키지 전체에서 한 번만 모으는 값(실행마다 캐시) | S2·S8·S9 |
| [6346](vupdate.py#L6346) | `_struct_bodies` | struct/class 이름과 본문({} 안) 목록 | S2·S8·S9 |
| [6357](vupdate.py#L6357) | `_brace_close` | code[o] 가 '{' 일 때 짝이 되는 '}' 의 위치(없으면 -1) | S2·S8·S9 |
| [6371](vupdate.py#L6371) | `_det_time_t_struct_io` | time_t 멤버가 있는 구조체를 sizeof 로 통째로 파일·통신·메모리에 쓰고 읽는 곳 | S2·S8·S9 |
| [6389](vupdate.py#L6389) | `_det_mfc_on_message` | ON_MESSAGE, ON_REGISTERED_MESSAGE, ON_THREAD_MESSAGE 에 이은 처리 함수의 선언이 LRESULT f(WPARAM, LPARAM) 꼴이 아닌 곳 (VS2… | S2·S8·S9 |
| [6413](vupdate.py#L6413) | `_det_opeq_nonconst` | C++20: const 가 없는 멤버 operator==(인자 하나) | S2·S8·S9 |
| [6437](vupdate.py#L6437) | `_det_cxx20_aggregate` | C++20: 생성자를 사용자가 선언한(= default, = delete 라도) 구조체는 집합체가 아니다 | S2·S8·S9 |
| [6467](vupdate.py#L6467) | `_det_ptr_trunc_var` | x64: 이 파일에서 포인터로 선언한 변수·인자를 32비트 정수로 캐스팅하는 곳 | S2·S8·S9 |
| [6493](vupdate.py#L6493) | `_ptr_trunc_hits` | 블록 안에서 그 이름들을 32비트 정수로 캐스팅하는 곳 | S2·S8·S9 |
| [6511](vupdate.py#L6511) | `_det_printf_size` | x64: printf 계열의 %d, %u, %x, %ld 에 크기 값(sizeof, strlen, .size() 등. size_t 64비트)이나 포인터를 넘기는 곳. %Iu / %zu, 포인터… | S2·S8·S9 |
| [6548](vupdate.py#L6548) | `_det_dyn_except_remove` | C++17: 함수 선언·정의 뒤의 throw(형식) 를 지운다(MSVC 는 이 지정을 무시해 왔다 | S2·S8·S9 |
| [6594](vupdate.py#L6594) | `_param_adjust_unsure` | 형식 글 a 를 함수 매개변수로 쓸 때 조정(맨 바깥 const·volatile 제거, 배열·함수 -> 포인터)이 일어나지 않음을 증명하지 못한 사유('' 면 증명) | S2·S8·S9 |
| [6635](vupdate.py#L6635) | `_pkg_class_names` | 패키지에서 정의한 클래스·구조체·공용체·열거형 이름(본문 { 가 있는 것) | S2·S8·S9 |
| [6645](vupdate.py#L6645) | `_det_result_of` | C++17 사용 중단, C++20 제거: std::result_of<F(A, B)> -> std::invoke_result<F, A, B> (result_of_t 도) | S2·S8·S9 |
| [6689](vupdate.py#L6689) | `_top_level` | 본문에서 중괄호 안(중첩 클래스, 함수 본문)을 공백으로 지운 글(그 클래스의 직접 멤버만 남는다) | S2·S8·S9 |
| [6704](vupdate.py#L6704) | `_iter_name_used` | 글이 std::iterator 에서 물려받은 이름(iterator)이나 std::iterator 를 쓰는가 | S2·S8·S9 |
| [6726](vupdate.py#L6726) | `_iter_blank_bases` | 기반 목록의 std::iterator<…>(class X : public std::iterator<…>)와 전처리 줄을 지운 글 | S2·S8·S9 |
| [6743](vupdate.py#L6743) | `_iter_qual_iterator` | 글 t 에서 클래스 이름(또는 별칭, alt) 뒤에 공백·템플릿 인자(람다·중괄호 식 포함)를 건너 '::' 로 이어지는 한정 이름에 iterator 가 있으면(I::iterator, I<…>… | S2·S8·S9 |
| [6775](vupdate.py#L6775) | `_iter_qual_unsure` | 글 t 에서 클래스 이름(alt)…:: 멤버(…) 꼴을 풀어, 한정자·멤버 이름·인자 목록·정의의 뒤를 다 풀지 못한 곳이 있으면 그 사유 | S2·S8·S9 |
| [6833](vupdate.py#L6833) | `_iter_index` | 패키지 전체에서 std::iterator 상속에 기대는 곳(실행마다 한 번 모음) | S2·S8·S9 |
| [6908](vupdate.py#L6908) | `_iter_used_elsewhere` | std::iterator 를 상속한 클래스 cls 의 기반 형식에 기대는 곳이 있는가(패키지 전체) | S2·S8·S9 |
| [6920](vupdate.py#L6920) | `_det_iterator_base` | C++17 사용 중단(STL4015): std::iterator 를 상속한 클래스(그것만 상속할 때)를 형식 정의 5줄로 바꾼다 | S2·S8·S9 |
| [7022](vupdate.py#L7022) | `_split_str` | 글을 맨 바깥의 쉼표에서 나눈 조각 목록 | S2·S8·S9 |
| [7027](vupdate.py#L7027) | `_hits_overlap` | 탐지가 주어진 범위들과 겹치는가 | S2·S8·S9 |
| [7031](vupdate.py#L7031) | `_rule_if_active` | 이번 실행에서 켜진 규칙이면 그 규칙(헤더 전처리가 고친 사본 포함), 아니면 None | S2·S8·S9 |
| [7041](vupdate.py#L7041) | `_minus_fixed` | 규칙의 'minus' 에 적은 고치는 규칙이 켜져 있으면, 그 규칙이 바꾸는 곳과 겹치는 탐지를 뺀다(수동 검토 목록에 고친 곳이 남지 않게) | S2·S8·S9 |
| [7067](vupdate.py#L7067) | `_class_spans` | 클래스 정의: [(이름, 기반 클래스 이름들, 본문 시작 '{', 본문 끝 '}')] | S2·S8·S9 |
| [7079](vupdate.py#L7079) | `_scope_spans` | 이름공간과 클래스의 범위: [(종류, 이름, '{', '}')] | S2·S8·S9 |
| [7092](vupdate.py#L7092) | `_scope_at` | pos 를 감싼 이름공간·클래스 이름(바깥부터) | S2·S8·S9 |
| [7097](vupdate.py#L7097) | `_qual_candidates` | scope 안에서 쓴 이름 name 이 가리킬 수 있는 정규화된 이름들(안쪽 범위부터) | S2·S8·S9 |
| [7105](vupdate.py#L7105) | `_mfc_classes` | 패키지에서 MFC 기반 클래스(CWnd 등)를 직접 또는 거쳐 상속했거나 메시지 맵(afx_msg, DECLARE_MESSAGE_MAP)을 가진 클래스 | S2·S8·S9 |
| [7143](vupdate.py#L7143) | `_mfc_resolve` | pos 에서 쓴 클래스 이름 written 을 정규화된 이름으로 풀어 MFC 인가 | S2·S8·S9 |
| [7163](vupdate.py#L7163) | `_def_scan` | code[k] 가 인자 목록의 닫는 ')' 일 때, 그 뒤를 읽어 함수 정의인지 가린다 | S2·S8·S9 |
| [7306](vupdate.py#L7306) | `_def_body_open` | code[k] 가 인자 목록의 닫는 ')' 일 때, 함수 정의면 본문의 '{' 자리, 아니면 -1. _def_scan 으로(정의로 보이면 unsure 도) | — (호출 없음) |
| [7312](vupdate.py#L7312) | `_def_body_spans` | 함수 정의의 본문들(catch 본문, 초기화 목록 포함) | — (호출 없음) |
| [7324](vupdate.py#L7324) | `_mfc_resolve_q` | pos 에서 쓴 클래스 이름 written 이 가리키는 패키지 클래스의 정규화된 이름 | S2·S8·S9 |
| [7344](vupdate.py#L7344) | `_mfc_arity` | name_at 의 함수 이름 뒤 인자 목록의 인자들(글) | S2·S8·S9 |
| [7353](vupdate.py#L7353) | `_mfc_handler_sig` | 메시지 처리 함수의 꼴인가. head: 문장 앞에서 이름 앞까지의 글(반환형이 든 곳) | S2·S8·S9 |
| [7371](vupdate.py#L7371) | `_mfc_sites` | 패키지 전체의 처리 함수 name 의 선언·정의 자리(실행마다 한 번 모음) | S2·S8·S9 |
| [7435](vupdate.py#L7435) | `_mfc_static_decl` | 클래스 cls 의 본문에 name 의 static 선언(인자 수가 같은 것)이 있는가 | S2·S8·S9 |
| [7444](vupdate.py#L7444) | `_mfc_pair_ok` | 클래스 cls 의 처리 함수 name 의 선언(클래스 본문)과 정의(Class::name)를 패키지에서 모두 찾아, 모두 규칙의 꼴(pats)에 걸리고 정의의 'Class::' 를 cls 로… | S2·S8·S9 |
| [7486](vupdate.py#L7486) | `_det_mfc_sig` | MFC 처리 함수의 시그니처 변경(OnNcHitTest, OnTimer, OnActivateApp) | S2·S8·S9 |
| [7549](vupdate.py#L7549) | `_lib_vs` | _MSC_VER 네 자리 -> VS 제품 연도 | S1 |
| [7577](vupdate.py#L7577) | `_msvc_dead_spans` | MSVC(cl)로 컴파일하면 확실히 빠지는 전처리 분기의 글 범위 [(시작, 끝)]. #ifdef __unix, #if defined(__GNUC__), #ifndef _WIN32, #ifnd… | S2·S8·S9 |
| [7630](vupdate.py#L7630) | `_win_test` | 조건이 Windows 플랫폼을 시험하는가: 'pos'(Windows 일 때 참), 'neg'(Windows 가 아닐 때 참), ''(시험하지 않음). defined(_WIN32), #ifdef… | S2·S8·S9 |
| [7655](vupdate.py#L7655) | `_platform_branch_spans` | Windows 가 아닌 플랫폼을 위한 분기로 보이는 범위 [(시작, 끝, 사유)]. #if/#elif/#else 사슬에서 ① 그 분기의 조건이 Windows 가 아님을 시험하거나(#ifndef… | S2·S8·S9 |
| [7705](vupdate.py#L7705) | `_drop_dead_fixes` | MSVC 로 컴파일하지 않는 분기(#ifdef __unix 등) 안의 자동 수정은 하지 않는다 | S2·S8·S9 |
| [7728](vupdate.py#L7728) | `rule_hits` | 규칙 하나를 파일 하나에 적용한 결과 | S2·S8·S9 |
| [7734](vupdate.py#L7734) | `_rule_hits_raw` | 규칙 하나의 탐지(검출기·정규식·action) 원본 결과 | S2·S8·S9 |
| [7946](vupdate.py#L7946) | `_db_llm_rules` | DB 의 sLLM 규칙과 그 수동 짝. --compat-llm 3 이면 sLLM 에(지침), 그보다 낮으면 수동 목록에 올린다 | 적재 시 |
| [7977](vupdate.py#L7977) | `_scope_twins` | 범위 단계별 쌍둥이 규칙 만들기 | 적재 시 |
| [8001](vupdate.py#L8001) | `coverage_rows` | 커버리지 표를 줄 목록으로 만든다 | 명령 |
| [8018](vupdate.py#L8018) | `coverage_summary` | 처리 방식별 건수 | S9 |

<a id="s07"></a>
## M06 sLLM연결 — 토큰 추정과 보정, HTTP 호출, 오류 분류

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [8044](vupdate.py#L8044) | `est_tokens` | 토큰 수 추정(보정 전) | S6 |
| [8050](vupdate.py#L8050) | `count_tokens` | 프롬프트 크기 판단에 쓰는 토큰 수 | S6 |
| [8056](vupdate.py#L8056) | `overhead_tokens` | 요청마다 py 가 보낸 본문 말고 더 드는 입력 토큰(서버가 덧붙이는 공통 프롬프트, 대화 틀) | S6 |
| [8062](vupdate.py#L8062) | `fits_limit` | 입력이 need 토큰(count_tokens 값)인 요청이 한도 안에 드는가 | S6 |
| [8067](vupdate.py#L8067) | `_refit_tokens` | 모아 둔 표본으로 (비율, 고정분)을 다시 구한다 | S6 |
| [8094](vupdate.py#L8094) | `learn_tokens` | 서버가 알려 준 실제 입력 토큰 수(actual)로 추정식을 보정한다 | S6 |
| [8122](vupdate.py#L8122) | `classify_llm_error` | 오류 응답을 분류한다 | S5·S6·완료 |
| [8142](vupdate.py#L8142) | `_llm_headers` | sLLM HTTP 요청 머리 | S5·S6·완료 |
| [8175](vupdate.py#L8175) | `llm_probe` | 서버에 모델 목록을 물어 토큰 한도를 받아 온다(vLLM 은 /models 응답에 max_model_len 을 준다) | S6 |
| [8200](vupdate.py#L8200) | `llm_connect_state` | sLLM 접속 점검 | 완료 |
| [8256](vupdate.py#L8256) | `llm_connect_check` | sLLM 에 실제로 닿고 생성하는지 짧게 확인한다 | — (호출 없음) |
| [8263](vupdate.py#L8263) | `llm_chat` | sLLM 한 번 호출 | S5·S6·완료 |
| [8327](vupdate.py#L8327) | `_trace_llm` | C20: sLLM 호출 한 번. q 는 물음의 지문(작업 판정 줄 C22 의 q 와 같다) | S5·S6·완료 |

<a id="s08"></a>
## M07 컴파일 — Visual Studio 찾기, cl /Zs 호출

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [8353](vupdate.py#L8353) | `_ver_key` | '10.0.19041.0' 같은 판 이름을 견줄 수 있는 값으로 | S0 |
| [8358](vupdate.py#L8358) | `resolve_sdk` | 직접 지정한 Windows SDK 폴더에서 헤더 폴더들을 찾는다(--sdk-path 또는 환경변수 VUPDATE_SDK_PATH) | S0 |
| [8398](vupdate.py#L8398) | `find_tools` | 컴파일러, Windows SDK, MFC 의 설치 여부를 파일 존재로 확인한다 | S0 |
| [8469](vupdate.py#L8469) | `get_vs_env` | 컴파일러를 부를 때 쓸 환경변수 | S0·S1·S2·S6·S8·S9 |
| [8512](vupdate.py#L8512) | `run_cl_syntax` | cl /Zs 로 파일 하나를 검사한다 | S0·S2·S6·S8·S9 |
| [8553](vupdate.py#L8553) | `_xml_unent` | XML 속성 값의 문자 참조를 푼다(&quot; &amp; &lt; &gt; &apos; &#10; &#x0D;) | S1 |
| [8560](vupdate.py#L8560) | `_xml_attrs` | 속성 글에서 {이름: 문자 참조를 푼 값} | S1 |
| [8570](vupdate.py#L8570) | `parse_vcproj` | VS2008 .vcproj 에서 구성별 설정과 소스 목록을 뽑는다(정규식 기반) | S1 |
| [8619](vupdate.py#L8619) | `_vcx_tag` | vcxproj XML 태그 이름(이름공간 제거) | S1 |
| [8626](vupdate.py#L8626) | `parse_vcxproj` | VS2010 이후의 .vcxproj 에서 구성별 설정과 소스 목록을 뽑는다(정규식 기반) | S1 |
| [8720](vupdate.py#L8720) | `_decode_text` | 속성 시트 같은 글 파일의 바이트를 글로(utf-8, utf-16, cp949 순서) | S1·S2·S6·S8·S9 |
| [8726](vupdate.py#L8726) | `_read_any` | 패키지 기준 경로(패키지 밖이면 | S1·S2·S6·S8·S9 |
| [8741](vupdate.py#L8741) | `_inc_expand` | include 폴더 글 하나를 패키지 기준 폴더(들)로 푼다 | S1 |
| [8778](vupdate.py#L8778) | `_read_sheet` | 속성 시트(.vsprops, .props) 하나의 include 폴더 글과 사용자 매크로 | S1 |
| [8817](vupdate.py#L8817) | `_sheet_props` | 속성 시트 하나(가져오는 시트 포함)의 구조체 정렬(/Zp)과 포함 디렉터리(IncludePath) | S1 |
| [8875](vupdate.py#L8875) | `_include_path_eval` | IncludePath 값을 차례대로 평가한다 | S1 |
| [8896](vupdate.py#L8896) | `_sheet_cands` | 속성 시트를 가리키는 글(ref)의 패키지 기준 경로 후보(first_dir 기준 먼저) | S1 |
| [8910](vupdate.py#L8910) | `_sln_dirs` | 프로젝트 파일(소문자 패키지 기준 경로) -> 그 프로젝트를 싣는 .sln 의 폴더 목록 | S1 |
| [8927](vupdate.py#L8927) | `resolve_project_includes` | 프로젝트마다 구성의 include 폴더를 패키지 기준 폴더(inc_rel)와 패키지 밖의 절대 폴더(inc_abs)로 푼다 | S1 |
| [8972](vupdate.py#L8972) | `_cfg_sheet_props` | 구성 c 의 구조체 정렬(zp_eff, zp_src)과 IncludePath 폴더(ip_rel, ip_abs)를 정한다 | S1 |
| [9017](vupdate.py#L9017) | `_cfg_plat` | 구성 이름(Release\|x64)의 플랫폼 부분(소문자) | S1·S2·S6·S8·S9 |
| [9023](vupdate.py#L9023) | `pick_config` | 검사에 쓸 구성 하나를 고른다(Release\|Win32 우선). platform(--platform x64 / x86): 그 플랫폼의 구성(Release -> Debug -> 그 플랫폼의 아… | S1·S2·S6·S8·S9 |
| [9044](vupdate.py#L9044) | `config_guess_note` | 요청 플랫폼의 구성이 없어 다른 플랫폼의 구성으로 검사할 때의 설명('' 면 맞는 구성) | S2·S6·S8·S9 |
| [9052](vupdate.py#L9052) | `config_arch` | 컴파일러의 대상 아키텍처. --platform x64/x86 이면 그것, keep 이면 고른 구성의 플랫폼(x64 구성만 있으면 x64) | S2·S6·S8·S9 |
| [9080](vupdate.py#L9080) | `_project_checks_more` | D안: 없어진 옵션(/Gm, /YX, /Op, /G5 …, 링커 /OPT:NOWIN98), 출력 파일 이름이 프로젝트 이름과 다름(MSB8012), 빌드 이벤트의 $(InputName) 등,… | S1 |
| [9119](vupdate.py#L9119) | `_target_rt_vs` | 대상 VS 의 런타임 판(2015 이상은 하나: 2015) | S1 |
| [9124](vupdate.py#L9124) | `redist_checks` | 패키지 안의 옛 Visual C++ 재배포 파일과 그것을 부르는 설치 스크립트 | S1 |
| [9167](vupdate.py#L9167) | `_dumpbin_run` | dumpbin 한 번(같은 개발자 환경) | S1 |
| [9188](vupdate.py#L9188) | `lib_facts` | dumpbin /directives, /symbols 의 출력에서 .lib 의 성질을 읽는다 | S1 |
| [9232](vupdate.py#L9232) | `_lib_users` | 패키지의 .lib 경로(소문자) -> 그것을 링크하는 (프로젝트, 구성) | S1 |
| [9314](vupdate.py#L9314) | `lib_checks` | C안: 패키지의 미리 빌드된 .lib 를 dumpbin 으로 본다(Windows, 개발자 환경) | S1 |
| [9403](vupdate.py#L9403) | `project_checks` | 프로젝트 파일(.vcproj)의 설정 가운데 버전 전환에서 문제가 되는 것을 찾는다(소스가 아니라 설정의 문제). env: 환경값 | S1 |
| [9452](vupdate.py#L9452) | `cl_flags_for` | 프로젝트 구성에서 cl 옵션을 만든다 | S2·S6·S8·S9 |

<a id="s09"></a>
## 실행 문맥 — 단계 함수들이 공유하는 값 묶음

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [9536](vupdate.py#L9536) | 클래스 `Ctx` | 실행 한 번의 문맥 | 시작 |
| [9572](vupdate.py#L9572) | `get_doc` | 스냅샷의 파일을 읽어 분석한 Doc | 공통 |

<a id="s10"></a>
## S0 준비 — 환경 점검과 원본 스냅샷

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [9595](vupdate.py#L9595) | `smoke_test_compiler` | 03_확인사항 4.4: math.h 를 쓰는 두 줄짜리 소스를 실제로 검사해 본다 | S0 |
| [9617](vupdate.py#L9617) | `cl_banner` | cl 을 인자 없이 실행해 판 줄(Microsoft (R) C/C++ Optimizing Compiler Version 19.44.35207 …)을 얻는다 | S0 |
| [9632](vupdate.py#L9632) | `detect_msvc` | 컴파일러가 있으면 그 판(19.xx -> MSVC 14.xx)을 읽어 환경값에 넣는다 | S0 |
| [9655](vupdate.py#L9655) | `decide_grade` | 환경 등급 | S0 |
| [9694](vupdate.py#L9694) | `_bk_date_ok` | 숫자 6자리(YYMMDD)나 8자리 이상(YYYYMMDD...)이 날짜로 읽히는가 | S0 |
| [9701](vupdate.py#L9701) | `_bk_date4_ok` | 숫자 4자리가 연도(1990~2099)나 월일(MMDD)로 읽히는가 | S0 |
| [9711](vupdate.py#L9711) | `_bk_norm` | 견줄 꼴: 소문자, 공백·'_'·'-' 를 뺀다 | S0 |
| [9716](vupdate.py#L9716) | `_bk_sib_norm` | 같은 폴더 이름들의 견줄 꼴 -> 원래 이름(소문자) | S0 |
| [9731](vupdate.py#L9731) | `_bk_strips` | 이름 끝(또는 이름 안)의 약한 표시를 하나 뗀 이름들: [(남은 이름, 뗀 표시, 이것만으로 백업 표시가 되는가)] | S0 |
| [9762](vupdate.py#L9762) | `_bk_chain` | 약한 표시를 차례로 떼어(최대 4번) 같은 폴더의 이름과 견준다 | S0 |
| [9784](vupdate.py#L9784) | `_bk_safe_rel` | 풀리지 않는 바이트가 든 경로(리눅스에서 다른 인코딩의 파일 이름)를 읽을 수 있는 글로: 바이트를 CP949 로 풀고 안 되면 대체 문자 | S0 |
| [9796](vupdate.py#L9796) | `backup_reason` | 이름이 백업으로 보이면 그 까닭을, 아니면 빈 글을 돌려준다 | S0 |
| [9832](vupdate.py#L9832) | `_bk_project_refs` | 프로젝트 파일(또는 솔루션)이 참조하는 파일의 경로들(패키지 기준, 소문자) | S0 |
| [9850](vupdate.py#L9850) | `_bk_write_report` | 백업으로 보여 뺀 것의 목록을 out/backup_excluded.md 에 쓴다 | S0 |
| [9880](vupdate.py#L9880) | `_strip_angles` | 맨 안쪽부터 <…> 를 지운다(템플릿 인자) | S0 |
| [9890](vupdate.py#L9890) | `_deprecated_decl_name` | 사용 중단 표시가 붙은 선언의 이름. before: 표시 앞의 글, decl: 표시 뒤부터 ';' 또는 '{' 앞까지(표시를 지운 글). - 클래스 머리(struct [[deprecated]]… | S0 |
| [9926](vupdate.py#L9926) | `parse_deprecations` | 전처리한 글에서 사용 중단 표시(__declspec(deprecated("…")), [[deprecated("…")]])가 붙은 이름을 모은다(docs/69 와 같은 방법) | S0 |
| [9952](vupdate.py#L9952) | `_depscan_supported` | 헤더 전처리를 할 수 있는 환경인가(시험이 바꿔 끼운다) | S0 |
| [9957](vupdate.py#L9957) | `_depscan_run` | cl /E 한 번 | S0 |
| [9964](vupdate.py#L9964) | `_depscan_tu` | 헤더 묶음을 전처리한다 | S0 |
| [9991](vupdate.py#L9991) | `_depscan_apply` | 헤더 전처리로 모은 이름의 탐지 패턴(pats: 규칙 ID -> 덧붙일 패턴)을 규칙 사전에 넣는다 | S0·완료 |
| [10008](vupdate.py#L10008) | `scan_deprecations` | 안 B(docs/69): 이 PC 의 컴파일러로 CRT·SDK 헤더를 전처리(cl /E)해 사용 중단 표시를 모으고, 내장 목록에 없는 이름을 설정 안내 규칙(R-T0-CRT-SECURE, R… | S0 |
| [10087](vupdate.py#L10087) | `s0_prepare` | S0 준비: 도구 찾기·시험 컴파일·등급·스냅샷 | **S0** |

<a id="s11"></a>
## S1 인벤토리 — 파일 조사

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [10285](vupdate.py#L10285) | `classify_headers` | include 된 헤더를 출처별로 나눈다(03_확인사항 4.7) | S1 |
| [10321](vupdate.py#L10321) | `write_preflight_report` | 환경 점검 보고서. 03_확인사항.md 의 4절(확인 절차)과 5.3(대체 수단)을 자동으로 채운 것이다 | S1 |
| [10395](vupdate.py#L10395) | `s1_inventory` | S1 인벤토리: 인코딩·함수·include·프로젝트 조사 | **S1** |

<a id="s12"></a>
## S2 탐지 — 규칙 스캔

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [10538](vupdate.py#L10538) | `_pkg_rel` | 진단의 파일 경로를 패키지 기준 경로(패키지에 있는 대소문자 그대로)로 | S2 |
| [10548](vupdate.py#L10548) | `_diag_msg_key` | 진단 메시지를 견줄 꼴로(공백 정리) | S2·S9 |
| [10553](vupdate.py#L10553) | `hold_evidence_rounds` | 근거 부족(HOLD) 답에 근거를 찾아 다시 묻는 횟수 | S6·S9 |
| [10564](vupdate.py#L10564) | `build_error_files_limit` | 원본 컴파일 오류를 모으는 번역 단위 수의 상한 | S2·S9 |
| [10579](vupdate.py#L10579) | `_build_type_defs` | 형식 이름 name 의 정의가 패키지 어디에 있는가 | S2 |
| [10601](vupdate.py#L10601) | `_build_cascade` | 번역 단위 tu 의 진단(나온 차례대로)에서 선행 타입 오류(C2061 '형식')와 그 뒤의 후속 진단을 묶는다 | S2 |
| [10688](vupdate.py#L10688) | `build_error_scan` | B안: 원본 번역 단위를 대상 설정으로 컴파일해(cl /Zs) 오류를 모은다(--compat-llm 3 이고 컴파일러가 있을 때, R-T3-BUILD-ERR 이 켜졌을 때) | S2 |
| [10835](vupdate.py#L10835) | `_dup_body_check` | C2084(함수에 이미 본문이 있음)가 '헤더의 인라인 정의 + .cpp 의 정의' 로 같은 함수인지 확인한다 | S2 |
| [10906](vupdate.py#L10906) | `build_error_recheck` | R-T3-BUILD-ERR 로 고친 것을 결과본(work/merged)으로 다시 컴파일해 같은 오류가 남았는지 본다 | S9 |
| [11131](vupdate.py#L11131) | `_be_adopt_unverified` | 오류 줄을 직접 고치지 않은 수정이 맡은 컴파일 오류 이슈(ids) 가운데 '고침'으로 적힌 것을 수동 검토로 돌린다 | S9 |
| [11147](vupdate.py#L11147) | `build_error_gone_recheck` | 컴파일 오류 이슈 가운데 'sLLM 이 그 줄을 고치지 않아' 수동 검토로 남은 것을 결과본으로 다시 컴파일해 본다 | S9 |
| [11243](vupdate.py#L11243) | `_revert_ineffective` | 고친 뒤에도 같은 오류가 같은 자리에 남은 이슈(sure_ids)만 고친 수정을 되돌린다 | S9 |
| [11310](vupdate.py#L11310) | `_orig_to_merged_ranges` | 원본(패키지)의 줄 번호 -> 결과본(work/merged)에서 그 줄이 된 줄들의 집합(1부터) | S9 |
| [11329](vupdate.py#L11329) | `_line_map_sets` | 줄 목록 a(원본) -> b(결과본)의 대응 | S6·S8·S9 |
| [11353](vupdate.py#L11353) | `_recheck_by_location` | 고친 뒤 남은 진단(remain: 이 번역 단위의 같은 (파일, 코드))을 원본 자리로 되짚는다 | S9 |
| [11400](vupdate.py#L11400) | `_pkg_rel_merged` | 재확인 진단의 파일을 패키지 기준 경로로(결과본 또는 원본 아래) | S9 |
| [11411](vupdate.py#L11411) | `_merged_lines` | 결과본(없으면 원본)의 줄 목록 | S9 |
| [11428](vupdate.py#L11428) | `_c4430_omitted` | C4430 이 난 줄이 실제로 형식을 생략한 선언인가(예전 컴파일러가 int 로 보던 꼴) | S2·S8·S9 |
| [11452](vupdate.py#L11452) | `_det_build_error` | build_error_scan 이 모은 이 파일의 오류 줄 | S2·S8·S9 |
| [11509](vupdate.py#L11509) | `_skip_marks` | 소스에 적어 둔 예외 표식을 찾는다(요구사항 C11 의 줄 단위 예외). '// vupdate:skip' 은 그 줄, '// vupdate:skip-next' 는 다음 줄의 탐지를 뺀다 | S2 |
| [11522](vupdate.py#L11522) | `_hit_skipped` | vupdate:skip 표시로 건너뛸 탐지인가 | S2 |
| [11533](vupdate.py#L11533) | `s2_detect` | S2 탐지: 켜진 규칙으로 이슈 만들기 | **S2** |

<a id="s13"></a>
## S3 설정흡수 — 코드 변경 없이 해결할 항목 정리

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [11606](vupdate.py#L11606) | `s3_absorb` | S3 설정흡수: T0 이슈를 프로젝트 설정으로 | **S3** |

<a id="s14"></a>
## S4 규칙적용 — T1/T2 규칙 -> 수정 레코드

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [11637](vupdate.py#L11637) | `s4_apply_rules` | S4 규칙적용: T1·T2 이슈를 수정 기록으로 | **S4** |

<a id="s15"></a>
## S5 영향분석 — 요청문의 의미 분석, 대상 찾기, 배열·표 -> 구조체, 헤더 의존 관계

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [11687](vupdate.py#L11687) | `_c_int` | C 의 정수 상수 글 하나의 값. 0x | S2·S5·S6·S8·S9 |
| [11700](vupdate.py#L11700) | `_to_int` | 글을 정수로(못 하면 None) | S2·S5·S6·S8·S9 |
| [11705](vupdate.py#L11705) | `_resolve_names` | 매크로나 열거형 이름의 정수 값을 패키지에서 찾는다(#define 이름 값, enum 의 항목) | S5 |
| [11789](vupdate.py#L11789) | `_sx_split` | s[a:b] 를 맨 바깥 쉼표로 나눈 (시작, 끝) 목록 | S2·S5·S6·S8·S9 |
| [11805](vupdate.py#L11805) | `_sx_trim` | 구조 분석 글 다듬기 | S5·S6·S8 |
| [11813](vupdate.py#L11813) | `_sx_base_size` | 타입 글의 크기(바이트) | S2·S5·S6·S8·S9 |
| [11833](vupdate.py#L11833) | `_sx_parse_decl` | 선언 문장 하나(세미콜론 제외)를 읽는다 | S2·S5·S6·S8·S9 |
| [11870](vupdate.py#L11870) | `_sx_consts` | 패키지의 정수 상수(#define 이름 값, enum 항목) | S2·S5·S6·S8·S9 |
| [11902](vupdate.py#L11902) | `_strip_comments` | 주석만 공백으로 바꾼 글(문자열과 문자 상수는 그대로 둔다) | S2·S5·S6·S8·S9 |
| [11914](vupdate.py#L11914) | `_sx_defines` | 패키지의 #define 표(한 번 만든다) | S5·S6 |
| [11951](vupdate.py#L11951) | `_sx_char_value` | 문자 상수('A', '\n', '\x20', '\040')의 값 | S5 |
| [11968](vupdate.py#L11968) | `_sx_unparen` | 식 전체를 감싼 바깥 괄호를 벗긴다 | S5 |
| [11978](vupdate.py#L11978) | `_sx_fill_value` | 채우는 값의 글이 상수이면 그 값(정수)을, 상수인지 확인하지 못하면 None 을 돌려준다 | S5 |
| [12015](vupdate.py#L12015) | `_sx_macro_expand` | 문장 하나(세미콜론 제외)가 함수 꼴 매크로의 호출 하나이면 (매크로 이름, 펼친 글)을 돌려준다 | S5 |
| [12068](vupdate.py#L12068) | `_sx_fill_parse` | text(문장 하나, 세미콜론 제외)가 target 전체를 값 하나로 채우는 호출이면 (함수 이름, 값의 글, 길이의 글)을 돌려준다 | S5 |
| [12099](vupdate.py#L12099) | `_sx_len_whole` | 길이의 글이 대상 전체의 크기인가. sizeof(대상) 꼴이거나, 값이 대상의 바이트 수(total)와 같은 상수식이면 참이다 | S5 |
| [12115](vupdate.py#L12115) | `_sx_macro_stmt` | 세미콜론 없이 줄마다 쓴 매크로 호출(본문이 문장을 끝내는 매크로)을 문장 하나로 떼어 낸다 | S5 |
| [12134](vupdate.py#L12134) | `_sx_fill_text` | 채우는 문장 x(배열 x["name"] 을 채운다)를 target 을 채우는 문장으로 다시 쓴다 | S5 |
| [12160](vupdate.py#L12160) | `_inc_table` | 패키지 안의 파일과 include 글의 표(한 번 만든다) | S1·S2·S5·S6·S8·S9 |
| [12174](vupdate.py#L12174) | `_dir_near` | 두 폴더 경로가 앞에서부터 같은 단계의 수 | S2·S5·S6·S8·S9 |
| [12184](vupdate.py#L12184) | `_project_of` | 패키지의 파일 -> 그 파일을 실은 프로젝트 파일 | S2·S5·S6·S8·S9 |
| [12210](vupdate.py#L12210) | `_projects_all` | 패키지의 파일 -> 그 파일을 실은 프로젝트 파일 모두(실은 순서). _project_of 는 그 가운데 첫 프로젝트다 | S1·S2·S6·S8·S9 |
| [12236](vupdate.py#L12236) | `_inc_dirs` | rel 을 싣고 있는 프로젝트 파일의 추가 include 폴더(AdditionalIncludeDirectories)를 패키지 기준 경로의 목록으로 돌려준다 | S2·S5·S6·S8·S9 |
| [12245](vupdate.py#L12245) | `_proj_inc_dirs` | 프로젝트 pf 의 include 폴더(패키지 기준) | S2·S5·S6·S8·S9 |
| [12274](vupdate.py#L12274) | `_cfg_own_dirs` | 구성 하나의 include 폴더(패키지 기준) | S1 |
| [12293](vupdate.py#L12293) | `_inc_tu_walk` | 번역 단위 tu 를 컴파일러(MSVC)처럼 따라간다 | S1 |
| [12333](vupdate.py#L12333) | `_inc_autoadd` | 프로젝트 자체 헤더 폴더를 찾는다 | S1 |
| [12478](vupdate.py#L12478) | `_inc_resolve` | #include 에 적힌 글을 패키지의 파일로 푼다 | S2·S5·S6·S8·S9 |
| [12510](vupdate.py#L12510) | `_inc_reach` | rel 이 직접 또는 다른 헤더를 거쳐 include 하는 패키지 안의 파일 | S2·S5·S6·S8·S9 |
| [12540](vupdate.py#L12540) | `_inc_incomplete` | rel 의 include 를 다 풀지 못한 사유 목록(비면 다 풀었다). #include 매크로의 값을 패키지에서 찾지 못한 것 | S6·S8 |
| [12546](vupdate.py#L12546) | `_pick_by_file` | 같은 이름의 정의가 든 파일들(rels) 가운데 파일 rel 에서 보이는 것을 고른다 | S2·S5·S6·S8·S9 |
| [12569](vupdate.py#L12569) | `_sx_packs` | #pragma pack 의 흐름 | S2·S5·S6·S8·S9 |
| [12598](vupdate.py#L12598) | `_sx_members` | 구조체·클래스 본문의 멤버 선언을 읽는다 | S2·S5·S6·S8·S9 |
| [12665](vupdate.py#L12665) | `_prod` | 정수들의 곱(빈 목록은 1) | S5·S6 |
| [12673](vupdate.py#L12673) | `_sx_shape_size` | 멤버 배열의 모양 {(바탕 크기, (차원...))} 에서 첨자 k 개를 붙인 칸의 크기 | S5·S6 |
| [12681](vupdate.py#L12681) | `_sx_node_path` | 구조체 e 의 필드 경로(칸 첨자 포함)의 노드 | S5·S6 |
| [12707](vupdate.py#L12707) | `_sx_path_size` | 구조체 e 의 필드 경로 path(칸 첨자 포함 가능)의 크기 | S5·S6 |
| [12731](vupdate.py#L12731) | `_sx_first_dim` | 배열 선언의 첫 차원(칸 수) | S2·S5·S6·S8·S9 |
| [12737](vupdate.py#L12737) | `_sx_layout_mem` | 멤버 목록의 배치를 계산한다 | S2·S5·S6·S8·S9 |
| [12820](vupdate.py#L12820) | `_sx_layout` | 구조체 하나의 멤버 위치를 계산한다 | S2·S5·S6·S8·S9 |
| [12846](vupdate.py#L12846) | `_sx_sig` | 배치의 지문(크기와 필드의 위치·길이) | S2·S5·S6·S8·S9 |
| [12851](vupdate.py#L12851) | `_sx_resolve` | 파일 rel 에서 이름 name 이 가리키는 구조체 정의를 고른다 | S2·S5·S6·S8·S9 |
| [12883](vupdate.py#L12883) | `_sx_view` | 파일 rel 에서 본 구조체 표(파일마다 한 번 만든다) | S5·S6·S9 |
| [12913](vupdate.py#L12913) | `_sx_structs` | 패키지의 구조체 표(한 번 만든다) | S2·S5·S6·S8·S9 |
| [13012](vupdate.py#L13012) | `_sx_macro_words` | 매크로 본문에 나오는 이름들(그 매크로의 인자 이름은 뺀다) | S5 |
| [13040](vupdate.py#L13040) | `_case36` | 인자 있는 매크로를 펼쳐 커서 값을 센 자리를 확인 사례로 남긴다 | S5·S6 |
| [13060](vupdate.py#L13060) | `_sx_outer_decl` | 지역 변수가 아닌 이름(메서드가 속한 클래스의 멤버, 파일 범위 변수)의 선언: {"type", "dims", "ptr", "kind", "text"} 또는 None. lookup_decl(o… | S5 |
| [13085](vupdate.py#L13085) | `_sx_sizeof_norm` | sizeof(inner) 를 파일 범위에서 컴파일로 확인할 수 있는 식으로 | S5 |
| [13144](vupdate.py#L13144) | `_sx_cur_check_expr` | 커서 근거 식 ex 를 배치 검사(파일 범위 컴파일)에 넣을 꼴로 | S5 |
| [13166](vupdate.py#L13166) | `_sx_split_top` | t 를 맨 바깥(괄호 밖)의 op(&& 또는 \|\|)로 나눈 조각 목록 | S5·S6 |
| [13185](vupdate.py#L13185) | `_sx_split_and` | 반복 조건을 && 로 나눈 조각 | S5·S6 |
| [13190](vupdate.py#L13190) | `_sx_split_or` | 검사 조건을 \|\| 로 나눈 조각 | S5·S6 |
| [13207](vupdate.py#L13207) | `_ask_cursor_scope` | 요청 원문에서 커서 위치 치환 정책을 문장·절별로 읽는다 | S5 |
| [13271](vupdate.py#L13271) | `_ask_clause_cuts` | 문장 하나를 절로 나눌 자리(정렬한 위치 목록) | S5 |
| [13290](vupdate.py#L13290) | `_ask_name_resolve` | 원문의 이름 -> (대상 이름 목록, 불명확 사유) | S5 |
| [13302](vupdate.py#L13302) | `_ask_clause_targets` | 커서 정책이 있는 절 하나의 대상 | S5 |
| [13337](vupdate.py#L13337) | `_ask_policy_decide` | 한 대상(또는 공통)에 모인 절들의 정책을 하나로 | S5 |
| [13354](vupdate.py#L13354) | `_ask_attach_cursor` | 요청문에서 읽은 커서 정책(_ask_cursor_scope 의 결과)을 자동 구조 분석 요청 ft 에 붙인다 | S5 |
| [13369](vupdate.py#L13369) | `_ask_cursor_policy` | 요청문 전체의 공통 커서 정책 | — (호출 없음) |
| [13376](vupdate.py#L13376) | `_sx_accum` | 대입의 오른쪽이 누적식(name + E, E + name, name - E)이면 증분 E 의 글, 아니면 None | S5·S6 |
| [13411](vupdate.py#L13411) | `_sx_linear` | 식을 변수 var 하나에 대한 1차식 c0 + k × var 로 읽는다 | S5·S6 |
| [13483](vupdate.py#L13483) | 클래스 `_SxFn` | 함수 하나를 문장 순서대로 따라가며 전문 버퍼의 접근과 겹쳐 보기 포인터를 모은다 | S5·S6 |
| [14469](vupdate.py#L14469) | `_sx_state` | 접근 하나의 상태 키: ok(확정) / rel(반복 안의 상대 위치) / whole(버퍼 전체) / nolen(길이 모름) / nopos(위치 모름) | S5·S9 |
| [14485](vupdate.py#L14485) | `_sx_local_arrays` | 함수 안에서 선언된 지역 배열 | S5 |
| [14523](vupdate.py#L14523) | `_sx_sites` | s[a:b] 에서 배열 이름이 나온 곳을 전부 분류한다 | S5 |
| [14645](vupdate.py#L14645) | `_fn_defs` | 패키지의 함수 정의 색인 {짧은 이름: [(파일, 블록)]} | S5·S6·S8 |
| [14663](vupdate.py#L14663) | `_sx_params` | 함수 머리의 인자 이름 목록(이름을 못 읽은 인자는 빈 글) | S5·S6·S8 |
| [14687](vupdate.py#L14687) | `_back_open` | pos 앞에서 닫히지 않은 '(' 의 위치 | S5·S6·S8 |
| [14705](vupdate.py#L14705) | `_sx_len` | 길이 인자의 값(상수식, sizeof(기본 타입) 포함) | S5·S6·S8 |
| [14711](vupdate.py#L14711) | `_sx_fmt_convs` | 서식 글의 변환 목록 [(문자, 폭, 정밀도)]. %% 는 건너뛴다 | S5·S6·S8 |
| [14731](vupdate.py#L14731) | `_sx_lib_acts` | 라이브러리 호출의 인자 i 로 넘긴 포인터(+k 바이트)의 쓰임 | S5·S6·S8 |
| [14785](vupdate.py#L14785) | `_sx_expr_use` | d.struct[a:b] 가 가리키는 바이트(+k)를 그 자리의 문맥(함수 lo..hi 안)이 어떻게 쓰는지 | S5·S6·S8 |
| [14886](vupdate.py#L14886) | `_sx_call_acts` | 사용자 함수 name 의 인자 i 로 넘긴 포인터(+k): 소스가 있으면 그 인자를 따라간다 | S5·S6·S8 |
| [14927](vupdate.py#L14927) | `_call_start` | 여는 괄호 op 앞의 호출 이름의 시작 | S5·S6·S8 |
| [14937](vupdate.py#L14937) | `_sx_before` | ev 위치의 문장(0 으로 지우기, NUL 을 쓰는 쓰기)이 rd 위치의 읽기보다 먼저 늘 실행된다고 볼 수 있는가 | S5·S6·S8 |
| [14971](vupdate.py#L14971) | `_sx_judge` | 배열(필드) n 의 한 칸(cap 바이트)을 넘긴 곳들의 쓰임 [(줄, 첨자, 쓰임, 위치)] 을 판정한다 | S5·S6·S8 |
| [15018](vupdate.py#L15018) | `_sx_row_safety` | 묶음의 배열마다 한 칸(행)을 넘긴 곳의 쓰임을 따라가 판정한다 | S5 |
| [15049](vupdate.py#L15049) | `_rg_check_merged` | 병합한 결과에서 묶음 grp 의 계약을 본다: 같은 레코드·필드(var[i].이름)를 칸 안에서 쓰는가, 옛 배열 이름이 남았는가, 접근 수가 맞는가 | S6·S8 |
| [15106](vupdate.py#L15106) | `_sx_line_comment` | 문장 끝(b) 뒤, 같은 줄에 있는 주석의 글 | S5 |
| [15118](vupdate.py#L15118) | `_sx_del_span` | 문장 [a, b) 를 지울 범위 | S5 |
| [15129](vupdate.py#L15129) | `_sx_plan_group` | 묶음 하나를 '구조체의 배열'로 바꾸는 계획 | S5 |
| [15310](vupdate.py#L15310) | `_sx_groups` | 함수 하나의 지역 병렬 배열 묶음 | S5 |
| [15357](vupdate.py#L15357) | `_sx_scan` | 처리 대상 파일의 함수를 분석한다 | S5 |
| [15397](vupdate.py#L15397) | `_sx_loop_norm` | 반복 안의 접근 r 의 주소를 '시작 A + 바퀴 번호 j × 간격 B' 로 나타낸다(j 는 0부터) | S5 |
| [15434](vupdate.py#L15434) | `_sx_elem_type_text` | 구조체 e 의 배열 필드 arr_node 의 칸 크기를 캐스팅 없이 쓰는 글: sizeof(칸 타입 이름) | S5 |
| [15446](vupdate.py#L15446) | `_sx_find_cell` | 구조체 e 안에서 '시작 A, 간격 B, 길이 ln' 으로 바퀴마다 나아가는 접근이 가리키는 배열 필드의 칸과 그 안의 필드 | S5 |
| [15476](vupdate.py#L15476) | `_sx_node_inside` | 접근 r 이 구조체 e 의 필드 하나의 시작에서 시작하고 그 필드 안에서 끝나는가(예: spare[100] 의 처음 4바이트 복사) | S5 |
| [15486](vupdate.py#L15486) | `_sx_full_layout` | _sx_match 와 같은 기준의 '배치가 모두 맞음': 필드와 같은 접근이 2곳 이상(요소 접근 포함)이고 구조체 범위 안에서 어긋나는 접근이 없다 | S5 |
| [15494](vupdate.py#L15494) | `_sx_embeds` | 구조체 t 의 처음 ln 바이트가 구조체 p 의 처음 ln 바이트와 같은 배치인가(p 가 t 의 앞부분 = 헤더 등) | S5 |
| [15509](vupdate.py#L15509) | `_sx_rel_resolve` | 버퍼와 관계 근거가 있는 구조체를 모두 모아, 전체 전문과 일부 구간(헤더 복사 등)을 나눠 하나로 정한다 | S5 |
| [15562](vupdate.py#L15562) | `_sx_node_for` | 확정 행 r(위치, 길이)에 대응하는 구조체 e 의 필드 | S5 |
| [15580](vupdate.py#L15580) | `_sx_field_expr` | 필드 접근의 글 | S5 |
| [15589](vupdate.py#L15589) | `_sx_match` | 확정된 (위치, 길이)들과 배치가 맞는 기존 구조체를 고른다 | S5 |
| [15629](vupdate.py#L15629) | `_sx_sees` | 파일 rel 의 before 위치에서 구조체 e 가 보이는가 | S5 |
| [15639](vupdate.py#L15639) | `_sx_recordish` | 멤버 목록이 고정 길이 전문의 구조체로 보이는가: 글자 배열 멤버가 둘 이상이다(안쪽 정의의 것도 센다) | S5 |
| [15650](vupdate.py#L15650) | `_sx_miss_hint` | 이 파일이 include 하는 구조체 가운데 배치를 확정하지 못해 후보가 되지 못한 것을 알리는 글(없으면 빈 글). '맞는 구조체가 없음'만 적으면, 있는 구조체가 왜 후보가 아니었는지 알… | S5 |
| [15669](vupdate.py#L15669) | `_sx_body_top` | 함수 본문의 첫 줄에 선언을 넣을 (위치, 들여쓰기) | S5 |
| [15693](vupdate.py#L15693) | `_sx_ev_fields` | 식 t 안의 offsetof(T, 필드)와 sizeof(((T*)0)->필드)를 구조 분석의 배치 값(숫자)으로 바꾼다 | S5·S6 |
| [15713](vupdate.py#L15713) | `_sx_type_text` | offsetof 에 쓸 구조체 타입의 글 | S5 |
| [15730](vupdate.py#L15730) | `_std_name_clash` | 함수 정의도 본다(패키지가 같은 이름의 함수를 직접 정의했으면 겹친다) | S5·S6 |
| [15740](vupdate.py#L15740) | `_std_name_clash0` | 표준 헤더 header 를 rel 에 넣으면 rel(과 include 로 닿는 패키지 헤더)이 직접 정의한 같은 이름과 겹치는가 | S5·S6 |
| [15756](vupdate.py#L15756) | `_sx_stddef_seen` | rel 에서 offsetof 를 쓸 수 있는가(stddef.h 나 cstddef 가 이 파일 또는 include 로 닿는 패키지 헤더에 있다) | S5 |
| [15768](vupdate.py#L15768) | `_sx_include_at` | #include <stddef.h> 를 넣을 자리: before 앞에서, #if 안이 아닌 마지막 #include 줄의 다음 줄 처음 | S5·S6 |
| [15782](vupdate.py#L15782) | `_sx_plan_offset` | 숫자 위치를 구조체 이름 기준의 식으로 바꾼다 | S5 |
| [16000](vupdate.py#L16000) | `_sx_offset_verify` | 바꾼 결과를 같은 분석기로 다시 읽어, 이 버퍼의 접근표(순서, 위치, 길이, 읽기·쓰기, 호출)가 원래와 같은지 본다 | S5 |
| [16046](vupdate.py#L16046) | `_layout_probe` | 배치 검사: 병합 결과 뒤에 offsetof·sizeof 가 분석 값과 같은지 보는 줄을 붙여 컴파일만 한다(work/merged 에 임시 파일) | S8 |
| [16123](vupdate.py#L16123) | `_sx_mark_payload` | 길이를 모르는(실행 중에 정해지는) 접근 가운데 시작 위치가 상수이고 헤더(구조체 e) 밖인 것은 페이로드다 | S5 |
| [16134](vupdate.py#L16134) | `_sx_buf_rx` | 버퍼 이름(a->b, a.b 꼴 포함)을 찾는 정규식 글. -> | S5 |
| [16146](vupdate.py#L16146) | `_sx_sql_buffer` | 버퍼가 SQL 문을 조립하는 문자열 버퍼인가 | S5 |
| [16169](vupdate.py#L16169) | `_sx_owner_field` | 버퍼가 '변수->필드', '변수.필드' 꼴이고 그 변수의 선언 타입이 아는 구조체이며 그 구조체에 그 필드가 있으면 (구조체 항목, 필드 노드) | S5·S9 |
| [16186](vupdate.py#L16186) | `_sx_owner_member` | '변수->필드', '변수.필드' 꼴이고 변수의 선언 타입이 아는 구조체이며, 멤버 목록(선언)에 그 필드 경로가 있으면 (구조체 항목, 멤버, 경로) | S5 |
| [16224](vupdate.py#L16224) | `_sx_type_keep` | 도구가 선언 타입으로 '이미 구조체'임을 확인한 버퍼면 그 근거 글, 아니면 빈 글 | S5 |
| [16257](vupdate.py#L16257) | `_sx_llm_related` | sLLM 에 필드 표를 줄 후보 구조체 e 와 버퍼 buf 사이에 도구가 확인한 관계가 있는가 | S5 |
| [16289](vupdate.py#L16289) | `_sx_relation` | 버퍼 buf 와 구조체 e 사이에 코드가 보여 주는 관계의 근거 글(없으면 빈 글) | S5 |
| [16295](vupdate.py#L16295) | `_sx_relation_info` | 버퍼 buf 와 구조체 e 사이의 관계 근거 | S5 |
| [16413](vupdate.py#L16413) | `_sx_plan_buffer` | 함수 하나, 버퍼 하나의 처리 계획 | S5 |
| [16707](vupdate.py#L16707) | `_sx_map_loop` | 반복 안의 접근(시작 A + 바퀴 × B 로 증명된 것)을 구조체 e 의 배열 필드 칸으로 대응시킨다 | S5 |
| [16725](vupdate.py#L16725) | `_sx_plan_loop_only` | 반복 안의 접근만 있는 버퍼: 관계 근거(또는 요청의 struct)로 구조체를 하나 정하고, 칸으로 증명된 접근만 offsetof 식으로 바꾼다 | S5 |
| [16767](vupdate.py#L16767) | `_sx_reset_judge` | 접근 하나의 요청 종속 판정(헤더 밖, 이미 구조체의 필드, 정상 유지, 주소만 바꿈, sLLM 지정 꼴, 반복 주소 등)을 지운다 | S5 |
| [16773](vupdate.py#L16773) | `_sx_ok_keep` | 정상 유지(근거가 확정된 무변경 접근)인가: 표시가 있고 결과 글이 지금도 '그대로 둠(정상)' 일 때만 | S5 |
| [16780](vupdate.py#L16780) | `_sx_mark_part_copy` | 부분 관계의 근거인 헤더 복사(예: memcpy(&stH, buf, sizeof(HDR)), HDR 가 전문의 처음 8바이트와 같은 배치)는 여러 필드에 걸쳐 필드 하나로 바꿀 수 없지만, 관… | S5 |
| [16805](vupdate.py#L16805) | `_sx_plan_buffer_safe` | _sx_plan_buffer 를 부른다 | S5 |
| [16823](vupdate.py#L16823) | `_sx_field_table` | 확정 행으로 만든 필드 표의 글(대응하는 구조체가 없을 때 사람이 구조체를 만들 근거로 쓴다) | S5·S9 |
| [16830](vupdate.py#L16830) | `_sx_units` | 버퍼 하나를 처리할 단위들 [(f, fn, 선언 표기)] | S5 |
| [16865](vupdate.py#L16865) | `_sx_hit` | 요청의 targets 에 해당하는가. targets 가 비면 전부다 | S5 |
| [16895](vupdate.py#L16895) | `_req_conditions` | 공통 조건(요청 파일의 common, 요청문의 constraint 의도)을 기계적 변환의 후보 선별 조건으로 읽는다 | S5·S6·S8 |
| [16962](vupdate.py#L16962) | `_req_violation` | 수정 하나(before -> after)가 요청 조건을 어기는가 | S5·S8 |
| [16980](vupdate.py#L16980) | `_cond_target_why` | 조건의 이름(제외·한정)으로 이 대상을 빼야 하면 그 사유, 아니면 빈 글 | S5 |
| [16989](vupdate.py#L16989) | `_sx_cursor_policy` | 구조 분석 요청 하나의 커서 위치 치환 정책 | S5 |
| [17006](vupdate.py#L17006) | `_sx_cursor_opts` | 함수 func 의 버퍼 buf 에 쓸 계획 옵션(커서 정책만 바꾼 사본, 대상별 정책이 없으면 opts 그대로) | S5 |
| [17022](vupdate.py#L17022) | `_sx_record_access` | 요청 rid 가 계획한 접근마다 요청별 기록(by_req: 계획 글, 덧붙임 글)을 남기고 접근 집계(stat["access"])를 센다 | S5 |
| [17037](vupdate.py#L17037) | `_sx_merge_units` | 같은 이름을 선언별로 나눠 처리한 단위들(_sx_units)의 접근과 계획을 함수 단위 기록(f0, fn0)에 모은다 | S5 |
| [17050](vupdate.py#L17050) | `_sx_request` | 구조 분석 요청 하나(buffer_fields 또는 record_group)를 처리한다 | S5 |
| [17467](vupdate.py#L17467) | `_request_safe` | 요청 하나를 처리하는 함수 fn(*args) 를 부른다 | S5 |
| [17500](vupdate.py#L17500) | `_sx_final_state` | 요청 수정의 최종 상태: {파일: [(시작, 끝, 반영됨?, 상태, 메모)]} | S5·S9 |
| [17509](vupdate.py#L17509) | `_sx_row_final` | '변환' 으로 계획한 접근의 최종 결과 글 | S5·S9 |
| [17525](vupdate.py#L17525) | `_sx_row_cat` | 접근 결과 글의 갈래: 반영 / 반영 안 됨 / 정상 유지 / 불일치·보류 | S5·S9 |
| [17536](vupdate.py#L17536) | `_sx_is_llm` | 접근의 결과 글이 sLLM 에 맡긴 것인가(규칙이 확정하지 못해 맡김, 정해 준 꼴로 수정 요청) | S5·S9 |
| [17541](vupdate.py#L17541) | `_sx_access_cat` | 접근 집계의 갈래: sLLM 에 맡겼는지는 계획 글로 보고, 나머지(반영/반영 안 됨/정상 유지/불일치·보류)는 최종 글(없으면 계획 글)로 본다 | S5·S9 |
| [17548](vupdate.py#L17548) | `_sx_row_view` | 구조 분석 보고서의 접근 한 행 | S5·S9 |
| [17575](vupdate.py#L17575) | `_sx_write_scan` | 구조 분석의 결과를 out/struct_scan.md 에 쓴다 | S5·S9 |
| [17698](vupdate.py#L17698) | `_rg_final_result` | 묶음의 결과 글. final 이면 계약의 묶음 수정(edit_ids)이 남았는지 보고 반영 / 반영 안 됨을 나눈다 | S5·S9 |
| [17714](vupdate.py#L17714) | `_sx_names` | 구조 분석이 찾은 것의 이름(버퍼, 겹쳐 보는 구조체, 병렬 배열, 그것이 든 함수) | S5 |
| [17730](vupdate.py#L17730) | `_name_where` | 이름이 코드에 처음 나온 곳과 나온 횟수 | S5 |
| [17764](vupdate.py#L17764) | `_array_policy` | 배열 요청의 처리 방식. 0.9.0 부터 한 가지다(정책 키는 뺐다) | S5 |
| [17771](vupdate.py#L17771) | `_site_sub` | 이름 뒤가 옛 접근 꼴인가. 1차원은 이름[..], 2차원은 이름[..][..] 이다 | S5·S8 |
| [17789](vupdate.py#L17789) | `_count_sub` | 본문에서 옛 접근 꼴의 수를 센다(잔여 재탐지용) | S8 |
| [17794](vupdate.py#L17794) | `_bracket_end` | pos 의 '[' 와 짝이 되는 ']' 의 위치(없으면 -1) | S5 |
| [17799](vupdate.py#L17799) | `_array_decl_rx` | '타입 이름[크기]' 또는 '타입 이름[행][열]' 로 시작하는 선언(줄의 처음) | S5 |
| [17805](vupdate.py#L17805) | `_array_scan` | 배열(표)의 선언을 정하고, 이름이 나온 곳을 전부 분류한다 | S5 |
| [17969](vupdate.py#L17969) | `_array_fill_other` | 이름이 나온 곳을 전부 분류해 plan["sites"] 에 채운다(선언을 못 정했어도 건수를 보고하기 위해 항상 한다) | S5 |
| [18135](vupdate.py#L18135) | `_array_gate` | 요청을 적용할지 판정한다(원자성) | S5 |
| [18148](vupdate.py#L18148) | `_array_apply` | 분류 결과대로 이슈와 수정 레코드를 만든다 | S5 |
| [18234](vupdate.py#L18234) | `_array_sites_report` | 요청 하나의 사용처 전수 목록을 out/request_<id>_sites.md 로 쓴다(적용했든 안 했든 쓴다) | S5 |
| [18258](vupdate.py#L18258) | `_array_request` | 배열(표) -> 구조체 요청 하나를 처리한다 | S5 |
| [18338](vupdate.py#L18338) | `_contract_excerpt` | 배열 -> 구조체 계약 가운데 이 조각에 필요한 부분만 지침 글로 만든다(요구사항 B6, E3) | S6 |
| [18429](vupdate.py#L18429) | `_call_index` | 패키지에서 호출 꼴(이름 뒤에 여는 괄호)로 쓰인 이름의 색인. {이름: [횟수, 예로 쓸 줄]} | S5 |
| [18449](vupdate.py#L18449) | `_ask_model` | 분석용 호출 한 번 | S5 |
| [18473](vupdate.py#L18473) | `_json_from` | 모델의 답에서 key 를 가진 JSON 객체 하나를 꺼낸다 | S5 |
| [18486](vupdate.py#L18486) | `_str_list` | 값을 글 목록으로 | S5 |
| [18492](vupdate.py#L18492) | `_uniq` | 순서 유지 중복 제거 | S5 |
| [18500](vupdate.py#L18500) | `_ask_hints` | 요청 원문의 영문 이름 가운데 패키지에 실제로 있는 것과 그 종류 | S5 |
| [18520](vupdate.py#L18520) | `_check_intents` | 모델이 낸 JSON 을 검증해 의도 목록으로 만든다 | S5 |
| [18568](vupdate.py#L18568) | `analyze_ask` | 요청 원문 하나를 모델에 보내 의도별 묶음을 받는다 | S5 |
| [18621](vupdate.py#L18621) | `fix_level_values` | 단계 n 의 {impact, scrt_track, force_fix}. scrt_track 은 모든 종류를 담은 dict 로 | 시작·S2·S5·S6·S8·S9 |
| [18628](vupdate.py#L18628) | `fix_level_of` | 수정 단계(1~3) | 시작·S2·S5·S6·S8·S9 |
| [18639](vupdate.py#L18639) | `_fix_value` | 단계에 묶인 값 하나 | 시작·S2·S5·S6·S8·S9 |
| [18649](vupdate.py#L18649) | `_fix_desc` | 재처리 안내에 쓰는 설정 값 하나의 글 | 시작 |
| [18658](vupdate.py#L18658) | `fix_level_text` | 보고서와 로그에 적는 수정 단계 한 줄 | 시작·S9 |
| [18666](vupdate.py#L18666) | `force_fix_on` | 정의 없이 수정(--fix-level 3) | 시작·S6·S9 |
| [18672](vupdate.py#L18672) | `ask_match_level` | 요청문의 이름을 찾는 범위(1~4). --ask-match 가 있으면 그 값, 없으면 설정 limits.ask_match_level, 그것도 없으면 1 | S5·S9 |
| [18680](vupdate.py#L18680) | `_name_index` | 코드에 나오는 이름마다 [쓰인 횟수, 처음 나온 파일, 처음 나온 위치] | S5 |
| [18708](vupdate.py#L18708) | `_name_sample` | 이름이 처음 나온 줄(후보 목록에 예로 보여 준다) | S5 |
| [18721](vupdate.py#L18721) | `widen_name` | 코드에 없는 이름을 단계(level)만큼 넓혀 찾는다 | S5 |
| [18746](vupdate.py#L18746) | `expand_words` | 낱말이 '낱말 단위로' 든 이름을 고른다 | S5 |
| [18770](vupdate.py#L18770) | `check_candidates` | 낱말로 고른 후보 이름을 번호 목록으로 보내 의도에 맞는 번호를 받는다(150개씩 나눠 묻는다) | S5 |
| [18809](vupdate.py#L18809) | `_field_names` | 인덱스 상수의 이름에서 필드 이름을 만든다 | S5 |
| [18829](vupdate.py#L18829) | `_auto_array_feature` | 요청문에서 온 '배열 -> 구조체' 의도를 정형 요청(array_to_struct)으로 만든다 | S5 |
| [18881](vupdate.py#L18881) | `_ask_unresolved` | 분석하지 못했거나 대상을 찾지 못한 요청을 수동 검토 목록에 올린다 | S5 |
| [18887](vupdate.py#L18887) | `_scope_files` | 요청의 파일 범위(pats: 경로·패턴·파일 이름)에 드는 파일만 | S5 |
| [18901](vupdate.py#L18901) | `_analyze_asks` | 요청문(--ask)을 분석해 ctx.request 의 asks(대상을 찾을 의도), features(배열 요청), common(조건)에 넣는다 | S5 |
| [19117](vupdate.py#L19117) | `_is_decl_head_at` | code 의 a~b(이름) 가 함수 선언·정의의 머리인가: 앞에 타입이 있고, 괄호 뒤가 ; { : 이다(const, throw 는 건너뜀) | S5 |
| [19132](vupdate.py#L19132) | `_where_filter` | 위치 조건에 맞는 구간을 합쳐서 돌려준다 | S5 |
| [19151](vupdate.py#L19151) | `_in_spans` | 위치가 범위들 안에 있는가 | S5 |
| [19158](vupdate.py#L19158) | `_ask_unsearched` | 요청문 검색에서 빠지는 소스 파일과 까닭. out/ask_unsearched.md 에 적는다 | S5 |
| [19172](vupdate.py#L19172) | `_user_asks` | 분석이 끝난 의도(ctx.request['asks'])마다 대상 줄을 찾아 sLLM 대상 이슈로 넣는다 | S5 |
| [19298](vupdate.py#L19298) | `_safe_lines` | 기록용 함수를 부른다 | S5·S9 |
| [19310](vupdate.py#L19310) | `_ask_log_answer` | 모델의 답 원문을 실행 로그에 줄마다 남긴다 | S5 |
| [19321](vupdate.py#L19321) | `_ids_of` | '1,2,3' 꼴 ID 글을 목록으로 | S5·S6·S9 |
| [19332](vupdate.py#L19332) | `_side_call` | 수정 작업 밖의 sLLM 물음을 센다(meta llm_side_calls: {목적: {"call": 서버 호출, "cache": 캐시 재사용}}) | S5·S6·완료 |
| [19345](vupdate.py#L19345) | `_calls_of_tasks` | 작업 번호들의 (서버 호출 수, 캐시 재사용 수) | S5·S9 |
| [19357](vupdate.py#L19357) | `_llm_counts` | sLLM 의 건수를 단위별로 겹침 없이 센다 | S6·S9 |
| [19398](vupdate.py#L19398) | `_llm_count_lines` | 보고서 6절의 '대상·작업·호출' 표와 설명 줄 | S9 |
| [19420](vupdate.py#L19420) | `_tally_rows` | 이슈 행들을 세어 집계 하나로 만든다 | S5·S9 |
| [19481](vupdate.py#L19481) | `_result_stage` | 이슈 하나의 결과 단계 | S5·S6·S9 |
| [19498](vupdate.py#L19498) | `_first_at` | 비고 뒤에 붙이는 처음 위치 | S9 |
| [19504](vupdate.py#L19504) | `_tally_text` | 집계 한 줄. ask 가 참이면 요청문의 의도, 거짓이면 규칙의 처리 단계에 쓰는 꼴이다 | S5·S9 |
| [19519](vupdate.py#L19519) | `_ask_tally` | 요청문의 의도 하나(iid)에서 나온 이슈를 센다 | S5·S9 |
| [19527](vupdate.py#L19527) | `_stage_tally` | 환경 호환성 규칙의 이슈를 처리 단계별로 센다 | S9 |
| [19545](vupdate.py#L19545) | `_risk_report_lines` | 리스크별 집계: 낮음(규칙 자동), 중간(sLLM, 검증), 높음(수동), 설정 | S9 |
| [19564](vupdate.py#L19564) | `_level_report_lines` | 빌드 영향 단계별 집계: 단계마다 켜진 규칙, 처리 범위 밖으로 꺼진 규칙, 탐지, 고침, 설정 안내, 수동 검토 | S9 |
| [19588](vupdate.py#L19588) | `_stage_extra` | 단계 집계에 붙이는 설명 줄: 지금 단계, 보안 CRT 경고 줄 가운데 코드가 그대로 남은 줄 수(설정으로 경고만 끈 것) | S9 |
| [19622](vupdate.py#L19622) | `_log_tallies` | 처리 단계별 집계와 요청문의 의도별 집계를 실행 로그에 적는다(S9) | S9 |
| [19662](vupdate.py#L19662) | `_tally_total` | 집계 여러 행의 합: 대상(곳)은 더하고, 작업·호출은 작업 번호의 합집합으로 겹침 없이 센다 | S5·S9 |
| [19674](vupdate.py#L19674) | `_stage_table` | 처리 단계별 표. '보낸 것(작업/호출)' 한 칸에 섞어 적던 대상·작업·호출을 세 칸으로 나누고, 겹침 없는 합계 행을 붙인다 | S9 |
| [19688](vupdate.py#L19688) | `_stage_report_lines` | 보고서 4절에 붙이는 처리 단계별 집계 | S9 |
| [19714](vupdate.py#L19714) | `_left_row` | 이슈 행이 미수정(또는 대상 없음)인가. _tally_rows 의 미수정 판정과 같다 | S9 |
| [19726](vupdate.py#L19726) | `write_unchanged_list` | 미수정·대상 없음의 곳마다의 전체 목록(out/unchanged_list.md) | S9 |
| [19751](vupdate.py#L19751) | `_ask_trace_report_lines` | 보고서에 붙이는 요청문 처리 추적: 요청문 -> 의도 -> 대상과 수정 요청의 건수 | S9 |
| [19791](vupdate.py#L19791) | `_write_ask_trace` | out/ask_trace.md: 요청 원문, 의미 분석의 답 원문, 해석된 의도, 의도별 처리 경로와 건수, 미수정 비고, sLLM 작업 목록 | S5·S9 |
| [19857](vupdate.py#L19857) | `_write_ask_plan` | 요청문 분석의 결과를 out/ask_plan.json 에 적는다 | S5 |
| [19901](vupdate.py#L19901) | `compat_level_of` | --compat-llm 의 값을 단계(1, 2, 3)로 만든다 | 시작·S5·S6·S9·완료 |
| [19916](vupdate.py#L19916) | `compat_level` | --compat-llm 값(1~3) | S5·S6·S9·완료 |
| [19923](vupdate.py#L19923) | `_soft_issue` | 고치지 않아도 되는 대상인가(모델이 판단해 그대로 둘 수 있다) | S6 |
| [19931](vupdate.py#L19931) | `_mark_unchanged` | sLLM 이 고치지 않았거나(failed=False) 고치려다 실패한(failed=True) 지점의 처리 | S6 |
| [19946](vupdate.py#L19946) | `s5_impact` | S5 영향분석: 요청문 분석·대상 찾기·헤더 의존 관계 | **S5** |

<a id="s16"></a>
## 수정 레코드 공용 함수 — S6, S7, S8 이 같이 쓴다

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [19999](vupdate.py#L19999) | `live_edits` | 파일의 살아 있는 수정 기록 목록 | S6·S7·S8·S9 |
| [20004](vupdate.py#L20004) | `apply_edits` | 겹치지 않는 수정 레코드를 본문에 적용한다 | S6·S7·S8·S9 |
| [20021](vupdate.py#L20021) | `shift_pos` | 스냅샷 본문의 위치를 규칙 수정 반영 후 본문의 위치로 옮긴다 | S6·S9 |
| [20034](vupdate.py#L20034) | `reject_edits` | 수정 레코드를 기각하고, 연결된 이슈를 수동 검토로 돌린다 | S6·S7·S8 |
| [20048](vupdate.py#L20048) | `_reject_edits_body` | 수정 기록 기각(본체) | S6·S7·S8 |
| [20070](vupdate.py#L20070) | `_request_rollback` | 요청 하나에서 나온 수정(규칙 적용분과 sLLM 수정분)을 전부 기각한다 | S7 |
| [20087](vupdate.py#L20087) | `_requests_finalize` | 병합(S7) 앞에서 부른다 | S7 |
| [20130](vupdate.py#L20130) | `_rg_contract_check` | 병렬 배열 묶음(record_group) 요청의 최종 계약 검사(병합·검증 뒤) | S8 |
| [20190](vupdate.py#L20190) | `_req_cond_final` | 최종 편집 검토: 요청 조건(no_cast, no_local)을 어긴 수정이 결과에 남았는가 | S8 |
| [20232](vupdate.py#L20232) | `_requests_check` | 검증(S8) 끝에서 부른다 | S8 |

<a id="s17"></a>
## S6 sLLM수정 — T3 이슈를 조각으로 잘라 sLLM 에 보내고 수정 블록을 검사한다

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [20312](vupdate.py#L20312) | `_hold_norm` | 'HOLD[갈래]: 사유', 'HOLD(갈래): 사유' 를 'HOLD: [갈래] 사유' 로 맞춘다(_HOLD_RE 가 읽도록) | S6 |
| [20352](vupdate.py#L20352) | `_load_prompt` | sLLM 지시문 파일 읽기 | S6 |
| [20361](vupdate.py#L20361) | `build_view` | text[a:b] 에서 큰 초기화 목록을 자리표시자로 바꾼 '보기'를 만든다 | S6 |
| [20386](vupdate.py#L20386) | `view_to_text` | sLLM 조각 보기를 본문 글로 | S6 |
| [20393](vupdate.py#L20393) | `_fuzzy_find` | 줄 끝 공백 차이만 무시하고 찾는다 | S6 |
| [20414](vupdate.py#L20414) | `_line_starts` | 줄마다 시작 위치 | S2·S6·S8·S9 |
| [20418](vupdate.py#L20418) | `_trim_same_lines` | 수정(before -> after)의 앞뒤에서 같은 줄을 떼어 낸다 | S6 |
| [20433](vupdate.py#L20433) | `_alt_bad` | 겹친 수정 후보로 남길 블록의 검사(받는 블록과 같은 검사) | S6 |
| [20445](vupdate.py#L20445) | `_blocks_to_edits` | 블록 목록을 수정 목록으로 | S6 |
| [20466](vupdate.py#L20466) | `_trim_edit` | 수정의 앞뒤에서 바뀌지 않은 줄을 빼 실제로 바뀐 범위만 남긴다(뜻은 같다) | S6 |
| [20482](vupdate.py#L20482) | `_hold_by_target` | HOLD 문장마다 그 문장이 가리키는 대상 이슈 번호 집합 | S6 |
| [20516](vupdate.py#L20516) | `_hold_split` | HOLD 사유를 대상 이슈마다 나눈다 | S6 |
| [20527](vupdate.py#L20527) | `_hold_msg` | 대상 하나의 보류 메모(머리 + 사유 + 근거 찾기 결과) | S6 |
| [20537](vupdate.py#L20537) | `_followup_ok` | 이어 묻는 작업을 만들어도 되는가 | S6 |
| [20557](vupdate.py#L20557) | `_hold_followup` | 블록과 HOLD 가 함께 온 답: 받은 블록은 두고, 블록이 없는 대상(left)만 같은 조각으로 다시 묻는 작업을 만든다 | S6 |
| [20601](vupdate.py#L20601) | `_span_hit` | 두 수정의 범위가 겹치는가(같은 자리에 넣는 두 수정, 다른 수정의 안에 넣는 수정도 겹침으로 본다) | S6 |
| [20612](vupdate.py#L20612) | `_dedupe_edits` | 같은 자리를 같은 글로 바꾸는 수정은 하나만 남긴다 | S6 |
| [20625](vupdate.py#L20625) | `_line_bounds` | [a, b) 를 줄 단위로 넓힌다(시작은 줄 머리, 끝은 그 줄의 줄바꿈 다음) | S6 |
| [20632](vupdate.py#L20632) | `_merge_line_cands` | 같은 원문(base)을 고친 후보 글들(fulls)을 줄 단위로 합친다 | S6 |
| [20669](vupdate.py#L20669) | `_merge_overlaps` | 한 응답 안의 겹친 블록을 줄 단위로 합친다 | S6 |
| [20710](vupdate.py#L20710) | `_coupled_edits` | 걸린 블록(others 의 글)과 새 이름을 함께 쓰는 블록 | S6 |
| [20721](vupdate.py#L20721) | `_block_feedback` | 되묻기 안내: 걸린 블록의 사유, 겹친 블록의 줄과 그 줄의 요청, 받아 둔 블록 | S6 |
| [20745](vupdate.py#L20745) | `check_block` | 수정 블록 하나의 수용 검사 | S6 |
| [20826](vupdate.py#L20826) | `_symbol_hits` | 이름의 정의(#define, typedef, struct·class·union·enum)가 있는 (파일, 위치) 목록 | S2·S6 |
| [20846](vupdate.py#L20846) | `_proto_hits` | 본문 없는 함수 선언(헤더의 프로토타입, 클래스 안의 멤버 함수 선언)이 있는 곳. [(파일, 선언 시작, 선언 끝, 클래스 이름 또는 "")] 함수 표(functions)는 본문이 있는 정의… | S2·S6·S8·S9 |
| [20903](vupdate.py#L20903) | `_proto_snippet` | 본문 없는 함수 선언의 글(// 파일:줄 머리 + 선언문) | S6 |
| [20931](vupdate.py#L20931) | `_sx_type_snippet` | 구조 분석이 찾은 구조체·공용체·클래스 정의(typedef struct {필드} 이름; 꼴 포함)의 전문 | S6 |
| [20989](vupdate.py#L20989) | `find_symbol_snippet` | NEED_CONTEXT 로 요청된 심볼의 정의를 찾아 앞부분을 돌려준다(없으면 빈 문자열) | S6 |
| [21045](vupdate.py#L21045) | `_fixable_why` | 다시 물으면 고칠 수 있는 기각 사유인가(인자 순서, 크기 인자, 인자의 수, 형식 등) | S6 |
| [21050](vupdate.py#L21050) | `_llm_log_name` | sLLM 물음·답 로그의 파일 이름 | S6 |
| [21059](vupdate.py#L21059) | `write_llm_index` | out/llm_index.md: sLLM 호출마다 대상 파일·줄·규칙·판정·로그 파일·받은 수정을 한 줄로. diff 의 줄에서 그 수정을 만든 물음을 찾는다 | S9 |
| [21099](vupdate.py#L21099) | `_need_decl_snippet` | 모델이 요청한 이름이 변수면 묻는 자리에서 보이는 선언을 준다(지역·인자·멤버·전역) | S6 |
| [21152](vupdate.py#L21152) | `_fn_param_names` | 함수 정의 머리(functions 의 한 행)의 인자 이름 목록(차례대로, 이름 없는 인자는 빈 글) | S6 |
| [21167](vupdate.py#L21167) | `_fn_param_range` | 함수 정의 머리의 인자 수 범위 (최소, 최대) | S6 |
| [21181](vupdate.py#L21181) | `_caller_sites` | 함수 fname 을 부르는 곳(패키지의 소스, 함수 본문 안의 호출만, 최대 limit 곳) | S6 |
| [21243](vupdate.py#L21243) | `_caller_rows` | 함수 fname 을 부르는 곳 하나(site: _caller_sites 의 항목)의 근거 줄과 요약. used: [(인자 번호, 인자 이름)] | S6 |
| [21273](vupdate.py#L21273) | `_hold_evidence` | sLLM 이 근거 부족(HOLD)으로 답한 작업에 붙일 근거를 코드에서 찾는다 | S6 |
| [21442](vupdate.py#L21442) | `_ev_budget_tok` | 근거 찾기 글에 쓸 토큰 | S6 |
| [21455](vupdate.py#L21455) | `_param_types` | 함수 머리 글의 인자 형식 목록(이름·기본값을 뺀 꼴) | S2·S6 |
| [21476](vupdate.py#L21476) | `_ref_recheck` | 작업의 [참고: 선언]에 든 함수 참고를 대상 줄의 호출마다 _call_ref 로 다시 고른다 | S6 |
| [21513](vupdate.py#L21513) | `_task_fns` | 작업의 대상 이슈(대상 줄)가 속한 함수들(나온 차례, 중복 없음) | S6 |
| [21544](vupdate.py#L21544) | `_issue_err_code` | 원본 컴파일 오류 이슈(R-T3-BUILD-ERR)의 첫 오류 코드 | S6 |
| [21555](vupdate.py#L21555) | `_iid` | 대상 항목의 이슈 번호(이슈 행·dict 가 아니거나 번호가 없으면 None) | S6 |
| [21563](vupdate.py#L21563) | `_target_pairs` | 대상 이슈 번호 -> 그 대상 줄이 속한 함수의 선언·구현 대조 정보(_decl_impl_info) | S6 |
| [21590](vupdate.py#L21590) | `_decl_in_prompt` | 대조 정보의 선언 글이 이 작업의 물음(조각, 참고, 추가 정의, 물음 전문)에 실제로 들어갔는가 | S6 |
| [21599](vupdate.py#L21599) | `_ev_path_check` | 대상 이슈 하나에 현재 파일(이 작업)에서 고칠 길이 없는지 도구가 판정한다 | S6 |
| [21633](vupdate.py#L21633) | `_ev_field_where` | 대상 줄에서 obj->fld, obj.fld 로 쓴 필드의 선언 위치 사실(한 줄). obj 의 선언에서 형식 이름을 읽고, 그 형식의 정의가 패키지에 하나일 때만(같은 이름의 정의가 여럿이면… | S6 |
| [21671](vupdate.py#L21671) | `_ev_name_where` | HOLD 사유에 나온 이름(대상 줄·조각에도 나오는 것)의 선언이 어디에 있는지 도구가 확인한 사실 목록. '범위 밖' 이라는 모델의 말을 선언 위치로 뒷받침하거나(다른 파일의 멤버·전역) 반… | S6 |
| [21724](vupdate.py#L21724) | `_pair_mark` | 선언·구현 대조 글(_decl_impl_pair)에 읽기 전용·편집 가능을 붙인다 | S6 |
| [21751](vupdate.py#L21751) | `_sig_parts` | 함수 선언부 글(본문 앞까지)을 반환형·인자 형식·const/volatile·참조 한정자(&, &&)·noexcept 로 나눈다(선언·구현 비교 전용). _param_types 는 그대로 두고… | S2·S6 |
| [21782](vupdate.py#L21782) | `_sig_diffs` | 두 선언부(_sig_parts)의 다른 부분 목록 | S2·S6 |
| [21790](vupdate.py#L21790) | `_decl_impl_info` | 메서드 f(Class::method)의 선언·구현 대조를 대상별 정보로 돌려준다(글은 _decl_impl_pair 가 이것으로 만든다) | S6 |
| [21848](vupdate.py#L21848) | `_decl_impl_pair` | 메서드 f(Class::method)의 클래스 안 선언 줄과 구현 머리를 나란히 적은 근거 글 | S6 |
| [21872](vupdate.py#L21872) | `_ev_counter` | 근거 찾기 통계(asked 다시 물음, none 찾은 근거 없음, fixed 그 뒤 고침, still 그 뒤에도 보류, nochg_hold NO_CHANGE 를 보류로 읽음) | S6 |
| [21884](vupdate.py#L21884) | `_reject_evidence` | 수정 블록을 기각해 다시 물을 때, 기각 사유에 나온 이름의 정의·값 가운데 아직 주지 않은 것을 [추가 정의]에 붙인다 | S6 |
| [21918](vupdate.py#L21918) | `_extra_add` | [추가 정의]에 글을 붙이고 구획(어떤 이름을 다루는가, 어디서 왔는가)으로도 남긴다 | S6 |
| [21925](vupdate.py#L21925) | `_ev_item_names` | 근거 항목이 다루는 이름 | S6 |
| [21936](vupdate.py#L21936) | `_inherit_task` | 다시 계획한 작업(nt)에 옛 작업(t)이 확보한 추가 정의·근거와 탐색 이력을 옮긴다 | S6 |
| [21971](vupdate.py#L21971) | `_fit_extra` | [추가 정의]에 붙일 글이 이 작업의 남는 송신 토큰을 넘으면 줄 경계에서 자르고 몇 줄을 뺐는지 적는다 | S6 |
| [21985](vupdate.py#L21985) | `_hold_evidence_round` | 근거 부족(HOLD) 답을 받았을 때: 근거를 찾아 다시 물으면 True | S6 |
| [22074](vupdate.py#L22074) | `_ok_strip` | 정상 사유를 뺀 나머지 글 | S6 |
| [22084](vupdate.py#L22084) | `_ev_hold_kind` | 보류 사유의 갈래. need: 정의·선언이 더 필요(근거를 더 찾을 일), modify: 선언·헤더 자체를 고쳐야 함(작업 범위 밖일 수 있음), "": 그 밖. 1) 모델이 붙인 갈래([근거… | S6 |
| [22106](vupdate.py#L22106) | `_ev_other_given` | 처음 물음의 참고에 다른 파일(헤더)에 있는 선언을 선언·구현 대조로 이미 주었는가. ctx 를 주면 대상과 잇는다: 대상 이슈(iid, 없으면 대상 가운데 하나라도)가 속한 함수 -> 그 선… | — (호출 없음) |
| [22118](vupdate.py#L22118) | `_ev_unprovided` | 보류 사유에 나온 이름 가운데 코드에 정의가 있는데 아직 다 주지 않은 것(정의 본문의 줄이 하나라도 빠짐) | S6 |
| [22139](vupdate.py#L22139) | `_hold_kind_of` | 작업의 보류 갈래: 마지막 근거 찾기에서 나눈 갈래, 없으면 응답을 받을 때 원래 사유로 나눈 갈래(hold_kind), 없으면 사유로 다시 나눔 | S6 |
| [22148](vupdate.py#L22148) | `_hold_body` | 보류 메모의 본문 | S6 |
| [22154](vupdate.py#L22154) | `_hold_head` | 모델 보류 메모의 머리 | S6 |
| [22162](vupdate.py#L22162) | `_hold_ev_note` | 보류 메모에 덧붙일 근거 찾기 결과(사람이 볼 근거 요약). iid 를 주면 그 대상의 확인 사실만 적는다 | S6 |
| [22183](vupdate.py#L22183) | `_mark_manual` | 이슈를 수동 검토로 표시 | S6 |
| [22192](vupdate.py#L22192) | `_sx_anon_text` | 이름 없는 구조체를 가리키는 글: 파일:줄(필드 몇 개) | S5 |
| [22198](vupdate.py#L22198) | `_sx_anon_log` | 이름이 없어 뺀 구조체를 실행 로그에 한 번만 적는다(같은 자리, 같은 구조체, 같은 까닭은 다시 적지 않는다) | S5 |
| [22209](vupdate.py#L22209) | `_decl_line` | find_decl 이 돌려준 선언 위치의 줄 | S5·S6·S9 |
| [22216](vupdate.py#L22216) | `_sx_llm_ref` | sLLM 에 맡기는 접근 하나의 참고 자료: {"known": 도구가 아는 위치·길이, "ref": [(줄, 글)] 앞선 계산(버퍼 선언, 커서를 정하고 올린 문장)} | S5 |
| [22252](vupdate.py#L22252) | `_sx_llm_cands` | sLLM 에 필드 표를 줄 구조체 후보(많아야 4개) | S5·S6 |
| [22282](vupdate.py#L22282) | `_sx_fix_guidance` | 대응을 확인했지만 규칙이 식의 꼴 때문에 바꾸지 못한 접근을 sLLM 에 맡길 때의 지침 | S6 |
| [22298](vupdate.py#L22298) | `_sx_rows_at` | 본문 text 에서 line 을 품은 함수를 구조 분석으로 읽어 버퍼 buf 의 접근 목록을 돌려준다 | S6 |
| [22315](vupdate.py#L22315) | `_sx_llm_check` | 전문 버퍼의 접근을 sLLM 에 맡긴 작업의 답을 받기 전에 본다 | S6 |
| [22412](vupdate.py#L22412) | `_sx_llm_guidance` | 전문 버퍼의 남은 자리(위치나 길이를 규칙이 확정하지 못한 접근)를 sLLM 에 맡길 때의 지침 | S6 |
| [22483](vupdate.py#L22483) | `_sizeof_pointer_check` | 보안 CRT 함수(_s)의 크기 인자로 sizeof(이름)이나 _countof(이름)을 새로 썼는데 그 이름이 배열이 아니면 기각 사유를 돌려준다 | S6 |
| [22528](vupdate.py#L22528) | `_scrt_policy` | 보안 CRT 이름 하나의 처리 정책 | S2·S6·S8·S9 |
| [22540](vupdate.py#L22540) | `_scrt_unsup_line` | 지원 밖 함수의 근거·명세 문구(같은 글) | S6 |
| [22644](vupdate.py#L22644) | `_os_winnt` | 대상 OS(--to-os)의 _WIN32_WINNT 값 | S6 |
| [22660](vupdate.py#L22660) | `_api_cond` | 함수의 사용 조건 | S6 |
| [22693](vupdate.py#L22693) | `_api_names` | 글에 나오는 호출(이름 + 여는 괄호)과 auto_ptr 같은 형식 이름 | S6 |
| [22702](vupdate.py#L22702) | `_api_spec_block` | [API 명세]: first(대상 줄)에 나오는 함수와 그 대체 함수, 자리가 남으면 rest(조각)의 것 | S6 |
| [22732](vupdate.py#L22732) | `_api_arg_check` | 받는 쪽: 새로 쓴 호출이 명세의 인자 수와 버퍼·크기 인자의 자리를 따르는지 본다 | S6 |
| [22787](vupdate.py#L22787) | `parse_scrt_track` | 추적 종류의 글을 {종류: bool} 로. all, none, 종류, 종류=true\|false 를 쉼표로 잇는다(설정 파일의 limits.scrt_track 이 글일 때) | 시작·S2·S6·S8·S9 |
| [22806](vupdate.py#L22806) | `scrt_track` | 켠 추적 종류의 집합. --fix-level 이 정한다: 1 없음, 2 global·elem2d, 3 모두 | 시작·S2·S6·S8·S9 |
| [22820](vupdate.py#L22820) | `_scrt_track_hint` | 보류 사유 끝에 붙이는 추적 안내 | S2·S6·S8·S9 |
| [22828](vupdate.py#L22828) | `_idx_safe` | 첨자 식이 값을 바꾸지 않는가(++, --, =, 함수 호출이 없다) | S2·S6·S8·S9 |
| [22833](vupdate.py#L22833) | `_scrt_rawrx` | mode 별 바이트 단위 함수의 정규식. dest: 버퍼를 바이트로 쓰거나 견주는 함수, src: 버퍼를 끝에 0 없이 채울 수 있는 함수 | S2·S6·S8·S9 |
| [22849](vupdate.py#L22849) | `_scrt_lit_copy` | 바이트 단위 호출 rm(괄호 닫힘 rc)이 names 의 버퍼(목적지 인자가 이름 그대로)에 문자열 리터럴을 NUL 까지 복사하는가 | S2·S6·S8·S9 |
| [22874](vupdate.py#L22874) | `_scrt_raw_hit` | s[lo:hi] 의 바이트 단위 호출 가운데 인자에 names 의 이름이 든 것의 함수 이름(없으면 "") text(s 와 같은 자리의 원문)를 주면 문자열 리터럴을 NUL 까지 버퍼에 복사하… | S2·S6·S8·S9 |
| [22902](vupdate.py#L22902) | `_files_mentioning` | rels 가운데 글자 word 가 든 파일(스냅샷의 바이트에서 찾는다 | S2·S6·S8·S9 |
| [22928](vupdate.py#L22928) | `_scrt_src_files` | 보안 CRT 판정에 쓸 소스 파일 목록 | S2·S6·S8·S9 |
| [22932](vupdate.py#L22932) | `_scrt_raw_pkg` | 패키지 전체에서 names 가 바이트 단위 호출의 인자에 쓰이는 첫 곳 (파일, 함수) 또는 None | S2·S6·S8·S9 |
| [22951](vupdate.py#L22951) | `_decl_type` | 선언 글에서 name 의 타입 이름(한정자와 struct·class 를 뺀 마지막 낱말) | S2·S6·S8·S9 |
| [22962](vupdate.py#L22962) | `_scrt_type_raw` | (member) 패키지 어디서든 타입 tname(또는 그 필드 fld)이 바이트 단위로 쓰이는 첫 곳 (파일, 함수, 글) 또는 None. sizeof(타입), 필드 접근(.fld, ->fld… | S2·S6·S8·S9 |
| [23004](vupdate.py#L23004) | `_scrt_moves` | 포인터 p 를 옮기거나(p++, p += n) 주소를 넘기는(&p) 곳의 글(없으면 "") | S2·S6·S8·S9 |
| [23010](vupdate.py#L23010) | `_scrt_buf` | 보안 함수의 목적지(mode dest) 또는 원본(mode src) 식 하나가 크기를 아는 char 버퍼인가 | S2·S6·S8·S9 |
| [23194](vupdate.py#L23194) | `_scrt_offset` | buf + n, &buf[n]: 기준 배열 buf(이름 하나로 판정 | S2·S6·S8·S9 |
| [23223](vupdate.py#L23223) | `_scrt_nodecl` | 선언을 찾지 못한 이름의 까닭 | S2·S6·S8·S9 |
| [23234](vupdate.py#L23234) | `_scrt_alias` | (pointer) 지역 포인터 p 가 가리키는 버퍼의 크기 | S2·S6·S8·S9 |
| [23295](vupdate.py#L23295) | `_scrt_fn_external` | 함수(short, 클래스 cls 의 멤버면 cls)를 패키지 밖에서 부를 수 있다는 표지가 선언 쪽에 있는가 | S2·S6·S8·S9 |
| [23330](vupdate.py#L23330) | `_scrt_param` | (param) 함수 인자 p 의 버퍼 크기: 패키지에서 그 함수를 부르는 곳을 모두 찾아, 그 자리에 넘기는 버퍼의 크기를 따라간다 | S2·S6·S8·S9 |
| [23432](vupdate.py#L23432) | `_scrt_src_bytes` | 원본 식의 바이트(그 안의 문자열은 바이트-1 자까지) | S2·S6·S8·S9 |
| [23444](vupdate.py#L23444) | `_char_arr_bytes` | 그 자리에서 보이는 name 이 크기를 아는 char 1차원 배열이면 그 바이트(지역·멤버·전역 | — (호출 없음) |
| [23461](vupdate.py#L23461) | `_scrt_judge` | 보안 CRT 호출 하나(옛 호출이든 sLLM 이 바꾼 호출이든)를 바꿔도 동작이 같다고 증명되는가. [근거](물음)와 받는 쪽 검사(_scrt_llm_proof)가 이 함수 하나로 판정한다(지… | S2·S6·S8·S9 |
| [23548](vupdate.py#L23548) | `d_text_slice` | 근거에 보일 원문(가리지 않은 본문). aux 에 원문이 없으면 가린 본문 | S2·S6·S8·S9 |
| [23554](vupdate.py#L23554) | `_scrt_evidence` | [근거: 보안 함수로 바꿀 수 있는지] 보안 CRT 대상 줄마다 목적지·원본·형식의 최대 길이·뒤의 쓰임과 도구의 판정 | S6 |
| [23675](vupdate.py#L23675) | `_scrt_ev_assign` | 보안 CRT 이슈 하나에 판정을 적는다 | S6 |
| [23697](vupdate.py#L23697) | `_scrt_llm_proof` | sLLM 이 쓴 보안 CRT 호출 하나가 동작이 같다고 증명되는가 | S6 |
| [23729](vupdate.py#L23729) | `_is_hold_reason` | 안전성을 증명하지 못해(또는 검사를 하지 못해) 받지 않은 사유인가 | S6 |
| [23738](vupdate.py#L23738) | `_drop_why_by_issue` | 뺀 블록의 사유를 그 블록이 덮는 이슈마다 나눈다(작업 전체의 사유를 모으지 않는다) | S6 |
| [23753](vupdate.py#L23753) | `_hold_note` | 보류한 이슈의 사유 글 | S6 |
| [23762](vupdate.py#L23762) | `_secure_convert_check` | 3단계(R-T3-CRT-SECURE-REST)의 작업에서 sLLM 이 새로 쓴 보안 CRT 호출이 도구가 확인할 수 있는 꼴인지 본다 | S6 |
| [23845](vupdate.py#L23845) | `_code_norm` | 견주기용 코드 글: 주석과 줄 이음을 지우고, 문자열·글자 상수 밖의 공백을 없앤다(상수 안의 글은 그대로) | S6 |
| [23851](vupdate.py#L23851) | `_scrt_unconvert` | 글 안의 보안 CRT 호출 X_s(…, 목적지, 크기, …)을 옛 꼴 X(…, 목적지, …)로 되돌린 글(크기 인자를 빼고 이름의 _s 를 뗀다) | S6 |
| [23874](vupdate.py#L23874) | `_be_same_fn` | 수정 블록이 덮지 않은 컴파일 오류 이슈 가운데, 같은 함수 본문 안에 받은 수정이 있는 것의 번호 목록 | S6 |
| [23894](vupdate.py#L23894) | `_scope_check` | 받은 블록이 지침의 범위를 넘는지 본다 | S6 |
| [23955](vupdate.py#L23955) | `_soft_side` | 요청문(ASK) 이슈 가운데 '대상 줄만 고친다'로 볼 수 있는 것: 호출·이름을 바꾸는 단순 수정 의도 | S6 |
| [23963](vupdate.py#L23963) | `_stmt_lines` | line 을 품은 문장이 걸친 줄 번호들(위로는 앞 문장의 끝 ; { } : 다음 줄부터, 아래로는 ; { } 로 끝나는 줄까지 | S6 |
| [23985](vupdate.py#L23985) | `_edit_side_lines` | 받은 수정이 [수정 대상 줄]이 아닌 줄의 글도 바꿨는가 | S6 |
| [24002](vupdate.py#L24002) | `_blocked_header_lines` | 컴파일 검사를 막은 헤더(원본의 C1083)의 이름과 분류 | S9 |
| [24052](vupdate.py#L24052) | `_inc_where` | rel 이 직접 또는 헤더를 거쳐 base 이름의 헤더를 include 하는 첫 자리(파일:줄) | S9 |
| [24068](vupdate.py#L24068) | `_proj_label` | 파일을 실은 프로젝트 | S9 |
| [24077](vupdate.py#L24077) | `_seen_rel` | 컴파일 기록의 경로를 패키지 기준으로(스냅샷, 작업 폴더, 원본 패키지) | S9 |
| [24090](vupdate.py#L24090) | `_inc_line_of` | include 글 hn 이 파일 f 의 몇째 줄인가(모르면 0) | S9 |
| [24100](vupdate.py#L24100) | `_inc_chain_text` | include 경로 사슬을 글로 | S9 |
| [24107](vupdate.py#L24107) | `_inc_auto_lines` | 보고서 2절: 자동으로 더한 프로젝트 자체 헤더 폴더(번역 단위·구성별)와 실제로 고른 헤더(원본/수정본), 프로젝트마다 다른 같은 이름 헤더, 정하지 못한 헤더, 프로젝트 설정 보완 제안,… | S9 |
| [24180](vupdate.py#L24180) | `_l3_unverified` | 컴파일 검사를 할 수 있는 환경에서 마지막 컴파일 검사(L3)가 미수행인 변경 파일 [(파일, 사유)] | S9·완료 |
| [24192](vupdate.py#L24192) | `_guarantee_lines` | 보고서 2절의 보장 범위 | S9 |
| [24233](vupdate.py#L24233) | `_ask_of` | 이슈의 규칙 ID 가 요청 의도면 그 의도(dict), 아니면 None | S6 |
| [24238](vupdate.py#L24238) | `_task_iface` | 작업의 요청 의도가 선언을 바꾸는가: change / keep / ""(요청이 아니거나 모름·섞임) | S6 |
| [24245](vupdate.py#L24245) | `_ask_iface_conflict` | 선언을 바꾸는 요청(iface=change)이 기본 설정(영향도 검사)과 부딪히는가 | S5 |
| [24289](vupdate.py#L24289) | `_ask_iface_guidance` | 요청 분석의 iface 에 따른 지침 한 줄(요청 작업의 지침 끝에 붙인다) | S6 |
| [24300](vupdate.py#L24300) | `_request_guidance` | 규칙 카탈로그에 없는 ID 의 이슈에 붙일 수정 지침 | S6 |
| [24346](vupdate.py#L24346) | `_common_guidance` | 요청 파일의 공통 요청(common)을 [수정 지침] 뒤에 붙일 줄 목록으로 만든다 | S6 |
| [24379](vupdate.py#L24379) | `_const_index` | 패키지의 정수 상수 후보 색인(한 번 만든다) | S2·S6·S8·S9 |
| [24417](vupdate.py#L24417) | `_const_eval` | 정수 상수식 expr 의 값을 파일 rel 에서 보이는 #define·열거형으로 계산한다 | S6 |
| [24463](vupdate.py#L24463) | `_const_steps_text` | 값 계산에 쓴 정의 목록의 글: 'BUFF_SIZE = (HDR_LEN + BODY_LEN) Inc/conf.h:5, HDR_LEN = 16 Inc/conf.h:3' | S6 |
| [24474](vupdate.py#L24474) | `_const_ref` | 참고·근거에 넣는 상수 값 한 줄 | S6 |
| [24489](vupdate.py#L24489) | `_decl_dims` | 선언 글의 배열 차원 식 목록(초기값 앞까지). 'char sz[A][B + 1] = ...' -> ['A', 'B + 1'] | S6 |
| [24495](vupdate.py#L24495) | `_def_span` | 파일 rel 에서 위치 pos(정의가 시작하는 줄 안)의 정의 하나를 정확한 범위로 돌려준다 | S6 |
| [24519](vupdate.py#L24519) | `_cap_lines` | 글이 cap 글자를 넘으면 줄 경계에서 자르고 몇 줄 가운데 몇 줄을 넣었는지 적는다(앞부분을 정의 전체처럼 주지 않는다) | S6 |
| [24533](vupdate.py#L24533) | `_sx_layout_note` | 구조체 정의 항목 e 의 묶음(#pragma pack)과 배치 한 줄 | S6 |
| [24555](vupdate.py#L24555) | `_sx_entry_at` | 파일 rel 의 line 줄에서 시작하는 구조체 정의 항목(구조 분석의 것) | S6 |
| [24567](vupdate.py#L24567) | `_macro_ref_lines` | 매크로 이름 하나의 참고 줄: 객체 꼴이면 값(계산한 정의와 그 파일:줄), 값이 정수가 아니면 #define 원문(이어진 줄까지) | S6 |
| [24591](vupdate.py#L24591) | `_room_tokens` | 한 요청에서 지금 물음(used_tok, count_tokens 값) 말고 더 넣을 수 있는 입력 토큰. fits_limit 과 같은 계산(여유 10%, 출력 상한, 서버 몫) | S6 |
| [24598](vupdate.py#L24598) | `_tok_chars` | 토큰 수를 근거 글의 글자 수로 바꾼다 | S6 |
| [24603](vupdate.py#L24603) | `ref_budget_auto` | 처음 물음의 [참고: 선언] 상한을 송신 토큰 여유로 정하는가(limits.ref_budget: auto 기본, fixed 면 ref_chars 그대로) | S6 |
| [24608](vupdate.py#L24608) | `_snippet_cached` | find_symbol_snippet 의 결과를 이름별로 기억해 둔다(같은 이름을 작업마다 다시 찾지 않게) | S6 |
| [24623](vupdate.py#L24623) | `_global_index` | 파일 범위(어느 블록에도 들지 않은 자리)의 변수 선언 색인. {이름: [(파일, 선언 글, 배열인가, 포인터인가, 줄)]} 처음 필요할 때 한 번 만든다 | S2·S5·S6·S8·S9 |
| [24653](vupdate.py#L24653) | `_class_index` | 이름 있는 구조체·클래스 본문의 위치. {이름: [(파일, 여는 위치, 닫는 위치)]} | S2·S5·S6·S8·S9 |
| [24676](vupdate.py#L24676) | `lookup_decl` | 이름의 선언을 찾는다: 지역 -> 인자 -> (함수가 Class::method 면) 클래스 멤버 -> 파일 범위 | S2·S5·S6·S8·S9 |
| [24717](vupdate.py#L24717) | `_decl_where` | [참고: 선언]의 변수·멤버 줄 끝에 붙이는 갈래와 선언 위치 | S6 |
| [24739](vupdate.py#L24739) | `_decl_refs` | 대상 줄에 쓰인 이름의 선언 가운데 조각(a~b) 밖에 있는 것을 [참고: 선언]의 줄 목록으로 만든다 | S6 |
| [24913](vupdate.py#L24913) | `_ns_chain` | 파일 rel 의 위치 pos 를 감싼 이름공간 이름들(바깥 -> 안) | S6 |
| [24929](vupdate.py#L24929) | `_fn_full_scope` | 함수 정의 r(functions 표의 행)의 전체 소속: 감싼 이름공간 + 이름의 한정자. 'A::C::ping' 이면 'A::C', 자유 함수는 이름공간(없으면 '') | S6 |
| [24935](vupdate.py#L24935) | `_resolve_class` | 형식 글(예: 'A::C*', 'const Node&', 'C')이 가리키는 클래스·구조체 정의 하나 | S6 |
| [24970](vupdate.py#L24970) | `_member_type` | 구조체·클래스 정의 e 의 멤버 name 의 형식 글(이름 없는 공용체·구조체 안도 본다) | S6 |
| [24983](vupdate.py#L24983) | `_call_target` | 호출 name( 의 꼴: 한정자, 객체, 인자 수, 감싼 함수 | S6 |
| [25036](vupdate.py#L25036) | `_call_ref` | 호출 name( 의 참고로 붙일 함수 정의 하나를 고른다 | S6 |
| [25142](vupdate.py#L25142) | `_enclosing_refs` | 대상 위치를 감싼 제어문 가운데 머리 줄이 조각보다 위에 있는 것을 [참고: 감싼 구문]의 줄 목록으로 만든다(안쪽 3개까지) | S6 |
| [25156](vupdate.py#L25156) | `_snap_big` | 조각의 시작이나 끝이 큰 초기화 목록 안에 떨어지면, 그 목록이 속한 문장의 처음(선언 머리)과 끝(;)까지 넓힌다 | S6 |
| [25170](vupdate.py#L25170) | `_issue_coupled` | 이 이슈가 '결합 수정'인가 | S6 |
| [25198](vupdate.py#L25198) | `_norm_ret` | return/goto 문을 비교할 꼴로(빈칸 하나, return(X) -> return X) | S6 |
| [25207](vupdate.py#L25207) | `_fail_ref` | 요청(ASK) 작업에 붙이는 [참고: 이 함수의 실패 처리] | S6 |
| [25294](vupdate.py#L25294) | `_fail_check` | 요청(ASK) 작업의 받는 쪽 검사 | S6 |
| [25318](vupdate.py#L25318) | `_make_task` | 본문 text1 의 la~lb 줄을 조각으로 하는 작업 하나를 만든다 | S6 |
| [25424](vupdate.py#L25424) | `_function_head` | 분할 조각에 참고로 붙일 함수 앞부분(지역 변수 선언이 모여 있는 곳) | S6 |
| [25440](vupdate.py#L25440) | `plan_chunks` | 분할 순차: 한 번에 보낼 수 없는 구간을 문장 경계에서 나눠 조각 작업 목록을 만든다(나눌 수 없으면 None) | S6 |
| [25540](vupdate.py#L25540) | `_group_ledger` | 분할 순차: 앞 조각에서 수용된 수정을 '원문 => 바뀐 내용' 목록으로 요약한다(글자 수 제한) | S6 |
| [25562](vupdate.py#L25562) | `_est_out` | 이 작업의 응답(수정 블록)이 차지할 토큰 수의 추정 | S6 |
| [25567](vupdate.py#L25567) | `_register_tasks` | 작업 목록을 tasks 표에 넣고 번호를 붙인다 | S6 |
| [25596](vupdate.py#L25596) | `_scrt_prejudge` | R-T3-CRT-SECURE-REST 줄을 보내기 전에 [근거]와 같은 판정을 한다 | S6 |
| [25633](vupdate.py#L25633) | `plan_tasks` | T3(llm) 이슈를 파일별로 모아, 가까운 것끼리 한 작업으로 묶고 프롬프트에 넣을 조각을 만든다 | S6 |
| [25779](vupdate.py#L25779) | `_task_end_why` | sLLM 작업이 끝난 까닭(다시 묻지 않은 까닭)을 갈래로 세어 둔다 | S6 |
| [25818](vupdate.py#L25818) | `_ask_rej_report` | 보고서 줄: 기본 설정과 부딪혀 기각한 사용자 요청(보내기 전 기각 + 받는 쪽에서 기각 + 선언 유지 요청으로 풀 수 없음) | S9 |
| [25829](vupdate.py#L25829) | `_task_end_report` | 보고서 줄: sLLM 작업이 끝난 까닭별 작업 수(그중 1차 물음에서 끝난 수) | S9 |
| [25839](vupdate.py#L25839) | `_hold_ev_report` | 보고서 한 줄: 근거 부족(HOLD) 답의 근거 찾기 결과와 NO_CHANGE 를 보류로 읽은 수 | S9 |
| [25854](vupdate.py#L25854) | `_task_prompt` | sLLM 작업 하나의 요청 글 만들기 | S6 |
| [25867](vupdate.py#L25867) | `_replan` | 토큰 한도에 걸린 작업을 더 작게 다시 만든다 | S6 |
| [25931](vupdate.py#L25931) | `_explain_no_calls` | 수정 요청을 한 건도 보내지 않을 때 그 이유를 모아 로그와 보고서에 낸다(조용히 끝나지 않게 한다) | S6 |
| [26004](vupdate.py#L26004) | `impact_mode` | 영향도(report, limit, propagate). --fix-level 이 정한다: 1·2 limit, 3 propagate | 시작·S5·S6·S9 |
| [26011](vupdate.py#L26011) | `post_check_on` | --post-check 의 값 | S6 |
| [26022](vupdate.py#L26022) | `_tok_norm` | 주석과 공백을 무시한 토큰열 | S6 |
| [26027](vupdate.py#L26027) | `_scope_block` | namespace, extern "C" 블록인가(그 안은 파일 범위로 본다) | S6 |
| [26032](vupdate.py#L26032) | `_decl_name` | 선언의 글에서 이름을 뽑는다 | S6 |
| [26050](vupdate.py#L26050) | `_diff_span` | 수정(text[start:end] -> after)에서 실제로 다른 글의 범위(text 기준) | S6 |
| [26065](vupdate.py#L26065) | `_iface_change` | 수정 하나(text[start:end] -> after)가 인터페이스(다른 곳에서 이름으로 쓰는 선언)를 바꾸는지 본다 | S6 |
| [26145](vupdate.py#L26145) | `_fn_spans` | 파일 rel 의 함수 범위 [(서명 시작, 본문 시작, 끝, 이름)] | S6 |
| [26156](vupdate.py#L26156) | `_name_sites` | 이름(짧은 이름)이 나오는 모든 곳(스냅샷 기준). [{"rel", "pos", "line", "kind": use/def/decl, "call", "member", "fn", "scope"}… | S6 |
| [26191](vupdate.py#L26191) | `_shadowed` | 쓰인 곳 s 에서 이름이 그 함수의 지역 변수나 인자를 가리키는가 | S6 |
| [26202](vupdate.py#L26202) | `_writable` | 도구가 고칠 수 있는 파일인가(같은 바이트로 다시 쓸 수 있는 소스이고, 제외·백업이 아니다) | S5·S6 |
| [26214](vupdate.py#L26214) | `_out_of_scope` | --only 로 정한 처리 범위 밖인가 | S6 |
| [26219](vupdate.py#L26219) | `_export_names` | 패키지 밖에서 쓸 수 있다고 표시된 이름: .def 파일의 EXPORTS, 예외 파일의 exports | S6 |
| [26246](vupdate.py#L26246) | `_includers` | 헤더 -> 그 헤더에 include 로 닿는 소스(.c, .cpp 등 헤더가 아닌 파일)의 집합 | S6·S8 |
| [26260](vupdate.py#L26260) | `_file_projects` | 파일 rel 이 들어가는 링크 단위(프로젝트 파일)의 집합 | S6·S8 |
| [26283](vupdate.py#L26283) | `_def_is_static` | 함수 정의(functions 표의 한 줄)의 머리에 static 이 있는가 | S6 |
| [26293](vupdate.py#L26293) | `_fn_scope` | 바뀐 자유 함수가 닿는 범위로 영향받는 곳과 같은 이름의 정의를 가른다 | S6 |
| [26363](vupdate.py#L26363) | `_fgrp_note` | propagate: 요청(ASK-…)이 바꾼 함수 머리를 (요청, 이름)으로 모은다 | S6 |
| [26386](vupdate.py#L26386) | `_fgrp_settle` | propagate: 한 요청이 같은 이름 함수의 머리를 여러 곳(다른 파일의 static, 다른 프로젝트, 선언과 정의)에서 바꿨는데 그 가운데 하나라도 들어가지 못했으면, 그 요청의 그 이름… | S6 |
| [26436](vupdate.py#L26436) | `_param_kind` | 인자 타입의 종류: num(정수·실수), str(문자열을 받음), vptr(void*), ptr(그 밖의 포인터), None(모름: 참조, 클래스, 모르는 typedef) | S6 |
| [26452](vupdate.py#L26452) | `_var_kind` | find_decl 이 찾은 변수 선언의 종류: num, cstr(char 포인터·배열), ptr(그 밖의 포인터·배열), str(CString 등), None(모름) | S6 |
| [26472](vupdate.py#L26472) | `_arg_kind` | typeof(이름) 이 있으면 맨 이름 하나인 인자는 그 변수의 선언으로 종류를 정한다(C-12) | S6 |
| [26482](vupdate.py#L26482) | `_arg_kind0` | 호출 인자 글 하나의 종류: str(문자열 리터럴), zero(0, NULL, nullptr), num(그 밖의 수 리터럴, sizeof, __LINE__), addr(&이름), None(모름) | S6 |
| [26496](vupdate.py#L26496) | `_kind_ok` | 인자 종류 ak 를 인자 타입 종류 pk 에 넘길 수 있는가(모르면 된다고 본다) | S6 |
| [26515](vupdate.py#L26515) | `_call_args` | 호출 글 f(a, b) 의 인자 글 목록 | S6 |
| [26525](vupdate.py#L26525) | `_kind_bind` | 호출(인자 n 개)이 묶일 수 있는 선언들 | S6 |
| [26544](vupdate.py#L26544) | `_scope_na_reason` | 범위 확인 답에서 '해당 없음'의 이유 | S6 |
| [26551](vupdate.py#L26551) | `_scope_ask_max` | 요청문 하나의 sLLM 호출 상한 | S6 |
| [26558](vupdate.py#L26558) | `_scope_key` | 같은 이름 함수의 범위 열쇠: static 이면 ("file", 경로), 그 밖은 ("proj", 프로젝트 집합) | S6 |
| [26566](vupdate.py#L26566) | `_scope_missing` | 요청(ASK-…)이 대상으로 잡은 같은 이름 함수의 선언·정의 줄 가운데, 그 범위에서 머리를 바꾼 작업이 없는 것 | S6 |
| [26605](vupdate.py#L26605) | `_scope_ask` | (A1 다, propagate) _scope_missing 의 범위를 그 작업에 전용 물음으로 한 번 더 보낸다 | S6 |
| [26649](vupdate.py#L26649) | `_scope_reask` | 범위 확인 물음의 답이 애매한(머리를 바꾸지도, NOT_APPLICABLE 줄을 쓰지도 않은) 작업에 형식만 한 번 더 묻는다 | S6 |
| [26673](vupdate.py#L26673) | `_scope_settle` | (A1 다) 범위 확인 물음의 답을 정리한다(_fgrp_settle 앞) | S6 |
| [26700](vupdate.py#L26700) | `_scope_report_lines` | impact.md 에 붙일 '같은 요청의 다른 범위' 절(report·limit 은 묻지 않고 적기만 한다) | S6 |
| [26718](vupdate.py#L26718) | `_impact_eval` | 인터페이스 변경 하나의 영향받는 곳과 막을 사유 | S6 |
| [26786](vupdate.py#L26786) | `_impact_record` | out/impact.md 에 낼 한 줄을 모은다 | S6 |
| [26800](vupdate.py#L26800) | `_virtual_named` | 패키지 어디에선가 이름 short 가 가상 함수로 선언됐는가(virtual ... short( 또는 short(...) override) | S5·S6 |
| [26819](vupdate.py#L26819) | `_hard_iface` | 컴파일로 잡히지 않고 동작이 바뀔 수 있는 함수 머리 변경의 사유(없으면 "") | S6 |
| [26836](vupdate.py#L26836) | `_impact_on_accept` | sLLM 수정 블록들의 인터페이스 변경을 보고 모드에 따라 판정한다 | S6 |
| [26912](vupdate.py#L26912) | `_func_sig` | 함수 선언의 꼴(이름, 인자의 타입 목록) | S6 |
| [26933](vupdate.py#L26933) | `_impact_scope_bad` | 전파 작업(영향받는 곳을 고치는 작업)의 수정 블록 가운데 영향받는 줄에 닿지 않는 것 | S6 |
| [26948](vupdate.py#L26948) | `_impact_commit` | 받은 수정의 전파를 예약한다(수용이 정해진 뒤에 부른다) | S6 |
| [26967](vupdate.py#L26967) | `_cset_of` | 작업 t 의 변경 묶음 번호 | S6 |
| [26976](vupdate.py#L26976) | `_impact_static` | 규칙·요청사항 수정의 인터페이스 변경(보고만) | S6 |
| [26994](vupdate.py#L26994) | `_impact_plan` | 전파 예약(ctx._prop_queue)을 영향받는 곳의 이슈로 만들고 작업으로 계획한다 | S6 |
| [27096](vupdate.py#L27096) | `_reject_task_edits` | 작업 tid 의 살아 있는 sLLM 수정을 모두 기각한다(held 면 대기로 둔 것도) | S6 |
| [27111](vupdate.py#L27111) | `_reopen_task` | 작업 t 를 다시 물을 수 있게 연다: 받은 수정은 빼고(새 답으로 바꾼다), 이슈는 open, 작업은 retry, 시도 수와 받은 글은 비운다 | S6 |
| [27123](vupdate.py#L27123) | `_name_rx` | 이름들 가운데 하나가 낱말로 든 글을 찾는 정규식(없으면 None) | S6 |
| [27129](vupdate.py#L27129) | `_drop_named` | 작업 tid 의 살아 있는 sLLM 수정 가운데 이름(names)을 건드린 것만 되돌린다 | S6 |
| [27143](vupdate.py#L27143) | `_cset_fail` | 변경 묶음 하나를 실패로 하고 그 묶음의 수정을 되돌린다 | S6 |
| [27172](vupdate.py#L27172) | `_cset_settle` | 작업이 끝난 변경 묶음을 정리한다 | S6 |
| [27192](vupdate.py#L27192) | `_merged_spans` | 병합 본문과, 살아 있는 수정마다 병합 본문에서의 범위 | S6·S8 |
| [27229](vupdate.py#L27229) | `_header_includers` | 헤더 rel 을 직접 또는 다른 헤더를 거쳐 include 하는 소스 파일을 가까운 것부터 n 개(깊이 -> 같은 폴더 -> 경로 순). n 이 None 이면 모두 | S6·S8 |
| [27248](vupdate.py#L27248) | `_diag_rel` | 컴파일러가 낸 진단의 파일 경로를 패키지 안 경로로 바꾼다 | S6·S8 |
| [27260](vupdate.py#L27260) | `_quoted_names` | 오류 글이 따옴표로 가리키는 이름들(함수, 변수, 타입) | S6·S8 |
| [27268](vupdate.py#L27268) | `_precheck_units` | 컴파일할 소스와, 그 소스로 확인하는 파일 | S6 |
| [27285](vupdate.py#L27285) | `_precheck_compile` | 병합 결과를 work/precheck 에 쓰고 컴파일해 새 오류를 모은다 | S6 |
| [27340](vupdate.py#L27340) | `_attach_errors` | 오류(줄, 글)마다 원인 후보 수정을 찾는다 | S6·S8 |
| [27358](vupdate.py#L27358) | `_isolate` | 오류의 원인을 가린다 | S6·S8 |
| [27413](vupdate.py#L27413) | `_attach_all` | 컴파일 오류를 그 오류를 낸 수정에 붙인다 | S6·S8 |
| [27464](vupdate.py#L27464) | `_review_chunks` | 재검토할 수정을 가까운 것끼리 묶는다 | S6 |
| [27480](vupdate.py#L27480) | `_edit_guide` | 재검토 물음에 붙일 수정의 지침(한 줄) | S6 |
| [27494](vupdate.py#L27494) | `_post_review` | sLLM 재검토(빌드로 확인할 수 없는 파일) | S6 |
| [27567](vupdate.py#L27567) | `_post_keep_rest` | 재시도 뒤에도 검사에 걸린 작업: 걸린 수정(원인)과, 그것이 건드린 '머리가 바뀐 함수'의 같은 작업 수정만 뺀다 | S6 |
| [27601](vupdate.py#L27601) | `_rg_groups_by_edit` | 수정 id -> (계약 id, 묶음 열쇠, 묶음) | S6 |
| [27613](vupdate.py#L27613) | `_rg_exclude` | 묶음 g 의 수정(선언, 초기화, 사용처)을 함께 반영에서 뺀다 | S6·S8 |
| [27635](vupdate.py#L27635) | `_rg_post_flag` | 사후 검토가 묶음의 수정을 지적함: 병합한 결과로 그 묶음의 쓰임을 더 깊이(따라가는 깊이 2배) 따라가 코드로 위험(칸보다 더 읽거나 씀, NUL 근거 없는 문자열 읽기, 포인터 보관)이 확… | S6 |
| [27664](vupdate.py#L27664) | `_post_check` | 수정 뒤 검사(고정 로직) | S6 |
| [27802](vupdate.py#L27802) | `_s6_next` | sLLM 단계의 한 차례가 끝난 뒤: 변경 묶음을 정리하고, 전파할 것이 있으면 전파 작업을, 없으면 수정 뒤 검사의 재시도 작업을 돌려준다 | S6 |
| [27819](vupdate.py#L27819) | `_impact_hold` | 병합 단계의 처음에 부른다: 전파가 대기로 남은 변경 묶음의 수정을 이번 결과에서 다시 뺀다(병합 단계가 held 를 되살리므로) | S7 |
| [27826](vupdate.py#L27826) | `_impact_reset` | sLLM 단계에 들어올 때 영향도와 수정 뒤 검사의 상태를 비운다 | S6 |
| [27846](vupdate.py#L27846) | `_impact_finish` | sLLM 단계의 끝: 규칙 수정의 영향을 보태고, 수정마다 확인 수준을 적고, out/impact.md 와 요약을 낸다 | S6 |
| [27934](vupdate.py#L27934) | `_impact_report_lines` | 보고서에 붙일 영향도와 수정 뒤 검사의 요약 | S9 |
| [27969](vupdate.py#L27969) | `_cf_task` | 수정 레코드를 만든 작업(이번 단계의 작업 표에서) | S6 |
| [27975](vupdate.py#L27975) | `_cf_ids` | 겹친 수정 묶음의 수정 ID | S6 |
| [27979](vupdate.py#L27979) | `_cf_groups` | 같은 줄을 고친 수정의 묶음(규칙 수정 반영 본문 기준의 살아 있는 수정과 후보) | S6 |
| [27992](vupdate.py#L27992) | `_cf_reqs` | 후보를 만든 요청(이슈의 규칙/요청과 제목) | S6 |
| [28001](vupdate.py#L28001) | `_cf_open` | 겹친 수정 묶음을 수동 검토로 열기 | S6 |
| [28006](vupdate.py#L28006) | `_cf_ask` | 후보를 sLLM 에 다시 고르게 한다 | S6 |
| [28047](vupdate.py#L28047) | `_conflict_rejudge` | S6 끝: 같은 줄을 서로 다르게 고친 수정(다른 작업의 수정, 같은 작업의 겹친 수정 후보)을 후보 A/B/C 로 묶어 정한다 | S6 |
| [28175](vupdate.py#L28175) | `_conflict_rejudge_safe` | 재판정이 오류로 멈추면 후보를 모두 빼고(먼저 받은 수정이 남는다) 경고만 남긴다 | S6 |
| [28185](vupdate.py#L28185) | `_conflict_report_lines` | 보고서의 겹친 수정 절 | S9 |
| [28193](vupdate.py#L28193) | `s6_llm` | S6 sLLM수정: 규칙이 못 고친 이슈만 sLLM 에 묻고 답을 검사 | **S6** |
| [28247](vupdate.py#L28247) | `_new_names` | rel 의 살아 있는 수정이 새로 쓰게 된 바깥 이름(함수 호출, 선언의 타입) | S6 |
| [28277](vupdate.py#L28277) | `_inc_has` | rel(과 include 로 닿는 패키지 파일)에 hdr 의 include 가 이미 있는가(<cstring> 같은 C++ 이름도 본다) | S6 |
| [28294](vupdate.py#L28294) | `_auto_inc_llm` | 표에 없는 새 이름의 헤더를 sLLM 에 묻는다(파일 하나에 한 번) | S6 |
| [28320](vupdate.py#L28320) | `_auto_includes` | sLLM 단계의 끝: 수정이 새로 쓰게 된 이름의 선언이 그 파일에서 보이지 않으면 표준 C 헤더를 include 한다 | S6 |
| [28399](vupdate.py#L28399) | `_auto_include_prune` | 자동으로 넣은 include 가운데 그것을 필요로 한 수정이 모두 빠진 것을 뺀다 | S8 |
| [28414](vupdate.py#L28414) | `_auto_include_lines` | 보고서에 붙일 자동 include 의 요약 | S9 |
| [28434](vupdate.py#L28434) | `_s6_finalize` | S6 의 모든 요청이 끝난 뒤의 정리 | S6 |
| [28470](vupdate.py#L28470) | `_s6_core` | keep: 앞 차례의 작업과 수정을 그대로 두고, 지금 열린 이슈(고른 주제의 곳)만 새 작업으로 보낸다 | S6 |
| [28497](vupdate.py#L28497) | `_mark_rule_covered` | 규칙 수정이 이미 바꾼 범위 안의 sLLM 대상 이슈를 '규칙 수정 범위에 포함됨'으로 닫는다 | S6 |
| [28511](vupdate.py#L28511) | `_s6_core_send` | _s6_core 의 본체: 열린 이슈로 작업을 만들어 보내고 받는다 | S6 |
| [28953](vupdate.py#L28953) | `_unused_new_decl` | 수정한 글(마스킹)에서 n 을 선언만 하고 쓰지 않는가 | S6 |
| [28967](vupdate.py#L28967) | `_decl_names` | 마스킹한 코드 조각에서 선언된 이름을 뽑는다 | S6·S7 |
| [28983](vupdate.py#L28983) | `_code_names` | 패키지의 소스 코드에 실제로 나오는 이름 전부(주석과 문자열 안은 뺀다) | S5·S6·S8 |
| [28997](vupdate.py#L28997) | `_package_names` | 새 이름 검사에서 '아는 이름'으로 칠 것: 코드의 이름, 규칙 지침에 나오는 이름, 공통 요청에 나오는 이름 | S6 |
| [29027](vupdate.py#L29027) | `_unknown_secure_names` | 수정에 새로 생긴 '_s 로 끝나는 함수 호출' 가운데 조각, 패키지, C 런타임 어디에도 없는 이름을 찾는다 | S6 |
| [29047](vupdate.py#L29047) | `_edit_grade` | 수정 하나가 미치는 범위의 등급(요구사항 E2). 1: 함수 본문 안, 2: 파일 안(static 선언·static 함수 머리), 3: 파일 밖에 영향 | S6 |
| [29057](vupdate.py#L29057) | `_edit_checks` | 수정 블록들의 추가 검사 | S6 |
| [29127](vupdate.py#L29127) | `_dup_decl_check` | 병합(S7) 직전에 부른다 | S7 |
| [29191](vupdate.py#L29191) | `_forced_hits` | _forced_check 의 꼴이 나온 곳 | S6 |
| [29205](vupdate.py#L29205) | `_forced_check` | 정의 없이 다시 물은 작업(--force-fix true)의 수정 블록 가운데, 정의를 모르는 이름에 크기·필드·캐스팅을 새로 붙인 것을 찾는다 | S6 |
| [29227](vupdate.py#L29227) | `_overload_table` | 패키지의 자유 함수(클래스 밖) 선언·정의를 이름마다 모은다: {이름: [(최소 인자 수, 최대 인자 수, 선언 글, 파일, 줄, 인자 타입)]} | S6 |
| [29249](vupdate.py#L29249) | `_ovl_ptype` | 인자 선언 하나의 타입(기본값과 이름을 뗀 글) | S6·S8 |
| [29259](vupdate.py#L29259) | `_calls_of` | text 안의 자유 함수 호출 name(...) 들의 (인자 수, 호출 글) | S6 |
| [29277](vupdate.py#L29277) | `_req_says` | 작업 t 의 요청(ASK-…)의 원문에 바뀐 뒤의 호출 꼴이 그대로(띄어쓰기는 보지 않음) 있는가 | S6 |
| [29291](vupdate.py#L29291) | `_overload_check` | sLLM 이 고친 호출의 인자 수가 바뀌어 다른 겹지정(또는 기본 인자 범위가 다른 선언)에 묶이는지 본다 | S6 |
| [29363](vupdate.py#L29363) | `_case39` | 겹지정 '확인 필요'의 인자가 멤버·전역 변수라 종류를 정하지 않은 자리를 확인 사례로 남긴다 | S6 |
| [29395](vupdate.py#L29395) | `_overload_note` | 겹지정 항목을 보고서용으로 모은다(같은 자리·같은 결과는 한 번) | S6 |
| [29409](vupdate.py#L29409) | `_overload_report_lines` | 보고서의 오버로드 절 | S9 |
| [29430](vupdate.py#L29430) | `_decl_types_in` | 수정 글(text)에 든 name 의 선언·정의 머리들의 인자 타입 목록(정의의 { 가 다음 줄에 있어도 찾는다) | S6·S8 |
| [29440](vupdate.py#L29440) | `_same_fn_scope` | 파일 rel 의 호출이 수정 e 가 바꾼 함수를 부를 수 있는가. static 정의는 그 파일 안, 그 밖은 같은 프로젝트(링크 단위) | S6 |
| [29449](vupdate.py#L29449) | `_decl_head_ok` | _DECL_RX 의 찾음 m 이 선언·정의의 머리인가(앞에 타입이 있다) | S6·S8 |
| [29455](vupdate.py#L29455) | `_decl_rows` | 문서 d 의 자유 함수(클래스 밖) 선언·정의: [(이름, 최소 인자 수, 최대 인자 수, 인자 타입, 선언 글, 줄, 인자 미지정)] | S6 |
| [29496](vupdate.py#L29496) | `_arity_settle` | 인자 수 정합 검사 | S6 |
| [29620](vupdate.py#L29620) | `_impact_site_ok` | 영향받는 곳에 이미 들어간 다른 수정이 바뀐 선언에 맞는가(함수: 그 수정 안의 호출이 모두 새 선언의 인자 수에 맞다) | S6 |
| [29643](vupdate.py#L29643) | `_handle_response` | 응답 하나를 처리한다 | S6 |

<a id="s18"></a>
## S7 병합 — 수정 레코드를 적용해 결과 파일을 만든다

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [30162](vupdate.py#L30162) | `build_merged` | 파일 하나의 병합 결과 본문을 만든다(파일은 쓰지 않는다) | S6·S7·S8·S9 |
| [30177](vupdate.py#L30177) | `write_merged` | 병합 본문을 파일로 쓴다 | S6·S7·S8·S9 |
| [30195](vupdate.py#L30195) | `s7_merge` | S7 병합: 수정 기록을 합쳐 결과 파일 쓰기 | **S7** |

<a id="s19"></a>
## S8 검증 — 결과 파일 검증과 되돌림

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [30255](vupdate.py#L30255) | `verify_static` | L0~L2 검사: 괄호·#if 균형, 새 include, 자동 치환 재탐지 | S8 |
| [30296](vupdate.py#L30296) | `_compile_flags` | rel 이 속한(또는 가장 가까운) 프로젝트의 구성에서 cl 옵션을 만든다 | S2·S6·S8·S9 |
| [30327](vupdate.py#L30327) | `compile_workers` | 컴파일 검사 동시 수 | S6·S8 |
| [30332](vupdate.py#L30332) | `_compile_plan` | rel 의 컴파일 검사에 쓸 값을 모은다 | S2·S6·S8·S9 |
| [30362](vupdate.py#L30362) | `_plan_tu` | 컴파일하는 파일이 번역 단위면 그 경로 | S2·S6·S8·S9 |
| [30368](vupdate.py#L30368) | `_compile_run` | L3: 병합 결과와 스냅샷을 각각 cl /Zs 로 검사해 새로 생긴 오류만 본다 | S6·S8 |
| [30387](vupdate.py#L30387) | `_cc_load` | 같은 입력의 컴파일 결과 기록(compile_cache.json) | 시작 |
| [30399](vupdate.py#L30399) | `_cc_save` | 컴파일 결과 캐시 저장 | 완료 |
| [30412](vupdate.py#L30412) | `_cc_file` | 파일의 해시와 include 글 목록(파일 시각과 크기가 같으면 다시 읽지 않는다) | S6·S8 |
| [30433](vupdate.py#L30433) | `_cc_key` | 컴파일 한 번의 입력 키: 도구, 대상, 옵션(실행 폴더 경로는 뺌), 소스와 include 로 닿는 패키지 파일의 내용 | S6·S8 |
| [30477](vupdate.py#L30477) | `_cc_get` | 컴파일 결과 캐시 읽기 | S6·S8 |
| [30486](vupdate.py#L30486) | `_trace_cl` | C31: 컴파일 한 번(기록을 다시 썼는지, 진단 건수와 앞 3개) | S6·S8 |
| [30499](vupdate.py#L30499) | `_cc_rel_diags` | 진단의 파일 경로를 컴파일 폴더 기준(<ROOT>/…)으로 바꾼다 | S6·S8 |
| [30514](vupdate.py#L30514) | `_cc_abs_diags` | 기록의 <ROOT>/… 경로를 지금 컴파일 폴더의 경로로 되돌린다 | S6·S8 |
| [30526](vupdate.py#L30526) | `_cc_put` | 컴파일 결과 캐시에 넣기 | S6·S8 |
| [30542](vupdate.py#L30542) | `_inc_seen_note` | /showIncludes 의 기록에서 자동으로 더한 헤더를 실제로 어디에서 골랐는지 적는다 | S6·S8 |
| [30563](vupdate.py#L30563) | `_compile_run1` | 프로젝트 하나의 설정(cfg, pdir)으로 원본과 수정본을 컴파일해 새 오류를 본다 | S6·S8 |
| [30670](vupdate.py#L30670) | `_diag_loc_map` | 진단 비교용 줄 대응 {수정 전 줄: 수정 뒤 줄 집합}(_line_map_sets) | S6·S8 |
| [30686](vupdate.py#L30686) | `_diag_line_map` | 수정 전(root_a)과 수정 뒤(root_b)의 같은 파일에서 줄 번호의 대응 {전: 뒤} | — (호출 없음) |
| [30703](vupdate.py#L30703) | `verify_compile` | 파일 하나의 컴파일 검사(주 스레드용) | — (호출 없음) |
| [30708](vupdate.py#L30708) | `_precompile` | 변경 파일의 컴파일 검사를 미리 병렬로 돌려 둔다 | S8 |
| [30730](vupdate.py#L30730) | `_rebase_post_rule` | rel 의 스냅샷 기준 수정 가운데 일부가 빠졌을 때(old_e0: 빠지기 전의 스냅샷 기준 수정들), post_rule 기준 수정(sLLM)의 위치를 새 기준으로 옮긴다 | S8 |
| [30770](vupdate.py#L30770) | `_s8_iface_names` | 이번 실행의 sLLM·요청사항 수정이 머리(선언·정의)를 바꾼 이름 | S6·S8 |
| [30784](vupdate.py#L30784) | `_s8_drop` | 검증 단계에서 수정을 뺀다(H-30) | S8 |
| [30839](vupdate.py#L30839) | `_s8_compile` | 검증의 컴파일 검사 | S8 |
| [30910](vupdate.py#L30910) | `_s8_causes` | 새 컴파일 오류의 원인 수정 | S8 |
| [30926](vupdate.py#L30926) | `_layout_drop_ids` | 배치 검사에서 불합격한 구조체의 offsetof 치환 수정 | S8 |
| [30946](vupdate.py#L30946) | `_s8_file` | 파일 하나의 검증 | S8 |
| [31057](vupdate.py#L31057) | `s8_verify` | S8 검증: 바뀐 파일마다 L0~L3 검사, 걸린 수정 빼고 다시 검사 | **S8** |
| [31103](vupdate.py#L31103) | `_live_edit_map` | 반영 중인 수정 번호 -> 파일 | S8 |
| [31108](vupdate.py#L31108) | `_s8_final_conditions` | 최종 조건 검사와 다시 검증 | S8 |
| [31141](vupdate.py#L31141) | `_requests_check_reset` | 계약 검사(_requests_check)를 다시 하기 전에 앞 결과(E4 검증 기록, 그 검사가 남긴 수동 검토, 계약의 어긋남 표시)를 지운다 | S8 |
| [31155](vupdate.py#L31155) | `_s8_reverify` | 최종 조건 검사가 바꾼 파일만 다시 검증한다(헤더면 그 헤더를 include 하는 소스도) | S8 |

<a id="s20"></a>
## S9 산출 — diff, 보고서, 매니페스트, 수동 검토 목록

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [31204](vupdate.py#L31204) | `_table` | 마크다운 표 만들기 | S0·S1·S2·S5·S6·S9 |
| [31210](vupdate.py#L31210) | `prompt_version` | 프롬프트의 판(요구사항 B7) | S9 |
| [31219](vupdate.py#L31219) | `_struct_outcome_lines` | 보고서: 배열 -> 구조체 요청의 성과를 실제로 반영한 수정 레코드로 구분해 센다 | S9 |
| [31335](vupdate.py#L31335) | `_extra_report_lines` | 보고서 7절 뒤에 붙는 부분: 변경 계약(E3, E4, E6), 빌드 로그에서 넣은 이슈(F8), 예외로 건너뛴 탐지(C11), 규칙 후보(C12) | S9 |
| [31474](vupdate.py#L31474) | `_scrt_cause_lines` | 보고서: 3단계 보안 CRT 줄(R-T3-CRT-SECURE-REST) 가운데 바꾸지 않은 줄의 원인 표 | S9 |
| [31515](vupdate.py#L31515) | `_issue_final_recheck` | 최종 병합 결과로 이슈의 표시를 다시 본다 | S9 |
| [31590](vupdate.py#L31590) | `_line_map` | 줄 목록 al -> bl 의 차이에서 al 의 줄(1부터) 집합 lines 가 bl 의 어느 줄로 가는가 | S9 |
| [31611](vupdate.py#L31611) | `_fixed_rule_recheck` | sLLM 수정으로 '고침'이 된 규칙 이슈를 최종 반영 본문에서 원래 규칙으로 다시 탐지한다 | S9 |
| [31683](vupdate.py#L31683) | `_manual_rule_recheck` | 규칙이 만든 일반 수동 검토 이슈를 최종 반영 본문에서 원래 규칙으로 다시 탐지한다 | S9 |
| [31786](vupdate.py#L31786) | `_lossy_report_lines` | 보고서 3절: 인코딩을 판별하지 못한 파일(바꿔 읽어 찾기·보고만 한 것, 읽지 않은 것) | S9 |
| [31821](vupdate.py#L31821) | `_hold_group` | 수동 검토·보류 이슈 한 줄의 갈래 번호(_HOLD_GROUPS) | S9 |
| [31843](vupdate.py#L31843) | `_summary_data` | 요약에 쓰는 수. report.md 의 '한눈에' 와 summary.md 가 같은 값을 쓴다 | S9 |
| [31870](vupdate.py#L31870) | `_summary_glance` | '한눈에' 표와 '지금 할 일'(줄 목록) | S9 |
| [31913](vupdate.py#L31913) | `_summary_lines` | out/summary.md 의 줄 | S9 |
| [31952](vupdate.py#L31952) | `s9_report` | S9 산출: 최종 재판정·diff·보고서·목록 | **S9** |

<a id="s21"></a>
## M10b 재처리 — (0.14.0) 끝난 실행의 실패만 다시 처리한다(--retry)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [32264](vupdate.py#L32264) | `_retry_site_key` | 이슈 하나(곳)의 키 | S6·S9 |
| [32269](vupdate.py#L32269) | `_retry_classify` | 실패한 이슈의 구분(F1~F5) | S9 |
| [32291](vupdate.py#L32291) | `_retry_topic_key` | 재처리 주제 묶음 키 | S9 |
| [32300](vupdate.py#L32300) | `_retry_topics` | 지금 상태의 실패를 주제로 묶는다 | S9 |
| [32368](vupdate.py#L32368) | `_retry_ident_index` | 패키지 파일의 이름(낱말) -> 처음 나온 곳 '경로:줄' | S9 |
| [32390](vupdate.py#L32390) | `_retry_name_hint` | F5 '모델이 낸 이름이 코드에 없음' | S9 |
| [32420](vupdate.py#L32420) | `_retry_list_text` | out/retry_list.md 의 글 | S9 |
| [32477](vupdate.py#L32477) | `_retry_parse` | 고친 목록을 읽는다 | 시작 |
| [32530](vupdate.py#L32530) | `_retry_ro_meta` | 기준 실행 DB 의 meta 읽기(읽기 전용) | 시작 |
| [32539](vupdate.py#L32539) | `_retry_open_base` | 기준 실행이 재처리할 수 있는 실행인지 보고(끝남, 같은 판, 탐지만 한 실행이 아님), 목록을 읽는다 | 시작 |
| [32583](vupdate.py#L32583) | `_retry_warn_ignored` | 재처리에서 무시되는 옵션 경고 | 시작 |
| [32590](vupdate.py#L32590) | `_retry_new_dir` | 기준 폴더 옆에 새 폴더(이름_r1, _r2 …)를 만든다 | 시작 |
| [32603](vupdate.py#L32603) | `_retry_push` | 51: 재처리가 끝나면 기준 폴더의 스냅샷을 지운다 | 완료 |
| [32622](vupdate.py#L32622) | `_retry_orig_files` | 기준 실행이 스냅샷에 복사한 파일(해시를 적어 둔 것): [(경로, 해시)] | 시작 |
| [32631](vupdate.py#L32631) | `_retry_orig_diff` | 원본 패키지의 파일이 기준 실행 때와 다른 것(없어짐 포함)의 경로 목록 | 시작 |
| [32644](vupdate.py#L32644) | `_retry_copy_base` | 기준 실행의 스냅샷, 상태(state.db), 컴파일 기록을 새 폴더로 복사한다 | 시작 |
| [32663](vupdate.py#L32663) | `_retry_site_why` | 그 곳의 지난번 실패 사유(곳마다 따로 | 시작 |
| [32670](vupdate.py#L32670) | `_retry_prepare` | 재처리 실행의 준비: 원본이 바뀌었는지 보고, 고른 주제를 다시 열고, 코멘트(곳마다)와 막을 실패를 meta 에 적는다 | 시작 |
| [32733](vupdate.py#L32733) | `_retry_s5` | 재처리의 S5: 기준 실행의 요청 분석 결과(의도, 조건, 배열 요청)를 다시 싣는다 | S5 |
| [32802](vupdate.py#L32802) | `_retry_s6_setup` | S6 의 처음: 재처리 차례 B 면 지금 이슈 번호로 코멘트(곳마다)를 맞춘다(재처리의 S5 가 F5 요청의 이슈를 다시 만들어 번호가 바뀔 수 있다) | S6 |
| [32814](vupdate.py#L32814) | `_retry_phase_b` | 재처리의 sLLM 단계를 준비한다 | S6 |
| [32846](vupdate.py#L32846) | `_view_spans` | 조각에 반영한 기준 실행의 수정들이 고친 뒤 본문에서 차지하는 범위 [(시작, 끝)] | S6 |
| [32856](vupdate.py#L32856) | `_view_pos_in` | 규칙 수정 반영 본문의 위치 -> 고친 뒤 본문의 위치 | S6 |
| [32871](vupdate.py#L32871) | `_task_target_spans` | 작업의 [수정 대상 줄]이 고친 뒤 본문에서 차지하는 범위 [(시작, 끝)] | S6 |
| [32877](vupdate.py#L32877) | `_retry_replace` | 재처리 수정 new_id 가 기준 수정 old_ids 를 덮어 합쳤다 | S6 |
| [32893](vupdate.py#L32893) | `_retry_restore` | 빠진 수정이 덮었던 기준 수정을 되살린다(상태, 사유, 그 수정의 이슈 상태) | S6·S7·S8 |
| [32912](vupdate.py#L32912) | `_view_unshift` | 고친 뒤 본문의 위치 -> 규칙 수정 반영 본문의 위치 | S6 |
| [32927](vupdate.py#L32927) | `_retry_view_edits` | 재처리 차례 B 에서 조각에 반영할 기준 실행의 수정(규칙 수정 반영 본문 기준, 살아 있는 것, 겹치지 않고 글이 맞는 것) | S6 |
| [32940](vupdate.py#L32940) | `_task_vline` | 작업 조각 안의 줄 번호(물음의 [수정 대상 줄]과 같은 셈) | S6 |
| [32950](vupdate.py#L32950) | `_retry_view_diff` | 이 조각 안에서 기준 실행이 바꾼 줄(전→후) | S6 |
| [32972](vupdate.py#L32972) | `_retry_note` | 재처리 차례 B 의 물음에 붙이는 글: 조각이 고친 뒤의 모습이라는 것, 이미 바꾼 줄(diff 함께), 코멘트, 그 곳의 실패 사유 | S6 |
| [33010](vupdate.py#L33010) | `_retry_write` | S9: 실패 주제 목록(meta retry_topics, out/retry_list.md)을 쓰고, 재처리 실행이면 고른 주제의 결과를 보고서 줄로 돌려준다 | S9 |

<a id="s22"></a>
## M10 실행기 — 단계 순서 실행, 재개, 오류 처리

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [33065](vupdate.py#L33065) | `_finish_cleanup` | 끝난 실행의 snapshot(원본 사본)과 work(컴파일 검사용 전체 사본)를 지운다 | 완료 |
| [33086](vupdate.py#L33086) | `_trace_counts` | 상태 DB 의 건수(이슈·수정 상태별, 작업, sLLM 호출) | 완료 |
| [33097](vupdate.py#L33097) | `_trace_env` | C00: 실행 환경 | 완료 |
| [33121](vupdate.py#L33121) | `_trace_finish` | C99: 끝 요약. logs/trace_summary.md 와 logs/db/*.csv(상태 DB 의 표)를 쓴다 | 완료 |
| [33131](vupdate.py#L33131) | `_trace_dump_db` | 상태 DB 의 표를 CSV 로(Windows 에서 sqlite 없이 Excel 로 열 수 있게 UTF-8 BOM) | 완료 |
| [33149](vupdate.py#L33149) | `_trace_summary` | trace_summary.md: 실제 시험 뒤 먼저 볼 것을 한 장에 | 완료 |
| [33214](vupdate.py#L33214) | `_llm_gate` | --compat-llm 3 이고 sLLM 을 쓰는 실행이면 단계를 돌기 전에 sLLM 연결을 확인한다 | 완료 |
| [33246](vupdate.py#L33246) | `run_pipeline` | S0~S9 를 차례로 돈다 | **완료** |

<a id="s23"></a>
## M12 부가명령 — 서버 점검(llmcheck)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [33352](vupdate.py#L33352) | `read_log_text` | 빌드 로그를 읽는다 | — (호출 없음) |
| [33393](vupdate.py#L33393) | `_check_filler` | 추정 토큰 수가 대략 n_tokens 인 채움 본문(코드 모양) | 명령 |
| [33399](vupdate.py#L33399) | `run_llmcheck` | 서버 점검 | 명령 |
| [33517](vupdate.py#L33517) | `cmd_llmcheck` | 명령 llmcheck: sLLM 서버 점검 | 명령 |

<a id="s24"></a>
## M11 명령줄 — run / preflight / status / rules / selftest (llmcheck 는 M12)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [33568](vupdate.py#L33568) | `out_root` | 실행 폴더를 만들 바탕: 도구(vupdate.py, exe)가 있는 폴더의 out. args.out 은 자체 시험만 쓴다 | 시작 |
| [33573](vupdate.py#L33573) | `_make_ctx` | run/preflight 공통: 실행 폴더를 만들고 ctx 를 채운다 | **시작** |
| [33714](vupdate.py#L33714) | `reselect_rules` | 실행 중에 정해지는 환경값(컴파일 검사 가능 여부 cl_ok, 대상 MSVC 판)으로 켜질 규칙을 다시 고른다 | S0·완료 |
| [33733](vupdate.py#L33733) | `cmd_run` | 명령 run: 실행(단계 계획 → run_pipeline) | 명령 |
| [33747](vupdate.py#L33747) | `cmd_preflight` | 명령 preflight: S0·S1 만 | 명령 |
| [33762](vupdate.py#L33762) | `cmd_status` | 명령 status: 실행 상태 보기 | 명령 |
| [33788](vupdate.py#L33788) | `cmd_rules` | 규칙 목록. --from-vs/--to-vs 를 주면 그 환경값에서 켜지는지와 꺼진 이유도 보여 준다 | 명령 |
| [33837](vupdate.py#L33837) | `_selftest_make_package` | selftest 용 작은 패키지 만들기 | 명령 |
| [33900](vupdate.py#L33900) | `_selftest_mock_server` | 모의 sLLM 서버. typedef 줄은 가드로 감싸고, SetWindowLong 줄은 Ptr 판으로 바꾸는 수정 블록을 돌려준다 | 명령 |
| [34001](vupdate.py#L34001) | `_new_run_dir` | 새 실행 폴더를 만든다 | 시작 |
| [34015](vupdate.py#L34015) | `_selftest_ns` | 자체 시험용 실행 인자 | 명령 |
| [34028](vupdate.py#L34028) | `_selftest_llm_defaults` | 자체 시험은 PC 의 config/server.json 값에 흔들리지 않도록 관련 설정을 고정한다 | 명령 |
| [34037](vupdate.py#L34037) | `_selftest_chunk` | 분할 순차 시험: 토큰 한도를 일부러 작게 잡아, 한 구간이 여러 조각으로 나뉘어 순서대로 처리되는지 본다 | 명령 |
| [34079](vupdate.py#L34079) | `_selftest_rules` | 규칙 선택 시험: 버전 구간에 따라 켜지는 규칙이 달라지는지, 처리 범위(--only)가 지켜지는지 본다 | 명령 |
| [34111](vupdate.py#L34111) | `_selftest_limit` | 토큰 한도 시험: 서버의 실제 한도가 설정보다 작고, 서버가 세는 토큰 수가 py 의 추정보다 많은 상황을 만든다 | 명령 |
| [34151](vupdate.py#L34151) | `_selftest_busy_trunc` | 과부하 응답과 잘린 응답 시험: 429 뒤에는 기다렸다 다시 보내고, 응답이 출력 상한에서 잘리면 같은 요청을 반복하지 않고 수정 지점을 나눠 다시 보내는지 본다 | 명령 |
| [34177](vupdate.py#L34177) | `_selftest_v050` | 0.5.0 에서 더한 것의 시험: .vcxproj, 예외 파일과 소스의 표식, 원본 쪽 언어 표준, 고유 매크로 | 명령 |
| [34246](vupdate.py#L34246) | `_selftest_v090` | 0.9.0 의 시험: 요청문(--ask)을 sLLM 이 의도별로 나누고, 도구가 그 결과로 대상을 찾아 의도별로 수정 요청을 보낸다 | 명령 |
| [34283](vupdate.py#L34283) | `_selftest_v040` | 0.4.0 에서 더한 것의 시험: 새 규칙, 공통 요청, 프로젝트 점검, 고치지 않은 지점의 처리, 서버 점검(llmcheck) | 명령 |
| [34349](vupdate.py#L34349) | `cmd_selftest` | 명령 selftest: 자체 시험 | 명령 |

<a id="s25"></a>
## M13 사용 예 — 옵션별 사용 예(vupdate examples)

| 줄 | 함수 | 하는 일 | 쓰는 단계 |
|---:|---|---|---|
| [34527](vupdate.py#L34527) | `_ex_show` | 자리표시를 예시 경로로 바꾼다 | 명령 |
| [34534](vupdate.py#L34534) | `_ex_full` | 표의 명령을 전체 명령으로 만든다(자리표시는 그대로 둔다) | — (호출 없음) |
| [34539](vupdate.py#L34539) | `usage_text` | 옵션별 사용 예를 글로 만든다 | 명령 |
| [34568](vupdate.py#L34568) | `_run_actions` | run 명령의 옵션 [(키, argparse action)] | 시작 |
| [34582](vupdate.py#L34582) | `_opt_kind` | 옵션의 꼴: flag(켬/끔), list(여러 번 줄 수 있음), value | 시작 |
| [34591](vupdate.py#L34591) | `run_options_of` | 이번 실행의 run 옵션 전체를 {옵션: 값} 으로 | 시작 |
| [34619](vupdate.py#L34619) | `cmd_options_example` | 모든 run 옵션을 설명 주석과 함께 담은 예시와 최소 예시를 만든다 | 명령 |
| [34653](vupdate.py#L34653) | `cmd_examples` | 명령 examples: 옵션별 사용 예 | 명령 |
| [34658](vupdate.py#L34658) | `build_parser` | 명령줄 인자 정의 | 명령 |
| [34826](vupdate.py#L34826) | `main` | 진입점: 인자 해석 → 명령 실행 | 명령 |
