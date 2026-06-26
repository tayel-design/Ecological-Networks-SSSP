@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 goto :error
python src\ecological_project.py
if errorlevel 1 goto :error
echo.
echo Finished. Open the results folder to see CSV files, plots, and videos.
pause
exit /b 0
:error
echo.
echo The project stopped because of an error. Read the message above.
pause
exit /b 1
