@echo off
echo 🚀 Windows용 실행 파일 빌드를 시작합니다...

:: 가상환경 활성화 (필요한 경우)
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)

:: 필요한 라이브러리 설치 확인
pip install flet pyinstaller ecdsa

:: Flet 패키징 실행
:: --name: 실행 파일 이름
:: --icon: 앱 아이콘 지정
flet pack main.py --name "BitcoinPuzzleSolver" --icon "resources/icon.png"

echo ✅ 빌드가 완료되었습니다. 'dist' 폴더를 확인하세요.
pause
