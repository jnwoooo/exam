# vupdate 간단 흐름 (함수 → 저장 → 사용)

| 항목 | 내용 |
|---|---|
| 대상 | `vupdate.py` 0.22.2 |
| 이 문서 | 어떤 함수가 어떤 차례로 돌고, 무엇을 어디(변수·표)에 저장했다가, 어디서 꺼내 쓰고, 규칙을 무엇을 보고 판단하는지를 흐름대로 한 줄씩 적었다. 단계별 설명은 `flow.md`, 함수 전체는 `function.md` |
| 읽는 법 | 줄마다 "누가 → 어디에 저장 → 누가 꺼내 씀". 함수 이름으로 `vupdate.py` 를 찾아 들어간다 |

## 전체를 잇는 두 그릇

- **`ctx`**(`Ctx` 객체, 실행 하나 동안 메모리): `opts`(옵션), `cfg`(서버 설정), `env`(환경값), `rules`·`rule_by_id`(켜진 규칙), `rules_off`, `tools`, `grade`, `store`, 지연 생성 캐시(`_docs`, `_aux`, `_sx_*` 등).
- **`ctx.store`** = 실행 폴더의 `state.db`(sqlite). 단계끼리는 이 표로만 자료를 넘긴다. 재처리(`--retry`)는 이 DB 를 다시 연다.

| 표 | 내용 | 쓰는 곳 → 읽는 곳 |
|---|---|---|
| `meta` | 키-값(JSON): tools, projects, settings, settings_flags, asks, contracts, stages_done … | 모든 단계 |
| `files` | 파일별 인코딩·BOM·줄끝·다시쓰기 가능·상태·검증 수준 | S1 → S7·S8·S9 |
| `functions`, `includes`, `big_inits` | 함수 경계, include 관계, 큰 초기화 목록 | S1 → S5·S6·S7·S8 |
| `issues` | 고칠 곳(path, start, end, line, source, rule_id, tier, llm, after, review, status, note) | S2·S5 → S3·S4·S6·S9 |
| `edits` | 수정 기록(base, start, end, before, after, origin, issue_ids, review, status) | S4·S5·S6 → S7·S8·S9 |
| `tasks` | sLLM 작업(issue_ids, 줄 범위, status, attempts) | S6 → S9·재처리 |
| `llm_calls`, `llm_cache` | 호출 기록(프롬프트·응답 파일, 토큰, 성공 여부), 같은 물음의 답 | S5·S6 → S9 |
| `verifications` | 검증 결과(path, level, result, detail) | S8 → S9 |

## 흐름

1. **시작** `main` → `cmd_run` → `_make_ctx`
   - `collect_opts`: 명령줄 + `config/server.json` + 기본값 → `ctx.opts`(dict), 서버 설정 → `ctx.cfg`
   - `build_env` → `ctx.env`(dict: from_vs, to_vs, cpp_standard, platform, scope, compat …)
   - `load_rules`: 내장 160개 + `config/rules.json` → 규칙 dict 목록(id, tier, when, pattern|detector, action, llm, hold, guidance …)
   - 규칙마다 `rule_state(rule, env)`: `when` 의 조건(since·removed·until·min_std·compat·compat_max·need_cl·platform)을 `env` 와 견줘 켜진 것만 `ctx.rules`, 꺼진 것은 이유와 함께 `ctx.rules_off`
   - `run.json` 을 쓰고, `--compat-llm 3` 이면 `_llm_gate` 로 서버 확인(`meta.llm_gate`)
2. **단계 돌리기** `run_pipeline`: `STAGE_FUNCS` 표의 차례로 단계 함수를 부른다. 끝난 단계는 `meta.stages_done`
3. **S0** `s0_prepare`
   - `find_tools`·`smoke_test_compiler` → `ctx.tools`, `meta.tools`
   - `decide_grade` → `ctx.grade`('가'/'나'), `env.cl_ok = grade=='나' and not no_compile`
   - `reselect_rules`: 찾은 컴파일러 판으로 규칙을 다시 고름
   - 원본 → `snapshot/` 복사(`backup_reason` 으로 백업 이름은 뺌)
4. **S1** `s1_inventory`
   - 파일마다 `make_doc` → Doc 객체(text, code = 주석·문자열을 지운 본문, 줄 위치, 인코딩) → `files`, `functions`, `includes`, `big_inits` 행. Doc 은 `get_doc(ctx, rel)` 이 `ctx._docs`(LRU)에 다시 만들어 둔다
   - `parse_vcproj`/`parse_vcxproj` → `resolve_project_includes` → `meta.projects`(프로젝트 → 구성 → includes, inc_abs, inc_skip, inc_map, defines …). S8 과 컴파일 점검의 `cl_flags_for`·`pick_config` 가 꺼내 쓴다
   - (`--compile-check`) `compile_check` → `config/include_dirs.json` 을 쓰고 판정을 돌려줌. 5·2 면 `run_pipeline` 이 여기서 끝냄
5. **S2** `s2_detect`
   - 파일 × 규칙마다 `rule_hits(rule, doc, env)` = `_rule_hits_raw` → `_drop_dead_fixes`
     - `detector` 가 있으면 `_DETECTORS[이름]` 함수가 Doc 을 직접 읽어 판정(선언·크기·클래스 등)
     - 없으면 `pattern` 정규식을 `doc.code` 에 대고, `action` 이 있으면 바꿀 글(`after`)을 만듦
     - 결과 hit dict: start, end, detail, after, hold, no_llm
   - hit → `issues` 행. 처음 상태:

     | 조건 | 상태 |
     |---|---|
     | 다시 쓸 수 없는 파일 | `manual` |
     | T3 인데 llm 규칙이 아님 | `manual` |
     | hit 에 hold 가 있음 | `manual`(note = 보류 사유) |
     | 나머지 | `open` |

   - (compat 3 + 컴파일러) `build_error_scan`: 원본 컴파일 오류 → `issues`(source='build')
6. **S3** `s3_absorb`: `issues` 의 tier='T0' → 규칙의 `setting`·`defines`·`cl_opts` 를 `meta.settings`, `meta.settings_flags` 로 모음. 이슈는 `absorbed`. `settings_flags` 는 S8 컴파일 옵션에, `settings` 는 S9 의 `project_settings.md` 에 쓰인다
7. **S4** `s4_apply_rules`: `issues` 의 T1·T2 중 `after` 가 있고 `open` 인 것을 위치 순으로 → `edits` 행(base='snapshot', origin='rule', before, after, issue_ids, status='accepted'). 범위가 겹치면 뒤의 issue 는 `manual`
8. **S5** `s5_impact`
   - `_analyze_asks`: 요청문 → sLLM 의도(`meta.asks`, `ask_plan.json`) → `_user_asks` 가 대상 줄을 `issues`(source='ask', llm=1, `open`)로
   - 구조 변환(`_array_request`/`_sx_request`): 기계적으로 되는 곳은 바로 `edits`, 나머지는 `issues`, 계약은 `meta.contracts`
   - 헤더 의존은 `includes` 표로 계산
9. **S6** `s6_llm`
   - `plan_tasks`: `issues`(tier='T3' AND llm=1 AND status='open')를 파일·가까운 범위로 묶어 → `tasks` 행. 근거 재료는 `ctx._aux`
   - `_task_prompt`: snapshot Doc 조각 + 규칙 `guidance` + 근거(`_decl_refs`, `_caller_rows` 등) → 프롬프트
   - `_s6_core_send` → 서버. 호출마다 `llm_calls` 행(task_id, prompt_file, response_file, tok, ok, kind, cached), 글은 `logs/llm/`. 같은 물음은 `llm_cache`
   - `_handle_response`: 블록 / NO_CHANGE / NEED_CONTEXT / HOLD 로 나눔
     - 블록은 `_edit_checks` 체인(`_api_arg_check`, `_secure_convert_check`, `_gets_form_check`, `_buf_size_check`, `_scope_check` 등)을 통과해야 `edits`(base='post_rule', origin='llm', review=1, `accepted`), issue 는 `fixed`
     - 못 통과하면 다시 묻거나 issue 를 `manual`(note 에 까닭)
   - task 상태: done / manual / waiting(대기) / retry
10. **S7** `s7_merge`: `build_merged` = snapshot 본문 + `live_edits(base='snapshot')` → 그 결과 + `live_edits(base='post_rule')`(규칙 수정이 빠지면 그 파일의 sLLM 수정도 뺌) → `write_merged` 가 `work/merged/`, `out/changed/` 에 씀. `edits` → `applied`, `files.status` = 변경됨
11. **S8** `s8_verify`
    - `_s8_file`: `verify_static`(L0~L2) → (grade '나' 이고 compile 모드가 off 가 아닐 때) `_s8_compile`(L3: 원본·수정본을 같은 옵션으로 컴파일. 옵션은 `meta.projects` + `meta.settings_flags`)
    - 결과 → `verifications` 행. 통과하면 `edits` → `verified`(L3) / `static_ok`
    - 걸리면 `_s8_causes` 가 원인 edit 를 `rejected` 로 바꾸고 다시 병합·검사. `files.status`·`verify_level` 갱신
12. **S9** `s9_report`
    - `_issue_final_recheck`·`_fixed_rule_recheck`: 최종 본문에 `rule_hits` 를 다시 돌려 `issues.status` 고침
    - `build_error_recheck`: 재컴파일로 build 이슈 확정·되돌림
    - `issues`·`edits`·`tasks`·`llm_calls`·`verifications`·`meta` 를 읽어 `summary.md`, `manual_review.md`(issues.status='manual'), `report.md`, `retry_list.md`(tasks 의 대기·실패), `diff/` 를 씀
13. **완료** `run_pipeline` 끝: 같은 표로 종료 코드를 센다. `_finish_cleanup` 이 `snapshot/`, `work/` 를 지운다

    | 차례 | 셈 | 코드 |
    |---|---|---|
    | 1 | 대기 tasks | 4 |
    | 2 | `_call_fail_count` | 4 |
    | 3 | manual issues / review=1 edits / `_l3_unverified` / `_bk_used_unfixed` | 1 |
    | 4 | 해당 없음 | 0 |

## 한 줄 요약

규칙(`when` → `rule_state`) → hit(`rule_hits`) → `issues` → (T1·T2) `edits`(snapshot 기준) / (T3) `tasks` → `llm_calls` → `edits`(post_rule 기준) → `build_merged` → `verifications` → S9 재판정 → 보고서와 종료 코드.

## 상태 값

| 표 | 상태 | 뜻 |
|---|---|---|
| `issues` | `open` | 처리 대상(S4 규칙 수정 또는 S6 sLLM) |
| | `absorbed` | 설정으로 처리(T0) |
| | `fixed` | 고침 |
| | `manual` | 수동 검토 |
| | `skipped` | 할 것이 없음(다른 수정이 처리, 고칠 필요 없음) |
| | `pending` | sLLM 대기 |
| `edits` | `accepted` | 받아들인 수정(아직 파일에 안 씀) |
| | `applied` | S7 이 파일에 씀 |
| | `verified` / `static_ok` | S8 통과(L3 / 정적 검사만) |
| | `rejected` / `held` | 뺌 / 보류 |
| `tasks` | `done`, `manual`, `waiting`, `retry`, `cancelled`, `skipped`, `replanned` | 작업의 끝 상태 |
