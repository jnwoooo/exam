<#
.SYNOPSIS
  C++ 버전 업데이트 대응 자동화의 단일 진입 명령.
.DESCRIPTION
  같은 폴더의 vupdate.exe (없으면 python vupdate.py) 를 호출한다.
  처리는 전부 vupdate 가 한다. 이 스크립트는 인자를 넘기고 종료 코드를 돌려줄 뿐이다.
  종료 코드: 0 완료(사람이 확인할 것 없음) / 1 완료(확인 필요: 수동 검토, 적용했지만 확인할 수정, 컴파일 검사 미수행, 고치지 않은 쓰이는 백업 이름 파일)
             2 단계 실패 / 3 입력 오류
             4 sLLM 의 답을 받지 못한 작업이 남음(서버가 계속 바쁨, 0.22.1 부터 호출 실패: 서버 오류·연결 끊김). 서버를 확인하고 out\retry_list.md 에서 골라 -Retry 로 보낸다
             5 설정(config\include_dirs.json) 검토 후 재실행(0.22.0 의 --compile-check. 이 스크립트에는 그 매개변수가 없다: Invoke-VupdateJson.ps1 이나 vupdate 를 직접 쓴다)

  sLLM(또는 중계 서버) 주소는 이 스크립트에 적지 않는다. 다음 순서로 정해진다.
    1) -LlmEndpoint  2) 환경변수 VUPDATE_LLM_ENDPOINT  3) config\server.json 의 llm.endpoint
  서버 점검(llmcheck)은 vupdate 를 직접 부른다. 예: vupdate.exe llmcheck
  Visual Studio 자동 탐지가 틀리면 -VsPath 또는 환경변수 VUPDATE_VS_PATH 로 설치 폴더를 지정한다.
  Windows SDK 는 -SdkPath 또는 환경변수 VUPDATE_SDK_PATH 로 지정한다(예: C:\Program Files (x86)\Windows Kits\10).
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Package D:\src\PKG_A -FromVs 2008 -ToVs 2022
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Package D:\src\PKG_A -FromVs 2015 -ToVs 2022 -Platform x64 -Only "Src/Net/*" -NoLlm
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Package D:\src\PKG_A -FromVs 2008 -ToVs 2022 -FromOs "Windows 7" -ToOs "Windows 11" -FromDb "Oracle 11g" -ToDb "Oracle 19c"
  (OS 와 DB 의 원본/대상. 선택이다. sLLM 요청의 [환경]과 보고서에 들어가고, 낮은 WINVER 를 대상 OS 의 값으로 올린다)
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Package D:\src\PKG_A -FromVs 2008 -ToVs 2022 -FromDb 2008 -ToDb 2025 -CompatLlm 3
  (SQL Server 판의 규칙. 처리 깊이는 -CompatLlm 을 따른다: 1 설정·수동 목록, 2 기계적 변환, 3 남은 것을 sLLM 에. 옵션 전체를 JSON 으로 주려면 Invoke-VupdateJson.ps1)
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Retry D:\vupdate\out\PKG_A\20261124_101500
  (끝난 실행 폴더를 준다. 결과는 늘 도구 폴더의 out\<패키지 이름>\<시각> 에 생긴다. 패키지와 옵션은 그 폴더의 run.json 에서 읽고,
   out\retry_list.md 에서 '- 다시: 예'로 고른 실패 주제만 sLLM 에 다시 묻는다. 결과는 새 폴더 20261124_101500_r1)
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Package D:\src\PKG_A -FromVs 2008 -ToVs 2022 -CompatLlm 3 -FixLevel 1
  (수정 단계. 3(기본) 적극 / 2 보수에 가깝게 / 1 완전 보수)
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Package D:\src\PKG_A -FromVs 2017 -ToVs 2022 -FromCpp c++17 -ToCpp c++20
  (VS 는 컴파일러 제품, Cpp 는 그 컴파일러로 빌드할 언어의 판이다. 원본이 이미 c++17 이면 c++17 규칙은 끈다)
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Package D:\src\PKG_A -FromVs 2008 -ToVs 2022 -Ask "WriteLog 호출에 줄 번호 인자를 추가하고 g_data 배열을 구조체로 바꾼다"
  (요청문. 형식 없이 글로 적는다. sLLM 이 의도별로 나누고 도구가 대상을 찾아 수정 요청을 보낸다. 결과는 out\ask_plan.json)
.EXAMPLE
  .\Invoke-VersionUpdate.ps1 -Package D:\src\PKG_A -FromVs 2008 -ToVs 2022 -CompatLlm 3
  (환경 호환성 항목의 처리 깊이. 1: 기계적 변경만(기본), 2: 1 + 선언을 읽어 판정하는 기계적 변환(지역 배열에 쓰는 보안 CRT 호출),
   3: 2 + 기계적 변경 뒤에 남은 것을 sLLM 에. 옵션별 사용 예는 vupdate examples)
#>
param(
    [string]$Package,
    [string]$FromVs,
    [string]$ToVs,
    [string]$ToCpp,
    [string]$FromCpp,
    [string]$Platform,
    [string]$Conformance,
    [ValidateSet('suppress', 'build', 'warn', 'all')]
    [string]$Scope,
    [string]$FromOs,
    [string]$ToOs,
    [string]$FromDb,
    [string]$ToDb,
    [string]$Request,
    [string[]]$Ask,
    # (기능보류:1130) [string]$Exceptions,
    # (기능보류:1130) [string[]]$DisableRule,
    [string[]]$Only,
    [string]$AskMatch,
    [ValidateSet('1', '2', '3')]
    [string]$FixLevel,
    [ValidateSet('false', 'true')]
    [string]$PostCheck,
    [string]$LlmEndpoint,
    [int]$MaxParallel = 0,
    [string]$VsPath,
    [string]$SdkPath,
    [string]$Retry,
    [switch]$DryRun,
    [switch]$NoCompile,
    [switch]$NoLlm,
    [int]$CompatLlm = 0
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$exe = Join-Path $here "vupdate.exe"
$py = Join-Path $here "vupdate.py"

$a = @("--console-encoding", "utf-8", "run")
if ($Retry) {
    $a += @("--retry", $Retry)
} else {
    if (-not $Package) { Write-Host "오류: -Package 로 대상 패키지 폴더를 지정하세요."; exit 3 }
    $a += @("--package", $Package)
}
if ($Ask)     { foreach ($x in $Ask) { $a += @("--ask", $x) } }
# (기능보류:1130) if ($Exceptions)  { $a += @("--exceptions", $Exceptions) }
# (기능보류:1130) if ($DisableRule) { $a += @("--disable-rule", ($DisableRule -join ",")) }
if ($FromVs)      { $a += @("--from-vs", $FromVs) }
if ($ToVs)        { $a += @("--to-vs", $ToVs) }
if ($ToCpp)       { $a += @("--to-cpp", $ToCpp) }
if ($FromCpp)     { $a += @("--from-cpp", $FromCpp) }
if ($Platform)    { $a += @("--platform", $Platform) }
if ($Conformance) { $a += @("--conformance", $Conformance) }
if ($Scope)       { $a += @("--scope", $Scope) }
if ($FromOs)      { $a += @("--from-os", $FromOs) }
if ($ToOs)        { $a += @("--to-os", $ToOs) }
if ($FromDb)      { $a += @("--from-db", $FromDb) }
if ($ToDb)        { $a += @("--to-db", $ToDb) }
if ($Request)     { $a += @("--request", $Request) }
foreach ($p in $Only)    { if ($p) { $a += @("--only", $p) } }
if ($AskMatch)    { $a += @("--ask-match", $AskMatch) }
if ($FixLevel)    { $a += @("--fix-level", $FixLevel) }
if ($PostCheck)   { $a += @("--post-check", $PostCheck) }
if ($LlmEndpoint) { $a += @("--llm-endpoint", $LlmEndpoint) }
if ($MaxParallel -gt 0) { $a += @("--max-parallel", "$MaxParallel") }
if ($VsPath)      { $a += @("--vs-path", $VsPath) }
if ($SdkPath)     { $a += @("--sdk-path", $SdkPath) }
if ($DryRun)      { $a += "--dry-run" }
if ($NoCompile)   { $a += "--no-compile" }
if ($NoLlm)       { $a += "--no-llm" }
if ($CompatLlm -ne 0) { $a += @("--compat-llm", "$CompatLlm") }

if (Test-Path $exe) {
    & $exe @a
} elseif (Test-Path $py) {
    & python $py @a
} else {
    Write-Host "오류: vupdate.exe 또는 vupdate.py 가 이 스크립트와 같은 폴더에 없습니다."
    exit 3
}
exit $LASTEXITCODE
