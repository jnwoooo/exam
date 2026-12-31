# vupdate 처리 흐름 (S0 ~ S9, 완료)

| 항목 | 내용 |
|---|---|
| 대상 | `vupdate.py` 0.22.6 (파이썬 표준 라이브러리만 쓰는 파일 하나) |
| 이 문서 | 도구가 실행되는 차례를 단계마다 "무엇을, 왜, 어떻게"로 풀어 쓴 설명서다. 이 문서만 보고 흐름을 남에게 설명할 수 있게 썼다 |
| 짝 문서 | 사용자 쪽 요약(할 일, 옵션, 설정 파일, 종료 코드, 보류)은 `139_분석흐름_인수인계.md`, 함수 1042개 전체는 `function.md`, 규칙 160개는 `rules.md` |
| 코드 링크 | `` [`함수`](…) `` 는 그 함수가 시작하는 줄로 간다. 코드를 고친 뒤 `python tools/mkflowlinks.py vupdate.py flow.md` 로 줄 번호를 다시 맞춘다 |
| 확인 범위 | Linux, 모의 sLLM, 모의 cl 로 시험했다. 실제 Windows cl 과 gemma4 로 돌린 기록은 없다 |

## 0. 한눈에

```
vupdate run --package <폴더> --from-vs 2008 --to-vs 2022
  │
  ├─ 시작     옵션 읽기 → 환경값 정하기 → 켤 규칙 고르기 → 실행 폴더 만들기
  │           (--compat-llm 3) sLLM 에 닿는지 확인 ─ 안 닿으면 멈춤(2)
  │
  ├─ S0 준비      컴파일러 찾기 → 환경 등급(가/나) → 원본을 snapshot/ 으로 복사
  ├─ S1 인벤토리  인코딩·함수·include·프로젝트 설정 조사
  │               (--compile-check true) 컴파일 환경 점검 ─ 설정 검토 필요면 멈춤(5)
  ├─ S2 탐지      규칙으로 고칠 곳(이슈) 찾기 + 원본 컴파일 오류 모으기
  ├─ S3 설정흡수  설정으로 풀 이슈 → 프로젝트 설정 안내
  ├─ S4 규칙적용  규칙이 고칠 이슈 → 수정 기록(아직 파일은 안 씀)
  ├─ S5 영향분석  요청문(--ask) 분석, 헤더 의존 관계
  ├─ S6 sLLM수정  남은 것만 sLLM 에 묻고, 받은 답을 검사
  ├─ S7 병합      수정 기록을 합쳐 결과 파일을 씀 ← 파일을 쓰는 유일한 단계
  ├─ S8 검증      원본과 견줘 새 문제가 없는지(L0~L3). 걸린 수정은 뺀다
  ├─ S9 산출      최종 재판정 → summary·manual_review·diff·report 등
  │
  └─ 완료     종료 코드(0~5) → snapshot·work 삭제
```

한 줄로 말하면: **확실한 것은 설정과 규칙으로 고치고, 남은 것만 sLLM 에 묻고, 받은 답은 도구가 검사하고, 그래도 안 되는 것은 사람에게 넘긴다.** 원본은 읽기만 하고 결과는 따로 낸다.

### 실행 폴더

결과는 모두 실행 폴더 하나에 모인다: `<도구 폴더>/out/<패키지>/<날짜_시각>/`

| 이름 | 내용 |
|---|---|
| `run.json` | 이번 실행의 옵션(키는 `***` 로 가림). 재처리가 이것을 읽는다 |
| `state.db` | 단계 진행, 파일, 이슈, 수정 기록, sLLM 호출의 기록(sqlite) |
| `logs/` | 실행 로그 |
| `out/` | 사람이 볼 결과물(9절) |
| `snapshot/`, `work/` | 원본의 복사본과 컴파일 검사용 사본. 끝나면 지운다 |

### 코드 위치 한눈에

| 단계 | 시작 함수 | 함께 보면 좋은 함수 |
|---|---|---|
| 시작 | [`cmd_run`](vupdate.py#L35757) → [`_make_ctx`](vupdate.py#L35597) | [`collect_opts`](vupdate.py#L1134), [`build_env`](vupdate.py#L738), [`rule_state`](vupdate.py#L3138) |
| 단계 돌리기 | [`run_pipeline`](vupdate.py#L34452) | [`STAGES`](vupdate.py#L146), [`STAGE_FUNCS`](vupdate.py#L34267) |
| S0 준비 | [`s0_prepare`](vupdate.py#L10117) | [`find_tools`](vupdate.py#L8420), [`decide_grade`](vupdate.py#L9685), [`backup_reason`](vupdate.py#L9826) |
| S1 인벤토리 | [`s1_inventory`](vupdate.py#L10425) | [`make_doc`](vupdate.py#L1591), [`parse_vcproj`](vupdate.py#L8592), [`resolve_project_includes`](vupdate.py#L8949) |
| 컴파일 환경 점검 | [`compile_check`](vupdate.py#L34977) | [`_cc_classify`](vupdate.py#L34907), [`incdirs_update`](vupdate.py#L34813) |
| S2 탐지 | [`s2_detect`](vupdate.py#L11820) | [`rule_hits`](vupdate.py#L7749), [`_drop_dead_fixes`](vupdate.py#L7726), [`build_error_scan`](vupdate.py#L10721) |
| S3 설정흡수 | [`s3_absorb`](vupdate.py#L11893) | — |
| S4 규칙적용 | [`s4_apply_rules`](vupdate.py#L11924) | [`_det_scrt_local`](vupdate.py#L6064) |
| S5 영향분석 | [`s5_impact`](vupdate.py#L20283) | [`_analyze_asks`](vupdate.py#L19232), [`_user_asks`](vupdate.py#L19503), [`_array_request`](vupdate.py#L18589) |
| S6 sLLM수정 | [`s6_llm`](vupdate.py#L29257) | [`_s6_core_send`](vupdate.py#L29575), [`_task_prompt`](vupdate.py#L26885), [`_handle_response`](vupdate.py#L30761), [`_edit_checks`](vupdate.py#L30121) |
| S7 병합 | [`s7_merge`](vupdate.py#L31342) | [`build_merged`](vupdate.py#L31309), [`write_merged`](vupdate.py#L31324) |
| S8 검증 | [`s8_verify`](vupdate.py#L32204) | [`_s8_file`](vupdate.py#L32093), [`verify_static`](vupdate.py#L31402), [`_s8_compile`](vupdate.py#L31986) |
| S9 산출 | [`s9_report`](vupdate.py#L33150) | [`_issue_final_recheck`](vupdate.py#L32662), [`build_error_recheck`](vupdate.py#L11175), [`_summary_lines`](vupdate.py#L33107) |
| 완료 | [`run_pipeline`](vupdate.py#L34452) 끝부분 | [`_l3_unverified`](vupdate.py#L25006), [`_finish_cleanup`](vupdate.py#L34271) |

## 1. 먼저 알아 둘 말

| 말 | 뜻 |
|---|---|
| 이슈 | 규칙이 찾은 '고칠 곳' 하나. 파일, 줄, 규칙, 상태를 가진다 |
| 규칙의 등급(tier) | T0 = 프로젝트 설정으로 푼다(코드 안 고침). T1 = 기계적 치환. T2 = 선언 등을 읽어 판정한 뒤 치환. T3 = sLLM 이나 사람이 고친다 |
| 환경 등급 | **나** = 이 PC 에서 컴파일 검사가 된다(Windows + cl). **가** = 안 된다(검증은 컴파일 없이 할 수 있는 데까지) |
| 수정 기록 | "어느 파일의 어느 범위를 무엇으로 바꾼다"는 기록. S4·S5·S6 은 기록만 만들고, 파일은 S7 이 한 번에 쓴다 |
| 수동 검토 | 도구가 정하지 못해 사람에게 넘긴 곳. `out/manual_review.md` |
| 보류 | 동작이 같다고 증명하지 못해 바꾸지 않은 곳. 대부분 수동 검토로 간다 |
| 대기 | 서버 한도·호출 예산 때문에 sLLM 에 보내지 못한 곳. `retry_list.md` 로 다시 보낸다 |
| 호출 실패 | 보냈지만 답을 받지 못한 곳(서버 오류, 연결 끊김, 형식이 아닌 응답). 대기와 함께 종료 코드 4 |
| `--compat-llm` | 처리 깊이. 1 = 규칙만, 2 = 선언을 읽는 기계적 변환까지, 3 = sLLM 까지(기본) |
| `--scope` | 처리 범위. build(기본) = 빌드 실패·동작 변화, warn = + 경고, all = + 권고, suppress = 분석만 하고 고친 사본은 안 만듦 |

## 2. 시작 (단계 전) — [`cmd_run`](vupdate.py#L35757)

무엇을: 이번 실행의 조건을 정하고, 그 조건에 맞는 규칙만 켠다.

1. 옵션을 읽는다. 차례는 명령줄 → (재처리면) 기준 실행의 `run.json` → `config/server.json` → 기본값이다. [`collect_opts`](vupdate.py#L1134), [`load_server_config`](vupdate.py#L615)
2. 환경값을 정한다: 대상 VS, 대상 C++ 표준(VS2015 이상은 기본 C++14), 플랫폼(기본 keep), OS, DB, 범위, 처리 깊이. [`build_env`](vupdate.py#L738)
3. 환경값으로 규칙을 고른다. 내장 160개와 추가 규칙 파일(`config/rules.json`) 가운데 이번 환경에 맞는 것만 켠다. 추가 규칙의 검출기가 없으면 시작할 때 알리고 끈다. [`load_rules`](vupdate.py#L3280), [`rule_state`](vupdate.py#L3138)
4. 실행 폴더를 만들고 옵션을 `run.json` 에 적는다. [`_new_run_dir`](vupdate.py#L36025), [`run_options_of`](vupdate.py#L36621)
5. `--compat-llm 3` 이면 sLLM 에 닿는지 먼저 확인한다(주소, 모델 목록, 인증, 짧은 생성). 닿지 않으면 단계를 돌지 않고 멈춘다(종료 코드 2). `--no-llm`, `--dry-run`, 2 이하, `limits.llm_gate: false` 는 확인하지 않는다. [`_llm_gate`](vupdate.py#L34420), [`llm_connect_check`](vupdate.py#L8278)
6. `--compile-check true` 면 같이 줄 수 없는 옵션(`--no-compile`)과 `config/include_dirs.json` 의 형식을 먼저 본다. 걸리면 입력 오류(3)이고, 형식 오류는 줄 번호를 알려 주며 파일을 덮어쓰지 않는다. [`compile_check_precheck`](vupdate.py#L34884), [`incdirs_read`](vupdate.py#L34658)

왜 먼저 확인하나: 몇 시간짜리 실행이 중간에 서버 문제로 무의미해지는 것을 막기 위해서다.

## 3. S0 준비 — [`s0_prepare`](vupdate.py#L10117)

무엇을: 이 PC 에서 무엇을 검사할 수 있는지 정하고, 원본을 복사해 둔다.

1. 컴파일러(cl.exe)와 Windows SDK 를 찾고, 두 줄짜리 소스로 시험 컴파일한다. [`find_tools`](vupdate.py#L8420), [`smoke_test_compiler`](vupdate.py#L9625)
2. 환경 등급(가/나)을 정한다. [`decide_grade`](vupdate.py#L9685)
3. 찾은 컴파일러의 판(MSVC 14.xx)에 맞춰 규칙을 다시 고른다. [`detect_msvc`](vupdate.py#L9662), [`reselect_rules`](vupdate.py#L35738)
4. Windows 면 SDK·CRT 헤더를 훑어 사용 중단 함수 목록을 더한다(`out/deprecation_scan.md`). [`scan_deprecations`](vupdate.py#L10038)
5. 원본 패키지를 `snapshot/` 으로 복사한다. 이후 모든 작업은 이 복사본으로 한다.
6. 백업으로 보이는 파일(`_bak`, `복사본`, 날짜 꼬리, `(2)` 등)은 뺀다(`out/backup_excluded.md`). 꼬리를 떼어 같은 폴더의 원래 이름과 견줘 판단한다. [`backup_reason`](vupdate.py#L9826), [`_bk_chain`](vupdate.py#L9792)
   - 이름은 백업 같아도 프로젝트가 참조하거나 소스가 include 하는 파일은 **읽기 전용 의존성**으로 둔다. 컴파일과 분석에는 쓰지만 고치지 않고, 요약의 할 일과 종료 코드 1 로 알린다. [`_bk_used_unfixed`](vupdate.py#L32993)

## 4. S1 인벤토리 — [`s1_inventory`](vupdate.py#L10425)

무엇을: 파일과 프로젝트를 조사해, 뒤 단계가 쓸 사실을 모은다. 아무것도 고치지 않는다.

1. 파일마다 인코딩(CP949·UTF-8·BOM), 줄끝, 함수 경계, 큰 초기화 목록, include(`#include NAME` 매크로 포함)를 기록한다. [`make_doc`](vupdate.py#L1591)
2. 같은 바이트로 다시 쓸 수 없는 파일은 '읽기전용'(탐지와 보고만), 인코딩을 모르는 파일은 보고만 한다.
3. 프로젝트 파일(.sln, .vcproj, .vcxproj, 속성 시트)에서 구성별 include 폴더, 정의, 런타임, 문자 집합, IncludePath, 구조체 정렬(/Zp)을 읽는다. 전환할 때 문제 되는 설정도 점검한다. [`parse_vcproj`](vupdate.py#L8592), [`parse_vcxproj`](vupdate.py#L8648), [`resolve_project_includes`](vupdate.py#L8949), [`project_checks`](vupdate.py#L9429)
4. 프로젝트의 include 폴더로 못 찾는 헤더는 패키지에서 찾아, 후보가 하나면 그 소스의 컴파일 옵션에 더한다. `config/include_dirs.json` 에 적힌 폴더도 여기서 더한다. [`_inc_autoadd`](vupdate.py#L12657), [`cl_flags_for`](vupdate.py#L9478)
5. 옛 재배포 파일, (Windows 면) .lib 를 점검한다. [`redist_checks`](vupdate.py#L9150), [`lib_checks`](vupdate.py#L9340)
6. `out/preflight.md` 를 쓴다. 풀지 못한 include 폴더도 여기에 나온다. [`write_preflight_report`](vupdate.py#L10351)
7. `--compile-check true` 면 이어서 컴파일 환경 점검을 한다(5절).

## 5. 컴파일 환경 점검 — [`compile_check`](vupdate.py#L34977)

무엇을: 코드를 고치기 전에 "원본이 이 PC 에서 헤더를 다 찾는가"를 확인한다. 헤더를 못 찾은 채로 진행하면 S8 의 컴파일 검사가 헤더 오류에 막혀 수정을 검증할 수 없기 때문이다.

언제: `run --compile-check true`(S1 뒤) 또는 명령 `compile-check`(점검만).

1. 컴파일러가 실제로 도는지 본다. 안 되면 멈춘다(2).
2. 프로젝트에 실린 소스를 **원본 그대로** 컴파일해, 헤더를 못 찾는 오류(C1083)만 본다. 코드 오류는 여기서 보지 않는다.
3. 못 찾은 헤더는 패키지에서 같은 경로 꼬리의 헤더(후보)를 찾아 `config/include_dirs.json` 의 그 프로젝트 칸에 적는다. [`_cc_classify`](vupdate.py#L34907), [`incdirs_update`](vupdate.py#L34813)

| 경우 | 적는 꼴 | 사람이 할 일 |
|---|---|---|
| 후보 1곳 + 근거 있음(이 프로젝트의 항목, 프로젝트 폴더 아래 등) | 쓰는 줄 `[vupdate 자동]` | 없음 |
| 후보 여럿, 또는 후보 1곳인데 근거 없음 | 주석 줄 `[vupdate 선택]` + `[vupdate 후보]` | 못 찾은 헤더마다 쓸 폴더 줄의 `//` 를 지운다 |
| 패키지에 없음 | 적을 자리 `[vupdate 못 찾음]` | 헤더가 있는 폴더를 직접 적는다 |
| 정할 것이 있는 프로젝트 | `[vupdate 원본 설정]` | 원본 프로젝트가 쓰던 include 폴더 수, 쓰지 못한 항목과 까닭을 보고 고를 때 참고 |

4. 새로 적은 줄로 다시 컴파일해 본다(앞 헤더에 가려진 다음 헤더를 찾기 위해, 상한 `limits.compile_check_rounds`).
5. 결과
   - 통과(0): `run` 은 S2 부터 그대로 간다. `compile-check` 명령은 여기서 끝난다.
   - 확인 필요(1, 프로젝트 파일이 없음, 컴파일하지 못한 소스 등): 알리고 계속한다.
   - 설정 검토 필요(5): S2 전에 멈춘다. 파일을 고치고 같은 명령을 다시 실행한다.
6. 사용자가 주석을 지운 줄과 직접 적은 줄은 건드리지 않는다. 도구는 `[vupdate …]` 표시가 붙은 줄만 다시 쓰고, 쓰기 전의 글은 `.bak` 에 둔다. 결과는 `out/compile_check.md` 와 `summary.md`. [`_cc_finish`](vupdate.py#L35287), [`_cc_orig_lines`](vupdate.py#L35182)

알아 둘 점: 패키지에 없는 헤더가 남으면 계속 5 다. 구할 수 없는 헤더라면 코드 수정은 `--compile-check` 없이 실행한다. 이 점검이 이미 컴파일한 번역 단위는 S2 가 결과를 다시 쓴다(두 번 컴파일하지 않는다).

## 6. S2 탐지 — [`s2_detect`](vupdate.py#L11820)

무엇을: 켜진 규칙을 모든 소스에 대어 고칠 곳(이슈)을 만든다. 아직 고치지 않는다.

1. 규칙마다 정규식이나 탐지 함수로 찾는다. 주석과 문자열 안은 보지 않는다(문자열을 보는 규칙은 따로 표시). [`rule_hits`](vupdate.py#L7749)
2. 이슈마다 등급(T0~T3)과 처음 상태를 정한다. 바꿔도 동작이 같다고 증명하지 못한 곳은 처음부터 **보류**로 적는다. [`_rule_hits_raw`](vupdate.py#L7755)
3. MSVC 가 컴파일하지 않는 분기(`#ifdef __unix`, `#ifndef _WIN32` 등)의 수정은 버리고, 다른 플랫폼용으로 보이는 분기는 보류로 돌린다. [`_drop_dead_fixes`](vupdate.py#L7726)
4. (`--compat-llm 3` + 컴파일러가 있을 때) 원본을 대상 컴파일러로 컴파일해 고칠 수 있는 오류를 모은다(`out/build_errors.md`, 상한 `--build-error-files` 기본 3000). [`build_error_scan`](vupdate.py#L10721)
   - 앞의 형식 오류 하나에서 줄줄이 나온 뒤따르는 오류는 묶어서 보류한다(원인을 먼저 풀어야 하므로). [`_build_cascade`](vupdate.py#L10634)
   - 헤더의 인라인 정의와 .cpp 정의가 겹치는 오류(C2084)는 본문까지 같고 확실할 때만 .cpp 쪽을 지울 대상으로, 아니면 수동 검토로 둔다. [`_dup_body_check`](vupdate.py#L11091)
   - 클래스에 선언이 없는 멤버의 정의(C2039)는 빈 정의면 지울 후보로, 아니면 수동 검토로 나눈다. [`_undecl_member_def`](vupdate.py#L10902)

탐지의 경계 예: 같은 이름의 함수 선언은 호출로 세지 않는다. 같은 이름의 멤버가 있는 클래스 안의 POSIX 이름은 멤버 호출로 본다. `SetWindowLong` 은 인덱스가 스타일 값이면 잡지 않는다.

## 7. S3 설정흡수 — [`s3_absorb`](vupdate.py#L11893)

무엇을: T0 이슈를 "프로젝트에 넣을 설정"으로 모은다(예: `_CRT_SECURE_NO_WARNINGS`). 코드는 건드리지 않는다.

- 이 정의·옵션은 이후의 컴파일 검사에도 넣는다(실제 빌드와 같은 조건으로 보기 위해).
- 안내는 S9 가 `out/project_settings.md` 에 쓴다. 범위(`--scope`)와 무관하게 늘 낸다.

## 8. S4 규칙적용 — [`s4_apply_rules`](vupdate.py#L11924)

무엇을: T1·T2 이슈 가운데 바꿀 글이 정해진 것을 수정 기록으로 만든다. 파일은 아직 쓰지 않는다.

1. 두 규칙의 수정 범위가 겹치면 뒤의 것을 수동 검토로 돌린다.
2. `--compat-llm 2` 이상이면 지역 char 배열에 쓰는 `strcpy`·`strcat`·`sprintf` 를 보안 함수로 바꾼다. 다음은 바꾸지 않고 보류한다. [`_det_scrt_local`](vupdate.py#L6064), [`_scrt_site`](vupdate.py#L5795)
   - static 배열의 `strcat`, 목적지가 원본에도 쓰이는 복사, 중괄호 없는 반복 안의 `strcat`
   - 값이 하나로 정해지지 않는 크기 매크로, 별칭이 가려지는 자리, 내보낸 함수·가상 함수의 인자
   - 넘침·겹침이 의심되는 곳(단계와 관계없이 줄 단위 수동 검토)
3. S2 에서 확실하다고 본 중복 정의(C2084)의 제거도 수정 기록으로 만든다. [`_apply_dup_removals`](vupdate.py#L11966)

## 9. S5 영향분석 — [`s5_impact`](vupdate.py#L20283)

무엇을: 사용자의 요청문을 코드의 대상 줄로 바꾸고, 바꿀 이름이 어디에 영향을 주는지 정리한다.

1. **요청문(`--ask`)**: sLLM 으로 의도를 나누고(무엇을, 어디서, 선언을 바꾸는지), 코드에서 대상 줄을 찾아 sLLM 대상 이슈로 만든다(`out/ask_plan.json`). [`_analyze_asks`](vupdate.py#L19232), [`_user_asks`](vupdate.py#L19503)
2. **기본 설정과 부딪히는 요청은 기각한다.** 예: 선언을 바꾸는 요청이 기본 설정(선언 유지)과 부딪히면 보내지 않는다. [`_ask_iface_conflict`](vupdate.py#L25071)
3. **구조 변환**(배열·전문 버퍼 → 구조체): 그 버퍼를 쓰는 곳을 모두 분류해, 기계적으로 되는 곳은 수정 기록으로, 나머지는 sLLM 대상으로 만든다. [`_array_request`](vupdate.py#L18589), [`_sx_request`](vupdate.py#L17381)
   - 위치·길이가 맞는다는 것만으로 바꾸지 않는다. 버퍼와 구조체의 **관계 근거**(선언, 캐스팅, 복사 관계) 또는 요청의 명시가 있어야 바꾼다. 없으면 후보와 보류 사유만 남긴다. [`_sx_relation`](vupdate.py#L16620)
   - 요청의 조건(캐스팅 금지 등)은 절마다 읽어 후보를 고를 때 적용한다. 읽지 못한 절이 있으면 그 요청의 기계적 변환은 보류한다. [`_req_conditions`](vupdate.py#L17226)
   - 오프셋 계산은 상수·`sizeof`·`offsetof` 와 단순 반복(시작 + 바퀴 × 간격)만 인정하고, 바꾼 뒤 같은 주소인지 다시 계산해 본다.
4. 헤더를 include 하는 파일 목록(의존 관계)을 만든다. S8 이 헤더 수정의 영향을 볼 때 쓴다.

## 10. S6 sLLM 수정 — [`s6_llm`](vupdate.py#L29257)

무엇을: 규칙이 못 고친 것만 sLLM 에 묻고, 받은 답을 도구가 검사한다. **sLLM 의 답을 그대로 믿지 않는 것**이 이 단계의 핵심이다.

### 10.1 보내기

1. 대상: sLLM 규칙의 이슈(T3 + llm), 원본 컴파일 오류, 요청문의 대상. 도구가 먼저 판정할 수 있는 줄은 보내지 않는다. [`_scrt_prejudge`](vupdate.py#L26626)
2. 함수 전체가 아니라 **수정 지점 주변 조각**만 보낸다(토큰 한도 안). 가까운 대상은 한 작업으로 묶는다. [`plan_tasks`](vupdate.py#L26663), [`_s6_core_send`](vupdate.py#L29575)
3. 물음에는 근거를 붙인다: 쓰는 이름의 선언(파일:줄), 배열 크기·매크로 값, 본문 없는 함수 선언, 포인터 인자면 부르는 곳과 넘긴 버퍼의 크기, 대상 API 의 명세. [`_task_prompt`](vupdate.py#L26885), [`_decl_refs`](vupdate.py#L25569), [`_caller_rows`](vupdate.py#L21625)
   - 규칙 수정(중복 정의 삭제 등)으로 줄이 밀려도, 대상이 속한 함수와 선언은 **원본 줄**로 찾는다. 대상마다 원본 줄, 수정 후 줄, 조각 안 줄을 따로 둔다. [`_member_src_line`](vupdate.py#L20375), [`_src_pos`](vupdate.py#L20386)
   - 선언과 구현의 인자 형식은 주석과 기본값을 뺀 뒤 견준다. [`_param_types`](vupdate.py#L21911)

### 10.2 답의 네 가지 꼴

| 답 | 뜻 | 도구가 하는 일 |
|---|---|---|
| SEARCH/REPLACE 블록 | 이렇게 고쳐라 | 검사(10.3)를 통과한 것만 수정 기록으로 |
| `NO_CHANGE: 까닭` | 고칠 필요 없음 | 규칙 대상이면 건너뜀. 요청문 대상이면 수동 검토(요청이 이뤄졌는지 도구가 확인 못 하므로) |
| `NEED_CONTEXT` | 정의를 더 달라 | 정의를 찾아 붙여 다시 묻는다 |
| `HOLD: [근거부족]` / `[범위밖]` | 보류 | 근거부족이면 근거를 찾아 다시 묻고(10.4), 범위밖이면 수동 검토 |

### 10.3 받은 블록의 검사 — [`_handle_response`](vupdate.py#L30761), [`_edit_checks`](vupdate.py#L30121)

다음에 걸리면 까닭을 붙여 다시 묻는다. 그래도 안 되면 원래 코드로 두고 수동 검토로 보낸다.

| 검사 | 막는 것 | 코드 |
|---|---|---|
| 범위 | 대상과 관계없는 줄을 바꾼 블록, 대상 줄을 지우기만 한 블록 | [`_scope_check`](vupdate.py#L24720) |
| API 인자 | 보안 함수의 크기 인자가 틀린 것, 대상 환경에서 못 쓰는 함수 | [`_api_arg_check`](vupdate.py#L23302) |
| gets 꼴 | `gets_s(이름, _countof(이름))` 꼴이 아닌 것(fgets·scanf 로 바꿈, 틀린 크기) | [`_gets_form_check`](vupdate.py#L24561) |
| 버퍼 크기 | 크기 인자가 버퍼의 선언 크기보다 큰 것(증명되는 넘침만) | [`_buf_size_check`](vupdate.py#L24454) |
| 선언 변경 | 선언 유지 요청인데 함수 머리를 바꾼 것 | [`_impact_on_accept`](vupdate.py#L27879) |
| 괄호·꼴 | 괄호 짝이 깨진 것, SEARCH 글이 원문과 안 맞는 것 | [`_edit_checks`](vupdate.py#L30121) |

사람이 방법을 정한 블록(요청문 대상, 재처리 코멘트)은 gets 꼴 검사를 하지 않는다.

### 10.4 보류에 대한 다시 묻기

1. HOLD [근거부족] 이면 도구가 코드에서 근거(이름의 선언·정의, 부르는 곳)를 찾아 한 번 더 묻는다. 기본 1회, `--hold-evidence-rounds` 1~5. [`_hold_evidence_round`](vupdate.py#L22555)
2. 사유는 대상마다 나눈다. 가리킨 대상만 그 사유로 보류하고, 사유가 없거나 빠뜨린 대상만 다시 묻는다. 블록과 HOLD 가 함께 오면 받은 블록은 두고 보류한 대상만 이어서 묻는다. [`_hold_by_target`](vupdate.py#L20868), [`_hold_followup`](vupdate.py#L20943)
3. 선언과 구현의 시그니처를 견줘, 지금 파일에서 고칠 길이 없을 때(헤더를 고쳐야 할 때)만 범위 밖으로 멈춘다. 보류 메모에는 도구가 확인한 사실만 적는다. [`_ev_path_check`](vupdate.py#L22056)

### 10.5 그 밖

- 같은 줄을 서로 다르게 고친 수정은 합치거나 sLLM 에 다시 고르게 한다(`out/conflicts.md`). [`_conflict_rejudge`](vupdate.py#L29111)
- 컴파일할 수 있으면 수정본을 미리 컴파일해, 새 오류가 나면 그 오류를 붙여 한 번 더 고치게 한다. [`_post_check`](vupdate.py#L28728)
- 못 보낸 것은 **대기**, 답을 받지 못한 것은 **호출 실패**로 남는다(둘 다 `retry_list.md`, 종료 코드 4). [`_call_fail_count`](vupdate.py#L32979)
- 끝에 수정마다 영향 범위(바꾼 이름이 쓰이는 다른 곳)를 정리한다(`out/impact.md`). [`_impact_finish`](vupdate.py#L28910)

## 11. S7 병합 — [`s7_merge`](vupdate.py#L31342)

무엇을: 복사본에 수정 기록(규칙, 요청, sLLM)을 합쳐 결과 파일을 쓴다. **파일을 쓰는 단계는 여기뿐이다.**

1. `work/merged/` 와 `out/changed/` 에 쓴다. [`build_merged`](vupdate.py#L31309), [`write_merged`](vupdate.py#L31324)
2. 인코딩, BOM, 줄끝은 원본을 그대로 따르고, 큰 초기화 목록이 그대로인지 확인한다. [`encode_work`](vupdate.py#L1559)
3. 맡긴 사용처 가운데 실패한 것이 있는 구조 변환 요청은 요청 전체를 되돌린다(반쪽 변환을 남기지 않는다). [`_requests_finalize`](vupdate.py#L20473)

왜 한 단계에서만 쓰나: 앞 단계는 기록만 만들기 때문에, 겹침 판정·되돌리기·검증이 파일을 건드리지 않고 기록 위에서 된다.

## 12. S8 검증 — [`s8_verify`](vupdate.py#L32204)

무엇을: 바뀐 파일마다 원본과 견줘 **새로 생긴 문제**가 없는지 본다. 원래 있던 문제는 탓하지 않는다. 파일 하나의 검증은 [`_s8_file`](vupdate.py#L32093).

| 수준 | 검사 | 코드 |
|---|---|---|
| L0 | 괄호 짝, `#if/#endif` 균형이 원본과 같은가 | [`verify_static`](vupdate.py#L31402) |
| L1 | 새로 넣은 include 를 찾을 수 있는가 | [`verify_static`](vupdate.py#L31402) |
| L2 | 규칙을 다시 돌렸을 때 고친 곳이 다시 잡히지 않는가 | [`verify_static`](vupdate.py#L31402) |
| L3 | (등급 '나', `--no-compile` 이 아님) 원본과 수정본을 같은 옵션으로 컴파일해 새로 생긴 오류만 본다. 파일과 수정 전후의 대응 줄까지 맞아야 같은 오류로 본다 | [`_s8_compile`](vupdate.py#L31986), [`_diag_loc_map`](vupdate.py#L31817) |

1. 컴파일 옵션은 요청 플랫폼의 프로젝트 구성(Release\|x64 등)에서 가져온다. 같은 소스를 싣는 다른 프로젝트도 각자의 구성으로 검사한다. 구성을 못 찾으면 추정했다고 보고서에 적는다. [`pick_config`](vupdate.py#L9049), [`cl_flags_for`](vupdate.py#L9478)
2. 헤더가 바뀌면 그 헤더를 include 하는 소스들을 모아 컴파일한다.
3. 걸리면 원인이 된 수정만 빼고 다시 검사한다. 그래도 걸리면 그 파일의 수정을 모두 뺀다. 다른 파일에서 수정을 빼 영향받은 파일도 다시 검사한다(최대 5차례). [`_s8_causes`](vupdate.py#L32057), [`_s8_drop`](vupdate.py#L31931)
4. 구조 변환 요청은 마지막에 계약(묶음의 수정이 모두 남았는지, 칸 밖을 쓰지 않는지)을 다시 보고, 어긋나면 묶음째 뺀다. [`_rg_contract_check`](vupdate.py#L20516), [`_s8_final_conditions`](vupdate.py#L32255)
5. 파일 상태는 변경됨 / 부분수정 / 수정 취소(변경없음) 가운데 하나가 된다.

## 13. S9 산출 — [`s9_report`](vupdate.py#L33150)

무엇을: 최종 본문으로 이슈를 다시 판정하고 결과물을 쓴다.

1. **최종 재판정**: 다른 수정이 고친 줄은 '확인만', 실제로 안 바뀐 줄은 수동 검토로. '고침'으로 적힌 규칙 이슈도 최종 본문에서 다시 탐지해, 그대로 잡히면 수동 검토로 돌린다. [`_issue_final_recheck`](vupdate.py#L32662), [`_fixed_rule_recheck`](vupdate.py#L32758), [`_manual_rule_recheck`](vupdate.py#L32830)
2. **원본 컴파일 오류의 재확인**: 다시 컴파일해 오류가 정말 없어졌는지 본다. 같은 오류가 같은 자리에 남은(효과 없는) 수정은 되돌리고, 원래 없던 오류가 생긴 수정은 수동 검토로. 수정 없이도 사라진 오류는 '고침'으로 바꾼다. [`build_error_recheck`](vupdate.py#L11175), [`build_error_gone_recheck`](vupdate.py#L11427)
3. sLLM 사용량은 단위를 나눠 센다: 대상(곳) = 고칠 자리, 작업(개) = 한 번에 묻는 조각, 호출(회) = 서버에 실제로 보낸 요청(캐시 재사용은 호출이 아님). [`_llm_counts`](vupdate.py#L19688)
4. 결과물을 쓴다. [`_summary_lines`](vupdate.py#L33107), [`_retry_write`](vupdate.py#L34216)

| 차례 | 파일 | 내용 |
|---|---|---|
| 1 | `summary.md` | 한눈에 보는 결과, 지금 할 일, 보류·수동 검토의 갈래, 진행 |
| 2 | `manual_review.md` | 사람이 봐야 할 줄과 까닭(보류, 기각된 수정, 호출 실패) |
| 3 | `changed/`, `diff/` | 바뀐 파일(원래 폴더 구조와 인코딩)과 원본과의 차이(`all.patch`) |
| 4 | `project_settings.md` | 프로젝트에 넣을 설정, 다시 빌드할 바이너리, 프로젝트 점검 |
| 5 | `build_guide.md` | 빌드 PC 에서 할 일의 차례 |
| 6 | `report.md` | 전체 보고서(환경, 검증 범위, 파일 결과, 이슈, 수정, sLLM 사용, 남은 일) |
| 7 | `retry_list.md` | 다시 보낼 수 있는 실패 주제(대기, 호출 실패) |
| 그 밖 | `unchanged_list.md`, `manifest.csv`, `build_errors.md`, `conflicts.md`, `impact.md`, `llm_index.md`, `preflight.md`, `compile_check.md`, `ask_plan.json`, `struct_scan.md` | 고치지 않은 곳 전체, 파일별 상태, 원본 컴파일 오류, 겹친 수정, 영향 범위, sLLM 호출 목록, 환경 점검, 컴파일 환경 점검, 요청문 분석, 구조 분석 |

건수 주의: `summary.md` 의 '보류·수동 검토 N곳'은 고치지 않은 곳을 넓게 센다(설정으로 경고만 끈 줄, sLLM 대기 포함). `manual_review.md` 의 '총 N건'은 사람이 볼 줄만 센다. 그래서 두 수가 다를 수 있다.

## 14. 완료 — [`run_pipeline`](vupdate.py#L34452) 끝부분

1. 종료 코드를 정한다. 여럿에 해당하면 4 가 1 보다 앞선다.

| 코드 | 뜻 | 정하는 곳 |
|---|---|---|
| 0 | 완료. 사람이 확인할 것이 없음 | — |
| 1 | 확인 필요: 수동 검토 / 적용했지만 확인할 수정(sLLM 수정 전부, 확인 표시가 붙은 규칙 수정) / 컴파일 검사를 다 하지 못한 변경 파일 / 이름이 백업 같아 고치지 않았지만 쓰이는 파일 | [`_l3_unverified`](vupdate.py#L25006), [`_bk_used_unfixed`](vupdate.py#L32993) |
| 2 | 실패: 단계 중단, sLLM 연결 실패, 컴파일러를 쓸 수 없음. 명령줄 해석 오류(모르는 옵션 등)도 2 | — |
| 3 | 입력 오류: 경로, 옵션 조합, 설정 파일 형식, 끝나지 않은 실행의 재처리 | [`UserInputError`](vupdate.py#L158) |
| 4 | sLLM 의 답을 받지 못한 작업이 남음(대기, 호출 실패) | [`_call_fail_count`](vupdate.py#L32979) |
| 5 | 설정 검토 후 재실행 필요(컴파일 환경 점검만 낸다) | [`compile_check`](vupdate.py#L34977) |

2. `snapshot/` 과 `work/` 를 지운다(설정 `keep_work` 로 남길 수 있다). [`_finish_cleanup`](vupdate.py#L34271)

`--dry-run` 은 S0·S1·S2 만 돌고 S9 로 보고서만 낸다.

## 15. 재처리 (`--retry <실행 폴더>`)

무엇을: 끝난 실행에서 실패한 주제만 골라 sLLM 에 다시 묻는다. 처음부터 다시 돌지 않는다.

1. 사람이 `retry_list.md` 에서 다시 물을 주제에 `- 다시: 예` 를 적는다(코멘트로 방법을 지시할 수도 있다).
2. 기준 실행의 옵션(`run.json`)과 S0~S4 결과를 그대로 쓰고 **S5 부터** 다시 돈다. [`RETRY_KEEP_STAGES`](vupdate.py#L33443), [`_retry_open_base`](vupdate.py#L33740), [`_retry_prepare`](vupdate.py#L33874)
3. S5·S6 은 고른 주제만, S7~S9 는 전체를 다시 한다. [`_retry_s5`](vupdate.py#L33939)
4. 결과는 `<날짜_시각>_r1/` 새 폴더에 낸다. 바꿀 수 있는 옵션은 `--max-parallel`, `--post-check`, `--fix-level`, `--vs-path`, `--sdk-path` 등이다. [`_retry_new_dir`](vupdate.py#L33794)
5. '확인함'으로 둔 주제는 호출 실패(4)로 세지 않는다. 끝나지 않은(중단된) 실행은 재처리할 수 없다(3).

## 16. 자동으로 바꾸지 않는 경우 (모든 단계 공통)

| 경우 | 처리 | 코드 |
|---|---|---|
| 바꾼 뒤 동작이 같다고 증명하지 못함(호출 대상, 형식, 버퍼 크기, 잘림 동작 등) | 수동 검토 | [`_rule_hits_raw`](vupdate.py#L7755) |
| MSVC 가 컴파일하지 않는 분기 | 바꾸지 않음 | [`_msvc_dead_spans`](vupdate.py#L7598) |
| 다른 플랫폼용으로 보이는 분기 | 수동 검토 | [`_platform_branch_spans`](vupdate.py#L7676) |
| 같은 바이트로 다시 쓸 수 없는 파일, 인코딩을 모르는 파일 | 보고만 | [`s1_inventory`](vupdate.py#L10425) |
| 처리 범위(`--scope`) 밖 | 코드 처리 안 함(설정 안내는 냄) | [`env_scope`](vupdate.py#L3130) |
| 기본 설정과 부딪히는 사용자 요청 | 기각 | [`_ask_iface_conflict`](vupdate.py#L25071) |
| 사용 중인 백업 이름 파일 | 읽기만 함 | [`_bk_used_unfixed`](vupdate.py#L32993) |

## 17. 설명할 때 자주 나오는 물음

| 물음 | 답 |
|---|---|
| sLLM 이 틀린 답을 내면? | 받는 쪽 검사(10.3)와 S8 의 컴파일 검사, S9 의 재판정을 거친다. 걸린 수정은 빠지고 수동 검토로 간다. sLLM 이 고친 것은 통과해도 종료 코드 1 로 사람이 확인하게 한다 |
| sLLM 없이도 쓸 수 있나? | 된다. `--no-llm` 이나 `--compat-llm 1·2` 면 규칙 수정만 하고, sLLM 대상은 수동 검토로 간다 |
| 컴파일러가 없는 PC 에서는? | 환경 등급 '가'. 검증은 L0~L2 까지만 하고, 보고서의 검증 범위에 그렇게 적는다. 컴파일러가 필요한 sLLM 규칙(원본 컴파일 오류 등)은 꺼진다 |
| 원본이 바뀌나? | 아니다. 원본은 읽기만 하고, 결과는 `out/changed/` 에 따로 나온다. 프로젝트 파일도 고치지 않는다 |
| 왜 수동 검토가 많이 남나? | 증명하지 못하면 바꾸지 않는 것이 원칙이라서다. 까닭은 `manual_review.md` 의 사유 칸과 `summary.md` 의 갈래 표에 있다 |
| 실행이 중간에 멈추면? | 끝나지 않은 실행은 이어서 하지 못한다. 처음부터 다시 실행한다 |
| `--compile-check` 가 계속 5 로 끝나면? | 패키지에 없는 헤더가 남아 있다. 헤더를 구해 폴더를 적거나, 구할 수 없으면 `--compile-check` 없이 실행한다 |
