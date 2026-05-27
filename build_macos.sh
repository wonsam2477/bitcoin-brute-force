#!/bin/bash

# macOS 빌드 스크립트
echo "🚀 macOS용 실행 파일 빌드를 시작합니다..."

# 가상환경 활성화 (필요한 경우)
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# macOS SSL 인증서 문제 해결
echo "🔧 SSL 인증서 설정을 확인합니다..."

# 1. Python 공식 인증서 설치 스크립트 실행 (설치된 경로에 따라 실행)
if [ -f "/Applications/Python 3.11/Install Certificates.command" ]; then
    echo "📜 시스템 인증서 설치 스크립트 실행 중..."
    sh "/Applications/Python 3.11/Install Certificates.command"
fi

# 2. certifi 라이브러리를 통해 인증서 경로 강제 지정
pip install certifi
export SSL_CERT_FILE=$(python3 -c "import certifi; print(certifi.where())")
export REQUESTS_CA_BUNDLE=$SSL_CERT_FILE

# 필요한 라이브러리 설치 확인
pip install -r requirements.txt

# Flet 패키징 실행
# --name: 실행 파일 이름
# --onefile: 하나의 파일로 병합 (기본값)
# --icon: 앱 아이콘 지정
if flet pack main.py --name "BitcoinPuzzleSolver" --icon "resources/icon.png"; then
    echo "🧹 임시 파일을 정리 중입니다..."
    rm -f *.spec
    rm -rf generated-*
    echo "✅ 빌드가 완료되었습니다. 'dist' 폴더를 확인하세요."
else
    echo "❌ 빌드에 실패했습니다. 위의 오류 메시지를 확인해 주세요."
    exit 1
fi
