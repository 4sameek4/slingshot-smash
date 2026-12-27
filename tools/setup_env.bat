@echo off
rem Creates a private Python environment with the needed libraries (first time only).
set "VENV=%LOCALAPPDATA%\SlingshotSmash\build-venv"
set "PY=%VENV%\Scripts\python.exe"
if exist "%PY%" goto install
echo Setting up, this takes a minute the first time...
py -3.11 -m venv "%VENV%" 2>nul || py -3.12 -m venv "%VENV%" 2>nul || python -m venv "%VENV%"
if errorlevel 1 goto failed
:install
"%PY%" -c "import pygame, pymunk, PyInstaller" >nul 2>nul && exit /b 0
"%PY%" -m pip install --disable-pip-version-check -r "%~dp0..\requirements.txt"
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo Setup failed. You need Python 3.11 or 3.12 from python.org, and internet for this first step.
exit /b 1
