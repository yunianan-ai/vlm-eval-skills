@echo off
setlocal
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul
if not errorlevel 1 goto run
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>nul
if errorlevel 1 goto missing
py -3 "%~dp0install.py" %*
exit /b %errorlevel%
:run
python "%~dp0install.py" %*
exit /b %errorlevel%
:missing
echo Please install Python 3.9+ and reopen the terminal. 1>&2
exit /b 1
