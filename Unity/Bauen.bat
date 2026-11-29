@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Bau-Sandbox bauen
rem Baut die Unity-PC-Version (HDRP) automatisch und startet sie danach.
set "ROOT=%~dp0"
set "PROJ=%ROOT%BauSandbox-PC"
set "UNITY="
for /d %%D in ("%ProgramFiles%\Unity\Hub\Editor\6000.0.*") do if exist "%%D\Editor\Unity.exe" set "UNITY=%%D\Editor\Unity.exe"
if not defined UNITY for /d %%D in ("%ProgramFiles%\Unity\Hub\Editor\6000.*") do if exist "%%D\Editor\Unity.exe" set "UNITY=%%D\Editor\Unity.exe"
if not defined UNITY (
  echo.
  echo Unity 6 wurde nicht gefunden.
  echo Bitte in Unity Hub unter "Installationen" -^> "Editor installieren" Unity 6 LTS ^(6000.0.x^) installieren.
  echo.
  pause
  exit /b 1
)
echo.
echo Gefunden: !UNITY!
rem HDRP-Version an die installierte Unity-Version anpassen (HDRP ist fest in den Editor eingebaut)
for %%I in ("!UNITY!") do set "UDIR=%%~dpI"
set "HDRPJSON=!UDIR!Data\Resources\PackageManager\BuiltInPackages\com.unity.render-pipelines.high-definition\package.json"
if exist "!HDRPJSON!" (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$v=(Get-Content -Raw -LiteralPath '!HDRPJSON!' | ConvertFrom-Json).version; $m='%PROJ%\Packages\manifest.json'; $j=Get-Content -Raw -LiteralPath $m | ConvertFrom-Json; $j.dependencies.'com.unity.render-pipelines.high-definition'=$v; [IO.File]::WriteAllText($m, ($j | ConvertTo-Json -Depth 5)); Write-Host ('HDRP-Version: ' + $v)"
)
echo Baue die Bau-Sandbox ^(beim ersten Mal 20-60 Minuten, Unity uebersetzt alle HDRP-Shader^) ...
echo Fortschritt steht in: %ROOT%build.log
echo.
"!UNITY!" -batchmode -quit -projectPath "%PROJ%" -executeMethod PcSetup.BuildWindows -logFile "%ROOT%build.log"
if errorlevel 1 (
  echo.
  echo Beim Bauen ist ein Fehler aufgetreten. Bitte die Datei build.log an Claude schicken.
  pause
  exit /b 1
)
if not exist "%PROJ%\Builds\Windows\Bau-Sandbox.exe" (
  echo.
  echo Das Spiel wurde nicht erzeugt. Bitte die Datei build.log an Claude schicken.
  pause
  exit /b 1
)
echo.
echo Fertig! Das Spiel liegt in: %PROJ%\Builds\Windows\Bau-Sandbox.exe
start "" "%PROJ%\Builds\Windows\Bau-Sandbox.exe"
exit /b 0
