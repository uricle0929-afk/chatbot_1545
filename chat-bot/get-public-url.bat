@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo ========================================
echo   공개 웹서버 주소 생성 중...
echo ========================================
echo.

:: Node.js 필요 (npx)
where npx >nul 2>&1
if %errorlevel% neq 0 (
  echo [오류] 이 기능은 Node.js 가 필요합니다.
  echo   설치: https://nodejs.org
  echo   설치 후 터미널을 다시 열고 이 파일을 실행하세요.
  echo.
  pause
  exit /b 1
)

set "PORT=8080"

:: 1. 백그라운드로 정적 서버 시작
echo [1/2] 로컬 서버 시작 (포트 %PORT%)...
start /B npx --yes serve -l %PORT% -s >nul 2>&1

:: 2. 서버가 뜰 때까지 대기
timeout /t 3 /nobreak >nul

:: 3. 터널로 공개 URL 생성
echo [2/2] 공개 주소 생성 중...
echo.
echo ========================================
echo   아래 주소로 어디서든 접속할 수 있습니다.
echo ========================================
echo.

npx --yes localtunnel --port %PORT%

echo.
pause
