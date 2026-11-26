@echo off
setlocal EnableExtensions

set "DIR=%~dp0..\data\entry\realtime"
set "REALTIME_DIR=%DIR%"
set "TARGET="

for /f "delims=" %%F in ('powershell -NoProfile -Command "$d=Get-Date; while ($d -ge [datetime]'1900-01-01') { $p=Join-Path $env:REALTIME_DIR ('rt_{0:yyyy-MM-dd}.txt' -f $d); if (Test-Path -LiteralPath $p -PathType Leaf) { Write-Output $p; break }; $d=$d.AddDays(-1) }"') do set "TARGET=%%F"

if not defined TARGET (
    echo [ERROR] No realtime file found for today or any earlier date under "%DIR%" 1>&2
    exit /b 1
)

rem 记录当前代码页，方便 type 后还原
set "OLDCP="
for /f "tokens=2 delims=:" %%C in ('chcp') do set "OLDCP=%%C"
set "OLDCP=%OLDCP: =%"

rem realtime 文件使用 GBK 编码
chcp 936 >nul
type "%TARGET%"

rem 还原代码页（避免影响你当前 cmd 会话后续命令）
if defined OLDCP chcp %OLDCP% >nul
exit /b 0