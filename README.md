# Bitcoin Brute Force Puzzle Solver (GUI)

현대적인 GUI 기반의 비트코인 퍼즐 해독기입니다.
이 툴은 [Bitcoin Puzzle Transaction](https://privatekeys.pw/puzzles/bitcoin-puzzle-tx?table=0&status=unsolved)에서 제공하는 퍼즐들을 풀기 위해 설계되었습니다.

## 주요 기능
- **GUI 지원**: Flet을 이용한 크로스플랫폼 인터페이스
- **범위 설정**: Start Key, End Key를 16진수로 직접 지정 가능
- **멀티프로세싱**: CPU 코어 수에 따른 병렬 연산 처리
- **연산 제어**: 시작, 일시정지, 재개, 중단 기능
- **결과 저장**: 발견 시 `result.json`으로 자동 저장

## 실행 방법
### 1. 환경 설정
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 프로그램 실행
```bash
python main.py
```

## 실행 파일(Binary) 빌드 방법
각 환경에 맞는 빌드 스크립트를 실행하여 `dist` 폴더에 단일 실행 파일을 생성할 수 있습니다.

### macOS
```bash
chmod +x build_macos.sh
./build_macos.sh
```

### Windows
`build_windows.bat` 파일을 더블 클릭하거나 터미널에서 실행합니다.

---
**주의**: 이 프로그램은 교육 및 연구 목적으로 작성되었습니다. 실제 비트코인 해독에는 천문학적인 시간이 소요될 수 있습니다.
