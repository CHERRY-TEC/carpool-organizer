@echo off
cd /d "%~dp0"
echo ============================================================
echo   RideTogether - setup check for a new laptop
echo ============================================================
echo.
where python >nul 2>nul
if %errorlevel%==0 (
  echo [OK] python found:
  python --version
  goto OPEN
)
where py >nul 2>nul
if %errorlevel%==0 (
  echo [OK] py launcher found:
  py --version
  goto OPEN
)
echo [PROBLEM] Python 3 is NOT installed on this laptop.
echo.
echo   Fix: go to https://www.python.org/downloads/
echo   download Python 3, run the installer,
echo   TICK the box "Add Python to PATH", click Install Now.
echo   Then restart this file.
echo.
pause
exit /b 1

:OPEN
echo.
echo [OK] Opening the VS Code workspace...
where code >nul 2>nul
if %errorlevel%==0 (
  code carpool.code-workspace
) else (
  echo VS Code is not in PATH. Open VS Code manually, then File - Open File - carpool.code-workspace
)
echo.
echo In VS Code, if a popup appears, click Yes / Trust / Allow.
echo Then in the terminal type: 10  and press Enter, then 5.
echo.
pause
