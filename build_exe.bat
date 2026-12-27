@echo off
rem Turns the source code into SlingshotSmash.exe. Close the game first.
cd /d "%~dp0"
call tools\setup_env.bat || goto failed
set "WORK=%LOCALAPPDATA%\SlingshotSmash\build"
"%PY%" -m PyInstaller --noconfirm --log-level WARN --onefile --windowed --name SlingshotSmash ^
  --icon "%CD%\icon.ico" --distpath "%CD%" --workpath "%WORK%" --specpath "%WORK%" ^
  --exclude-module numpy --exclude-module tkinter main.py
if errorlevel 1 goto failed
echo.
echo Done: SlingshotSmash.exe is ready.
if not "%1"=="nopause" pause
exit /b 0
:failed
echo.
echo The exe was NOT built. Read the message above.
if not "%1"=="nopause" pause
exit /b 1
