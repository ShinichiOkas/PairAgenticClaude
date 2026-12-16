@echo off
setlocal
:: Installs Pair Agent into %USERPROFILE%\.claude and %USERPROFILE%\.gemini. See tools\install_home.py --help
set "PYTHONUTF8=1"
set "PY="
python -c "import sys" >nul 2>&1 && set "PY=python"
if not defined PY py -3 -c "import sys" >nul 2>&1 && set "PY=py -3"
if not defined PY (
    echo [pair-agent] ERROR: python not found. Nothing was installed.
    exit /b 1
)
%PY% "%~dp0tools\install_home.py" %*
exit /b %ERRORLEVEL%
