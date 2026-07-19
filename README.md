# KDE - Knowledge Discovery Engine

매일 당신만을 위한 지식을 발견합니다.

## 🚀 빠른 시작

### 1. Deepseek API 키 설정

```bash
cp backend/.env.example backend/.env
# backend/.env 파일을 열어 DEEPSEEK_API_KEY 값을 입력하세요
```

### 2. 시스템 시작

```bash
chmod +x start.sh
./start.sh
```

브라우저에서 http://localhost:5173 접속

### 3. 첫 피드 생성

대시보드 오른쪽 상단의 **"새로 수집"** 버튼을 클릭하면 파이프라인이 실행됩니다.
약 2~5분 후 페이지를 새로고침하면 오늘의 Discovery Feed가 나타납니다.

---

## 🏗️ 아키텍처

```
External Sources → Collector → Normalizer → AI Pipeline
                                                ↓
                              Export ← Renderer ← KDF Generator ← Discovery Engine
```

## 📁 프로젝트 구조

```
KDE/
├── backend/
│   ├── collector/      # 정보 수집
│   ├── normalizer/     # 데이터 정규화
│   ├── ai/             # AI 분석 파이프라인
│   ├── discovery/      # 디스커버리 엔진
│   ├── generator/      # KDF 생성
│   ├── learning/       # 학습 신호
│   ├── export/         # 내보내기
│   ├── registry/       # 소스 관리
│   ├── database/       # DB 모델
│   ├── main.py         # FastAPI 앱
│   └── pipeline_runner.py  # 파이프라인 실행기
├── frontend/
│   └── src/
│       ├── components/ # UI 컴포넌트
│       ├── hooks/      # React 훅
│       └── utils/      # 유틸리티
└── start.sh            # 통합 시작 스크립트
```

## ⚙️ AI 설정

`backend/.env`:

```
DEEPSEEK_API_KEY=your_key_here
DEEPSEEK_MODEL=deepseek-chat

# Ollama 로컬 폴백 (선택사항)
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=deepseek-r1:7b
```

## 🔧 수동 실행

```bash
# 백엔드만
cd backend && source venv/bin/activate && python main.py

# 파이프라인 직접 실행
cd backend && source venv/bin/activate && python pipeline_runner.py

# 프론트엔드만
cd frontend && npm run dev
```
