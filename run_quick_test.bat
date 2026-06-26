@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 goto :error
python src\ecological_project.py --skip-videos
if errorlevel 1 goto :error
echo.
echo Quick test finished. Open results\summary and results\images.
pause
exit /b 0
:error
echo.
echo The quick test stopped because of an error. Read the message above.
pause
exit /b 1
