<#
.SYNOPSIS
  JSON 옵션 파일(옵션: 값)을 읽어 vupdate run 을 실행한다(0.14.6).
.DESCRIPTION
  -Options 의 JSON 을 읽어 run 의 명령줄로 바꾼 뒤 같은 폴더의 vupdate.exe(없으면 python vupdate.py)를 부른다.
  - 줄 전체가 // 로 시작하는 줄은 설명으로 보고 뺀다(run_options.example.jsonc). 값 뒤의 // 설명은 쓰지 않는다.
  - 키는 옵션 이름에서 -- 를 뗀 것이다(예: "from-vs"). "_" 로 시작하는 키는 설명이라 건너뛴다.
  - null 과 "" 는 주지 않은 것이다. 켬/끔 옵션(verbose, dry-run, no-compile, no-llm)은 true 면 붙이고 false 면 뺀다.
    그 밖의 true/false 는 "true"/"false" 로 넘긴다(post-check, force-fix).
  - 배열은 같은 옵션을 여러 번 준다(ask, only, exclude, disable-rule).
  - console-encoding, verbose 는 run 앞에 둔다.
  실행이 끝나면 실행 폴더의 out\run_options.json 에 이번 실행의 옵션 전체가 남는다. 그 파일을 -Options 로 주면 같은 옵션으로 다시 돈다.
  모든 옵션과 설명: vupdate.exe options-example (run_options.example.jsonc, run_options.min.json 을 만든다)
  종료 코드는 vupdate 의 것을 그대로 돌려준다(0 완료 / 1 수동 검토 있음 / 2 단계 실패 / 3 입력 오류 / 4 보내지 못한 작업 남음).
.EXAMPLE
  .\Invoke-VupdateJson.ps1 -Options .\config\run_options.min.json
.EXAMPLE
  .\Invoke-VupdateJson.ps1 -Options D:\work\runs\PKG_A\20261130_101500\out\run_options.json -Show
  (명령줄만 보여 주고 실행하지 않는다)
#>
param(
    [Parameter(Mandatory = $true)][string]$Options,
    [switch]$Show
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$exe = Join-Path $here "vupdate.exe"
$py = Join-Path $here "vupdate.py"
$Flags = @("verbose", "dry-run", "no-compile", "no-llm")
$Top = @("console-encoding", "verbose")

if (-not (Test-Path $Options)) { Write-Host "오류: 옵션 파일이 없습니다: $Options"; exit 3 }
$raw = Get-Content -Path $Options -Raw -Encoding UTF8
$lines = $raw -split "`r?`n" | Where-Object { $_ -notmatch '^\s*//' }
try {
    $obj = ($lines -join "`n") | ConvertFrom-Json
} catch {
    Write-Host "오류: 옵션 파일을 JSON 으로 읽지 못했습니다: $($_.Exception.Message)"
    exit 3
}

$pre = @()
$run = @()
foreach ($p in $obj.PSObject.Properties) {
    $k = $p.Name
    $v = $p.Value
    if ($k.StartsWith("_") -or $null -eq $v) { continue }
    $opt = "--" + $k
    $dst = if ($Top -contains $k) { [ref]$pre } else { [ref]$run }
    if ($Flags -contains $k) {
        if ($v -eq $true -or "$v" -eq "true") { $dst.Value += $opt }
        continue
    }
    if ($v -is [System.Array]) {
        foreach ($x in $v) { if ($null -ne $x -and "$x" -ne "") { $dst.Value += @($opt, "$x") } }
        continue
    }
    if ($v -is [bool]) { $v = if ($v) { "true" } else { "false" } }
    if ("$v" -eq "") { continue }
    $dst.Value += @($opt, "$v")
}
$a = $pre + @("run") + $run

if ($Show) {
    Write-Host ("vupdate " + (($a | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } }) -join " "))
    exit 0
}
if (Test-Path $exe) {
    & $exe @a
} elseif (Test-Path $py) {
    & python $py @a
} else {
    Write-Host "오류: vupdate.exe 또는 vupdate.py 가 이 스크립트와 같은 폴더에 없습니다."
    exit 3
}
exit $LASTEXITCODE
