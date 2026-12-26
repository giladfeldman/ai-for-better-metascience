@echo off
rem Hackathon guide launcher for Windows (hackathon-builder engine). One file serves START and AUTOPILOT:
rem a copy whose name contains AUTOPILOT starts the guide in autopilot mode. Never edit inside a kit.
setlocal DisableDelayedExpansion
chcp 65001 >nul 2>&1
cd /d "%~dp0"
set "EXTRA="
echo %~n0 | find /i "AUTOPILOT" >nul && set "EXTRA=--autopilot"

if not exist "%~dp0lib\start.py" (
  echo.
  echo   This window was started from inside the zip file, so the other files are missing.
  echo   Close it, right-click the zip, choose "Extract All...", open the new folder,
  echo   and double-click this file there.
  echo.
  pause
  exit /b 2
)

set "UV="
for /f "delims=" %%U in ('where uv 2^>nul') do if not defined UV set "UV=%%U"
if not defined UV if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV=%USERPROFILE%\.local\bin\uv.exe"
if not defined UV if exist "%USERPROFILE%\.cargo\bin\uv.exe" set "UV=%USERPROFILE%\.cargo\bin\uv.exe"

if defined UV (
  "%UV%" run --no-project --python 3.13 python "%~dp0lib\start.py" %EXTRA% %*
  goto :done
)

rem No uv: try a real Python (the Microsoft Store stub fails the version test)
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
if not errorlevel 1 (
  py -3 "%~dp0lib\start.py" %EXTRA% %*
  goto :done
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
if not errorlevel 1 (
  python "%~dp0lib\start.py" %EXTRA% %*
  goto :done
)
echo.
echo   The course AI pack is not installed on this computer (no uv and no Python found).
echo   Install it first (see the email from your teacher), then double-click this file again.
echo.

:done
echo.
pause
