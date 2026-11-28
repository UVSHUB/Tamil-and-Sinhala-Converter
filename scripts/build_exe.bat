@echo off
cd /d "%~dp0.."
echo === Building SinTam.exe ===

if not exist ".venv\Scripts\python.exe" (
  echo Create .venv first: python -m venv .venv
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -m pip install -q -r requirements.txt pyinstaller
if errorlevel 1 (
  echo pip install failed
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean scripts\SinTam.spec
if errorlevel 1 (
  echo Build failed
  pause
  exit /b 1
)

if not exist "dist\handoff" mkdir "dist\handoff"
copy /Y "dist\SinTam.exe" "dist\handoff\SinTam.exe" >nul
copy /Y ".env.example" "dist\handoff\.env.example" >nul
if exist ".env" (
  echo NOTE: .env was NOT copied. Create .env next to SinTam.exe before handing off.
)

echo.
echo Done.
echo Hand this folder over:  dist\handoff\
echo   SinTam.exe
echo   .env.example  ^(rename to .env and fill GEMINI_API_KEY + CALL_ENGINE_TOKEN^)
echo.
pause
