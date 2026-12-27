@echo off
rem Runs the game straight from the source code - use this while you are editing.
cd /d "%~dp0"
call tools\setup_env.bat || goto end
"%PY%" main.py
if not errorlevel 1 exit /b 0
:end
pause
exit /b 1
