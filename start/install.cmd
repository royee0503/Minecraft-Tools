@echo off
rem Windows double-click entry point. Keep this file ASCII only.
setlocal
set "CHECK=import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"
set "PY="
py -3 -c "%CHECK%" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "%CHECK%" >nul 2>&1 && set "PY=python"
if not defined PY goto nopython

rem One parsed block: cmd does not ask "Terminate batch job?" after Ctrl+C,
rem and the window stays open while you read the result.
(
%PY% "%~dp0quick_install.py"
echo.
pause
call exit /b %%ERRORLEVEL%%
)

:nopython
chcp 65001 >nul
type "%~dp0no_python.txt"
echo.
pause
exit /b 1
