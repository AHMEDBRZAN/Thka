@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% -c "import sys; sys.exit(sys.version_info < (3,10))" || (echo Install Python 3.10+ from python.org and tick Add to PATH & pause & exit /b 1)
where ffmpeg >nul 2>nul || (echo Installing ffmpeg... & winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements & echo Close this window and run run.bat again. & pause & exit /b 1)
if not exist .venv\Scripts\python.exe %PY% -m venv .venv
if not exist .venv\ok.txt (
  .venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || (pause & exit /b 1)
  .venv\Scripts\python -m studio setup
  echo ok> .venv\ok.txt
)
.venv\Scripts\python -m studio serve
pause
