# vupdate 처리 흐름 (S0 ~ S9, 완료)

| 항목 | 내용 |
|---|---|
| 대상 | `vupdate.py` 0.22.2 |
| 무엇을 하나 | VS2005~2008 시절 C++ 소스(MFC·Win32·DB)를 대상 Visual Studio(2010~2026)와 대상 C++ 표준으로 옮긴다. 기계적으로 확실한 것만 바꾸고, 나머지는 사내 sLLM 에 묻거나 사람에게 넘긴다 |
| 단계 | S0~S9 의 10 단계 다음에 '완료'(종료 판정·정리)가 있다. 별도의 S10 단계는 없다 |
| 원칙 | 원본은 읽기만 한다. 파일을 쓰는 단계는 S7 하나다. 동작이 같다고 증명하지 못한 변경은 하지 않고 수동 검토로 넘긴다 |
| 코드 링크 | `` [`함수`](…) `` 는 그 함수가 시작하는 줄로 간다(GitHub·VS Code 에서 열림). 코드를 고친 뒤 `python tools/mkflowlinks.py vupdate.py <이 파일>` 로 줄 번호를 다시 맞춘다 |
| 함수 목록 | 함수 1031 개 전체를 줄·하는 일·쓰는 단계와 함께 정리한 것은 `function.md` |

## 0. 한눈에

```
명령 실행 (vupdate run …)
  │  옵션 읽기 → 환경값(대상 VS·C++·플랫폼·OS·DB·범위) → 켤 규칙 고르기 → 실행 폴더 만들기
  ▼
(--compat-llm 3) sLLM 연결 확인 → 닿지 않으면 여기서 멈춤(종료 코드 2)
S0 준비      컴파일러 찾기·시험 컴파일 → 환경 등급(가/나) → 원본을 snapshot/ 으로 복사
S1 인벤토리  인코딩·함수·include·프로젝트 설정 조사 → preflight.md
S2 탐지      규칙으로 이슈 찾기 (+ 원본 컴파일 오류 수집)
S3 설정흡수  T0 이슈 → 프로젝트 설정 항목
S4 규칙적용  T1·T2 이슈 → 수정 기록(파일은 아직 안 씀)
S5 영향분석  요청문(--ask) 분석, 헤더 의존 관계
S6 sLLM수정  규칙이 못 고친 것만 sLLM 에 묻고 답을 검사 → 영향 범위(impact.md)
S7 병합      수정 기록을 합쳐 결과 파일을 씀 (유일하게 파일을 쓰는 단계)
S8 검증      L0~L3 검사, 걸린 수정은 빼고 다시 검사
S9 산출      최종 재판정 → diff·보고서·수동 검토 목록 등
  ▼
완료         종료 코드 결정(0/1/2/3/4) → snapshot·work 삭제
```

결과는 모두 실행 폴더 하나에 모인다: `<도구 폴더>/out/<패키지>/<날짜_시각>/`
(`run.json` 옵션, `state.db` 처리 기록, `compile_cache.json`, `logs/`, `out/` 결과물. `snapshot/`·`work/` 는 끝나면 지운다)

### 코드 위치 한눈에

| 단계 | 들어가는 함수 | 핵심 함수 |
|---|---|---|
| 시작 | [`cmd_run`](vupdate.py#L35412) → [`_make_ctx`](vupdate.py#L35252) | [`collect_opts`](vupdate.py#L1127), [`build_env`](vupdate.py#L737), [`rule_state`](vupdate.py#L3131) |
| 단계 돌리기 | [`run_pipeline`](vupdate.py#L34107) | [`STAGES`](vupdate.py#L146), [`STAGE_FUNCS`](vupdate.py#L33922) |
| S0 준비 | [`s0_prepare`](vupdate.py#L10109) | [`find_tools`](vupdate.py#L8412), [`decide_grade`](vupdate.py#L9677), [`backup_reason`](vupdate.py#L9818) |
| S1 인벤토리 | [`s1_inventory`](vupdate.py#L10417) | [`make_doc`](vupdate.py#L1584), [`parse_vcproj`](vupdate.py#L8584), [`project_checks`](vupdate.py#L9421) |
| S2 탐지 | [`s2_detect`](vupdate.py#L11810) | [`rule_hits`](vupdate.py#L7742), [`_drop_dead_fixes`](vupdate.py#L7719), [`build_error_scan`](vupdate.py#L10711) |
| S3 설정흡수 | [`s3_absorb`](vupdate.py#L11883) | — |
| S4 규칙적용 | [`s4_apply_rules`](vupdate.py#L11914) | — |
| S5 영향분석 | [`s5_impact`](vupdate.py#L20273) | [`_analyze_asks`](vupdate.py#L19222), [`_user_asks`](vupdate.py#L19493) |
| S6 sLLM수정 | [`s6_llm`](vupdate.py#L28912) | [`_s6_core_send`](vupdate.py#L29230), [`_handle_response`](vupdate.py#L30416), [`_edit_checks`](vupdate.py#L29776) |
| S7 병합 | [`s7_merge`](vupdate.py#L30997) | [`build_merged`](vupdate.py#L30964), [`write_merged`](vupdate.py#L30979) |
| S8 검증 | [`s8_verify`](vupdate.py#L31859) | [`_s8_file`](vupdate.py#L31748), [`verify_static`](vupdate.py#L31057), [`_s8_compile`](vupdate.py#L31641) |
| S9 산출 | [`s9_report`](vupdate.py#L32805) | [`_issue_final_recheck`](vupdate.py#L32317), [`build_error_recheck`](vupdate.py#L11165) |
| 완료 | [`run_pipeline`](vupdate.py#L34107) 끝부분 | [`_l3_unverified`](vupdate.py#L24866), [`_finish_cleanup`](vupdate.py#L33926) |

## 1. 시작 (단계 전)

| 하는 일 | 결과 | 코드 |
|---|---|---|
| 옵션 읽기: 명령줄 → (재처리면) 기준 실행 → `config/server.json` → 기본값 | 대상 VS, `--to-cpp`(VS2015 이상은 기본 C++14), `--platform`(기본 keep), `--to-os`, `--from-db`/`--to-db`, `--scope`(기본 build), `--compat-llm`(기본 3), `--fix-level`, `--build-error-files`(기본 3000) | [`collect_opts`](vupdate.py#L1127), [`build_env`](vupdate.py#L737), [`load_server_config`](vupdate.py#L614), [`DEFAULT_SERVER`](vupdate.py#L443) |
| 환경값으로 규칙 고르기 | 160 개 규칙 가운데 이번 환경에 맞는 것만 켠다(조건은 rules.md). 외부 규칙의 검출기가 등록되지 않았으면 시작할 때 한 번 알리고 설정 오류로 끈다(0.18.8) | [`load_rules`](vupdate.py#L3273), [`rule_state`](vupdate.py#L3131) |
| 실행 폴더 만들기, 옵션 기록 | `run.json` | [`_new_run_dir`](vupdate.py#L35680), [`run_options_of`](vupdate.py#L36276) |
| (0.17.2) `--compat-llm 3` 이면 sLLM 연결 확인: 주소, 모델 목록(/models), 401·403, 짧은 채팅(0.19.5: 목록이 정상이어도 생성까지 확인하고 상태를 나눠 meta `llm_gate.state` 에 남김. 0.19.7: 빈 응답은 '빈 응답·생성 미확인'). 닿지 않으면 단계를 돌지 않고 멈춤(종료 코드 2). `--no-llm`, `--dry-run`, compat 2 이하, `limits.llm_gate: false` 는 확인 안 함 | 로그, meta `llm_gate` | [`_llm_gate`](vupdate.py#L34075), [`llm_connect_check`](vupdate.py#L8270) |
| (0.22.0) `--compile-check true` 면 단계를 돌기 전에 같이 줄 수 없는 옵션(`--no-compile`)과 설정 파일(`config/include_dirs.json`)의 형식을 본다 | 걸리면 입력 오류(종료 코드 3). 형식 오류는 줄 번호를 알려 주고 파일을 덮어쓰지 않는다 | [`compile_check_on`](vupdate.py#L34528), [`compile_check_precheck`](vupdate.py#L34539), [`incdirs_read`](vupdate.py#L34313) |

## 2. 단계별 하는 일

### S0 준비 — [`s0_prepare`](vupdate.py#L10109)
- 컴파일러(cl.exe)와 Windows SDK 를 찾고 작은 파일로 시험 컴파일한다. [`find_tools`](vupdate.py#L8412), [`smoke_test_compiler`](vupdate.py#L9617)
- 환경 등급을 정한다: **나** = 컴파일 검사 가능(Windows + cl), **가** = 불가(검증은 L2 까지). [`decide_grade`](vupdate.py#L9677)
- 컴파일러 판(MSVC 14.xx)에 맞춰 규칙을 다시 고른다. [`detect_msvc`](vupdate.py#L9654), [`reselect_rules`](vupdate.py#L35393)
- Windows 면 SDK·CRT 헤더를 전처리해 사용 중단 함수 목록을 더한다(`out/deprecation_scan.md`). [`scan_deprecations`](vupdate.py#L10030)
- 원본 패키지를 `snapshot/` 으로 복사한다. 백업으로 보이는 파일(`_bak`, `복사본` 등)은 뺀다(`out/backup_excluded.md`). [`backup_reason`](vupdate.py#L9818), [`_bk_write_report`](vupdate.py#L9872)
  - 약한 표시(날짜 4·6·8자리, _old, (2), 한글·깨진 문자, 붙여 쓴 backup)는 차례로 떼어 같은 폴더의 원래 이름(대소문자·공백·'_'·'-' 무시)과 견준다(0.19.2). [`_bk_chain`](vupdate.py#L9784)
  - 이름은 백업 같아도 프로젝트 파일이 참조하거나 소스가 include 하는 파일은 읽기 전용 의존성이다(컴파일과 분석에만 쓰고 고치지 않는다, 0.15.2). (0.22.1) 그런 파일이 있으면 요약의 '지금 할 일'과 종료 코드 1 로 알린다. [`_bk_used_unfixed`](vupdate.py#L32648)

### S1 인벤토리 — [`s1_inventory`](vupdate.py#L10417)
- 파일마다 인코딩(CP949·UTF-8·BOM), 줄끝, 함수 경계, 큰 초기화 목록을 기록한다. [`make_doc`](vupdate.py#L1584), [`get_doc`](vupdate.py#L9594)
- include 를 기록한다(`#include NAME` 매크로 포함). [`_INC_MACRO_RE`](vupdate.py#L10295)
- 같은 바이트로 다시 쓸 수 없는 파일은 '읽기전용'(탐지·보고만), 인코딩을 모르는 파일은 바꿔 읽어 보고만 한다. ([`s1_inventory`](vupdate.py#L10417) 안)
- 프로젝트 파일(.vcproj/.vcxproj/.sln/속성 시트)에서 구성별 include 폴더·정의·런타임·문자 집합을 읽고, 전환 때 문제 되는 설정을 점검한다. [`parse_vcproj`](vupdate.py#L8584), [`parse_vcxproj`](vupdate.py#L8640), [`resolve_project_includes`](vupdate.py#L8941), [`project_checks`](vupdate.py#L9421) (0.20.4) 활성 구성의 IncludePath(VC++ 디렉터리)와 StructMemberAlignment 도 모은다. 정렬은 추가 옵션의 /Zp > 프로젝트 > 속성 시트(시트끼리 다르면 정하지 않음), IncludePath 는 적힌 차례로 평가한다. [`_cfg_sheet_props`](vupdate.py#L8989), [`_sheet_props`](vupdate.py#L8831), [`_include_path_eval`](vupdate.py#L8889)
- 옛 재배포 파일을 점검하고, Windows 면 .lib 를 dumpbin 으로 점검한다. [`redist_checks`](vupdate.py#L9142), [`lib_checks`](vupdate.py#L9332)
- 산출: `out/preflight.md`. [`write_preflight_report`](vupdate.py#L10343)
- (0.22.0) include 폴더 설정(`config/include_dirs.json`)은 `//` 주석, 남거나 빠진 쉼표, 역슬래시 경로를 받아들이고, 패키지 이름의 구역(`"패키지": {"프로젝트 파일": [폴더]}`)과 패키지 밖 폴더의 절대 경로를 읽는다. 패키지 밖 폴더에 있는 헤더는 못 찾은 것으로 보지 않는다. [`incdirs_read`](vupdate.py#L34313), [`json_lenient`](vupdate.py#L34306), [`_inc_autoadd`](vupdate.py#L12647), [`cl_flags_for`](vupdate.py#L9470)
- (0.22.0) `--compile-check true`(또는 명령 `compile-check`)면 S1 뒤에 컴파일 환경 점검을 한다: 컴파일러가 실제로 도는가, 원본을 컴파일할 때 헤더를 못 찾는가(C1083)만 본다. 못 찾은 헤더는 패키지에서 후보를 찾아 설정 파일에 적는다(후보 1곳은 쓰는 줄, 여럿이면 주석 줄, 패키지에 없으면 적을 자리). 사용자가 주석을 지운 줄과 직접 적은 줄은 건드리지 않는다. 새로 적은 것이나 골라야 할 것이 있으면 종료 코드 5 로 멈춘다(S2 를 시작하지 않는다). 산출: `out/compile_check.md`, `out/summary.md`. [`compile_check`](vupdate.py#L34632), [`_cc_classify`](vupdate.py#L34562), [`incdirs_update`](vupdate.py#L34468), [`_cc_finish`](vupdate.py#L34942), [`cmd_compile_check`](vupdate.py#L35001)
- (0.22.2) 설정 파일의 `[vupdate 선택]` 은 프로젝트마다 못 찾은 헤더마다 한 묶음이고, 묶음마다 그 헤더에 쓸 폴더를 고른다(한 묶음에서 여러 줄을 켜면 위의 줄이 먼저 쓰인다). 골라야 할 헤더나 패키지에 없는 헤더가 있는 프로젝트의 구역 맨 위에는 `[vupdate 원본 설정]` 줄로 프로젝트 파일에 적힌 include 폴더의 수, 쓰는 것, 쓰지 못하는 것의 적힌 글과 까닭(풀지 못한 매크로, 읽지 못한 속성 시트, 풀었지만 없는 폴더)을 적는다. [`_cc_orig_lines`](vupdate.py#L34837), [`resolve_project_includes`](vupdate.py#L8941)

### S2 탐지 — [`s2_detect`](vupdate.py#L11810)
- 켜진 규칙을 모든 소스에 적용해 이슈를 만든다. 각 이슈는 T0(설정), T1·T2(자동 치환 후보), T3(sLLM·수동) 중 하나다. [`rule_hits`](vupdate.py#L7742)
- 바꿀 수 있다고 증명하지 못한 곳은 처음부터 '보류'(수동 검토)로 적는다. MSVC 가 컴파일하지 않는 분기의 수정은 버리고, 다른 플랫폼용으로 보이는 분기의 수정은 보류로 돌린다. [`_drop_dead_fixes`](vupdate.py#L7719)
- (`--compat-llm 3` + 컴파일러가 있을 때) 원본을 대상 컴파일러로 한 번 컴파일(cl /Zs)해 고칠 수 있는 오류를 모은다. 상한은 `--build-error-files`(기본 3000). 산출: `out/build_errors.md`. [`build_error_scan`](vupdate.py#L10711), [`build_error_files_limit`](vupdate.py#L10587) (0.20.5) C2084(함수에 이미 본문이 있음)는 헤더 인라인 정의와 .cpp 정의가 같은 함수로 확인되면 근거를 붙여 수동 검토로 남긴다(자동으로 고치지 않음). [`_dup_body_check`](vupdate.py#L11081)
  - 같은 번역 단위의 선행 타입 오류(C2061 '형식')와 그 뒤의 후속 진단(그 형식을 쓰는 줄, 그 형식으로 선언한 인자·변수의 오류)은 묶어 보류한다. 본문 오류만 따로 sLLM 에 묻지 않고, 형식 정의가 없으면 원인을, 있으나 보이지 않으면 정의 위치를 적는다(0.19.3). 시그니처에 그 형식이 있어 분석에 실패한 함수의 범위 안 오류도 묶고(다음 독립 함수는 아님), C4430 의 int 지침은 형식 생략 선언으로 확인한 줄에만 준다(0.19.4). [`_build_cascade`](vupdate.py#L10624), [`_c4430_omitted`](vupdate.py#L11698)
- (0.21.0) 탐지 범위: 보안 CRT 호출의 선언 자리(같은 이름의 함수 선언)는 호출로 세지 않는다. POSIX 이름은 같은 이름의 멤버가 있는 클래스(파생 포함) 안의 호출만 멤버 호출로 가리고, MFC 헤더(afx.h 와 그것을 include 하는 헤더)에 닿으면 afx.h 가 include 하는 CRT 헤더를 include 한 것으로 본다. SetWindowLong 계열은 인덱스가 GWL_STYLE·GWL_EXSTYLE·GCL_STYLE 이면 탐지하지 않는다. [`_det_posix_rename`](vupdate.py#L4691), [`_posix_owners`](vupdate.py#L4606), [`_det_windowlong`](vupdate.py#L6213), [`_det_crt_rest`](vupdate.py#L6126)
- (0.21.2) 원본 컴파일 오류의 분류: C2084(헤더 인라인 정의 + .cpp 정의)는 본문까지 같고 확실하면 정책(`limits.dup_inline_def`)에 따라 .cpp 의 정의를 지울 대상으로, 다르거나 불확실하면 수동 검토로 둔다. C2039 가 선언이 없는 멤버의 클래스 밖 정의에서 나면 클래스 선언·쓰는 곳·본문을 확인해 로컬 삭제 후보(빈 정의)와 수동 검토로 나눈다. [`build_error_scan`](vupdate.py#L10711), [`_dup_body_check`](vupdate.py#L11081), [`_dup_body_same`](vupdate.py#L11035), [`_undecl_member_def`](vupdate.py#L10892)
- (0.22.0) 컴파일 환경 점검이 같은 명령으로 이미 컴파일한 번역 단위는 그 결과를 다시 쓴다(두 번 컴파일하지 않는다). [`build_error_scan`](vupdate.py#L10711)

### S3 설정흡수 — [`s3_absorb`](vupdate.py#L11883)
- T0 이슈를 "프로젝트에 넣을 설정"으로 모은다(예: `_CRT_SECURE_NO_WARNINGS`). 코드는 건드리지 않는다.
- 이 설정의 정의·옵션을 이후 컴파일 검사에도 넣는다. 산출은 S9 의 `out/project_settings.md`.

### S4 규칙적용 — [`s4_apply_rules`](vupdate.py#L11914)
- T1·T2 이슈 가운데 바뀐 글(after)이 정해진 것을 수정 기록으로 만든다. 파일은 아직 쓰지 않는다.
- 두 규칙의 수정 범위가 겹치면 뒤의 것을 수동 검토로 돌린다.
- (0.21.0) 보안 CRT 지역 배열 변환의 경계: static 배열의 strcat, 목적지가 원본에도 들어가는 복사, 중괄호 없는 반복의 strcat, 값이 하나로 정해지지 않는 크기 매크로, 별칭이 가려지는 자리, 내보낸 함수·가상 함수의 인자는 바꾸지 않는다. 크기를 안 적은 배열은 초기화 글 + NUL 로 센다. 넘침·겹침 의심은 단계(`--compat-llm`)와 관계없이 줄 단위 수동 검토로 낸다. [`_det_scrt_local`](vupdate.py#L6057), [`_scrt_site`](vupdate.py#L5788), [`_scrt_overlap`](vupdate.py#L5558), [`_scrt_cur_len`](vupdate.py#L5445), [`_scrt_values`](vupdate.py#L5726), [`_scrt_fn_external`](vupdate.py#L23725)
- (0.21.2) 본문이 같은 중복 정의(C2084)의 제거를 규칙 수정 레코드로 만든다(지울 범위는 탐지 때 확인한 .cpp 의 정의 전체). 그 안의 다른 규칙 수정은 건너뛴다. [`s4_apply_rules`](vupdate.py#L11914), [`_apply_dup_removals`](vupdate.py#L11956)

### S5 영향분석 — [`s5_impact`](vupdate.py#L20273)
- 요청문(`--ask`)이 있으면 sLLM 으로 의도를 나누고, 코드에서 대상 줄을 찾아 sLLM 대상 이슈로 만든다(`out/ask_plan.json`, `out/found_*.md`). [`_analyze_asks`](vupdate.py#L19222), [`_user_asks`](vupdate.py#L19493)
- 배열·표 → 구조체 같은 요청은 사용처를 모두 분류해, 기계적으로 되는 곳은 수정 기록으로, 나머지는 sLLM 대상으로 만든다. [`_array_request`](vupdate.py#L18579), [`_sx_request`](vupdate.py#L17371)
- 기존 구조체에 대응시킬 때는 위치·길이가 맞는 것만으로 바꾸지 않는다. 버퍼와 구조체의 선언·캐스팅·복사 관계나 명시적 지정(요청의 struct, 요청문의 구조체 이름, match: layout)이 있어야 바꾸고, 없으면 후보와 보류 사유를 남긴다. 이미 구조체의 필드인 버퍼는 그대로 둔다(0.17.0). 선언 타입으로 확인한 구조체 필드·구조체 배열 멤버는 위치·길이를 모르는 접근만 있어도 정상 유지로 두고 sLLM 에 보내지 않는다. 멤버 타입의 배치를 확정하지 못해도 선언·멤버 타입으로 필드임을 확인하면 정상 유지다(배치 검증은 숫자 오프셋을 바꾸는 경로에만, 0.19.4). 이름·필드 이름만 맞는 후보는 버퍼와의 관계(근거, 그 구조체 변수의 필드와 주고받는 문장, 요청의 지정)를 확인한 것만 sLLM 의 필드 표로 주고, 없으면 보내지 않는다(0.19.3). [`_sx_relation`](vupdate.py#L16610), [`_sx_owner_field`](vupdate.py#L16490), [`_sx_type_keep`](vupdate.py#L16545), [`_sx_llm_related`](vupdate.py#L16578)
- 공통 조건(요청 파일의 common, 요청문의 조건)을 수정 기록을 만들기 전에 후보 선별에 적용한다. 조건은 절마다 읽고, 읽지 못한 절이 있으면 그 요청의 기계적 변환은 보류(0.17.0, 0.17.3). 요청문 의도의 파일 범위를 구조 변환에도 걸고, SQL 문을 조립하는 버퍼는 전문이 아니라서 뺀다(0.17.3). 근거 원칙을 말하는 조건은 기본 규칙과 같다고 읽고, 보류한 버퍼는 sLLM 에 보내지 않으며, sLLM 에는 허용 방법·앞선 계산·대상 필드를 준다. 블록마다 따로 선언한 같은 이름의 버퍼는 보류한다(0.17.4). 보고 지시(사유를 기재·보고, 문맥 요청)는 변환을 막지 않고, sizeof(배열[첨자])를 계산해 커서·길이에 쓴다(0.17.5). 같은 이름을 블록마다 따로 선언한 버퍼는 접근마다 보이는 선언으로 나눠 선언별로 처리한다(0.17.6). 병렬 배열 묶음은 한 칸을 넘겨받은 함수를 따라가 칸 밖을 읽거나 쓰는 묶음, NUL 근거 없이 문자열을 칸보다 길게 읽는 묶음, 포인터를 보관하는 묶음을 보류한다(0.17.7). 서식의 폭은 읽는 상한이 아니고(정밀도만 상한), 칸 안 NUL 근거는 읽기보다 앞서고 조건 밖인 것만 쓴다(0.17.8). 같은 이름의 선언은 개수 제한 없이 모두 찾고, 선언을 정하지 못한 접근만 보류한다(0.17.9). 배치가 다 맞지 않아도 관계 근거가 있는 구조체 하나면 맞는 접근만 바꾸고, 필드 시작에서 필드 안까지만 쓰는 접근은 주소만 바꾼다(0.18.0). 반복 안의 접근은 시작 + 바퀴 × 간격으로 증명되면(단순 반복, 횟수가 배열 안) cursor: replace 일 때 offsetof(T, 배열[e0].필드) + (i) * sizeof(칸) 으로 바꾸고, 다시 읽어 같은 주소인지 견준다(0.18.1). 1차식은 식을 읽어 덧셈·상수 곱만 인정하고, 커서 근거는 같은 선언·앞선 문장만 쓰며(누적식은 증분으로, sizeof 는 실제 타입으로), 배치 1순위가 관계에서 떨어지면 관계가 맞는 후보를 다시 고르고, 반복 횟수가 실행 중에 정해져도 앞선 범위 검사·지역 값·&& 상수 한계가 있으면 바꾼다. 캐스팅·새 로컬 구조체 금지 조건은 기계적 생성과 S8 최종 편집 검토에도 건다(0.18.2). 커서 치환 정책은 요청 파일·요청문의 명시·실행 설정(limits.sx_cursor) 순으로 정해 자동 요청에도 전달하고, 클래스 멤버의 크기도 실제 선언 타입으로 검사 식을 만든다. 관계 근거는 적용 범위(전체/처음 N바이트)와 함께 모아, 다른 근거를 같은 위치·배치로 담는 구조체 하나(전체 전문)를 고르고 배치가 어긋나면 보류한다(0.18.3). 커서 정책은 원문을 문장·절별로 읽어(부정·조건부·충돌은 유지) 대상별로 나눠 그 함수·버퍼에만 쓰고, 관계 근거는 모두 모아 범위마다 판정하며, 한 줄 클래스의 멤버 선언도 찾는다(0.18.4). 나열한 대상은 한 묶음으로 정책을 받고, 함수가 함께 적힌 버퍼 정책은 그 함수로 한정하며, memcpy_s 의 길이는 넷째 인자로 읽고, 근거가 확정된 무변경 접근은 정상 유지로 센다(0.18.5). 함수 이름은 클래스까지 한정해 쓰고(축약 이름이 여럿과 맞으면 범위 불명확), 복사 길이는 확정·미상·초과로 나눠 0바이트·미상·초과 근거로 범위를 정하지 않으며, 헤더 복사 근거는 호출 위치로 잇고, 정상 유지는 요청마다 다시 입증해 요청별로 적고 센다(0.18.6). 여러 함수를 나열한 버퍼 정책은 함수마다 한정하고(축약 이름의 후보 묶음만 보류), 선언별로 나눈 버퍼는 재분석 전후의 같은 접근에 요청별 기록을 이어받아 요청별 기록과 그 요청의 수정 레코드로 센다(0.18.7). 요청 이력은 남기되 헤더 밖·정상 유지 같은 판정은 계획마다 지우고 현재 구조체 기준으로 다시 정한다(0.18.8). 판정은 커서 정책(_sx_cursor_policy, _sx_cursor_opts), 접근 기록(_sx_record_access), 보고서 행(_sx_row_view)으로 나눠 둔다(0.19.0). [`_req_conditions`](vupdate.py#L17216)
- 헤더를 include 하는 파일 목록(헤더 의존 관계)을 만든다. ([`s5_impact`](vupdate.py#L20273) 끝부분)

### S6 sLLM수정 — [`s6_llm`](vupdate.py#L28912)
- 규칙이 못 고친 이슈(T3 중 sLLM 규칙, 원본 컴파일 오류, 요청문 대상)만 sLLM 에 보낸다. 함수 전체가 아니라 수정 지점 주변 조각만 보낸다(24k 토큰 안). [`_s6_core_send`](vupdate.py#L29230), [`plan_tasks`](vupdate.py#L26319), [`_task_prompt`](vupdate.py#L26540)
- 도구가 먼저 판정할 수 있는 줄은 보내지 않는다(호출 전 판정). [`_scrt_prejudge`](vupdate.py#L26282)
- 답(SEARCH/REPLACE 블록)을 받는 쪽에서 검사한다: 범위 밖 수정, 괄호, 보안 함수의 크기 인자, API 인자, 대상 환경에서 못 쓰는 함수. 걸리면 까닭을 붙여 다시 묻고, 그래도 안 되면 원래 코드로 두고 수동 검토로. [`_handle_response`](vupdate.py#L30416), [`_edit_checks`](vupdate.py#L29776), [`_api_arg_check`](vupdate.py#L23162)
- 근거 부족(HOLD, 또는 까닭이 근거 부족인 NO_CHANGE)으로 답하면 코드에서 근거(이름의 선언·정의, 부르는 곳에서 넘긴 버퍼의 선언)를 찾아 한 번 더 묻는다. 그 뒤 수정은 '근거 보강 후 수정' 으로 검토, 그래도 보류면 찾은 근거를 메모에 남긴다(0.19.1). [`_hold_evidence_round`](vupdate.py#L22415) (0.20.5) 블록과 HOLD 가 함께 오면 받은 블록은 두고 보류한 대상만 근거를 붙여 이어서 묻는다(앞 답에서 받은 줄은 다시 못 바꿈). 범위 밖 보류는 대상마다 '대상 줄 → 함수 → 선언 파일·줄 → 물음에 있는가' 로 잇고, 현재 파일에서 고칠 길이 없을 때(선언과 시그니처가 같고 대상 줄이 구현 머리)만 멈추며, 메모에는 도구가 확인한 사실만 적는다. [`_hold_followup`](vupdate.py#L20884), [`_ev_path_check`](vupdate.py#L21926), [`_target_pairs`](vupdate.py#L21890), [`_decl_impl_info`](vupdate.py#L22117) (0.20.6) 선언·구현은 반환형·인자·const·참조 한정자까지 견주고 오버로드 대응이 불분명하면 단정하지 않으며, 조기 보류는 시그니처 컴파일 오류(C2511·C2555 등) 대상에만 쓴다. HOLD 문장은 대상에 이어 남은 대상의 사유만 넘기고, 분할 묶음·재처리(위치를 되돌릴 수 있을 때)에서도 이어 묻는다. [`_sig_parts`](vupdate.py#L22078), [`_hold_by_target`](vupdate.py#L20809), [`_followup_ok`](vupdate.py#L20864)
- 정의 근거(NEED_CONTEXT, HOLD 근거)는 구조 분석이 확보한 구조체 정의(typedef struct {…} 이름; 전문과 중첩 타입)를 먼저 주고, 부르는 곳 근거는 소속 클래스·객체 선언 타입·인자 수가 맞는 호출만 쓴다(0.19.3). 이미 준 글과의 중복은 정의 본문 전체로 판단하고(요약만 줬으면 완전한 정의), 선언·구현 시그니처를 함께 견주며, 완전한 정의를 준 뒤에도 헤더 수정이 필요한 보류는 다시 묻지 않는다(0.19.4). 비교는 대상 이슈가 속한 함수마다 하고(대응 선언 없음도 적음), '정의가 더 필요' 와 '선언 자체를 고쳐야 함' 을 나눠 대상 정의를 실제로 준 뒤 범위 밖 수정일 때만 멈춘다. 보강 횟수는 기본 1, `--hold-evidence-rounds` 1~5(0.19.5). 처음 물음의 함수 참고는 소속·가시성·인자 수로 하나를 정하고(모호하면 붙이지 않음) 함수별 선언·구현 대조도 넣으며, 보강 때 틀린 참고는 빼고 '참고 정정' 으로 적는다. 보류 갈래는 모델이 [근거부족]·[범위밖] 으로 붙이고, 없으면 '수정할 수 없어 해결 불가' 같은 문구도 범위 밖으로 읽어 메모 머리를 '작업 범위 밖 수정 필요' 로 적는다(0.19.6). 갈래는 원래 사유로 나눠 따로 두고(범위 밖 까닭의 NO_CHANGE 도 범위 밖 보류), 지침·안내·반환 설명도 같은 구분을 쓰며, 함수 참고는 전체 한정명과 객체 사슬의 형식을 끝까지 확인한 때만 고르고, 부르는 곳 근거도 함수마다 모은다(0.19.7). 정상 사유('수정할 필요 없음')의 NO_CHANGE 는 보류로 읽지 않고, 전역 한정 ::f 는 전역 함수로, 부르는 곳 검색도 처음 참고 선택과 같은 판별(_call_ref)을 쓰며, 함수 수로 자르지 않고 근거 글 상한을 넘으면 '호출자 근거 컨텍스트 초과' 로 밝힌다(0.19.8). 정상 사유는 절 단위로 빼고('…할 문제가 없다' 절은 통째로), 호출자 검색은 정의의 바이트 위치로 같은 정의인지 보며, 근거 글은 누락 알림 자리를 먼저 떼어 머리 바로 아래 [누락] 줄로 둔다(0.19.9). 처음 물음의 [참고: 선언]은 조각 안 선언의 줄만 생략하고 그 선언이 기대는 배열 크기·타입·초기값(매크로 식의 값과 고른 정의의 파일:줄)은 따로 붙이며, 정의는 정확한 범위(#define 과 이어진 줄, 짝 중괄호, 함수 선언문, 구조체 배치·pack)로 주고, 참고·근거 상한은 작업마다 남는 송신 토큰으로 정한다. 수정 블록 기각 재질문에는 사유에 나온 이름의 근거를, SEARCH 불일치에는 대상 줄 원문을, 근거 찾기에는 찾지 못한 이름을 붙인다(0.20.0). 보안 CRT 는 이름마다 정책 하나(_scrt_policy)를 탐지·근거·보낼 줄·API 명세·받는 검사가 함께 쓰고(itoa 는 _itoa 로 판정, 지원 밖 함수는 까닭을 적고 보내지 않음), 근거는 확보한 용량과 미확인 입력 길이를 따로 적으며, 보고서는 도구 기각을 모델 보류로 세지 않고 작업이 끝난 까닭(근거 중복 제외 포함)을 적는다(0.20.1). 요청문 분석은 의도마다 선언 변경 여부(iface)를 내고, 선언 변경 요청이 기본 설정과 부딪히면 보내지 않고 기각하며(기본 설정이 먼저), 선언 유지 요청은 머리를 바꾼 블록을 받지 않는다(0.20.2). S9 는 한눈에 보는 요약 `out/summary.md`(결과·할 일·보류 갈래·진행)를 쓰고 report.md 맨 앞에 같은 표를 둔다(0.20.3). [`_summary_lines`](vupdate.py#L32762) [`_ask_iface_conflict`](vupdate.py#L24931) [`_scrt_policy`](vupdate.py#L22958), [`_task_end_why`](vupdate.py#L26465) [`_const_eval`](vupdate.py#L25103), [`_def_span`](vupdate.py#L25181), [`_decl_refs`](vupdate.py#L25425), [`_ev_budget_tok`](vupdate.py#L21769), [`_reject_evidence`](vupdate.py#L22314) [`_call_ref`](vupdate.py#L25722), [`_ev_hold_kind`](vupdate.py#L22514), [`_hold_kind_of`](vupdate.py#L22569) [`_decl_impl_pair`](vupdate.py#L22278), [`_task_fns`](vupdate.py#L21840), [`_ev_hold_kind`](vupdate.py#L22514) [`_sx_type_snippet`](vupdate.py#L21258), [`_caller_sites`](vupdate.py#L21508) 분할 재계획도 확보한 추가 정의·근거와 탐색 이력을 자식 작업에 이어받는다(조각에 나오는 이름의 것만). 보안 CRT 판정은 문자열 리터럴을 NUL 까지 복사한 쓰기를 글 쓰기로 보고(용량·NUL 근거·바이트 관찰을 따로), strcat 은 앞선 확정 쓰기의 길이를 이어받으며, buf+n 은 기준 용량에서 상수 오프셋을 뺀다. 기계적 변경·받는 검사·근거가 같은 계산을 쓴다. [참고]는 읽기 전용이고 [코드 조각] 안의 같은 줄은 고칠 수 있다고 나눠 안내한다(0.20.4). [`_inherit_task`](vupdate.py#L22366), [`_scrt_cur_len`](vupdate.py#L5445), [`_scrt_offset`](vupdate.py#L23624), [`_scrt_lit_copy`](vupdate.py#L23279), [`_pair_mark`](vupdate.py#L22051)
- 같은 줄을 서로 다르게 고친 수정은 합치거나 sLLM 에 다시 고르게 한다(`out/conflicts.md`). [`_conflict_rejudge`](vupdate.py#L28766)
- 컴파일할 수 있으면 수정본을 미리 컴파일해, 걸린 수정은 오류를 붙여 한 번 더 고치게 한다. [`_post_check`](vupdate.py#L28383)
- 호출 예산·서버 한도로 못 보낸 것은 '대기'로 남는다(`out/retry_list.md`). (0.22.1) 서버 오류·연결 끊김·형식이 아닌 응답으로 답을 받지 못한 것은 수동 검토에 '호출 실패'로 남고 종료 코드 4 가 된다(일반 수동 검토와 구별). [`_call_fail_count`](vupdate.py#L32634), [`_call_fail_note`](vupdate.py#L32627)
- 끝에 수정마다 영향 범위(바꾼 이름이 쓰이는 다른 곳)를 정리한다(`out/impact.md`). [`_impact_finish`](vupdate.py#L28565)
- (0.21.0) 보류(HOLD) 사유는 대상마다 나눈다: 가리킨 대상만 그 사유로 보류하고, 사유가 없는 대상·빠뜨린 대상만 한 번 더 묻는다(컴파일 오류 대상은 제외). 보류 메모에는 사유의 이름이 선언된 곳(파일:줄, 조각 안팎)을 적는다. [`_hold_split`](vupdate.py#L20843), [`_hold_by_target`](vupdate.py#L20809), [`_hold_followup`](vupdate.py#L20884), [`_ev_name_where`](vupdate.py#L21998)
- (0.21.0) 받는 쪽 범위 검사: 보안 CRT 블록은 함수 이름과 크기 인자만 바뀌어야 하고, 대상 줄을 지우기만 한 블록과 대상 줄과 관계없는 줄을 바꾼 블록은 받지 않는다. 한 줄에 CRT 호출이 여럿이면 이슈마다 제 호출의 판정을 쓴다. [`_scope_check`](vupdate.py#L24580), [`_scrt_unconvert`](vupdate.py#L24517), [`_scrt_ev_assign`](vupdate.py#L24105)
- (0.21.0) 컴파일 오류는 오류 줄이 아니라 같은 함수의 다른 줄을 고친 블록도 받는다(S9 의 재컴파일이 확인한다). [`_be_same_fn`](vupdate.py#L24560)
- (0.21.0) 처음 물음의 근거: 멤버·전역 선언의 파일:줄, 본문 없는 함수 선언, 대상 줄마다 이름 상한(12개), 포인터 인자를 쓰는 대상 줄에는 그 함수를 부르는 곳과 넘긴 버퍼의 크기. API 명세는 대상 줄의 호출만. [`_decl_refs`](vupdate.py#L25425), [`_decl_where`](vupdate.py#L25403), [`_caller_rows`](vupdate.py#L21570), [`_proto_snippet`](vupdate.py#L21230)
- (0.21.2) 수정 블록과 HOLD 가 함께 온 답의 블록이 받아들여지지 않으면 HOLD 를 대상별로 보존한다: 가리킨 대상은 그 사유의 보류로 적어 두고, 다시 묻는 물음에 보류해 둔 줄과 '기각된 수정만 다시 쓴다'를 적으며, 다음 답에 이어 쓴다. [`_handle_response`](vupdate.py#L30416), [`_hold_keep_rejected`](vupdate.py#L30362), [`_task_prompt`](vupdate.py#L26540)
- (0.21.2) 클래스 밖 정의의 머리를 고친 블록은 고친 결과가 기존 클래스 선언과 단일·정확하게 일치하는지 먼저 본다. 일치하면 인터페이스 변경이 아니라 막지도 전파하지도 않는다. 로컬 삭제 후보(C2039)는 그 정의만 지운 블록만 받는다. [`_impact_on_accept`](vupdate.py#L27534), [`_out_of_line_impl_matches_decl`](vupdate.py#L22212), [`_stub_delete_check`](vupdate.py#L10981)
- (0.22.1) 대상 줄을 지우기만 한 블록의 판정은 덮인 대상의 지침 본문만 본다. 지침 줄 앞의 규칙 ID·제목과 덮이지 않은 다른 대상의 지침은 보지 않는다(규칙 ID `R-T3-GETS-REMOVED` 의 글자가 삭제 허용으로 읽혀 gets 줄을 지운 답을 받던 결함). [`_del_ok_text`](vupdate.py#L24540), [`_scope_check`](vupdate.py#L24580)
- (0.22.1) gets 계열(gets, _getws, _getts)을 고친 블록은 지침의 꼴 `gets_s(이름, _countof(이름))` 만 받는다. 이름은 선언이 배열로 확인되는 이름 하나이고, 함수 인자(포인터)는 물음에 실린 부르는 곳 근거의 버퍼 크기 이하인 숫자만 받는다. fgets·scanf 로 바꾸거나 틀린 크기를 준 답은 까닭을 붙여 다시 묻는다. 사람이 방법을 정한 블록(요청문 대상, 재처리 코멘트)은 꼴을 따지지 않는다. 끄기: `limits.gets_form=false`. [`_gets_form_check`](vupdate.py#L24421), [`_caller_buf_min`](vupdate.py#L24388)
- (0.22.1) 새로 쓴 호출의 크기 인자가 버퍼의 선언 크기보다 큰 것(증명되는 넘침: 1바이트 배열에 그보다 큰 숫자나 더 큰 배열의 sizeof)은 받지 않는다. 크기를 변수·식으로 준 것과 포인터 버퍼는 판정하지 못해 막지 않는다. [`_buf_size_check`](vupdate.py#L24314), [`_char_array_len`](vupdate.py#L24295)
- (0.22.1) 요청문 대상에서 모델이 고치지 않은 곳(`NO_CHANGE: 까닭`, 답에 그 대상이 없음)은 건너뜀이 아니라 수동 검토로 둔다(요청이 이뤄졌는지 도구가 확인하지 못한다). 설정으로 경고가 꺼지는 규칙 줄은 전과 같이 건너뜀. [`_mark_unchanged`](vupdate.py#L20256)

### S7 병합 — [`s7_merge`](vupdate.py#L30997)
- 스냅샷 + 수정 기록(규칙·요청·sLLM)을 합쳐 `work/merged/` 와 `out/changed/` 에 쓴다. **파일을 쓰는 유일한 단계.** [`build_merged`](vupdate.py#L30964), [`write_merged`](vupdate.py#L30979)
- 원본 파일의 인코딩·BOM·줄끝을 그대로 따른다. 큰 초기화 목록이 그대로인지 확인한다. [`encode_work`](vupdate.py#L1552)
- 맡긴 사용처가 실패한 요청은 요청 전체를 되돌린다. [`_requests_finalize`](vupdate.py#L20414)

### S8 검증 — [`s8_verify`](vupdate.py#L31859)
바뀐 파일마다 원본과 견줘 새 문제가 없는지 본다. 파일 하나의 검증은 [`_s8_file`](vupdate.py#L31748).

| 수준 | 검사 | 코드 |
|---|---|---|
| L0 | 괄호 짝, `#if/#endif` 균형이 원본과 같은가 | [`verify_static`](vupdate.py#L31057) |
| L1 | 새로 넣은 include 를 찾을 수 있는가 | [`verify_static`](vupdate.py#L31057) |
| L2 | 자동 치환 규칙을 다시 돌렸을 때 고친 곳이 다시 잡히지 않는가 | [`verify_static`](vupdate.py#L31057) |
| L3 | (등급 '나') 원본과 수정본을 같은 옵션으로 컴파일해 **새로 생긴 오류만** 본다. 오류는 파일·수정 전후의 대응 줄까지 맞아야 같은 것으로 본다 | [`_s8_compile`](vupdate.py#L31641), [`_compile_run1`](vupdate.py#L31365), [`_diag_loc_map`](vupdate.py#L31472) |

- 컴파일 설정: 요청 플랫폼의 프로젝트 구성(Release\|x64 등)을 고르고, 같은 소스를 싣는 보조 프로젝트도 각자의 구성·아키텍처로 검사한다. 구성이 없으면 추정했다고 보고서에 적는다. [`pick_config`](vupdate.py#L9041), [`config_arch`](vupdate.py#L9070), [`config_guess_note`](vupdate.py#L9062) (0.20.4) 구성의 IncludePath 폴더(추가 포함 디렉터리 다음)와 /ZpN 도 넣는다. [`cl_flags_for`](vupdate.py#L9470)
- 헤더는 그 헤더를 include 하는 소스(include 단계 제한 없음, `#include` 매크로 포함, 못 풀면 잠재 사용처까지)를 모두 컴파일한다. 하나라도 못 하면 L3 가 아니다. [`_inc_reach`](vupdate.py#L12831), [`_inc_incomplete`](vupdate.py#L12861)
- 걸리면 원인 수정만 빼고 다시 검사, 그래도 안 되면 그 파일의 수정을 모두 뺀다. [`_s8_causes`](vupdate.py#L31712), [`_s8_drop`](vupdate.py#L31586)
- 다른 파일에서 수정을 빼 영향받은 파일도 다시 검사한다(최대 5 차례). [`S8_RECHECK_ROUNDS`](vupdate.py#L31528)
- 파일 상태: 변경됨 / 부분수정 / 수정 취소(변경없음).
- 검증 끝에 계약 요청의 잔여 재탐지(E4). 병렬 배열 묶음(record_group)의 최종 계약 검사: 묶음의 수정이 모두 남았는지, 같은 레코드·필드를 칸 안에서 쓰는지 본다. 일부만 남았거나 코드로 위험이 확인되면 묶음째 뺀다(0.17.7). [`_rg_contract_check`](vupdate.py#L20457) (0.20.4) 요청 조건·계약 검사가 수정을 빼 본문이 바뀌면 바뀐 파일만 다시 검증해 통과 여부와 파일·이슈 상태를 고친다. [`_s8_final_conditions`](vupdate.py#L31910), [`_s8_reverify`](vupdate.py#L31957)

### S9 산출 — [`s9_report`](vupdate.py#L32805)
- 구조 분석 결과(struct_scan.md)를 최종 반영 상태로 다시 쓴다(반영 / 반영 안 됨 / 정상 유지 / 불일치·보류, 0.17.9). [`_sx_write_scan`](vupdate.py#L17896)
- 먼저 최종 결과로 이슈를 다시 판정한다(다른 수정이 고친 줄은 '확인만', 실제로 안 바뀐 줄은 수동 검토). [`_issue_final_recheck`](vupdate.py#L32317) (0.20.4) 규칙의 일반 수동 검토도 다른 수정이 그 줄을 바꿨으면 원래 규칙으로 다시 탐지해 사유 소멸(수정됨)·잔류·변경을 적는다. 줄이 바뀌었다는 것만으로는 처리됨으로 보지 않는다. [`_manual_rule_recheck`](vupdate.py#L32485)
- 원본 컴파일 오류를 다시 컴파일해 정말 없어졌는지 본다. 이슈 파일 밖에 원래 없던 오류가 생겼으면 그 수정은 수동 검토로. 같은 오류가 같은 자리에 남은(효과 없는) 수정은 되돌리고 한 번 더 컴파일해, 새 오류가 없을 때만 확정한다(0.17.6). [`build_error_recheck`](vupdate.py#L11165)
- (0.21.0) '고침' 으로 적힌 규칙 이슈도 최종 본문에서 다시 탐지해, 탐지 글이 그대로면 수동 검토로 돌린다. 오류 줄을 직접 고치지 않은 컴파일 오류 수정은 재컴파일에서 그 자리의 오류가 없을 때만 '고침' 으로 두고, 재컴파일하지 못했으면 수동 검토로 돌린다. 수정이 없어 수동 검토로 남은 컴파일 오류도 재컴파일에서 사라졌고 새 오류가 없으면 '고침' 으로 바꾼다. [`_fixed_rule_recheck`](vupdate.py#L32413), [`build_error_recheck`](vupdate.py#L11165), [`_be_adopt_unverified`](vupdate.py#L11401), [`build_error_gone_recheck`](vupdate.py#L11417)
- (0.21.1) sLLM 의 건수는 단위를 나눠 적는다: 대상(곳) = 고칠 자리, 작업(개) = 한 번에 묻는 코드 조각, 호출(회) = 서버에 실제로 보낸 요청. 캐시에서 답한 것은 호출이 아니라 캐시 재사용으로 세고, 요청문 분석·수정 뒤 재검토·겹친 수정 판정·include 보완·연결 확인도 호출에 넣는다. 단계·의도별 표의 작업·호출은 행끼리 겹칠 수 있어 합계 행과 보고서 6절이 겹침 없는 수를 적는다. [`_llm_counts`](vupdate.py#L19678), [`_llm_count_lines`](vupdate.py#L19719), [`_side_call`](vupdate.py#L19653), [`_tally_total`](vupdate.py#L19983), [`_stage_table`](vupdate.py#L19995)
- (0.21.2) 재컴파일 재확인이 지운 중복 정의(C2084)와 지운 로컬 삭제 후보(C2039)의 결과를 이슈 메모에 적고, 고치지 못한 로컬 삭제 후보에는 도구가 확인한 사실을 붙인다. [`build_error_recheck`](vupdate.py#L11165), [`_local_del_note`](vupdate.py#L10968)
- (0.22.0) 컴파일 환경 점검을 한 실행은 `summary.md` 에 그 결과(판정, 헤더 점검 수, 설정 파일에 적혀 있던 폴더가 쓰였는지, 할 일)를 싣는다. [`_summary_lines`](vupdate.py#L32762), [`_cc_summary_lines`](vupdate.py#L34920), [`_cc_todo`](vupdate.py#L34887)
- (0.22.1) `summary.md` 의 갈래에 'sLLM 호출 실패(답을 받지 못함)'를 '수정을 받았으나 기각'과 따로 두고, '한눈에'와 '지금 할 일'에 호출 실패로 남은 곳과 쓰이는데 고치지 않은 백업 이름 파일을 싣는다. [`_summary_glance`](vupdate.py#L32709), [`_hold_group`](vupdate.py#L32658), [`_summary_data`](vupdate.py#L32681)
- 재처리 목록(`retry_list.md`)을 쓴다. [`_retry_write`](vupdate.py#L33871)
- 결과물(`out/`):

| 파일 | 내용 |
|---|---|
| `changed/` | 바뀐 파일만(원래 폴더 구조·인코딩). 원본에 덮어쓰면 된다 |
| `diff/all.patch` | 스냅샷과 결과의 실제 차이 |
| `report.md` | 보고서(환경값, 등급·검증 범위, 파일 결과, 이슈, 수정, sLLM 사용, 남은 일) |
| `manual_review.md` | 사람이 봐야 할 줄과 까닭(보류, 기각된 수정) |
| `project_settings.md` | 프로젝트에 넣을 설정, 다시 빌드할 바이너리, 프로젝트 점검 |
| `build_guide.md` | 빌드 PC 에서 할 일 순서 |
| `manifest.csv` | 파일마다 상태·검증 수준·이슈·수정 수 |
| `retry_list.md` | 다시 보낼 수 있는 실패 주제 |
| 그 밖 | `build_errors.md`, `conflicts.md`, `unchanged_list.md`, `impact.md`, `llm_index.md`, `preflight.md`, `ask_*` |

## 3. 완료 — [`run_pipeline`](vupdate.py#L34107) 끝부분

| 종료 코드 | 뜻 |
|---|---|
| 0 | 완료. 사람이 확인할 것이 없음(아래 1 의 네 가지가 모두 없다) |
| 1 | 확인 필요. 수동 검토가 있거나, 컴파일 검사를 다 하지 못한 변경 파일이 있거나([`_l3_unverified`](vupdate.py#L24866)), (0.22.1) '적용했지만 확인할 수정'(sLLM 수정 전부, 확인 표시가 붙은 규칙 수정)이 있거나, 이름이 백업 같아 고치지 않았지만 쓰이는 파일이 있음([`_bk_used_unfixed`](vupdate.py#L32648)) |
| 2 | 단계 실패(중단), 또는 (0.17.2) --compat-llm 3 의 sLLM 연결 확인 실패(단계를 돌기 전). 끝나지 않은 실행은 재처리 불가 |
| 3 | 입력 오류(경로, 옵션 값) |
| 4 | sLLM 의 답을 받지 못한 작업이 남음: 못 보낸 것(호출 예산, 서버 한도)과 (0.22.1) 호출 실패(서버 오류, 연결 끊김, 형식이 아닌 응답). 서버를 확인하고 `retry_list.md` 에서 골라 `--retry` |
| 5 | (0.22.0) 설정(`config/include_dirs.json`)을 검토한 뒤 다시 실행해야 함. 컴파일 환경 점검(`compile-check`, `--compile-check true`)만 낸다 |

- 코드 값: [`EXIT_OK`](vupdate.py#L150)(0~3), [`EXIT_PENDING`](vupdate.py#L154)(4), [`EXIT_SETUP`](vupdate.py#L153)(5).
- 끝나면 `snapshot/`, `work/` 를 지운다(설정 `keep_work` 로 남길 수 있다). [`_finish_cleanup`](vupdate.py#L33926)
- `--dry-run` 은 S0·S1·S2 를 돌고 S9 로 보고서만 낸다. [`cmd_run`](vupdate.py#L35412)

## 4. 재처리 (`--retry <실행 폴더>`)

- 기준 실행의 옵션(`run.json`)과 S0~S4 결과를 그대로 쓰고 **S5 부터** 다시 돈다. [`RETRY_KEEP_STAGES`](vupdate.py#L33098), [`_retry_open_base`](vupdate.py#L33395), [`_retry_prepare`](vupdate.py#L33529)
- S5·S6 은 `retry_list.md` 에서 '다시: 예'로 고른 주제만, S7~S9 는 전체를 다시 한다. [`_retry_s5`](vupdate.py#L33594)
- (0.22.1) 요청문의 분석 호출이 실패했던 주제(F5, 사유가 '의미 분석 호출 실패')는 코멘트 없이 '예'만 적어도 같은 요청문으로 다시 분석한다. 사람이 '확인함'으로 둔 주제는 호출 실패(종료 코드 4)로 세지 않는다. [`_retry_open_base`](vupdate.py#L33395), [`_call_fail_count`](vupdate.py#L32634)
- 바꿀 수 있는 옵션: `--max-parallel`, `--post-check`, `--ask-match`, `--fix-level`, `--vs-path`, `--sdk-path` 등. 결과는 `<날짜_시각>_r1/` 새 폴더에 낸다. [`_retry_new_dir`](vupdate.py#L33449)

## 5. 자동 변경을 하지 않는 경우 (공통)

- 바꾼 뒤 동작이 같다고 증명하지 못함(호출 대상·형식·버퍼 크기·잘림 동작 등) → 수동 검토. (각 규칙의 탐지 함수가 `hold` 를 붙인다. [`_rule_hits_raw`](vupdate.py#L7748))
- MSVC 가 컴파일하지 않는 분기(`#ifdef __unix`, `#ifndef _WIN32` 등) → 바꾸지 않음. 다른 플랫폼용으로 보이는 분기 → 수동 검토. [`_msvc_dead_spans`](vupdate.py#L7591), [`_platform_branch_spans`](vupdate.py#L7669)
- 같은 바이트로 다시 쓸 수 없는 파일, 인코딩을 모르는 파일 → 보고만. [`s1_inventory`](vupdate.py#L10417)
- 범위(`--scope`) 밖 단계의 항목 → 코드 처리 안 함(설정 안내 T0 는 늘 냄). [`env_scope`](vupdate.py#L3123), [`LEVEL_CODE_SCOPE`](vupdate.py#L439)
