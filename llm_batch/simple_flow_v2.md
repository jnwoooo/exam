# vupdate 간단 흐름 v2 (함수 → 저장 → 사용)

| 항목 | 내용 |
|---|---|
| 대상 | `vupdate.py` 0.22.2 |
| 이 문서 | 어떤 함수가 어떤 차례로 돌고, 무엇을 어디(변수·표)에 저장했다가, 어디서 꺼내 쓰고, 규칙을 무엇을 보고 판단하는지를 흐름대로 적었다. v1(`simple_flow.md`)의 짧은 줄을 "누가 무엇을 해서 어디에 무엇을 남긴다"로 풀고, 주요 기능을 더했다 |
| 읽는 법 | 1절에서 기능을 훑고, 3절을 차례대로 읽는다. 함수 이름으로 `vupdate.py` 를 찾아 들어간다. 단계별 설명은 `flow.md`, 함수 전체는 `function.md` |

## 1. 주요 기능 (지금 상태)

| 기능 | 하는 일 | 켜는 법 | 처리 단계 |
|---|---|---|---|
| 규칙 수정 | 내장 160개 규칙 + 추가 규칙으로 고칠 곳을 찾고, 바꿀 글이 정해진 것은 바로 고친다 | 기본 | S2 → S4 |
| 설정 안내 | 코드 대신 프로젝트 설정(정의, 옵션)으로 풀 것을 모아 안내한다 | 기본 | S3 → S9 |
| 선언을 읽는 기계적 변환 | 지역 char 배열에 쓰는 `strcpy`·`strcat`·`sprintf` 를 보안 함수로 바꾼다 | `--compat-llm 2` 이상 | S2 → S4 |
| sLLM 수정 | 규칙이 못 고친 항목(없어진 함수, 남은 경고 줄 등)을 sLLM 에 묻고, 받은 답을 도구가 검사한다 | `--compat-llm 3`(기본) | S6 |
| 원본 컴파일 오류 수정 | 원본을 대상 컴파일러로 컴파일해 나온 오류를 sLLM 에 고치게 하고, 다시 컴파일해 정말 없어졌는지 본다 | 3 + 컴파일러 | S2 → S6 → S9 |
| 요청문 | 글로 적은 요청(`--ask`)을 대상 줄로 바꿔 sLLM 에 고치게 한다. 기본 설정과 부딪히면 기각한다 | `--ask "…"` | S5 → S6 |
| 구조 변환 | 배열·전문 버퍼 → 구조체. 쓰는 곳을 모두 분류해, 근거가 있는 곳만 바꾼다 | `--ask`, `--request` | S5 → S6 → S7·S8 |
| 보류 근거 재질문 | sLLM 이 근거 부족으로 보류하면 도구가 근거를 찾아 다시 묻는다 | 기본 1회 | S6 |
| 검증 | 바뀐 파일을 원본과 견줘 새 문제만 본다(L0~L2, 컴파일러가 있으면 L3). 걸린 수정은 뺀다 | 기본 | S8 |
| 컴파일 환경 점검 | 원본이 헤더를 다 찾는지 보고, 못 찾는 헤더의 폴더 후보를 설정 파일에 적는다 | `--compile-check true`, 명령 `compile-check` | S1 뒤 |
| 백업 제외 | 백업 이름의 파일을 처리에서 뺀다. 쓰이는 파일은 읽기만 한다 | 기본 | S0 |
| 인코딩 보존 | 원본의 인코딩·BOM·줄끝으로 다시 쓴다. 같은 바이트로 못 쓰는 파일은 고치지 않는다 | 기본 | S1, S7 |
| 재처리 | 끝난 실행에서 실패한 주제만 골라 다시 묻는다(S5 부터) | `--retry <실행 폴더>` | S5~S9 |
| 분석만 | 고친 사본을 만들지 않고 제안만 낸다 | `--scope suppress`, `--dry-run` | 전체 / S0~S2 |

## 2. 전체를 잇는 두 그릇

- **`ctx`**(`Ctx` 객체): 실행 하나 동안 메모리에만 있는 문맥이다. 옵션 `opts`, 서버 설정 `cfg`, 환경값 `env`, 켜진 규칙 `rules`·`rule_by_id`, 꺼진 규칙 `rules_off`, 도구 `tools`, 등급 `grade`, 저장소 `store`, 처음 필요할 때 만드는 캐시(`_docs`, `_aux`, `_sx_*` 등)를 담는다.
- **`ctx.store`**: 실행 폴더의 `state.db`(sqlite)다. **단계끼리는 이 표로만 자료를 넘긴다.** 앞 단계가 행을 넣거나 상태 칸을 바꾸면, 뒤 단계가 그 상태로 골라 읽는다. 재처리(`--retry`)는 이 DB 를 다시 연다.

| 표 | 한 행이 뜻하는 것 | 넣는 단계 → 읽는 단계 |
|---|---|---|
| `meta` | 이름 붙은 값 하나(JSON): tools, projects, settings, settings_flags, asks, contracts, stages_done … | 모든 단계 |
| `files` | 파일 하나: 인코딩·BOM·줄끝, 같은 바이트로 다시 쓸 수 있는지, 상태, 검증 수준 | S1 → S7·S8·S9 |
| `functions`, `includes`, `big_inits` | 함수 하나의 경계 / include 한 줄 / 큰 초기화 목록 하나 | S1 → S5·S6·S7·S8 |
| `issues` | 고칠 곳 하나: path, start, end, line, source(rule/build/ask), rule_id, tier, llm, after(바꿀 글), review, **status**, note(까닭) | S2·S5 → S3·S4·S6·S9 |
| `edits` | 수정 하나: base(어느 본문 기준의 위치인지), start, end, before, after, origin(rule/llm/…), issue_ids, review, **status** | S4·S5·S6 → S7·S8·S9 |
| `tasks` | sLLM 에 한 번에 묻는 작업 하나: issue_ids, 줄 범위, **status**, attempts | S6 → S9·재처리 |
| `llm_calls`, `llm_cache` | 서버 호출 한 번(프롬프트·응답 파일, 토큰, 성공 여부) / 같은 물음의 답 | S5·S6 → S9 |
| `verifications` | 파일 하나의 검증 결과 하나(path, level, result, detail) | S8 → S9 |

## 3. 흐름

### 3.1 시작 — `main` → `cmd_run` → `_make_ctx`

1. `collect_opts` 가 명령줄, `config/server.json`, 기본값을 합쳐 **`ctx.opts`(dict)를 만든다.** 서버 설정은 `ctx.cfg` 에 넣는다.
2. `build_env` 가 옵션에서 **`ctx.env`(dict)를 만든다**: from_vs, to_vs, cpp_standard, platform, scope, compat 등.
3. `load_rules` 가 내장 160개와 `config/rules.json` 을 읽어 **규칙 dict 목록을 만든다.** 규칙 하나는 id, tier, when(켜지는 조건), pattern 또는 detector(찾는 방법), action(바꾸는 방법), llm(sLLM 에 맡기는지), hold(보류 사유), guidance(sLLM 에 줄 지침)를 가진다.
4. 규칙마다 `rule_state(rule, env)` 가 **`when` 의 조건을 `env` 와 견줘 켤지 정한다.** 조건은 since·removed·until(어느 VS 에서 생기고 없어졌나), min_std(언어 표준), compat·compat_max(처리 깊이), need_cl(컴파일러가 있어야 하나), platform 이다. 켜진 규칙은 `ctx.rules` 에, 꺼진 규칙은 이유와 함께 `ctx.rules_off` 에 넣는다.
5. 실행 폴더를 만들고 옵션을 `run.json` 에 적는다. `--compat-llm 3` 이면 `_llm_gate` 가 서버에 닿는지 확인하고 결과를 `meta.llm_gate` 에 적는다. 안 닿으면 멈춘다(2).

### 3.2 단계 돌리기 — `run_pipeline`

- `STAGE_FUNCS` 표의 차례(S0 → S9)로 단계 함수를 부른다. 단계가 끝날 때마다 `meta.stages_done` 에 그 단계 이름을 더한다.

### 3.3 S0 준비 — `s0_prepare`

1. `find_tools` 가 컴파일러와 SDK 를 찾고 `smoke_test_compiler` 가 시험 컴파일을 해서, **그 결과를 `ctx.tools` 와 `meta.tools` 에 저장한다.**
2. `decide_grade` 가 시험 컴파일 성공 여부로 **`ctx.grade` 를 '나'(컴파일 검사 가능) 또는 '가'로 정한다.** 이어서 `env.cl_ok`(컴파일러로 확인하는 규칙을 켤지)를 `grade == '나'` 이고 `--no-compile` 이 아닐 때 참으로 정한다.
3. `reselect_rules` 가 찾은 컴파일러의 판(MSVC 14.xx)으로 **규칙을 다시 골라 `ctx.rules` 를 고친다.**
4. 원본 패키지를 `snapshot/` 으로 복사한다. 이때 `backup_reason` 이 백업으로 보이는 이름의 파일을 빼고, 뺀 목록을 `out/backup_excluded.md` 에 적는다.

### 3.4 S1 인벤토리 — `s1_inventory`

1. 파일마다 `make_doc` 이 **Doc 객체를 만든다**: text(원문), code(주석·문자열을 지운 본문. 규칙은 이것을 본다), 줄 위치, 인코딩. 조사한 사실은 `files`, `functions`, `includes`, `big_inits` 표에 행으로 넣는다. Doc 자체는 저장하지 않고, 필요할 때 `get_doc(ctx, rel)` 이 다시 만들어 `ctx._docs`(최근 몇 개만 두는 캐시)에 둔다.
2. `parse_vcproj`/`parse_vcxproj` 가 프로젝트 파일을 읽고, `resolve_project_includes` 가 include 폴더를 실제 경로로 푼다. **그 결과를 `meta.projects` 에 저장한다**: 프로젝트 → 구성 → includes(적힌 글), inc_abs(푼 경로), inc_skip(못 푼 것과 까닭), inc_map(적힌 글과 결과의 짝), defines 등. 뒤에서 `cl_flags_for`·`pick_config` 가 이것을 꺼내 컴파일 옵션을 만든다(S8, 컴파일 점검).
3. (`--compile-check true`) `compile_check` 가 원본을 컴파일해 못 찾는 헤더를 보고, **`config/include_dirs.json` 에 후보 폴더를 적은 뒤 판정(0·1·5·2)을 돌려준다.** 5 나 2 면 `run_pipeline` 이 S2 로 가지 않고 끝낸다.

### 3.5 S2 탐지 — `s2_detect`

1. 파일 하나 × 켜진 규칙 하나마다 `rule_hits(rule, doc, env)` 를 불러 **고칠 곳(hit)을 찾는다.** 안에서 `_rule_hits_raw` 가 찾고 `_drop_dead_fixes` 가 MSVC 가 컴파일하지 않는 분기의 hit 를 버린다.
   - 규칙에 `detector` 가 있으면 `_DETECTORS[이름]` 탐지 함수가 Doc 을 직접 읽어 판정한다(선언 찾기, 배열 크기 계산, 클래스 안인지 등). 바꿀 수 있음을 증명하지 못하면 hit 에 `hold`(보류 사유)를 붙인다.
   - `detector` 가 없으면 `pattern` 정규식을 `doc.code` 에 대어 찾고, `action` 이 있으면 바꿀 글(`after`)을 만든다.
   - hit 하나는 dict 다: start, end, detail, after, hold, no_llm.
2. hit 하나마다 **`issues` 표에 행을 하나 넣고, 처음 상태(status)를 정한다:**

   | 조건 | 넣는 상태 | 뜻 |
   |---|---|---|
   | 같은 바이트로 다시 쓸 수 없는 파일 | `manual` | 고치지 않고 사람에게 넘긴다 |
   | T3 인데 sLLM 규칙이 아님 | `manual` | 사람이 고칠 유형 |
   | hit 에 hold 가 있음 | `manual`(note = 보류 사유) | 증명 못 해 보류 |
   | 그 밖 | `open` | 뒤 단계(S3·S4·S6)가 처리할 대상 |

3. (compat 3 + 컴파일러) `build_error_scan` 이 원본을 대상 컴파일러로 컴파일해, **고칠 수 있는 오류마다 `issues` 에 행을 넣는다**(source='build', sLLM 대상).

### 3.6 S3 설정흡수 — `s3_absorb`

1. `issues` 에서 tier='T0'(설정으로 푸는 것) 행을 읽어, 그 규칙의 `setting`·`defines`·`cl_opts` 를 **`meta.settings`(안내할 설정 목록)와 `meta.settings_flags`(컴파일 옵션 목록)에 저장한다.**
2. 그 이슈들의 상태를 `absorbed`(설정으로 처리됨)로 바꾼다. 코드는 고치지 않는다.
3. 저장한 값은 뒤에서 쓰인다: `settings_flags` 는 S8 의 컴파일 옵션에 더해지고, `settings` 는 S9 가 `project_settings.md` 로 쓴다.

### 3.7 S4 규칙적용 — `s4_apply_rules`

1. `issues` 에서 T1·T2 이고 `after`(바꿀 글)가 있고 상태가 `open` 인 행을 파일·위치 순으로 읽는다.
2. 행마다 **`edits` 표에 수정 기록을 하나 넣는다**: base='snapshot'(위치가 원본 복사본 기준), origin='rule', before(지금 글), after(바꿀 글), issue_ids(어느 이슈의 수정인지), status='accepted'. 파일은 아직 쓰지 않는다.
3. 앞의 수정과 범위가 겹치면 수정 기록을 넣지 않고, 그 이슈의 상태를 `manual`(note = 범위가 겹침)로 바꾼다.

### 3.8 S5 영향분석 — `s5_impact`

1. `_analyze_asks` 가 요청문(`--ask`)을 sLLM 에 보내 의도(무엇을, 어디서, 선언을 바꾸는지)를 받아 **`meta.asks` 와 `out/ask_plan.json` 에 저장한다.** 이어서 `_user_asks` 가 의도에 맞는 코드 줄을 찾아, **줄마다 `issues` 에 sLLM 대상 행을 넣는다**(source='ask', llm=1, status='open'). 기본 설정과 부딪히는 의도는 넣지 않고 기각으로 기록한다.
2. 구조 변환 요청이면 `_array_request`/`_sx_request` 가 그 버퍼를 쓰는 곳을 모두 분류한다.
   - 도구가 확실히 바꿀 수 있는 곳은 **바로 `edits` 에 수정 기록을 넣는다.**
   - 도구가 바꿀 수 없는 곳은 **sLLM 이 고칠 대상으로 `issues` 에 행을 넣는다.**
   - 요청 단위로 "이 수정들이 모두 남아야 한다"는 약속을 **`meta.contracts` 에 저장한다**(S7·S8 이 이것으로 반쪽 변환을 막는다).
3. 헤더를 고치면 어느 소스가 영향받는지 `includes` 표로 계산해 둔다(S8 이 헤더 수정을 검사할 때 쓴다).

### 3.9 S6 sLLM 수정 — `s6_llm`

1. `plan_tasks` 가 `issues` 에서 tier='T3', llm=1, status='open' 인 행을 골라 같은 파일·가까운 범위끼리 묶고, **묶음마다 `tasks` 에 작업 행을 넣는다.** 작업에 붙일 근거 재료(선언, 부르는 곳 등)는 `ctx._aux` 에 모아 둔다.
2. `_task_prompt` 가 작업마다 **프롬프트(물음 글)를 만든다**: snapshot 의 코드 조각 + 그 규칙의 `guidance` + 근거(`_decl_refs` 의 선언, `_caller_rows` 의 부르는 곳 등).
3. `_s6_core_send` 가 프롬프트를 서버에 보낸다. **호출마다 `llm_calls` 에 행을 넣고**(task_id, prompt_file, response_file, 토큰, 성공 여부, cached), 물음과 답의 글은 `logs/llm/` 에 파일로 남긴다. 같은 물음이 이미 있으면 서버에 보내지 않고 `llm_cache` 에서 답을 꺼낸다.
4. `_handle_response` 가 답을 넷으로 나눠 처리한다.
   - **수정 블록**: `_edit_checks` 의 검사(`_api_arg_check`, `_secure_convert_check`, `_gets_form_check`, `_buf_size_check`, `_scope_check` 등)를 차례로 대 본다.
     - 통과하면 `edits` 에 수정 기록을 넣고(base='post_rule' = 규칙 수정을 먼저 적용한 본문 기준, origin='llm', review=1 = 사람이 확인할 수정, status='accepted'), 그 이슈의 상태를 `fixed` 로 바꾼다.
     - 걸리면 까닭을 붙여 다시 묻고, 그래도 안 되면 이슈의 상태를 `manual`(note = 걸린 까닭)로 바꾼다.
   - **NO_CHANGE**: 규칙 대상이면 이슈를 `skipped`, 요청문 대상이면 `manual` 로 바꾼다.
   - **NEED_CONTEXT**: 정의를 찾아 붙여 다시 묻는다.
   - **HOLD**: [근거부족]이면 근거를 찾아 다시 묻고, 아니면 이슈를 `manual` 로 바꾼다.
5. 작업이 끝나면 `tasks` 의 상태를 바꾼다: done(끝남), manual(사람에게 넘김), waiting(서버 한도로 못 보냄 = 대기), retry(다시 보냄) 등.

### 3.10 S7 병합 — `s7_merge`

1. `build_merged` 가 파일마다 **결과 본문을 만든다**: snapshot 본문에 base='snapshot' 인 살아 있는 수정(`live_edits`)을 적용하고, 그 결과에 base='post_rule' 인 수정을 적용한다. 규칙 수정 하나라도 적용하지 못하면 sLLM 수정의 위치 기준이 틀어지므로 그 파일의 sLLM 수정도 함께 뺀다.
2. `write_merged` 가 결과 본문을 원본의 인코딩·BOM·줄끝으로 **`work/merged/` 와 `out/changed/` 에 쓴다.** 파일을 쓰는 곳은 여기뿐이다.
3. 적용한 수정의 상태를 `applied` 로, `files.status` 를 '변경됨'으로 바꾼다.

### 3.11 S8 검증 — `s8_verify`

1. `_s8_file` 이 바뀐 파일마다 `verify_static` 으로 정적 검사(L0 괄호·`#if` 균형, L1 include, L2 규칙 재탐지)를 한다.
2. 등급이 '나'이고 컴파일 모드가 off 가 아니면 `_s8_compile` 이 **원본과 수정본을 같은 옵션으로 컴파일해 새로 생긴 오류만 본다**(L3). 옵션은 `meta.projects`(구성별 include·정의)와 `meta.settings_flags`(설정 안내의 정의)에서 만든다.
3. 검사 결과마다 **`verifications` 에 행을 넣는다.**
4. 통과하면 그 파일 수정의 상태를 `verified`(L3 까지 통과) 또는 `static_ok`(정적 검사만 통과)로 바꾼다.
5. 걸리면 `_s8_causes` 가 원인이 된 수정을 찾아 상태를 `rejected` 로 바꾸고, 그 수정을 뺀 채 다시 병합·검사한다. 끝으로 `files.status` 와 `verify_level` 을 고친다.

### 3.12 S9 산출 — `s9_report`

1. `_issue_final_recheck`·`_fixed_rule_recheck` 가 최종 본문에 `rule_hits` 를 다시 대어 본다. **'고침'인데 그대로 잡히는 줄은 이슈 상태를 `manual` 로 바꾸고**, 수동 검토인데 다른 수정이 근처를 바꾼 줄은 상태는 두고 note 앞에 '다른 수정으로 처리된 것으로 보임(확인)'을 붙인다.
2. `build_error_recheck` 가 다시 컴파일해, 원본 컴파일 오류가 정말 없어졌는지 본다. 고친 뒤에도 같은 오류가 같은 자리에 남은(효과 없는) 수정은 `_revert_ineffective` 가 되돌리고, 되돌리지 못하거나 원래 없던 오류가 생긴 것은 그 이슈를 `manual` 로 바꾼다.
3. 표들(`issues`, `edits`, `tasks`, `llm_calls`, `verifications`, `meta`)을 읽어 **결과물을 쓴다**:
   - `summary.md`: 한눈에 보는 결과와 할 일
   - `manual_review.md`: `issues` 에서 상태가 `manual` 인 행
   - `report.md`: 전체 보고서
   - `retry_list.md`: `tasks` 에서 대기·실패한 작업
   - `diff/`: 원본과 `changed/` 의 차이

### 3.13 완료 — `run_pipeline` 끝

1. 같은 표들을 세어 **종료 코드를 정한다**(위에서부터 먼저 걸리는 것):

   | 차례 | 무엇을 세나 | 코드 |
   |---|---|---|
   | 1 | `tasks` 에 대기가 남음 | 4 |
   | 2 | 답을 받지 못한 호출이 남음(`_call_fail_count`) | 4 |
   | 3 | `manual` 이슈, review=1 인 수정, 컴파일 검사를 다 못 한 변경 파일(`_l3_unverified`), 쓰이는 백업 이름 파일(`_bk_used_unfixed`) 가운데 하나라도 있음 | 1 |
   | 4 | 해당 없음 | 0 |

2. `_finish_cleanup` 이 `snapshot/` 과 `work/` 를 지운다.

## 4. 한 줄 요약

규칙을 켤지 정하고(`when` → `rule_state`) → 규칙이 고칠 곳을 찾아(`rule_hits`) `issues` 에 넣고 → 규칙이 고칠 수 있으면 `edits`(snapshot 기준)를, 아니면 sLLM 작업(`tasks`)을 만들어 → 호출(`llm_calls`)의 답을 검사해 통과한 것만 `edits`(post_rule 기준)에 넣고 → `build_merged` 로 파일을 쓰고 → 검증 결과를 `verifications` 에 남기고 → S9 가 다시 판정한 뒤 보고서와 종료 코드를 낸다.

## 5. 상태 값

| 표 | 상태 | 뜻 | 누가 바꾸나 |
|---|---|---|---|
| `issues` | `open` | 처리 대상(S4 의 규칙 수정 또는 S6 의 sLLM) | S2·S5 가 넣음 |
| | `absorbed` | 설정으로 처리(T0) | S3 |
| | `fixed` | 고침 | S6, S9 |
| | `manual` | 수동 검토로 넘김 | S2·S4·S6·S8·S9 |
| | `skipped` | 할 것이 없음(지워지는 정의 안, sLLM 이 고칠 필요 없다고 답함 등) | S4·S6 |
| | `pending` | sLLM 대기 | S6 |
| `edits` | `accepted` | 받아들인 수정(아직 파일에 안 씀) | S4·S5·S6 |
| | `applied` | S7 이 파일에 씀 | S7 |
| | `verified` / `static_ok` | S8 통과(L3 까지 / 정적 검사만) | S8 |
| | `rejected` / `held` | 뺌 / 보류 | S6·S8·S9 |
| `tasks` | `done`, `manual`, `waiting`, `retry`, `cancelled`, `skipped`, `replanned` | 작업의 끝 상태 | S6 |
