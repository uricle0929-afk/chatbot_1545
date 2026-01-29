@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "URL=http://localhost:8080"
echo.
echo ========================================
echo   뉴스 요약 챗봇 - 웹서버
echo ========================================
echo   웹서버 주소: %URL%
echo ========================================
echo   브라우저에서 위 주소를 열어주세요.
echo   종료하려면 Ctrl+C 를 누르세요.
echo ========================================
echo.
start "" "%URL%"

:: Python 있으면 Python HTTP 서버 사용
python -m http.server 8080 2>nul
if %errorlevel% equ 0 goto :eof

py -m http.server 8080 2>nul
if %errorlevel% equ 0 goto :eof

:: Node.js (npx serve) 시도
where npx >nul 2>&1
if %errorlevel% equ 0 (
  start "" "%URL%"
  npx --yes serve -l 8080
  goto :eof
)

echo [오류] Python 또는 Node.js 가 필요합니다.
echo.
echo - Python: https://www.python.org/downloads/
echo - 또는 index.html 을 더블클릭해 브라우저에서 직접 열 수 있습니다.
echo.
pause
exit /b 1
