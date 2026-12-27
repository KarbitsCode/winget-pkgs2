@echo off
setlocal

if "%~1"=="" (
  echo Usage: %~nx0 ^<version^>
  echo Example: %~nx0 1.66.0.0
  exit /b 1
)

set "VERSION=%~1"

for /f "usebackq delims=" %%A in (`
  komac show winaero.tweaker ^| powershell -NoLogo -Command ^
    "$input = $input | Out-String;" ^
    "$iturl = @([regex]::Matches($input, 'InstallerUrl:\s*(\S+)') | ForEach-Object { $_.Groups[1].Value } | Select-Object -Unique);" ^
    "if ($iturl) { Write-Output ('URL=' + $iturl) }" 2^>con
`) do set "%%A"

komac update winaero.tweaker ^
  --exit ^
  --output . ^
  --skip-pr-check ^
  --version %VERSION% ^
  --urls ^
    "%URL%|x86" ^
    "%URL%|x64"
