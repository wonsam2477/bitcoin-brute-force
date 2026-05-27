@echo off
echo 🚀 Windows용 실행 파일 빌드를 시작합니다...

:: 가상환경 활성화 (필요한 경우)
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)

:: 필요한 라이브러리 설치 확인
pip install -r requirements.txt

:: Flet 패키징 실행
:: --name: 실행 파일 이름
:: --icon: 앱 아이콘 지정
flet pack main.py --name "BitcoinPuzzleSolver" --icon "resources/icon.png"

if %ERRORLEVEL% EQU 0 (
    echo 🧹 임시 파일을 정리 중입니다...
    del /q *.spec
    for /d %%i in (generated-*) do rd /s /q "%%i"
    echo ✅ 빌드가 완료되었습니다. 'dist' 폴더를 확인하세요.
) else (
    echo ❌ 빌드에 실패했습니다. 위의 오류 메시지를 확인해 주세요.
)
pause
