# 🧠 Memory Archive - 치매 예방 AI 서비스

노년층을 위한 AI 기반 치매 예방 및 기억 보존 서비스

> **개발 기간**: 2025.10.23 ~ 진행 중 (4주 MVP)  
> **목표**: AI 기반 대화, 이미지 분석, 기억 재생성을 통한 치매 예방

---

## 📋 프로젝트 개요

Memory Archive는 노년층의 치매 예방과 기억 보존을 위한 통합 AI 플랫폼입니다.

### 핵심 기능

1. **🗣️ AI 대화 시스템**: 음성 인식(STT) 및 음성 합성(TTS)을 통한 자연스러운 대화
2. **🎨 Vision AI**: 사진 분석 → 메타데이터 추출 → AI 이미지 재생성
3. **📚 RAG 기반 지식 검색**: Perplexity API를 활용한 맥락 기반 정보 제공
4. **📊 위험도 분석**: 대화 내용 기반 치매 위험도 자동 평가
5. **📅 활동 기록 관리**: 일별 대화 기록 및 요약 자동 생성

---

## 🏗️ 프로젝트 구조

```
memory/
├── front/                      # 프론트엔드 & 백엔드
│   ├── src/                    # React + TypeScript 프론트엔드
│   │   ├── pages/              # 페이지 컴포넌트
│   │   ├── components/         # 공통 컴포넌트
│   │   ├── api.ts              # API 통신
│   │   └── types.ts            # TypeScript 타입 정의
│   │
│   └── backend/                # FastAPI 백엔드
│       ├── app.py              # 메인 서버
│       ├── database.py         # MySQL 연결
│       ├── models.py           # ORM 모델
│       ├── auth_service.py     # 인증 서비스
│       ├── tts_service.py      # 텍스트→음성 변환
│       ├── stt_service.py      # 음성→텍스트 변환
│       ├── vision_service.py   # Vision AI 통합
│       ├── gemini_image_service.py  # 이미지 생성
│       ├── perplexity_service.py    # RAG 검색
│       └── scheduler_service.py     # 자동 요약 스케줄러
│
├── vision/                     # Vision AI 파이프라인
│   ├── models/                 # 분석 모듈
│   │   ├── yolo_detector.py    # 객체 탐지
│   │   ├── clip_analyzer.py    # 스타일/감성 분석
│   │   └── caption_generator.py # 캡션 생성
│   │
│   ├── image_models/           # 이미지 생성 모듈
│   │   └── gemini_image_generator.py
│   │
│   ├── picture/                # 입력 이미지
│   ├── results/                # 분석 결과 (JSON)
│   └── generated_images/       # 생성된 이미지
│
├── rag/                        # RAG 시스템
│   ├── perplexity_3.py         # Perplexity API 통합
│   ├── convert_vision_to_keywords.py  # Vision → 키워드 변환
│   └── db_config.py            # DB 설정
│
├── .gitignore                  # Git 제외 파일
└── README.md                   # 이 파일
```

---

## 🚀 빠른 시작

### 1. 사전 요구사항

- **Node.js** 18+ (프론트엔드)
- **Python** 3.11+ (백엔드, Vision AI)
- **MySQL** 8.0+ (데이터베이스)
- **API Keys**:
  - Google Cloud TTS/STT
  - Gemini API
  - Perplexity API

### 2. 설치

#### 2.1 프론트엔드

```bash
cd front
npm install
```

#### 2.2 백엔드

```bash
cd front/backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### 2.3 Vision AI

```bash
cd vision
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### 2.4 RAG 시스템

```bash
cd rag
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. 환경 변수 설정

#### 백엔드 `.env` 파일

`front/backend/.env` 파일 생성:

```bash
# MySQL Database
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=UserDB
DATABASE_URL=mysql+aiomysql://root:your_password@localhost:3306/UserDB

# Google Cloud (TTS/STT)
GOOGLE_APPLICATION_CREDENTIALS=./tts-service-key.json

# Gemini API
GEMINI_API_KEY=your_gemini_api_key

# Perplexity API
PERPLEXITY_API_KEY=your_perplexity_api_key

# Application
APP_ENV=development
DEBUG=True
```

#### Vision AI `.env` 파일

`vision/.env` 파일 생성:

```bash
GEMINI_API_KEY=your_gemini_api_key
```

### 4. 데이터베이스 설정

```bash
# MySQL 접속
mysql -u root -p

# 데이터베이스 생성
CREATE DATABASE UserDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 테이블은 앱 실행 시 자동 생성됩니다
```

### 5. 실행

#### 5.1 백엔드 서버

```bash
cd front/backend
source venv/bin/activate
python app.py
# 또는
uvicorn app:app --host 0.0.0.0 --port 5000 --reload
```

서버 실행 후: `http://localhost:5000`

#### 5.2 프론트엔드 개발 서버

```bash
cd front
npm run dev
```

프론트엔드 실행 후: `http://localhost:5173`

---

## 📊 기술 스택

### 프론트엔드
- **React** 18.2 - UI 라이브러리
- **TypeScript** - 타입 안정성
- **Vite** - 빌드 도구

### 백엔드
- **FastAPI** - 고성능 Python 웹 프레임워크
- **SQLAlchemy** - ORM
- **MySQL** - 관계형 데이터베이스
- **Python-dotenv** - 환경 변수 관리

### AI/ML
- **YOLOv8** - 객체 탐지
- **CLIP** - 이미지 스타일/감성 분석
- **BLIP-2** - 이미지 캡션 생성
- **Gemini 2.5 Flash** - 이미지 생성, 프롬프트 개선
- **Perplexity API** - RAG 기반 지식 검색

### 음성 처리
- **Google Cloud TTS** - 텍스트 → 음성
- **Google Cloud STT** - 음성 → 텍스트

---

## 🎯 주요 API 엔드포인트

### 인증
- `POST /api/auth/register` - 회원가입
- `POST /api/auth/login` - 로그인
- `GET /api/auth/check-id/{id}` - ID 중복 확인
- `GET /api/auth/user/{id}` - 사용자 정보 조회

### 채팅
- `POST /api/chat/save` - 채팅 저장 (자동 위험도 분석)
- `GET /api/chat/history/{user_id}` - 채팅 기록 조회
- `POST /api/chat/generate-ai-response/{user_id}` - AI 응답 생성

### 활동 기록
- `GET /api/records/{user_id}` - 활동 기록 조회
- `POST /api/summary/generate/{user_id}` - 요약 생성

### Vision AI
- `POST /api/vision/analyze` - 이미지 분석
- `POST /api/generated-images/generate/{user_id}` - 이미지 생성
- `GET /api/generated-images/list/{user_id}` - 생성 이미지 목록
- `GET /api/generated-images/{filename}` - 이미지 다운로드

### 음성 처리
- `POST /api/tts` - 텍스트 → 음성 변환
- `POST /api/stt` - 음성 → 텍스트 변환

### 헬스체크
- `GET /api/health` - 서버 상태 확인
- `GET /api/db/status` - DB 연결 상태 확인

**API 문서**: `http://localhost:5000/docs` (Swagger UI)

---

## 💾 데이터베이스 스키마

### accounts (사용자 계정)
```sql
- user_id (VARCHAR(20), PK)
- password (VARCHAR(255))
- name (VARCHAR(20))
- gender (VARCHAR(10))
- birth_date (DATE)
- hometown (VARCHAR(100))
- summary (VARCHAR(200))
```

### chats (채팅 메시지)
```sql
- chat_id (INT, PK, AUTO_INCREMENT)
- user_id (VARCHAR(20), FK)
- speaker_role (TINYINT) - 0:사용자, 1:AI
- chat_content (VARCHAR(300))
- chat_created_at (DATETIME)
```

### records (활동 기록)
```sql
- record_id (INT, PK, AUTO_INCREMENT)
- user_id (VARCHAR(20), FK)
- record_date (DATE)
- topic (VARCHAR(200))
- conversation_count (INT)
- risk_level (VARCHAR(20)) - 정상/주의/경고/위험
```

### account_images (사용자 이미지)
```sql
- img_id (INT, PK, AUTO_INCREMENT)
- user_id (VARCHAR(20), FK)
- img_url (VARCHAR(200))
```

---

## 🔄 Vision AI 파이프라인

```
사용자 이미지 업로드
    ↓
[YOLOv8] 객체 탐지 → ["person", "tree", "house"]
    ↓
[CLIP] 스타일 분석 → "1980s Vintage Style"
    ↓
[CLIP] 감성 분석 → "Nostalgia, Warmth"
    ↓
[BLIP-2] 캡션 생성 → "a family gathering in front of house"
    ↓
[Gemini] 프롬프트 개선 → "Warm family gathering scene..."
    ↓
[Gemini] 이미지 생성 → PNG 파일 저장
    ↓
사용자에게 이미지 제공
```

---

## 🤖 AI 대화 흐름

```
사용자 음성 입력
    ↓
[STT] 음성 → 텍스트 변환
    ↓
[데이터베이스] 채팅 저장 + 위험도 분석
    ↓
[Vision AI] 관련 이미지 분석 결과 조회
    ↓
[Perplexity API] RAG 기반 맥락 정보 검색
    ↓
[Gemini] AI 응답 생성
    ↓
[TTS] 텍스트 → 음성 변환
    ↓
사용자에게 음성 응답
```

---

## 📈 위험도 분석

대화 내용을 기반으로 치매 위험도를 자동 평가합니다:

- **정상** (0-49점): 일상적인 대화
- **주의** (50-59점): 경미한 반복 또는 혼란
- **경고** (60-79점): 중간 수준의 기억력 문제
- **위험** (80-100점): 심각한 인지 장애 의심

분석 키워드:
- 기억력 문제: "기억이 안 나", "잊어버렸어"
- 혼란: "헷갈려", "어디인지 모르겠어"
- 반복: 동일 내용 반복
- 시간/장소 혼란: 날짜, 위치 관련 혼란

---

## 🗓️ 자동 스케줄러

매일 자정에 자동으로 실행됩니다:

1. **채팅 요약 생성**: 일일 대화 내용 요약
2. **활동 기록 생성**: 주제, 대화 수, 위험도 기록
3. **이미지 자동 생성**: 관련 Vision AI 데이터 기반 이미지 생성

---

## 🔐 보안 고려사항

### 중요 파일 보호

`.gitignore`에 다음이 포함되어 있습니다:
- `.env` - 환경 변수
- `*.key`, `*-key.json` - API 키
- `venv/` - 가상환경
- `node_modules/` - 패키지
- `*.log` - 로그 파일

### 비밀번호 암호화

- `passlib[bcrypt]`를 사용한 비밀번호 해싱
- 평문 비밀번호는 데이터베이스에 저장하지 않음

### CORS 설정

허용된 도메인만 API 접근 가능:
```python
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    # 프로덕션 도메인 추가 필요
]
```

---

## 📁 각 모듈 상세 문서

- **프론트엔드**: [`front/README.md`](front/README.md)
- **백엔드**: [`front/backend/README.md`](front/backend/README.md)
- **데이터베이스**: [`front/backend/README_DATABASE.md`](front/backend/README_DATABASE.md)
- **Vision AI**: [`vision/README.md`](vision/README.md)
- **Vision 통합**: [`front/backend/README_VISION.md`](front/backend/README_VISION.md)
- **이미지 생성**: [`front/backend/README_GEMINI_IMAGE.md`](front/backend/README_GEMINI_IMAGE.md)
- **스케줄러**: [`front/backend/README_SCHEDULER.md`](front/backend/README_SCHEDULER.md)

---

## 🐛 문제 해결

### 백엔드 연결 실패
```bash
# MySQL 서버 실행 확인
sudo systemctl status mysql
sudo systemctl start mysql

# 데이터베이스 존재 확인
mysql -u root -p -e "SHOW DATABASES;"
```

### 프론트엔드 CORS 오류
- 백엔드 `app.py`의 `origins` 리스트에 프론트엔드 URL 추가
- 백엔드 서버가 `0.0.0.0:5000`으로 실행 중인지 확인

### Vision AI 모델 다운로드 느림
- 첫 실행 시 CLIP, BLIP-2 모델이 Hugging Face에서 다운로드됨
- 인터넷 연결 확인 및 충분한 디스크 공간 확보

### API 키 오류
```bash
# .env 파일 확인
cat front/backend/.env
cat vision/.env

# 환경 변수 직접 설정 (테스트용)
export GEMINI_API_KEY="your_key"
export PERPLEXITY_API_KEY="your_key"
```

---

## 🗺️ 개발 로드맵

### ✅ 완료
- [x] React + TypeScript 프론트엔드 구축
- [x] FastAPI 백엔드 서버
- [x] MySQL 데이터베이스 연동
- [x] 회원 인증 시스템
- [x] TTS/STT 음성 처리
- [x] Vision AI 파이프라인
- [x] Gemini 이미지 생성
- [x] Perplexity RAG 통합
- [x] 위험도 분석 시스템
- [x] 자동 요약 스케줄러

### 🚧 진행 중
- [ ] UI/UX 개선
- [ ] 반응형 디자인 최적화
- [ ] 성능 최적화

### 📅 예정
- [ ] 클라우드 배포 (AWS/GCP)
- [ ] 모바일 앱 개발
- [ ] 다국어 지원
- [ ] 음성 인식 정확도 향상
- [ ] 실시간 알림 시스템

---

## 🤝 기여

이 프로젝트는 4주 MVP 개발 일정에 따라 진행됩니다.

**개발 원칙**:
- P1 기능 우선 구현
- 노년층 접근성 최우선
- 4주 일정 엄수

---

## 📄 라이선스

이 프로젝트는 교육 목적의 MVP입니다.

---

## 📞 문의

프로젝트 관련 문의: Memory Archive Team

---

## ⚙️ 시스템 요구사항

### 최소 요구사항
- CPU: 4코어 이상
- RAM: 8GB 이상
- 디스크: 20GB 여유 공간
- OS: Ubuntu 20.04+, macOS 11+, Windows 10+

### 권장 사양
- CPU: 8코어 이상
- RAM: 16GB 이상
- GPU: CUDA 지원 (Vision AI 가속용)
- 디스크: SSD 50GB 이상

---

**Last Updated**: 2025.12.12

