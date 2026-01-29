@echo off
cd /d "%~dp0"
echo Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo Failed to install. Make sure Python is installed and "Add to PATH" was checked.
    pause
    exit /b 1
)
echo.
echo Starting server at http://localhost:5000
echo Press Ctrl+C to stop.
python app.py
pause
