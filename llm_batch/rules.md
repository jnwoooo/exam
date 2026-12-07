# vupdate 규칙: 코드 판·DB 판에 따라 무엇을 바꾸나

| 항목 | 내용 |
|---|---|
| 대상 | `vupdate.py` 0.16.22 의 내장 규칙 160 개(T0 41, T1 14, T2 10, T3 95) |
| 만든 방법 | `python tools/mkrulesmd.py . docs/rules.md`(규칙 정의와 켜지는 조건을 코드에서 그대로 읽는다. 규칙을 고치면 다시 만든다) |
| 읽는 법 | 1 절(처리 방식)과 2 절(언제 켜지나)을 먼저 본다. 3~5 절은 판마다 새로 켜지는 규칙, 6 절은 경우별 수, 7 절은 전체 목록 |

## 1. 처리 방식(코드에 무엇을 하나)

| 등급 | 처리 | 코드 | 남는 곳 |
|---|---|---|---|
| T0 | 설정 | 바꾸지 않는다. 프로젝트에 넣을 정의·옵션을 안내한다(컴파일 검사에는 넣는다) | `project_settings.md` |
| T1 | 자동 | 정해진 꼴로 기계적으로 바꾼다 | `changed/`, `diff/` |
| T2 | 자동(판정 후) | 선언·형식·사용처를 읽어 안전하다고 판정한 곳만 바꾼다 | `changed/`, `diff/` |
| T3 | sLLM 또는 수동 | sLLM 규칙은 sLLM 이 고치고 도구가 검사한다. 그 밖은 수동 검토 목록에 올린다 | `manual_review.md` |

- **보류**: T1·T2 라도 동작이 같다고 증명하지 못한 곳은 바꾸지 않고 사유와 함께 수동 검토로 보낸다(0.16.16~). 표의 처리 '자동(보류 있음)' 은 증명한 곳만 바꾸는 규칙, '늘 보류(수동)' 는 T1·T2 로 남아 있지만 지금은 바꾸지 않고 늘 수동 검토로 보내는 규칙이다.
- **모든 자동 변경 공통**: MSVC 가 컴파일하지 않는 분기(`#ifdef __unix` 등)는 바꾸지 않는다. 다른 플랫폼용으로 보이는 분기는 보류(0.16.20).
- 바뀐 결과는 S8 에서 다시 검증하고, 걸리면 그 수정은 빠진다.

## 2. 언제 켜지나

규칙마다 `when` 조건이 있고, 모두 만족해야 켜진다.

| 조건 | 뜻 | 예 |
|---|---|---|
| VS 연도(since) | 원본 VS < 그 연도 ≤ 대상 VS 일 때(그 판에서 새로 생긴 문제) | VS2010부터 |
| standing | 원본이 이미 그 연도 이후여도 켠다(늘 남는 문제) | VS2005부터(원본이 그 뒤여도) |
| removed / until | 그 VS 에서 없어져 오류가 됨 / 그 VS 부터 설정으로 끄는 처리가 안 통함 | VS2026 에서 제거 |
| C++ 표준(min_std, below_std) | `--to-cpp` 가 그 표준 이상 / 미만일 때 | 표준>=c++17 |
| 플랫폼, 준수 모드 | `--platform x64`, `/permissive-`(C++20 이상은 자동으로 켜짐) | 플랫폼=x64 |
| --compat-llm | 처리 깊이(1 규칙만, 2 판정 변환까지, 3 sLLM 까지. 기본 3) | --compat-llm>=3 |
| 컴파일 검사 가능 | Windows 의 cl 이 있고 `--no-compile` 이 아닐 때 | 컴파일 검사 가능 |
| SQL Server 판(db_since) | `--from-db`, `--to-db` 를 줬고 원본 < 그 판 ≤ 대상일 때 | SQL Server 2012부터 |
| 처리 단계와 --scope | 코드 처리는 단계마다 범위가 다르다(아래). T0 설정 안내는 범위와 관계없이 낸다 | |

| 단계 | 뜻 | 코드 처리가 켜지는 --scope |
|---|---|---|
| 1 | 빌드 실패(코드) | build(기본) 이상 |
| 2 | 빌드 실패(설정) | all |
| 3 | 실행·동작 | build(기본) 이상 |
| 4 | 경고 | warn 이상 |
| 5 | 권고 | all |
| 0 | 환경(DB·HMI 등) | 범위와 관계없음 |

## 3. 코드 판(Visual Studio)에 따라

원본 VS 보다 뒤이고 대상 VS 까지인 연도의 규칙이 켜진다. 예: VS2008 → VS2022 면 2010~2022 의 규칙 + '늘 남는' 규칙.

### 3.1 대상 VS 와 관계없이 늘 켜지는 것(VS2005 이후 계속 남는 문제)

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-AFX-SECURE` | MFC 사용(보안 때문에 사용 중단된 MFC 함수의 경고 C4996. 예: CRichEditCtrl::Ge… | 설정 | 코드 그대로. 설정 안내: 정의 `_AFX_SECURE_NO_WARNINGS` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-ATL-SECURE` | ATL 사용(보안 때문에 사용 중단된 ATL 함수의 경고 C4996) | 설정 | 코드 그대로. 설정 안내: 정의 `_ATL_SECURE_NO_WARNINGS` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-CRT-NONSTDC` | POSIX 이름 함수 사용(C4996) | 설정 | 코드 그대로. 설정 안내: 정의 `_CRT_NONSTDC_NO_DEPRECATE` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-CRT-OBSOLETE` | 폐기된 CRT 함수 사용(_sleep, _beep, _seterrormode 등. C4996) | 설정 | 코드 그대로. 설정 안내: 정의 `_CRT_OBSOLETE_NO_WARNINGS` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-CRT-SECURE` | 보안 CRT 경고 대상 함수 사용(C4996) | 설정 | 코드 그대로. 설정 안내: 정의 `_CRT_SECURE_NO_WARNINGS` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-SWPRINTF-OLD` | 크기 인자가 없는 옛 꼴 swprintf / vswprintf(표준 꼴은 둘째 인자가 크기다. C4996,… | 설정 | 코드 그대로. 안내: 크기 인자를 넣는다(swprintf(buf, _countof(buf), fmt, ...)… | VS2005부터(원본이 그 뒤여도) |
| `R-T1-POW-INT` | pow 의 첫 인자가 정수 상수(pow(2, n))면 2.0 으로(대상 VS2005~2010 의 C2668… | 자동 | `pow(2, n)` → `pow(2.0, n)`(대상 VS2010 이하만) | VS2005부터(원본이 그 뒤여도), 대상<=2010 |
| `R-T1-CRT-NONSTDC` | POSIX 이름 함수를 밑줄 이름으로 치환 | 자동(보류 있음) | `strdup(s)` → `_strdup(s)` 같은 POSIX 이름 → 밑줄 이름. CRT 헤더를 include 하고 같은 이름으로 가린 곳이 없을 때만(아니면 R-T3-CRT-NONSTDC-HOLD 로 보류) | VS2005부터(원본이 그 뒤여도) |
| `R-T1-CRT-NONSTDC-EXT` | POSIX 이름 함수를 밑줄 이름으로 치환(0.16.1 에 더한 82개. 그 함수를 선언하는 CRT 헤더를… | 자동(보류 있음) | `open`·`close`·`unlink` 등 82 개 POSIX 이름 → 밑줄 이름(조건과 보류는 R-T1-CRT-NONSTDC 와 같음) | VS2005부터(원본이 그 뒤여도) |
| `R-T1-MFC-ACTIVATEAPP` | OnActivateApp 의 둘째 인자 HTASK -> DWORD(VS2005 의 MFC 시그니처 변경, … | 자동(보류 있음) | `OnActivateApp(BOOL, HTASK)` → `(BOOL, DWORD)`. 확인 못 하면 보류 | VS2005부터(원본이 그 뒤여도) |
| `R-T1-MFC-NCHITTEST` | OnNcHitTest 의 반환형 UINT -> LRESULT(VS2005 의 MFC 시그니처 변경, C24… | 자동(보류 있음) | `afx_msg UINT OnNcHitTest(CPoint)` → `LRESULT`. MFC 클래스이고 선언·정의 짝이 맞을 때만(아니면 R-T3-MFC-SIG-CHECK 로 보류) | VS2005부터(원본이 그 뒤여도) |
| `R-T1-MFC-ONTIMER` | OnTimer 의 인자 UINT -> UINT_PTR(VS2005 의 MFC 시그니처 변경. x64 에서 … | 자동(보류 있음) | `OnTimer(UINT)` → `OnTimer(UINT_PTR)`(선언·정의 함께). static 함수는 제외, 확인 못 하면 보류 | VS2005부터(원본이 그 뒤여도) |
| `R-T2-CRT-SECURE-LOCAL` | 지역 char 배열에 쓰는 strcpy/strcat/sprintf 를 보안 CRT 함수로(--compat-… | 자동(보류 있음) | 지역 char 배열의 `strcpy(b, "x")` → `strcpy_s(b, sizeof(b), "x")`(strcat·sprintf 도). 버퍼 크기와 원본 길이를 증명한 것만. 호출 대상이 CRT 인지 불확실(같은 이름의 선언·매크로·람다)하면 보류 | VS2005부터(원본이 그 뒤여도), --compat-llm>=2 |
| `R-T3-BUILD-ERR` | 원본을 대상 컴파일러로 컴파일할 때 나는 오류 가운데 한 줄·한 함수 안에서 고칠 수 있는 것(형식 생략,… | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | VS2005부터(원본이 그 뒤여도), --compat-llm>=3, 컴파일 검사 가능 |
| `R-T3-CRT-SECURE-REST` | 보안 CRT 경고(C4996)가 남은 호출을 sLLM 의 판단으로(--compat-llm 3, --scop… | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | VS2005부터(원본이 그 뒤여도), --compat-llm>=3 |
| `R-T3-AFX-ENABLE3D` | CWinApp::Enable3dControls / Enable3dControlsStatic 호출(MFC 5… | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-CRT-NONSTDC-HOLD` | POSIX 이름과 같은 이름의 호출인데 밑줄 이름으로 바꾸지 못함(CRT 헤더를 include 하지 않았거… | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-CRT-OBSOLETE-FIX` | (설정 대신 코드 수정 검토) 폐기된 CRT 함수 사용(_sleep, _beep, _seterrormode… | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-CRT-SECURE-W` | 보안 CRT 경고 대상 호출(설정으로 꺼진다). 보안 함수로 바꿀지 검토(--compat-llm 2 는 지… | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도), --compat-llm<=2 |
| `R-T3-DEPSCAN-NEW` | 이 PC 의 헤더에서 새로 찾은 사용 중단 함수(내장 목록에 없음) 호출 | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-MFC-ON-MESSAGE` | ON_MESSAGE 계열에 이은 처리 함수가 LRESULT f(WPARAM, LPARAM) 꼴이 아님(C2… | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-MFC-SIG-CHECK` | MFC 처리 함수와 이름·인자가 같지만 MFC 클래스인지 확인하지 못해 고치지 않음(OnNcHitTest,… | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-MSC-VER-BRANCH` | _MSC_VER 로 가르는 #if/#elif 의 결과가 원본과 대상 컴파일러에서 다름 | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-SWPRINTF-OLD-FIX` | (설정 대신 코드 수정 검토) 크기 인자가 없는 옛 꼴 swprintf / vswprintf(표준 꼴은 둘… | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-TIME-T-TRUNC` | time() 의 결과(64비트 time_t)를 32비트 정수로 받거나 캐스팅 | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |

### 3.2 VS2005 에서 생긴 것 (툴셋 v80, _MSC_VER 1400) — 원본 < VS2005 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T3-TIME-T-STRUCT-IO` | time_t 멤버가 있는 구조체를 통째로 파일·통신에 쓰고 읽음(구조체 크기·배치가 바뀜) | 수동 | 코드 그대로. 수동 검토 목록 | VS2005부터 |

### 3.3 VS2008 에서 생긴 것 (툴셋 v90, _MSC_VER 1500) — 원본 < VS2008 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T2-WINABLE-H` | 없어진 헤더 winable.h 를 winuser.h 로(C1083) | 자동 | `#include <winable.h>` → `#include <winuser.h>` | VS2008부터 |
| `R-T3-OSVER-GLOBALS` | 없어진 CRT 전역 변수(_osver, _winmajor 등) 사용 | 수동 | 코드 그대로. 수동 검토 목록 | VS2008부터 |

### 3.4 VS2010 에서 생긴 것 (툴셋 v100, _MSC_VER 1600) — 원본 < VS2010 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-ITER-DEBUG` | _SECURE_SCL / _HAS_ITERATOR_DEBUGGING 정의 사용 | 설정 | 코드 그대로. 안내: 조치 없이 빌드된다(_ITERATOR_DEBUG_LEVEL 로 통합됨). 단, 함께 링크… | VS2010부터 |
| `R-T2-AUTO-STORAGE` | 저장 클래스로 쓴 auto 제거(C3530/C4430) | 자동(보류 있음) | `auto int i` → `int i`. `auto DWORD = 7;`(형식 추론 변수)은 그대로, 가리지 못하면 보류 | VS2010부터 |
| `R-T2-MAKE-PAIR-NULL` | make_pair 인자의 NULL 을 nullptr 로(C2440/C2664) | 자동(보류 있음) | 받는 형식이 포인터인 `make_pair(…, NULL)` 의 NULL → `nullptr`. typedef 를 따라가 정하고, 모르면 보류 | VS2010부터 |
| `R-T2-WINVER-OLD` | WINVER / _WIN32_WINNT 값이 0x0501 미만(MFC, ATL 에서 C1189) | 자동(보류 있음) | `#define WINVER 0x0400` → `--to-os` 의 값(Windows 10: 0x0A00). **`--to-os` 가 없거나 값이 식이면 보류** | VS2010부터 |
| `R-T3-STDINT-TYPEDEF` | stdint 타입 이름의 자체 typedef(C2371 재정의) | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | VS2010부터 |
| `R-T3-CHECKED-FUNC` | 없어진 stdext::checked_*/unchecked_* 알고리즘(checked_copy 등) 사용(C… | 수동 | 코드 그대로. 수동 검토 목록 | VS2010부터 |
| `R-T3-ITER-DEBUG-FIX` | (설정 대신 코드 수정 검토) _SECURE_SCL / _HAS_ITERATOR_DEBUGGING 정의 사용 | 수동 | 코드 그대로. 수동 검토 목록 | VS2010부터 |
| `R-T3-KEYWORD-NAME-2010` | VS2010 에서 키워드가 된 이름(nullptr, static_assert, decltype)을 변수·함… | 수동 | 코드 그대로. 수동 검토 목록 | VS2010부터 |
| `R-T3-STD-HEADER-BREAK` | 표준 헤더가 더는 저절로 들어오지 않아 빌드가 깨지는 이름(VS2010 의 <iterator>, VS201… | 수동 | 코드 그대로. 수동 검토 목록 | VS2010부터(원본이 그 뒤여도) |
| `R-T3-STD-HEADER-NEED` | 표준이 요구하는 헤더를 include 하지 않고 표준 라이브러리 이름을 씀(다른 헤더를 거쳐 들어오던 것에… | 수동 | 코드 그대로. 수동 검토 목록 | VS2010부터(원본이 그 뒤여도) |
| `R-T3-TRIGRAPH` | 3문자 조합(??= ??/ ??' ??( ??) ??! ??< ??> ??-)이 있음(VS2010 부터 기… | 수동 | 코드 그대로. 수동 검토 목록 | VS2010부터 |
| `R-T3-VC-CRT-ASSEMBLY` | VC80/VC90 런타임 어셈블리(매니페스트 의존성, _BIND_TO_CURRENT_*_VERSION, m… | 수동 | 코드 그대로. 수동 검토 목록 | VS2010부터 |

### 3.5 VS2012 에서 생긴 것 (툴셋 v110, _MSC_VER 1700) — 원본 < VS2012 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-KEYWORD-MACRO` | 키워드를 매크로로 정의(C1189: forbids macroizing keywords) | 설정 | 코드 그대로. 설정 안내: 정의 `_ALLOW_KEYWORD_MACROS` | VS2012부터 |
| `R-T2-MAKE-PAIR` | make_pair 의 명시적 템플릿 인자: std::make_pair<A, B>(x, y) -> std::… | 자동(보류 있음) | `std::make_pair<A, B>(x, y)` → `std::pair<A, B>(x, y)`. 한정자(`s::` 등)를 std 로 확인 못 하면 보류 | VS2012부터 |
| `R-T3-KEYWORD-MACRO-FIX` | (설정 대신 코드 수정 검토) 키워드를 매크로로 정의(C1189: forbids macroizing key… | 수동 | 코드 그대로. 수동 검토 목록 | VS2012부터 |

### 3.6 VS2013 에서 생긴 것 (툴셋 v120, _MSC_VER 1800) — 원본 < VS2013 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-GETVERSIONEX` | GetVersion / GetVersionEx 의 사용 중단 경고(C4996) | 설정 | 코드 그대로. 안내: 이 경고를 끄는 정의가 없다(Windows SDK 의 __declspec(deprecat… | VS2013부터 |
| `R-T0-WINSOCK-DEPR` | 사용 중단된 Winsock 함수 사용(C4996) | 설정 | 코드 그대로. 설정 안내: 정의 `_WINSOCK_DEPRECATED_NO_WARNINGS` | VS2013부터 |
| `R-T2-C99-MATH-MACRO` | C99 함수와 같은 이름의 매크로 정의(round, isnan 등)를 구 컴파일러 전용으로 제한 | 늘 보류(수동) | **늘 보류**(0.16.16). `#define round(x) …` 는 표준 함수와 동작이 달라 가두지 않고 수동 검토 | VS2013부터 |
| `R-T3-WINSOCK-REST` | 사용 중단된 Winsock 주소 변환 함수를 sLLM 의 판단으로(--compat-llm 3) | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | VS2013부터, --compat-llm>=3 |
| `R-T3-C99-MATH-FUNC` | C99 함수와 같은 이름의 함수 정의(round, isnan 등) | 수동 | 코드 그대로. 수동 검토 목록 | VS2013부터 |
| `R-T3-GETVERSIONEX` | GetVersion / GetVersionEx 사용(사용 중단. 돌려주는 버전이 실제와 다를 수 있음) | 수동 | 코드 그대로. 수동 검토 목록 | VS2013부터 |
| `R-T3-WINSOCK-DEPR-W` | 사용 중단된 Winsock 함수(inet_addr, inet_ntoa 말고). 새 함수로 바꿀지 검토 | 수동 | 코드 그대로. 수동 검토 목록 | VS2013부터 |
| `R-T3-WINSOCK-INET-W` | inet_addr / inet_ntoa 사용(--compat-llm 3 이면 sLLM 이 판단한다) | 수동 | 코드 그대로. 수동 검토 목록 | VS2013부터, --compat-llm<=2 |

### 3.7 VS2015 에서 생긴 것 (툴셋 v140, _MSC_VER 1900) — 원본 < VS2015 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-HASH-MAP` | hash_map/hash_set 사용(C1189 사용 중단) | 설정 | 코드 그대로. 설정 안내: 정의 `_SILENCE_STDEXT_HASH_DEPRECATION_WARNINGS` | VS2015부터, VS2026 앞까지 |
| `R-T0-WCSTOK` | wcstok 사용(인자 2개짜리는 표준과 달라 C4996 오류) | 설정 | 코드 그대로. 안내: 전처리기 정의 추가: _CRT_NON_CONFORMING_WCSTOK (인자 2개짜리 w… | VS2015부터 |
| `R-T1-LITERAL-SPACE` | 문자열 리터럴 뒤에 붙은 매크로 사이에 공백 삽입 | 자동(보류 있음) | `"abc"PFX` → `"abc" PFX`(문자열 뒤에 붙은 매크로). 사용자 정의 리터럴인지 확인 못 하면 보류 | VS2015부터 |
| `R-T1-SNPRINTF-MACRO` | snprintf/vsnprintf 매크로 정의를 구 컴파일러 전용으로 제한 | 늘 보류(수동) | **늘 보류**(0.16.19). `#define snprintf _snprintf` 는 잘림 동작이 달라 가두지 않고 수동 검토 | VS2015부터 |
| `R-T3-CHAR16-TYPEDEF` | char16_t / char32_t 의 자체 typedef(C2628) | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | VS2015부터 |
| `R-T3-GETS-REMOVED` | 없어진 함수 gets, _getws, _getts 사용(C3861) | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | VS2015부터 |
| `R-T3-TIMESPEC` | struct timespec 의 자체 정의(C2011 재정의) | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | VS2015부터 |
| `R-T3-DTOR-THROW` | 소멸자 안에서 throw(VS2015 부터 소멸자는 noexcept: 예외가 밖으로 나가면 std::ter… | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-FILE-INTERNALS` | FILE 구조체 내부 필드 또는 _iob 직접 사용 | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-HASH-MAP` | hash_map/hash_set 사용 | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터, 또는 VS2026 에서 제거(원본이 그 앞이면 다른 조건과 무관) |
| `R-T3-KEYWORD-NAME-2015` | VS2015 에서 키워드가 된 이름(constexpr, noexcept, alignas, alignof, … | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-MATH-ABS-DOUBLE` | abs() 에 실수를 넘김: VS2015 부터 C++ 에서 abs(double) 이 골라져 결과가 실수(전… | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-NARROWING-CHAR` | char 배열 초기값의 좁히기 변환(C2397/C4838) | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-SIZED-DELETE` | size_t 인자를 받는 operator delete 정의(C++14 의 크기 있는 해제 함수로 해석됨) | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-VC-CRT-DLL-NAME` | VS2010~2013 런타임 DLL 이름(msvcr100.dll 등)을 코드에서 직접 씀 | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-WCSTOK-OLD` | 인자 2개짜리 wcstok(VS2015 부터 표준 꼴은 인자 3개. C4996, C 파일은 오류) | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터 |

### 3.8 VS2019 에서 생긴 것 (툴셋 v142, _MSC_VER 1920) — 원본 < VS2019 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-EXP-FILESYSTEM` | <experimental/filesystem> 사용(C1189 사용 중단) | 설정 | 코드 그대로. 설정 안내: 정의 `_SILENCE_EXPERIMENTAL_FILESYSTEM_DEPRECATION_WARNING` | VS2019부터, VS2026 앞까지 |
| `R-T3-EXP-FILESYSTEM-FIX` | (설정 대신 코드 수정 검토) <experimental/filesystem> 사용(C1189 사용 중단) | 수동 | 코드 그대로. 수동 검토 목록 | VS2019부터, VS2026 앞까지 |

### 3.9 VS2026 에서 생긴 것 (툴셋 v145, _MSC_VER 1950) — 원본 < VS2026 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T3-EXP-FILESYSTEM-REMOVED` | <experimental/filesystem> 사용(VS2026 의 MSVC 14.51 에서 없어짐) | 수동 | 코드 그대로. 수동 검토 목록 | VS2026 에서 제거(원본이 그 앞일 때) |
| `R-T3-HASH-MAP` | hash_map/hash_set 사용 | 수동 | 코드 그대로. 수동 검토 목록 | VS2015부터, 또는 VS2026 에서 제거(원본이 그 앞이면 다른 조건과 무관) |
| `R-T3-STDEXT-ARR-ITERS-REMOVED` | stdext::checked_array_iterator / unchecked_array_iterator 사… | 수동 | 코드 그대로. 수동 검토 목록 | VS2026 에서 제거(원본이 그 앞일 때) |

## 4. 대상 C++ 표준(--to-cpp)과 플랫폼에 따라

VS2015 이상의 기본 표준은 C++14. `--to-cpp c++17` 이상을 주면 아래가 더 켜진다(대상 VS 가 그 표준을 지원해야 한다).

### C++17 이상

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-DYN-EXCEPT` | 동적 예외 지정 throw(형식) 사용(C++17 에서 없어짐. 경고 C5040) | 설정 | 코드 그대로. 설정 안내: 옵션 `/wd5040` | 표준>=c++17 |
| `R-T0-REGISTER` | register 저장 클래스 사용(C++17 에서 없어짐. 경고 C5033) | 설정 | 코드 그대로. 설정 안내: 옵션 `/wd5033` | 표준>=c++17 |
| `R-T0-STD-BYTE` | using namespace std 사용(C++17 의 std::byte 와 Windows 헤더의 byte… | 설정 | 코드 그대로. 안내: C2872 'byte': 모호한 기호 가 나면 전처리기 정의 추가: _HAS_STD_BY… | 표준>=c++17 |
| `R-T0-STD17-DEPRECATED` | C++17 에서 사용 중단된 표준 라이브러리 기능 사용(경고 C4996) | 설정 | 코드 그대로. 설정 안내: 정의 `_SILENCE_ALL_CXX17_DEPRECATION_WARNINGS` | 표준>=c++17 |
| `R-T0-STD17-REMOVED` | C++17에서 제거된 표준 라이브러리 기능 사용 | 설정 | 코드 그대로. 설정 안내: 정의 `_HAS_AUTO_PTR_ETC=1` | 표준>=c++17 |
| `R-T0-STDEXT-ARR-ITERS` | stdext::checked_array_iterator / unchecked_array_iterator 사… | 설정 | 코드 그대로. 설정 안내: 정의 `_SILENCE_STDEXT_ARR_ITERS_DEPRECATION_WARNING` | VS2022부터(원본이 그 뒤여도), 표준>=c++17, VS2026 앞까지, VS2022 17.8(MSVC 14.38) 부터 |
| `R-T1-DYN-EXCEPT-REMOVE` | C++17: 함수 뒤의 동적 예외 지정 throw(형식) 지움(MSVC 는 이 지정을 무시해 왔다. 동작이… | 자동 | `void f() throw(A)` → `void f()`(`throw()` 는 그대로) | 표준>=c++17 |
| `R-T1-REGISTER-REMOVE` | C++17: register 저장 클래스 지움(뜻이 없어진 키워드. 동작이 같다) | 자동 | `register int i` → `int i` | 표준>=c++17 |
| `R-T1-TR1-NAMESPACE` | std::tr1:: 를 std:: 로 치환 | 자동 | `std::tr1::shared_ptr` → `std::shared_ptr` | 표준>=c++17, 또는 VS2026 에서 제거(원본이 그 앞이면 다른 조건과 무관) |
| `R-T1-NOT-FN` | C++17 사용 중단·C++20 제거: std::not1, std::not2 -> 같은 방식으로 부르는 람… | 자동(보류 있음) | `std::not1(p)` → 같은 일을 하는 람다. 표준 알고리즘의 직접 인자만, decltype·sizeof 안이면 보류 | 표준>=c++17 |
| `R-T1-UNCAUGHT-EXC` | C++17 사용 중단·C++20 제거: std::uncaught_exception() -> (std::un… | 자동(보류 있음) | `std::uncaught_exception()` → `(std::uncaught_exceptions() > 0)`. `::std::` 는 유지, 지역 std 가 있으면 보류 | 표준>=c++17 |
| `R-T2-ITERATOR-BASE` | C++17 사용 중단: std::iterator 상속을 형식 정의 다섯 줄로(그것만 상속한 클래스. 동작이… | 자동(보류 있음) | `struct It : std::iterator<Tag, T>` → 상속을 지우고 typedef 다섯 줄. 어디서도 `It::iterator` 를 쓰지 않을 때만, 아니면 보류 | 표준>=c++17 |
| `R-T2-RESULT-OF` | C++17 사용 중단·C++20 제거: std::result_of<F(A)> -> std::invoke_r… | 자동(보류 있음) | `std::result_of<F(A)>` → `std::invoke_result<F, A>`. 인자가 함수 형식에서 바뀌지 않음(별칭 추적)을 증명한 것만, 아니면 보류 | 표준>=c++17 |
| `R-T3-STD17-FUNC-LLM` | C++17 에서 없어진 함수 어댑터(bind1st, bind2nd, ptr_fun, mem_fun, mem… | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | 표준>=c++17, --compat-llm>=3, 컴파일 검사 가능 |
| `R-T3-STD-BYTE-FIX` | (설정 대신 코드 수정 검토) using namespace std 사용(C++17 의 std::byte 와… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-STD17-DEPRECATED-FIX` | (설정 대신 코드 수정 검토) C++17 에서 사용 중단된 표준 라이브러리 기능 사용(경고 C4996) | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-STD17-FUNC-M` | C++17 에서 없어진 함수 어댑터와 unary_function, binary_function 상속(sLL… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-STD17-REMOVED` | C++17에서 제거된 표준 라이브러리 기능 사용 | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-STDEXT-ARR-ITERS-FIX` | (설정 대신 코드 수정 검토) stdext::checked_array_iterator / unchecked… | 수동 | 코드 그대로. 수동 검토 목록 | VS2022부터(원본이 그 뒤여도), 표준>=c++17, VS2026 앞까지, VS2022 17.8(MSVC 14.38) 부터 |
| `R-T3-THROW0-THROWS` | throw() 를 적은 함수의 본문에서 throw(C++17 부터 throw() 는 noexcept: 예외… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-TR1-BARE` | std:: 없이 쓴 tr1:: 또는 tr1 이름공간 자체를 씀(using namespace std::tr1… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++17, 또는 VS2026 에서 제거(원본이 그 앞이면 다른 조건과 무관) |

### C++20 이상

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-STD20-DEPRECATED` | C++20 에서 사용 중단된 표준 라이브러리 기능 사용(u8path, 인자 없는 reserve(), is_… | 설정 | 코드 그대로. 설정 안내: 정의 `_SILENCE_ALL_CXX20_DEPRECATION_WARNINGS` | 표준>=c++20 |
| `R-T0-STD20-REMOVED` | C++20 에서 제거된 표준 라이브러리 기능 사용(result_of, not1/not2, uncaught_… | 설정 | 코드 그대로. 설정 안내: 정의 `_HAS_FEATURES_REMOVED_IN_CXX20=1` | 표준>=c++20 |
| `R-T3-CXX20-AGGREGATE` | C++20: 생성자를 선언한(= default, = delete) 구조체를 {값, …} 으로 초기화(집합체… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-KEYWORD-NAME-CXX20` | C++20 에서 키워드가 된 이름(concept, requires, co_await, co_yield, c… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-OPEQ-NONCONST` | C++20: const 가 없는 멤버 operator==(비교 연산자 재작성으로 모호한 호출 C2666) | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-STD20-DEPRECATED-FIX` | (설정 대신 코드 수정 검토) C++20 에서 사용 중단된 표준 라이브러리 기능 사용(u8path, 인자 … | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-STD20-REMOVED` | C++20 에서 제거된 표준 라이브러리 기능 사용(result_of, not1/not2, uncaught_… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-U8-LITERAL` | u8 문자열·문자 리터럴(C++20 부터 char8_t 형식: char* 나 std::string 에 넣으… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |

### C++23(preview)

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-STD23-DEPRECATED` | C++23 에서 사용 중단된 표준 라이브러리 기능 사용(aligned_storage, aligned_uni… | 설정 | 코드 그대로. 설정 안내: 정의 `_SILENCE_ALL_CXX23_DEPRECATION_WARNINGS` | 표준>=c++23preview |
| `R-T3-STD23-DEPRECATED-FIX` | (설정 대신 코드 수정 검토) C++23 에서 사용 중단된 표준 라이브러리 기능 사용(aligned_sto… | 수동 | 코드 그대로. 수동 검토 목록 | 표준>=c++23preview |

### C++17 미만(C++14 대상)일 때만

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-TR1-DEPR` | std::tr1 사용(VS2017 15.5 부터 C++14 모드에서 경고 STL4002, C4996) | 설정 | 코드 그대로. 설정 안내: 정의 `_SILENCE_TR1_NAMESPACE_DEPRECATION_WARNING` | VS2017부터(원본이 그 뒤여도), 표준<c++17, VS2026 앞까지 |
| `R-T1-TR1-NAMESPACE-W` | std::tr1:: 를 std:: 로 치환(C++14 대상의 사용 중단 경고 STL4002, --scope… | 자동 | `std::tr1::` → `std::`(C++14 대상의 경고, `--scope warn` 이상) | VS2017부터(원본이 그 뒤여도), 표준<c++17, VS2026 앞까지 |
| `R-T3-TR1-BARE-W` | std:: 없이 쓴 tr1:: 또는 tr1 이름공간 자체를 씀(C++14 대상의 사용 중단 경고, --sc… | 수동 | 코드 그대로. 수동 검토 목록 | VS2017부터(원본이 그 뒤여도), 표준<c++17, VS2026 앞까지 |

### x64(--platform x64)

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T3-WINDOWLONG` | SetWindowLong/GetWindowLong 계열 사용 | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | 플랫폼=x64 |
| `R-T3-INLINE-ASM` | 인라인 어셈블리 사용 | 수동 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-PRINTF-SIZE` | printf 계열의 %d·%u·%x 에 크기 값(size_t)이나 포인터를 넘김(C4477, 잘린 값 출력) | 수동 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-PTR-TRUNC` | 포인터를 32비트 정수로 캐스팅 | 수동 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-PTR-TRUNC-VAR` | 포인터로 선언한 변수·인자를 32비트 정수로 캐스팅(x64 에서 포인터가 잘림) | 수동 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-SIZE-TO-INT` | 크기 값(strlen, .size(), .length(). size_t 64비트)을 32비트 정수 변수에 … | 수동 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-TIME32-X64` | _USE_32BIT_TIME_T 정의(x64 에서는 쓸 수 없어 C1189) | 수동 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |

### 준수 모드(/permissive-)

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-STRICT-STRINGS` | 문자열 리터럴을 const 가 아닌 char* 로 받음(준수 모드에서 C2440/C2664) | 설정 | 코드 그대로. 설정 안내: 옵션 `/Zc:strictStrings-` | 준수모드=on |
| `R-T3-STRICT-STRINGS-FIX` | (설정 대신 코드 수정 검토) 문자열 리터럴을 const 가 아닌 char* 로 받음(준수 모드에서 C24… | 수동 | 코드 그대로. 수동 검토 목록 | 준수모드=on |

## 5. DB 판(SQL Server)에 따라

DB 규칙은 코드에서 DB API·SQL 문을 찾는다. 대부분은 판과 관계없이 늘 켜지고(쓰는 기술에 대한 안내), SQL Server 판에 묶인 것은 `--from-db`, `--to-db` 를 줬을 때만 켜진다.

### 5.1 DB 판과 관계없이 늘 켜지는 것

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-DB-ADO-IMPORT` | ADO 형식 라이브러리를 #import | 설정 | 코드 그대로. 안내: 빌드 PC 의 ADO 로 래퍼가 다시 만들어진다. Windows 7 SP1 이후의 PC … | 항상 |
| `R-T0-DB-ESQL` | 임베디드 SQL(EXEC SQL: Pro*C, tbESQL, APRE, ESQL/C, ECPG 등) 사용 | 설정 | 코드 그대로. 안내: 선행 컴파일러(proc, tbpc, apre, esql, ecpg 등)를 대상 DB 클라… | 항상 |
| `R-T0-DB-ESQL-GENERATED` | 선행 컴파일러가 만든 파일(Pro*C 출력) | 설정 | 코드 그대로. 안내: 이 파일은 .pc 에서 만들어진다. 이 도구가 여기서 고친 내용은 다시 선행 컴파일하면 … | 항상 |
| `R-T0-DB-MYSQL` | MySQL C API 사용 | 설정 | 코드 그대로. 안내: libmysql(또는 MariaDB Connector/C)을 대상 판과 같은 비트로 맞춘… | 항상 |
| `R-T0-DB-OCI` | Oracle OCI 사용 | 설정 | 코드 그대로. 안내: Oracle 클라이언트와 oci.lib 을 대상 판과 같은 비트(x64 면 64비트 클라… | 항상 |
| `R-T0-DB-ODBC` | ODBC 사용(API 또는 MFC 의 CDatabase) | 설정 | 코드 그대로. 안내: 대상 PC 에 대상 DB 의 ODBC 드라이버를 프로그램과 같은 비트로 설치한다. DSN… | 항상 |
| `R-T0-DB-OLEDB` | OLE DB 사용(ATL 소비자 템플릿 등) | 설정 | 코드 그대로. 안내: 쓰는 OLE DB 공급자가 대상 PC 에 프로그램과 같은 비트로 있어야 한다. 구 공급자… | 항상 |
| `R-T0-DB-VENDOR-SDK` | DB 제조사의 클라이언트 SDK 사용(CLI, CT-Library, libpq, CCI 등) | 설정 | 코드 그대로. 안내: 클라이언트 SDK 의 include 와 lib 를 대상 DB 판, 프로그램과 같은 비트,… | 항상 |
| `R-T3-DB-DAO` | DAO 사용(MFC 의 CDao 클래스). 32비트 전용이고 x64 에서는 컴파일되지 않는다. ODBC(C… | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-DBLIB` | DB-Library 사용(SQL Server 의 구 API). 지금의 SQL Server 에는 없다. OD… | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-MSDAORA` | Microsoft 의 Oracle 공급자(MSDAORA, Microsoft ODBC for Oracle) … | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-MYSQL-MYBOOL` | my_bool 사용. MySQL 8.0 의 헤더에는 없다. 클라이언트를 8.0 이상으로 올리면 bool 로… | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-OO4O` | Oracle Objects for OLE(OO4O) 사용. 11.2 가 마지막 지원 판이다. OCI, OL… | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-SNAC-ODBC` | ODBC 연결 문자열에 SQL Server Native Client 드라이버(SNAC). SQL Serve… | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-SQLNCLI` | SQL Server 의 구 공급자(SQLOLEDB, SQL Server Native Client) 사용. … | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |

### 5.2 SQL Server 2012 — 원본 < 2012 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T3-DB-DBOPTION` | sp_dboption. SQL Server 2012 부터 없다(ALTER DATABASE … SET) | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-DBPROPERTY` | DATABASEPROPERTY. SQL Server 2012 부터 없다(DATABASEPROPERTYEX) | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-FASTFIRSTROW` | 테이블 힌트 FASTFIRSTROW. SQL Server 2012 부터 없다(OPTION (FAST 1)) | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-OUTERJOIN` | 비 ANSI 외부 조인(*=, =*). SQL Server 2012 부터 없다(호환성 수준 90 이상에서 … | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-RAISERROR` | 옛 꼴 RAISERROR 번호 '글'. SQL Server 2012 부터 없다 | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-COMPAT80` | 호환성 수준 80 을 쓴다. SQL Server 2012 부터 80 이 없다(최소 90, 2014 부터 1… | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터 |
| `R-T3-DB-COMPUTE` | COMPUTE / COMPUTE BY 는 SQL Server 2012 부터 없다. ROLLUP 이나 별도 … | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터 |
| `R-T3-DB-DBOPTION-M` | sp_dboption. SQL Server 2012 부터 없다(ALTER DATABASE … SET). -… | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-DBPROPERTY-M` | DATABASEPROPERTY. SQL Server 2012 부터 없다(DATABASEPROPERTYEX)… | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-FASTFIRSTROW-M` | 테이블 힌트 FASTFIRSTROW. SQL Server 2012 부터 없다(OPTION (FAST 1))… | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-OUTERJOIN-M` | 비 ANSI 외부 조인(*=, =*). SQL Server 2012 부터 없다(호환성 수준 90 이상에서 … | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-RAISERROR-M` | 옛 꼴 RAISERROR 번호 '글'. SQL Server 2012 부터 없다. --compat-llm 3… | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-SQLDMO` | SQL-DMO 사용. SQL Server 2012 부터 없다. T-SQL 이나 SMO 로 다시 써야 한다 | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터 |

### 5.3 SQL Server 2014 — 원본 < 2014 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T3-DB-COMPAT90` | 호환성 수준 90 을 쓴다. SQL Server 2014 부터 최소가 100 이다 | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2014부터 |

### 5.4 SQL Server 2019 — 원본 < 2019 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T3-DB-TRUNC2628` | 문자열 잘림 오류 번호 8152 를 본다. SQL Server 2019(호환성 수준 150)부터 2628 … | sLLM | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2019부터, --compat-llm>=3 |
| `R-T3-DB-TRUNC2628-M` | 문자열 잘림 오류 번호 8152 를 본다. SQL Server 2019(호환성 수준 150)부터 2628 … | 수동 | 코드 그대로. 수동 검토 목록 | SQL Server 2019부터, --compat-llm<=2 |

### 5.5 SQL Server 2022 — 원본 < 2022 ≤ 대상이면

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-DB-ENCRYPT` | SQL Server 연결 문자열. 새 드라이버(ODBC 18, OLE DB 19)와 SQL Server 2… | 설정 | 코드 그대로. 안내: 연결 문자열의 Encrypt(Optional/Mandatory/Strict)와 Trust… | SQL Server 2022부터(원본이 그 뒤여도) |
| `R-T2-DB-ODBC-SNAC` | ODBC 연결 문자열의 SNAC 드라이버 이름을 ODBC Driver 17 for SQL Server 로(… | 늘 보류(수동) | **늘 보류**(0.16.16). `Driver={SQL Server Native Client 10.0}` → ODBC Driver 17 은 사유에만(설치 확인 필요) | SQL Server 2022부터, --compat-llm>=2 |

### 5.6 x64 에서만

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T3-DB-ODBC-LEN` | ODBC 함수의 길이·표시자 인자(x64). SQLINTEGER 가 아니라 SQLLEN, SQLULEN 이… | 수동 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |

- `-M` 이 붙은 규칙은 같은 항목의 수동 검토 판이다(`--compat-llm` 2 이하. 3 이면 sLLM 판이 맡는다).

### 5.7 HMI(판과 관계없음)

| 규칙 | 찾는 것 | 처리 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|
| `R-T0-HMI-ACTIVEX` | ActiveX 컨트롤(OCX) 사용 | 설정 | 코드 그대로. 안내: OCX 는 프로그램과 같은 비트여야 한다(x64 로 가면 64비트 OCX 가 있어야 한다… | 항상 |
| `R-T0-HMI-DDE` | DDE 사용 | 설정 | 코드 그대로. 안내: DDE 는 남아 있지만 권한 수준이 다른 프로세스 사이에서는 통하지 않는다(한쪽만 관리자… | 항상 |
| `R-T0-HMI-DIRECTX` | 구 DirectX(D3DX, DirectDraw, DirectInput 등) 사용 | 설정 | 코드 그대로. 안내: D3DX(d3dx9.h 등)와 dxerr 는 Windows SDK 에 없다. 2010년 … | 항상 |
| `R-T0-HMI-OPC-DA` | OPC DA(COM/DCOM) 사용 | 설정 | 코드 그대로. 안내: 다른 PC 의 OPC 서버에 붙는다면 Windows 의 DCOM 보안 강화(KB50044… | 항상 |
| `R-T0-HMI-QT` | Qt 사용 | 설정 | 코드 그대로. 안내: Qt 는 컴파일러 판마다 바이너리가 다르다. 대상 Visual Studio 용 Qt 를 … | 항상 |
| `R-T0-HMI-SCADA-SDK` | HMI/SCADA 제품의 개발 도구(iFIX EDA, Citect CTAPI, InTouch, WinCC … | 설정 | 코드 그대로. 안내: 제조사 SDK 는 HMI 제품의 판, 비트, 런타임 라이브러리가 맞아야 한다. 대상 HM… | 항상 |
| `R-T0-HMI-UILIB` | 서드파티 MFC UI 라이브러리(BCGControlBar, Codejock, Stingray, Ultima… | 설정 | 코드 그대로. 안내: 라이브러리를 대상 툴셋, 프로그램과 같은 비트, 같은 문자셋으로 다시 빌드하거나 대상 V… | 항상 |
| `R-T0-HMI-VB6-OCX` | Visual Basic 6 시절의 ActiveX 컨트롤(MSComm, MSFlexGrid, MSChart,… | 설정 | 코드 그대로. 안내: 32비트 전용 컨트롤이다. 프로그램을 x86 로 유지해야 쓸 수 있고, 대상 PC 에 O… | 항상 |
| `R-T3-HMI-GLAUX` | GLAUX 사용(glaux.h). 새 Windows SDK 에 없다(C1083). 비트맵 읽기 등은 다른 … | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-HMI-NETDDE` | NetDDE 사용. Windows Vista 부터 없다. 다른 통신 방식(소켓, OPC 등)으로 바꿔야 한다 | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-HMI-VB6-OCX` | Visual Basic 6 시절의 ActiveX 컨트롤(MSComm, MSFlexGrid, MSChart,… | 수동 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-HMI-WINHELP` | WinHelp(.hlp) 도움말 호출. Windows Vista 부터 WinHlp32 가 기본으로 없다. … | 수동 | 코드 그대로. 수동 검토 목록 | 항상 |

## 6. 경우별로 켜지는 규칙 수

원본 VS2008, `--compat-llm 3`, 컴파일 검사 가능, DB 판 없음 기준.

| 대상 VS | build(기본) | warn | all |
|---|---|---|---|
| VS2010 | 51 | 60 | 62 |
| VS2012 | 52 | 61 | 64 |
| VS2013 | 57 | 68 | 71 |
| VS2015 | 71 | 83 | 87 |
| VS2017 | 72 | 86 | 90 |
| VS2019 | 73 | 87 | 92 |
| VS2022 | 73 | 87 | 92 |
| VS2026 | 75 | 87 | 90 |

| VS2022 대상에서 바꾼 것(--scope all) | 켜지는 규칙 수 |
|---|---|
| C++14(기본) | 92 |
| --to-cpp c++17 | 109 |
| --to-cpp c++20 | 119 |
| --platform x64 | 101 |
| --from-db 2008 --to-db 2022 | 103 |

## 7. 전체 규칙 목록

분류마다 처리 방식 순. '단계'는 2 절의 처리 단계(VS2008 → VS2022 기준).

### 64비트 (6)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T3-WINDOWLONG` | SetWindowLong/GetWindowLong 계열 사용 | sLLM | 1 | sLLM 이 고침(도구 검사를 통과한 것만) | 플랫폼=x64 |
| `R-T3-INLINE-ASM` | 인라인 어셈블리 사용 | 수동 | 1 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-PRINTF-SIZE` | printf 계열의 %d·%u·%x 에 크기 값(size_t)이나 포인터를 넘김(C4477, 잘린 값 출력) | 수동 | 4 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-PTR-TRUNC` | 포인터를 32비트 정수로 캐스팅 | 수동 | 3 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-PTR-TRUNC-VAR` | 포인터로 선언한 변수·인자를 32비트 정수로 캐스팅(x64 에서 포인터가 잘림) | 수동 | 3 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-SIZE-TO-INT` | 크기 값(strlen, .size(), .length(). size_t 64비트)을 32비트 정수 변수에 … | 수동 | 4 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |

### C++ 표준 (56)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T0-DYN-EXCEPT` | 동적 예외 지정 throw(형식) 사용(C++17 에서 없어짐. 경고 C5040) | 설정 | 4 | 코드 그대로. 설정 안내: 옵션 `/wd5040` | 표준>=c++17 |
| `R-T0-EXP-FILESYSTEM` | <experimental/filesystem> 사용(C1189 사용 중단) | 설정 | 2 | 코드 그대로. 설정 안내: 정의 `_SILENCE_EXPERIMENTAL_FILESYSTEM_DEPRECATION_WARNING` | VS2019부터, VS2026 앞까지 |
| `R-T0-HASH-MAP` | hash_map/hash_set 사용(C1189 사용 중단) | 설정 | 2 | 코드 그대로. 설정 안내: 정의 `_SILENCE_STDEXT_HASH_DEPRECATION_WARNINGS` | VS2015부터, VS2026 앞까지 |
| `R-T0-ITER-DEBUG` | _SECURE_SCL / _HAS_ITERATOR_DEBUGGING 정의 사용 | 설정 | 2 | 코드 그대로. 안내: 조치 없이 빌드된다(_ITERATOR_DEBUG_LEVEL 로 통합됨). 단, 함께 링크… | VS2010부터 |
| `R-T0-KEYWORD-MACRO` | 키워드를 매크로로 정의(C1189: forbids macroizing keywords) | 설정 | 2 | 코드 그대로. 설정 안내: 정의 `_ALLOW_KEYWORD_MACROS` | VS2012부터 |
| `R-T0-REGISTER` | register 저장 클래스 사용(C++17 에서 없어짐. 경고 C5033) | 설정 | 4 | 코드 그대로. 설정 안내: 옵션 `/wd5033` | 표준>=c++17 |
| `R-T0-STD-BYTE` | using namespace std 사용(C++17 의 std::byte 와 Windows 헤더의 byte… | 설정 | 2 | 코드 그대로. 안내: C2872 'byte': 모호한 기호 가 나면 전처리기 정의 추가: _HAS_STD_BY… | 표준>=c++17 |
| `R-T0-STD17-DEPRECATED` | C++17 에서 사용 중단된 표준 라이브러리 기능 사용(경고 C4996) | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_SILENCE_ALL_CXX17_DEPRECATION_WARNINGS` | 표준>=c++17 |
| `R-T0-STD17-REMOVED` | C++17에서 제거된 표준 라이브러리 기능 사용 | 설정 | 2 | 코드 그대로. 설정 안내: 정의 `_HAS_AUTO_PTR_ETC=1` | 표준>=c++17 |
| `R-T0-STD20-DEPRECATED` | C++20 에서 사용 중단된 표준 라이브러리 기능 사용(u8path, 인자 없는 reserve(), is_… | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_SILENCE_ALL_CXX20_DEPRECATION_WARNINGS` | 표준>=c++20 |
| `R-T0-STD20-REMOVED` | C++20 에서 제거된 표준 라이브러리 기능 사용(result_of, not1/not2, uncaught_… | 설정 | 2 | 코드 그대로. 설정 안내: 정의 `_HAS_FEATURES_REMOVED_IN_CXX20=1` | 표준>=c++20 |
| `R-T0-STD23-DEPRECATED` | C++23 에서 사용 중단된 표준 라이브러리 기능 사용(aligned_storage, aligned_uni… | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_SILENCE_ALL_CXX23_DEPRECATION_WARNINGS` | 표준>=c++23preview |
| `R-T0-STDEXT-ARR-ITERS` | stdext::checked_array_iterator / unchecked_array_iterator 사… | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_SILENCE_STDEXT_ARR_ITERS_DEPRECATION_WARNING` | VS2022부터(원본이 그 뒤여도), 표준>=c++17, VS2026 앞까지, VS2022 17.8(MSVC 14.38) 부터 |
| `R-T0-TR1-DEPR` | std::tr1 사용(VS2017 15.5 부터 C++14 모드에서 경고 STL4002, C4996) | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_SILENCE_TR1_NAMESPACE_DEPRECATION_WARNING` | VS2017부터(원본이 그 뒤여도), 표준<c++17, VS2026 앞까지 |
| `R-T1-DYN-EXCEPT-REMOVE` | C++17: 함수 뒤의 동적 예외 지정 throw(형식) 지움(MSVC 는 이 지정을 무시해 왔다. 동작이… | 자동 | 4 | `void f() throw(A)` → `void f()`(`throw()` 는 그대로) | 표준>=c++17 |
| `R-T1-REGISTER-REMOVE` | C++17: register 저장 클래스 지움(뜻이 없어진 키워드. 동작이 같다) | 자동 | 4 | `register int i` → `int i` | 표준>=c++17 |
| `R-T1-TR1-NAMESPACE` | std::tr1:: 를 std:: 로 치환 | 자동 | 1 | `std::tr1::shared_ptr` → `std::shared_ptr` | 표준>=c++17, 또는 VS2026 에서 제거(원본이 그 앞이면 다른 조건과 무관) |
| `R-T1-TR1-NAMESPACE-W` | std::tr1:: 를 std:: 로 치환(C++14 대상의 사용 중단 경고 STL4002, --scope… | 자동 | 4 | `std::tr1::` → `std::`(C++14 대상의 경고, `--scope warn` 이상) | VS2017부터(원본이 그 뒤여도), 표준<c++17, VS2026 앞까지 |
| `R-T1-NOT-FN` | C++17 사용 중단·C++20 제거: std::not1, std::not2 -> 같은 방식으로 부르는 람… | 자동(보류 있음) | 4 | `std::not1(p)` → 같은 일을 하는 람다. 표준 알고리즘의 직접 인자만, decltype·sizeof 안이면 보류 | 표준>=c++17 |
| `R-T1-UNCAUGHT-EXC` | C++17 사용 중단·C++20 제거: std::uncaught_exception() -> (std::un… | 자동(보류 있음) | 4 | `std::uncaught_exception()` → `(std::uncaught_exceptions() > 0)`. `::std::` 는 유지, 지역 std 가 있으면 보류 | 표준>=c++17 |
| `R-T2-AUTO-STORAGE` | 저장 클래스로 쓴 auto 제거(C3530/C4430) | 자동(보류 있음) | 1 | `auto int i` → `int i`. `auto DWORD = 7;`(형식 추론 변수)은 그대로, 가리지 못하면 보류 | VS2010부터 |
| `R-T2-ITERATOR-BASE` | C++17 사용 중단: std::iterator 상속을 형식 정의 다섯 줄로(그것만 상속한 클래스. 동작이… | 자동(보류 있음) | 4 | `struct It : std::iterator<Tag, T>` → 상속을 지우고 typedef 다섯 줄. 어디서도 `It::iterator` 를 쓰지 않을 때만, 아니면 보류 | 표준>=c++17 |
| `R-T2-MAKE-PAIR` | make_pair 의 명시적 템플릿 인자: std::make_pair<A, B>(x, y) -> std::… | 자동(보류 있음) | 1 | `std::make_pair<A, B>(x, y)` → `std::pair<A, B>(x, y)`. 한정자(`s::` 등)를 std 로 확인 못 하면 보류 | VS2012부터 |
| `R-T2-MAKE-PAIR-NULL` | make_pair 인자의 NULL 을 nullptr 로(C2440/C2664) | 자동(보류 있음) | 1 | 받는 형식이 포인터인 `make_pair(…, NULL)` 의 NULL → `nullptr`. typedef 를 따라가 정하고, 모르면 보류 | VS2010부터 |
| `R-T2-RESULT-OF` | C++17 사용 중단·C++20 제거: std::result_of<F(A)> -> std::invoke_r… | 자동(보류 있음) | 4 | `std::result_of<F(A)>` → `std::invoke_result<F, A>`. 인자가 함수 형식에서 바뀌지 않음(별칭 추적)을 증명한 것만, 아니면 보류 | 표준>=c++17 |
| `R-T3-CHAR16-TYPEDEF` | char16_t / char32_t 의 자체 typedef(C2628) | sLLM | 1 | sLLM 이 고침(도구 검사를 통과한 것만) | VS2015부터 |
| `R-T3-STD17-FUNC-LLM` | C++17 에서 없어진 함수 어댑터(bind1st, bind2nd, ptr_fun, mem_fun, mem… | sLLM | 2 | sLLM 이 고침(도구 검사를 통과한 것만) | 표준>=c++17, --compat-llm>=3, 컴파일 검사 가능 |
| `R-T3-STDINT-TYPEDEF` | stdint 타입 이름의 자체 typedef(C2371 재정의) | sLLM | 1 | sLLM 이 고침(도구 검사를 통과한 것만) | VS2010부터 |
| `R-T3-CXX20-AGGREGATE` | C++20: 생성자를 선언한(= default, = delete) 구조체를 {값, …} 으로 초기화(집합체… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-DTOR-THROW` | 소멸자 안에서 throw(VS2015 부터 소멸자는 noexcept: 예외가 밖으로 나가면 std::ter… | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-EXP-FILESYSTEM-FIX` | (설정 대신 코드 수정 검토) <experimental/filesystem> 사용(C1189 사용 중단) | 수동 | 2 | 코드 그대로. 수동 검토 목록 | VS2019부터, VS2026 앞까지 |
| `R-T3-EXP-FILESYSTEM-REMOVED` | <experimental/filesystem> 사용(VS2026 의 MSVC 14.51 에서 없어짐) | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2026 에서 제거(원본이 그 앞일 때) |
| `R-T3-HASH-MAP` | hash_map/hash_set 사용 | 수동 | 2 | 코드 그대로. 수동 검토 목록 | VS2015부터, 또는 VS2026 에서 제거(원본이 그 앞이면 다른 조건과 무관) |
| `R-T3-ITER-DEBUG-FIX` | (설정 대신 코드 수정 검토) _SECURE_SCL / _HAS_ITERATOR_DEBUGGING 정의 사용 | 수동 | 2 | 코드 그대로. 수동 검토 목록 | VS2010부터 |
| `R-T3-KEYWORD-MACRO-FIX` | (설정 대신 코드 수정 검토) 키워드를 매크로로 정의(C1189: forbids macroizing key… | 수동 | 2 | 코드 그대로. 수동 검토 목록 | VS2012부터 |
| `R-T3-KEYWORD-NAME-2010` | VS2010 에서 키워드가 된 이름(nullptr, static_assert, decltype)을 변수·함… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2010부터 |
| `R-T3-KEYWORD-NAME-2015` | VS2015 에서 키워드가 된 이름(constexpr, noexcept, alignas, alignof, … | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-KEYWORD-NAME-CXX20` | C++20 에서 키워드가 된 이름(concept, requires, co_await, co_yield, c… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-NARROWING-CHAR` | char 배열 초기값의 좁히기 변환(C2397/C4838) | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-OPEQ-NONCONST` | C++20: const 가 없는 멤버 operator==(비교 연산자 재작성으로 모호한 호출 C2666) | 수동 | 1 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-SIZED-DELETE` | size_t 인자를 받는 operator delete 정의(C++14 의 크기 있는 해제 함수로 해석됨) | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-STD-BYTE-FIX` | (설정 대신 코드 수정 검토) using namespace std 사용(C++17 의 std::byte 와… | 수동 | 2 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-STD-HEADER-BREAK` | 표준 헤더가 더는 저절로 들어오지 않아 빌드가 깨지는 이름(VS2010 의 <iterator>, VS201… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2010부터(원본이 그 뒤여도) |
| `R-T3-STD-HEADER-NEED` | 표준이 요구하는 헤더를 include 하지 않고 표준 라이브러리 이름을 씀(다른 헤더를 거쳐 들어오던 것에… | 수동 | 5 | 코드 그대로. 수동 검토 목록 | VS2010부터(원본이 그 뒤여도) |
| `R-T3-STD17-DEPRECATED-FIX` | (설정 대신 코드 수정 검토) C++17 에서 사용 중단된 표준 라이브러리 기능 사용(경고 C4996) | 수동 | 4 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-STD17-FUNC-M` | C++17 에서 없어진 함수 어댑터와 unary_function, binary_function 상속(sLL… | 수동 | 2 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-STD17-REMOVED` | C++17에서 제거된 표준 라이브러리 기능 사용 | 수동 | 2 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-STD20-DEPRECATED-FIX` | (설정 대신 코드 수정 검토) C++20 에서 사용 중단된 표준 라이브러리 기능 사용(u8path, 인자 … | 수동 | 4 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-STD20-REMOVED` | C++20 에서 제거된 표준 라이브러리 기능 사용(result_of, not1/not2, uncaught_… | 수동 | 2 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |
| `R-T3-STD23-DEPRECATED-FIX` | (설정 대신 코드 수정 검토) C++23 에서 사용 중단된 표준 라이브러리 기능 사용(aligned_sto… | 수동 | 4 | 코드 그대로. 수동 검토 목록 | 표준>=c++23preview |
| `R-T3-STDEXT-ARR-ITERS-FIX` | (설정 대신 코드 수정 검토) stdext::checked_array_iterator / unchecked… | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2022부터(원본이 그 뒤여도), 표준>=c++17, VS2026 앞까지, VS2022 17.8(MSVC 14.38) 부터 |
| `R-T3-STDEXT-ARR-ITERS-REMOVED` | stdext::checked_array_iterator / unchecked_array_iterator 사… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2026 에서 제거(원본이 그 앞일 때) |
| `R-T3-THROW0-THROWS` | throw() 를 적은 함수의 본문에서 throw(C++17 부터 throw() 는 noexcept: 예외… | 수동 | 3 | 코드 그대로. 수동 검토 목록 | 표준>=c++17 |
| `R-T3-TR1-BARE` | std:: 없이 쓴 tr1:: 또는 tr1 이름공간 자체를 씀(using namespace std::tr1… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | 표준>=c++17, 또는 VS2026 에서 제거(원본이 그 앞이면 다른 조건과 무관) |
| `R-T3-TR1-BARE-W` | std:: 없이 쓴 tr1:: 또는 tr1 이름공간 자체를 씀(C++14 대상의 사용 중단 경고, --sc… | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2017부터(원본이 그 뒤여도), 표준<c++17, VS2026 앞까지 |
| `R-T3-U8-LITERAL` | u8 문자열·문자 리터럴(C++20 부터 char8_t 형식: char* 나 std::string 에 넣으… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | 표준>=c++20 |

### CRT (29)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T0-CRT-NONSTDC` | POSIX 이름 함수 사용(C4996) | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_CRT_NONSTDC_NO_DEPRECATE` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-CRT-OBSOLETE` | 폐기된 CRT 함수 사용(_sleep, _beep, _seterrormode 등. C4996) | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_CRT_OBSOLETE_NO_WARNINGS` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-CRT-SECURE` | 보안 CRT 경고 대상 함수 사용(C4996) | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_CRT_SECURE_NO_WARNINGS` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-SWPRINTF-OLD` | 크기 인자가 없는 옛 꼴 swprintf / vswprintf(표준 꼴은 둘째 인자가 크기다. C4996,… | 설정 | 4 | 코드 그대로. 안내: 크기 인자를 넣는다(swprintf(buf, _countof(buf), fmt, ...)… | VS2005부터(원본이 그 뒤여도) |
| `R-T0-WCSTOK` | wcstok 사용(인자 2개짜리는 표준과 달라 C4996 오류) | 설정 | 4 | 코드 그대로. 안내: 전처리기 정의 추가: _CRT_NON_CONFORMING_WCSTOK (인자 2개짜리 w… | VS2015부터 |
| `R-T1-POW-INT` | pow 의 첫 인자가 정수 상수(pow(2, n))면 2.0 으로(대상 VS2005~2010 의 C2668… | 자동 | 1 | `pow(2, n)` → `pow(2.0, n)`(대상 VS2010 이하만) | VS2005부터(원본이 그 뒤여도), 대상<=2010 |
| `R-T1-CRT-NONSTDC` | POSIX 이름 함수를 밑줄 이름으로 치환 | 자동(보류 있음) | 4 | `strdup(s)` → `_strdup(s)` 같은 POSIX 이름 → 밑줄 이름. CRT 헤더를 include 하고 같은 이름으로 가린 곳이 없을 때만(아니면 R-T3-CRT-NONSTDC-HOLD 로 보류) | VS2005부터(원본이 그 뒤여도) |
| `R-T1-CRT-NONSTDC-EXT` | POSIX 이름 함수를 밑줄 이름으로 치환(0.16.1 에 더한 82개. 그 함수를 선언하는 CRT 헤더를… | 자동(보류 있음) | 4 | `open`·`close`·`unlink` 등 82 개 POSIX 이름 → 밑줄 이름(조건과 보류는 R-T1-CRT-NONSTDC 와 같음) | VS2005부터(원본이 그 뒤여도) |
| `R-T2-CRT-SECURE-LOCAL` | 지역 char 배열에 쓰는 strcpy/strcat/sprintf 를 보안 CRT 함수로(--compat-… | 자동(보류 있음) | 4 | 지역 char 배열의 `strcpy(b, "x")` → `strcpy_s(b, sizeof(b), "x")`(strcat·sprintf 도). 버퍼 크기와 원본 길이를 증명한 것만. 호출 대상이 CRT 인지 불확실(같은 이름의 선언·매크로·람다)하면 보류 | VS2005부터(원본이 그 뒤여도), --compat-llm>=2 |
| `R-T1-SNPRINTF-MACRO` | snprintf/vsnprintf 매크로 정의를 구 컴파일러 전용으로 제한 | 늘 보류(수동) | 1 | **늘 보류**(0.16.19). `#define snprintf _snprintf` 는 잘림 동작이 달라 가두지 않고 수동 검토 | VS2015부터 |
| `R-T2-C99-MATH-MACRO` | C99 함수와 같은 이름의 매크로 정의(round, isnan 등)를 구 컴파일러 전용으로 제한 | 늘 보류(수동) | 1 | **늘 보류**(0.16.16). `#define round(x) …` 는 표준 함수와 동작이 달라 가두지 않고 수동 검토 | VS2013부터 |
| `R-T3-CRT-SECURE-REST` | 보안 CRT 경고(C4996)가 남은 호출을 sLLM 의 판단으로(--compat-llm 3, --scop… | sLLM | 4 | sLLM 이 고침(도구 검사를 통과한 것만) | VS2005부터(원본이 그 뒤여도), --compat-llm>=3 |
| `R-T3-GETS-REMOVED` | 없어진 함수 gets, _getws, _getts 사용(C3861) | sLLM | 1 | sLLM 이 고침(도구 검사를 통과한 것만) | VS2015부터 |
| `R-T3-TIMESPEC` | struct timespec 의 자체 정의(C2011 재정의) | sLLM | 1 | sLLM 이 고침(도구 검사를 통과한 것만) | VS2015부터 |
| `R-T3-C99-MATH-FUNC` | C99 함수와 같은 이름의 함수 정의(round, isnan 등) | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2013부터 |
| `R-T3-CRT-NONSTDC-HOLD` | POSIX 이름과 같은 이름의 호출인데 밑줄 이름으로 바꾸지 못함(CRT 헤더를 include 하지 않았거… | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-CRT-OBSOLETE-FIX` | (설정 대신 코드 수정 검토) 폐기된 CRT 함수 사용(_sleep, _beep, _seterrormode… | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-CRT-SECURE-W` | 보안 CRT 경고 대상 호출(설정으로 꺼진다). 보안 함수로 바꿀지 검토(--compat-llm 2 는 지… | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도), --compat-llm<=2 |
| `R-T3-DEPSCAN-NEW` | 이 PC 의 헤더에서 새로 찾은 사용 중단 함수(내장 목록에 없음) 호출 | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-FILE-INTERNALS` | FILE 구조체 내부 필드 또는 _iob 직접 사용 | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-MATH-ABS-DOUBLE` | abs() 에 실수를 넘김: VS2015 부터 C++ 에서 abs(double) 이 골라져 결과가 실수(전… | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-OSVER-GLOBALS` | 없어진 CRT 전역 변수(_osver, _winmajor 등) 사용 | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2008부터 |
| `R-T3-SWPRINTF-OLD-FIX` | (설정 대신 코드 수정 검토) 크기 인자가 없는 옛 꼴 swprintf / vswprintf(표준 꼴은 둘… | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-TIME-T-STRUCT-IO` | time_t 멤버가 있는 구조체를 통째로 파일·통신에 쓰고 읽음(구조체 크기·배치가 바뀜) | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2005부터 |
| `R-T3-TIME-T-TRUNC` | time() 의 결과(64비트 time_t)를 32비트 정수로 받거나 캐스팅 | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-TIME32-X64` | _USE_32BIT_TIME_T 정의(x64 에서는 쓸 수 없어 C1189) | 수동 | 1 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-VC-CRT-ASSEMBLY` | VC80/VC90 런타임 어셈블리(매니페스트 의존성, _BIND_TO_CURRENT_*_VERSION, m… | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2010부터 |
| `R-T3-VC-CRT-DLL-NAME` | VS2010~2013 런타임 DLL 이름(msvcr100.dll 등)을 코드에서 직접 씀 | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2015부터 |
| `R-T3-WCSTOK-OLD` | 인자 2개짜리 wcstok(VS2015 부터 표준 꼴은 인자 3개. C4996, C 파일은 오류) | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2015부터 |

### DB (34)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T0-DB-ADO-IMPORT` | ADO 형식 라이브러리를 #import | 설정 | 0 | 코드 그대로. 안내: 빌드 PC 의 ADO 로 래퍼가 다시 만들어진다. Windows 7 SP1 이후의 PC … | 항상 |
| `R-T0-DB-ENCRYPT` | SQL Server 연결 문자열. 새 드라이버(ODBC 18, OLE DB 19)와 SQL Server 2… | 설정 | 0 | 코드 그대로. 안내: 연결 문자열의 Encrypt(Optional/Mandatory/Strict)와 Trust… | SQL Server 2022부터(원본이 그 뒤여도) |
| `R-T0-DB-ESQL` | 임베디드 SQL(EXEC SQL: Pro*C, tbESQL, APRE, ESQL/C, ECPG 등) 사용 | 설정 | 0 | 코드 그대로. 안내: 선행 컴파일러(proc, tbpc, apre, esql, ecpg 등)를 대상 DB 클라… | 항상 |
| `R-T0-DB-ESQL-GENERATED` | 선행 컴파일러가 만든 파일(Pro*C 출력) | 설정 | 0 | 코드 그대로. 안내: 이 파일은 .pc 에서 만들어진다. 이 도구가 여기서 고친 내용은 다시 선행 컴파일하면 … | 항상 |
| `R-T0-DB-MYSQL` | MySQL C API 사용 | 설정 | 0 | 코드 그대로. 안내: libmysql(또는 MariaDB Connector/C)을 대상 판과 같은 비트로 맞춘… | 항상 |
| `R-T0-DB-OCI` | Oracle OCI 사용 | 설정 | 0 | 코드 그대로. 안내: Oracle 클라이언트와 oci.lib 을 대상 판과 같은 비트(x64 면 64비트 클라… | 항상 |
| `R-T0-DB-ODBC` | ODBC 사용(API 또는 MFC 의 CDatabase) | 설정 | 0 | 코드 그대로. 안내: 대상 PC 에 대상 DB 의 ODBC 드라이버를 프로그램과 같은 비트로 설치한다. DSN… | 항상 |
| `R-T0-DB-OLEDB` | OLE DB 사용(ATL 소비자 템플릿 등) | 설정 | 0 | 코드 그대로. 안내: 쓰는 OLE DB 공급자가 대상 PC 에 프로그램과 같은 비트로 있어야 한다. 구 공급자… | 항상 |
| `R-T0-DB-VENDOR-SDK` | DB 제조사의 클라이언트 SDK 사용(CLI, CT-Library, libpq, CCI 등) | 설정 | 0 | 코드 그대로. 안내: 클라이언트 SDK 의 include 와 lib 를 대상 DB 판, 프로그램과 같은 비트,… | 항상 |
| `R-T2-DB-ODBC-SNAC` | ODBC 연결 문자열의 SNAC 드라이버 이름을 ODBC Driver 17 for SQL Server 로(… | 늘 보류(수동) | 0 | **늘 보류**(0.16.16). `Driver={SQL Server Native Client 10.0}` → ODBC Driver 17 은 사유에만(설치 확인 필요) | SQL Server 2022부터, --compat-llm>=2 |
| `R-T3-DB-DBOPTION` | sp_dboption. SQL Server 2012 부터 없다(ALTER DATABASE … SET) | sLLM | 0 | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-DBPROPERTY` | DATABASEPROPERTY. SQL Server 2012 부터 없다(DATABASEPROPERTYEX) | sLLM | 0 | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-FASTFIRSTROW` | 테이블 힌트 FASTFIRSTROW. SQL Server 2012 부터 없다(OPTION (FAST 1)) | sLLM | 0 | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-OUTERJOIN` | 비 ANSI 외부 조인(*=, =*). SQL Server 2012 부터 없다(호환성 수준 90 이상에서 … | sLLM | 0 | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-RAISERROR` | 옛 꼴 RAISERROR 번호 '글'. SQL Server 2012 부터 없다 | sLLM | 0 | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2012부터, --compat-llm>=3 |
| `R-T3-DB-TRUNC2628` | 문자열 잘림 오류 번호 8152 를 본다. SQL Server 2019(호환성 수준 150)부터 2628 … | sLLM | 0 | sLLM 이 고침(도구 검사를 통과한 것만) | SQL Server 2019부터, --compat-llm>=3 |
| `R-T3-DB-COMPAT80` | 호환성 수준 80 을 쓴다. SQL Server 2012 부터 80 이 없다(최소 90, 2014 부터 1… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터 |
| `R-T3-DB-COMPAT90` | 호환성 수준 90 을 쓴다. SQL Server 2014 부터 최소가 100 이다 | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2014부터 |
| `R-T3-DB-COMPUTE` | COMPUTE / COMPUTE BY 는 SQL Server 2012 부터 없다. ROLLUP 이나 별도 … | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터 |
| `R-T3-DB-DAO` | DAO 사용(MFC 의 CDao 클래스). 32비트 전용이고 x64 에서는 컴파일되지 않는다. ODBC(C… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-DBLIB` | DB-Library 사용(SQL Server 의 구 API). 지금의 SQL Server 에는 없다. OD… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-DBOPTION-M` | sp_dboption. SQL Server 2012 부터 없다(ALTER DATABASE … SET). -… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-DBPROPERTY-M` | DATABASEPROPERTY. SQL Server 2012 부터 없다(DATABASEPROPERTYEX)… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-FASTFIRSTROW-M` | 테이블 힌트 FASTFIRSTROW. SQL Server 2012 부터 없다(OPTION (FAST 1))… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-MSDAORA` | Microsoft 의 Oracle 공급자(MSDAORA, Microsoft ODBC for Oracle) … | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-MYSQL-MYBOOL` | my_bool 사용. MySQL 8.0 의 헤더에는 없다. 클라이언트를 8.0 이상으로 올리면 bool 로… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-ODBC-LEN` | ODBC 함수의 길이·표시자 인자(x64). SQLINTEGER 가 아니라 SQLLEN, SQLULEN 이… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-DB-OO4O` | Oracle Objects for OLE(OO4O) 사용. 11.2 가 마지막 지원 판이다. OCI, OL… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-OUTERJOIN-M` | 비 ANSI 외부 조인(*=, =*). SQL Server 2012 부터 없다(호환성 수준 90 이상에서 … | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-RAISERROR-M` | 옛 꼴 RAISERROR 번호 '글'. SQL Server 2012 부터 없다. --compat-llm 3… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터, --compat-llm<=2 |
| `R-T3-DB-SNAC-ODBC` | ODBC 연결 문자열에 SQL Server Native Client 드라이버(SNAC). SQL Serve… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-SQLDMO` | SQL-DMO 사용. SQL Server 2012 부터 없다. T-SQL 이나 SMO 로 다시 써야 한다 | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2012부터 |
| `R-T3-DB-SQLNCLI` | SQL Server 의 구 공급자(SQLOLEDB, SQL Server Native Client) 사용. … | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-DB-TRUNC2628-M` | 문자열 잘림 오류 번호 8152 를 본다. SQL Server 2019(호환성 수준 150)부터 2628 … | 수동 | 0 | 코드 그대로. 수동 검토 목록 | SQL Server 2019부터, --compat-llm<=2 |

### HMI (12)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T0-HMI-ACTIVEX` | ActiveX 컨트롤(OCX) 사용 | 설정 | 0 | 코드 그대로. 안내: OCX 는 프로그램과 같은 비트여야 한다(x64 로 가면 64비트 OCX 가 있어야 한다… | 항상 |
| `R-T0-HMI-DDE` | DDE 사용 | 설정 | 0 | 코드 그대로. 안내: DDE 는 남아 있지만 권한 수준이 다른 프로세스 사이에서는 통하지 않는다(한쪽만 관리자… | 항상 |
| `R-T0-HMI-DIRECTX` | 구 DirectX(D3DX, DirectDraw, DirectInput 등) 사용 | 설정 | 0 | 코드 그대로. 안내: D3DX(d3dx9.h 등)와 dxerr 는 Windows SDK 에 없다. 2010년 … | 항상 |
| `R-T0-HMI-OPC-DA` | OPC DA(COM/DCOM) 사용 | 설정 | 0 | 코드 그대로. 안내: 다른 PC 의 OPC 서버에 붙는다면 Windows 의 DCOM 보안 강화(KB50044… | 항상 |
| `R-T0-HMI-QT` | Qt 사용 | 설정 | 0 | 코드 그대로. 안내: Qt 는 컴파일러 판마다 바이너리가 다르다. 대상 Visual Studio 용 Qt 를 … | 항상 |
| `R-T0-HMI-SCADA-SDK` | HMI/SCADA 제품의 개발 도구(iFIX EDA, Citect CTAPI, InTouch, WinCC … | 설정 | 0 | 코드 그대로. 안내: 제조사 SDK 는 HMI 제품의 판, 비트, 런타임 라이브러리가 맞아야 한다. 대상 HM… | 항상 |
| `R-T0-HMI-UILIB` | 서드파티 MFC UI 라이브러리(BCGControlBar, Codejock, Stingray, Ultima… | 설정 | 0 | 코드 그대로. 안내: 라이브러리를 대상 툴셋, 프로그램과 같은 비트, 같은 문자셋으로 다시 빌드하거나 대상 V… | 항상 |
| `R-T0-HMI-VB6-OCX` | Visual Basic 6 시절의 ActiveX 컨트롤(MSComm, MSFlexGrid, MSChart,… | 설정 | 0 | 코드 그대로. 안내: 32비트 전용 컨트롤이다. 프로그램을 x86 로 유지해야 쓸 수 있고, 대상 PC 에 O… | 항상 |
| `R-T3-HMI-GLAUX` | GLAUX 사용(glaux.h). 새 Windows SDK 에 없다(C1083). 비트맵 읽기 등은 다른 … | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-HMI-NETDDE` | NetDDE 사용. Windows Vista 부터 없다. 다른 통신 방식(소켓, OPC 등)으로 바꿔야 한다 | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |
| `R-T3-HMI-VB6-OCX` | Visual Basic 6 시절의 ActiveX 컨트롤(MSComm, MSFlexGrid, MSChart,… | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 플랫폼=x64 |
| `R-T3-HMI-WINHELP` | WinHelp(.hlp) 도움말 호출. Windows Vista 부터 WinHlp32 가 기본으로 없다. … | 수동 | 0 | 코드 그대로. 수동 검토 목록 | 항상 |

### MFC (8)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T0-AFX-SECURE` | MFC 사용(보안 때문에 사용 중단된 MFC 함수의 경고 C4996. 예: CRichEditCtrl::Ge… | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_AFX_SECURE_NO_WARNINGS` | VS2005부터(원본이 그 뒤여도) |
| `R-T0-ATL-SECURE` | ATL 사용(보안 때문에 사용 중단된 ATL 함수의 경고 C4996) | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_ATL_SECURE_NO_WARNINGS` | VS2005부터(원본이 그 뒤여도) |
| `R-T1-MFC-ACTIVATEAPP` | OnActivateApp 의 둘째 인자 HTASK -> DWORD(VS2005 의 MFC 시그니처 변경, … | 자동(보류 있음) | 1 | `OnActivateApp(BOOL, HTASK)` → `(BOOL, DWORD)`. 확인 못 하면 보류 | VS2005부터(원본이 그 뒤여도) |
| `R-T1-MFC-NCHITTEST` | OnNcHitTest 의 반환형 UINT -> LRESULT(VS2005 의 MFC 시그니처 변경, C24… | 자동(보류 있음) | 1 | `afx_msg UINT OnNcHitTest(CPoint)` → `LRESULT`. MFC 클래스이고 선언·정의 짝이 맞을 때만(아니면 R-T3-MFC-SIG-CHECK 로 보류) | VS2005부터(원본이 그 뒤여도) |
| `R-T1-MFC-ONTIMER` | OnTimer 의 인자 UINT -> UINT_PTR(VS2005 의 MFC 시그니처 변경. x64 에서 … | 자동(보류 있음) | 1 | `OnTimer(UINT)` → `OnTimer(UINT_PTR)`(선언·정의 함께). static 함수는 제외, 확인 못 하면 보류 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-AFX-ENABLE3D` | CWinApp::Enable3dControls / Enable3dControlsStatic 호출(MFC 5… | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-MFC-ON-MESSAGE` | ON_MESSAGE 계열에 이은 처리 함수가 LRESULT f(WPARAM, LPARAM) 꼴이 아님(C2… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |
| `R-T3-MFC-SIG-CHECK` | MFC 처리 함수와 이름·인자가 같지만 MFC 클래스인지 확인하지 못해 고치지 않음(OnNcHitTest,… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2005부터(원본이 그 뒤여도) |

### Windows API (8)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T0-GETVERSIONEX` | GetVersion / GetVersionEx 의 사용 중단 경고(C4996) | 설정 | 4 | 코드 그대로. 안내: 이 경고를 끄는 정의가 없다(Windows SDK 의 __declspec(deprecat… | VS2013부터 |
| `R-T0-WINSOCK-DEPR` | 사용 중단된 Winsock 함수 사용(C4996) | 설정 | 4 | 코드 그대로. 설정 안내: 정의 `_WINSOCK_DEPRECATED_NO_WARNINGS` | VS2013부터 |
| `R-T2-WINABLE-H` | 없어진 헤더 winable.h 를 winuser.h 로(C1083) | 자동 | 1 | `#include <winable.h>` → `#include <winuser.h>` | VS2008부터 |
| `R-T2-WINVER-OLD` | WINVER / _WIN32_WINNT 값이 0x0501 미만(MFC, ATL 에서 C1189) | 자동(보류 있음) | 1 | `#define WINVER 0x0400` → `--to-os` 의 값(Windows 10: 0x0A00). **`--to-os` 가 없거나 값이 식이면 보류** | VS2010부터 |
| `R-T3-WINSOCK-REST` | 사용 중단된 Winsock 주소 변환 함수를 sLLM 의 판단으로(--compat-llm 3) | sLLM | 4 | sLLM 이 고침(도구 검사를 통과한 것만) | VS2013부터, --compat-llm>=3 |
| `R-T3-GETVERSIONEX` | GetVersion / GetVersionEx 사용(사용 중단. 돌려주는 버전이 실제와 다를 수 있음) | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2013부터 |
| `R-T3-WINSOCK-DEPR-W` | 사용 중단된 Winsock 함수(inet_addr, inet_ntoa 말고). 새 함수로 바꿀지 검토 | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2013부터 |
| `R-T3-WINSOCK-INET-W` | inet_addr / inet_ntoa 사용(--compat-llm 3 이면 sLLM 이 판단한다) | 수동 | 4 | 코드 그대로. 수동 검토 목록 | VS2013부터, --compat-llm<=2 |

### 빌드 오류 (1)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T3-BUILD-ERR` | 원본을 대상 컴파일러로 컴파일할 때 나는 오류 가운데 한 줄·한 함수 안에서 고칠 수 있는 것(형식 생략,… | sLLM | 1 | sLLM 이 고침(도구 검사를 통과한 것만) | VS2005부터(원본이 그 뒤여도), --compat-llm>=3, 컴파일 검사 가능 |

### 언어 준수성 (4)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T0-STRICT-STRINGS` | 문자열 리터럴을 const 가 아닌 char* 로 받음(준수 모드에서 C2440/C2664) | 설정 | 2 | 코드 그대로. 설정 안내: 옵션 `/Zc:strictStrings-` | 준수모드=on |
| `R-T1-LITERAL-SPACE` | 문자열 리터럴 뒤에 붙은 매크로 사이에 공백 삽입 | 자동(보류 있음) | 1 | `"abc"PFX` → `"abc" PFX`(문자열 뒤에 붙은 매크로). 사용자 정의 리터럴인지 확인 못 하면 보류 | VS2015부터 |
| `R-T3-STRICT-STRINGS-FIX` | (설정 대신 코드 수정 검토) 문자열 리터럴을 const 가 아닌 char* 로 받음(준수 모드에서 C24… | 수동 | 2 | 코드 그대로. 수동 검토 목록 | 준수모드=on |
| `R-T3-TRIGRAPH` | 3문자 조합(??= ??/ ??' ??( ??) ??! ??< ??> ??-)이 있음(VS2010 부터 기… | 수동 | 3 | 코드 그대로. 수동 검토 목록 | VS2010부터 |

### 전처리 (1)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T3-MSC-VER-BRANCH` | _MSC_VER 로 가르는 #if/#elif 의 결과가 원본과 대상 컴파일러에서 다름 | 수동 | 1 | 코드 그대로. 수동 검토 목록 | 항상 |

### 표준 라이브러리 (1)

| 규칙 | 찾는 것 | 처리 | 단계 | 코드에 하는 일 | 켜지는 조건 |
|---|---|---|---|---|---|
| `R-T3-CHECKED-FUNC` | 없어진 stdext::checked_*/unchecked_* 알고리즘(checked_copy 등) 사용(C… | 수동 | 1 | 코드 그대로. 수동 검토 목록 | VS2010부터 |

