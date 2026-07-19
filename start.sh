#!/bin/bash
# KDE 전체 시스템 시작 스크립트

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=================================================="
echo "  KDE - Knowledge Discovery Engine"
echo "=================================================="

# ── Backend ────────────────────────────────────────
echo ""
echo "[1/3] 백엔드 서버 시작..."
cd "$PROJECT_ROOT/backend"

# .env 파일이 없으면 예시에서 복사
if [ ! -f ".env" ]; then
  echo "⚠  .env 파일이 없습니다. .env.example에서 복사합니다."
  cp .env.example .env
  echo "   ▶ backend/.env 파일에 DEEPSEEK_API_KEY를 입력해 주세요!"
fi

source venv/bin/activate
python main.py &
BACKEND_PID=$!
echo "   ✓ 백엔드 실행 중 (PID: $BACKEND_PID, http://localhost:8000)"

# ── Frontend ───────────────────────────────────────
echo ""
echo "[2/3] 프론트엔드 서버 시작..."
cd "$PROJECT_ROOT/frontend"

if [ ! -d "node_modules" ]; then
  echo "   npm install 실행 중..."
  npm install
fi

npm run dev &
FRONTEND_PID=$!
echo "   ✓ 프론트엔드 실행 중 (PID: $FRONTEND_PID, http://localhost:5173)"

# ── Info ───────────────────────────────────────────
echo ""
echo "=================================================="
echo "  ✅ KDE 실행 완료!"
echo ""
echo "  대시보드:  http://localhost:5173"
echo "  API Docs:  http://localhost:8000/docs"
echo ""
echo "  종료하려면 Ctrl+C를 누르세요."
echo "=================================================="

# 브라우저 자동 실행
echo "  브라우저를 엽니다..."
sleep 2
open http://localhost:5173 || true

# Ctrl+C 시 프로세스 종료
cleanup() {
  echo ""
  echo "KDE 종료 중..."
  kill $BACKEND_PID 2>/dev/null
  kill $FRONTEND_PID 2>/dev/null
  echo "완료."
}
trap cleanup EXIT INT TERM

wait
