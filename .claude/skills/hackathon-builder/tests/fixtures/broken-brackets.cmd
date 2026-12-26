@echo off
rem Demo Studio launcher for Windows. Double-click it. Needs uv (part of the course AI pack).
rem The packages go to %LOCALAPPDATA%\DemoStudio, never next to this file: a Dropbox or OneDrive folder
rem would sync thousands of package files and make the first start very slow.
setlocal DisableDelayedExpansion
chcp 65001 >nul 2>&1
cd /d "%~dp0"

if not exist "%~dp0studio\launch.py" (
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
if not defined UV (
  echo.
  echo   The course AI pack is not installed on this computer (uv not found).
  echo   Install it first (see the email from your teacher), then double-click this file again.
  echo.
  pause
  exit /b 2
)

set "UV_PROJECT_ENVIRONMENT=%LOCALAPPDATA%\DemoStudio\venv"
"%UV%" run --project "%~dp0studio" --python 3.12 python "%~dp0studio\launch.py"
echo.
pause
