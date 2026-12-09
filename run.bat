@echo off
cd /d "%~dp0"
if not exist "cli.py" (
  echo.
  echo ERROR: cli.py is not in this folder.
  echo Right-click the ZIP, Extract All, then run from the extracted folder.
  echo.
  pause
  exit /b 1
)
where python >nul 2>nul
if %errorlevel%==0 (
  python cli.py
) else (
  where py >nul 2>nul
  if %errorlevel%==0 (
    py cli.py
  ) else (
    echo Python 3 is not installed or not in PATH.
    echo Install from https://www.python.org/downloads/ and tick "Add Python to PATH".
  )
)
echo.
pause
