# Backend - TTS API 서버

Python Flask/FastAPI를 사용한 백엔드 서버입니다.

## 폴더 구조

```
backend/
├── app.py              # 메인 서버 파일 (Flask 또는 FastAPI)
├── tts_service.py      # TTS 로직이 구현된 파일 (여기에 TTS Python 파일 넣기)
├── requirements.txt    # Python 의존성
└── README.md          # 이 파일
```

## TTS 파일 위치

**TTS Python 파일은 `backend/tts_service.py`에 넣어주세요.**

만약 TTS 파일의 이름이 다르다면, `app.py`에서 import 경로를 수정하시면 됩니다.

## 설치 및 실행

### 1. Python 가상환경 생성 (권장)

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 2. 의존성 설치

```bash
pip install -r requirements.txt
```

### 3. 서버 실행

```bash
python app.py
```

서버가 `http://localhost:5000`에서 실행됩니다.

## API 엔드포인트

- `POST /api/tts` - 텍스트를 음성으로 변환
  - Request Body: `{ "text": "읽을 텍스트" }`
  - Response: 오디오 파일 스트림








