@echo off
setlocal
cd /d "%~dp0"
if not exist "intern\runtime\python.exe" (
  echo De meegeleverde Python-runtime ontbreekt in intern\runtime\.
  pause
  exit /b 1
)
"intern\runtime\python.exe" "intern\hoofdprogramma.py"
set "PTP_EXIT=%ERRORLEVEL%"
if not "%PTP_EXIT%"=="0" (
  echo.
  echo Portable Terminal Platform is afgesloten met foutcode %PTP_EXIT%.
  pause
)
exit /b %PTP_EXIT%
