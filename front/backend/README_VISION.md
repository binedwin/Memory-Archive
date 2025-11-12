# Vision AI 이미지 분석 기능

## 기능 설명

사용자가 업로드한 이미지를 Vision AI 파이프라인으로 자동 분석하는 기능입니다.

### 분석 항목
1. **YOLOv8 객체 탐지** - 이미지에서 객체(사람, 물건 등) 인식
2. **CLIP 스타일 분석** - 시대/스타일 분류 (예: Traditional Korean Style)
3. **CLIP 감성 분석** - 감성/분위기 분류 (예: Nostalgia, Warmth)
4. **BLIP-2 캡션 생성** - 이미지 설명 자동 생성

## 시스템 구성

```
frontend/src/pages/Home.tsx
    ↓ 이미지 업로드
backend/app.py (POST /api/vision/analyze)
    ↓ 이미지 저장
backend/vision_service.py
    ↓ 분석 실행
vision/test_full_pipeline.py
    ↓ 결과 생성
vision/results/*.json
```

## 파일 구조

```
memory/
├── front/
│   ├── backend/
│   │   ├── app.py                    # API 엔드포인트 추가
│   │   ├── vision_service.py         # Vision AI 통합 서비스 (새로 추가)
│   │   └── README_VISION.md          # 이 문서
│   └── src/
│       └── pages/
│           └── Home.tsx               # 이미지 업로드 UI
└── vision/
    ├── picture/                       # 업로드된 이미지 저장 폴더
    ├── results/                       # 분석 결과 JSON 파일
    ├── test_full_pipeline.py          # Vision AI 파이프라인
    └── models/
        ├── yolo_detector.py           # YOLOv8 객체 탐지
        ├── clip_analyzer.py           # CLIP 스타일/감성 분석
        ├── caption_generator.py       # BLIP-2 캡션 생성
        └── result_manager.py          # 결과 저장/관리
```

## 설치 방법

### 1. Vision AI 환경 설정

Vision 프로젝트의 가상환경이 이미 설정되어 있어야 합니다:

```bash
cd /home/web-77/memory/vision
source venv/bin/activate

# 필요한 패키지 확인
pip list | grep -E "torch|transformers|ultralytics|opencv"
```

### 2. 디렉토리 생성

필요한 폴더가 자동으로 생성되지만, 수동으로 생성하려면:

```bash
mkdir -p /home/web-77/memory/vision/picture
mkdir -p /home/web-77/memory/vision/results
```

### 3. 백엔드 서버 재시작

```bash
cd /home/web-77/memory/front/backend
source venv/bin/activate
python app.py
```

## 사용 방법

### 1. 프론트엔드에서 이미지 업로드

1. 웹 브라우저에서 `http://localhost:5173/` 접속
2. 로그인 후 메인 화면으로 이동
3. **"+ 버튼"** 클릭
4. 이미지 파일 선택 (JPG, PNG, WEBP, BMP)
5. 자동으로 분석이 시작됩니다

### 2. 분석 과정

```
1. 이미지 업로드 중...
   ↓
2. vision/picture/ 폴더에 저장
   ↓
3. YOLOv8 객체 탐지 (1-2초)
   ↓
4. CLIP 스타일/감성 분석 (1-2초)
   ↓
5. BLIP-2 캡션 생성 (2-3초)
   ↓
6. 결과를 vision/results/ 폴더에 JSON 저장
   ↓
7. 프론트엔드로 결과 반환
```

**총 소요 시간**: 약 5-10초

### 3. 분석 결과 확인

#### 브라우저 콘솔
F12 → Console 탭에서 확인:
```javascript
✅ 분석 완료:
- 객체: ["person", "chair", "table"]
- 시대/스타일: Traditional Korean Style, Formal Posed Photo
- 감성: Nostalgia And Memories, Warmth And Comfort
- 캡션: A family photo taken in a traditional Korean house...
```

#### 알림창
이미지 분석이 완료되면 캡션이 포함된 알림창이 표시됩니다.

#### JSON 파일
```bash
# 가장 최근 분석 결과 확인
cat /home/web-77/memory/vision/results/*.json | jq '.'
```

## API 엔드포인트

### POST /api/vision/analyze

이미지를 업로드하고 Vision AI로 분석합니다.

**요청**:
```bash
curl -X POST \
  http://localhost:5000/api/vision/analyze \
  -F "image=@/path/to/image.jpg"
```

**응답**:
```json
{
  "success": true,
  "message": "이미지 분석이 완료되었습니다.",
  "result": {
    "metadata": {
      "image_path": "/home/web-77/memory/vision/picture/image_20251112_123456.jpg",
      "image_name": "image_20251112_123456",
      "analysis_timestamp": "2025-11-12T12:34:56.789",
      "processing_time_seconds": 5.234
    },
    "vision_analysis": {
      "raw_objects": ["person", "chair", "table", "book"],
      "era_style": "Traditional Korean Style, Formal Posed Photo",
      "emotion_vibe": "Nostalgia And Memories, Warmth And Comfort, Love And Affection",
      "descriptive_caption": "A family photo taken in a traditional Korean house with warm lighting..."
    },
    "statistics": {
      "total_objects_detected": 4,
      "analysis_version": "1.0.0"
    },
    "uploaded_image": {
      "filename": "image.jpg",
      "saved_path": "/home/web-77/memory/vision/picture/image_20251112_123456.jpg"
    }
  }
}
```

**에러 응답**:
```json
{
  "detail": "지원하지 않는 이미지 형식입니다. (.jpg, .jpeg, .png, .webp, .bmp)"
}
```

## 분석 결과 활용

### 1. 채팅에 활용
분석된 캡션을 AI 대화에 컨텍스트로 제공:
```javascript
// 예시: 이미지 캡션을 채팅 메시지로 전송
const caption = result.result.vision_analysis.descriptive_caption
sendMessage(`이 사진에 대해 이야기해주세요: ${caption}`)
```

### 2. 회상 치료
- 탐지된 객체(objects)로 관련 질문 생성
- 시대/스타일(era_style)로 과거 추억 유도
- 감성(emotion_vibe)에 맞는 대화 진행

### 3. 데이터베이스 저장
분석 결과를 `account_images` 테이블에 저장하여 활용:
```sql
INSERT INTO account_images (user_id, img_url, analysis_result)
VALUES ('user123', '/path/to/image.jpg', '{"caption": "..."}');
```

## 로그 확인

### 백엔드 로그
```
INFO:__main__:이미지 업로드 수신: family_photo.jpg
INFO:vision_service:💾 이미지 저장 완료: /home/web-77/memory/vision/picture/family_photo_20251112_123456.jpg
INFO:vision_service:🚀 Vision AI 분석 시작: /home/web-77/memory/vision/picture/family_photo_20251112_123456.jpg
INFO:__main__:✅ Vision AI 분석 완료: family_photo.jpg
```

### Vision 파이프라인 로그
```
============================================================
🚀 Vision AI 전체 파이프라인 시작
============================================================

📸 분석 이미지: /home/web-77/memory/vision/picture/image.jpg

------------------------------------------------------------
1️⃣  YOLOv8 객체 탐지
------------------------------------------------------------
✅ 탐지된 객체: ['person', 'chair', 'table', 'book']

------------------------------------------------------------
2️⃣  CLIP 스타일/감성 분석
------------------------------------------------------------
✅ 시대/스타일: Traditional Korean Style, Formal Posed Photo
✅ 감성/분위기: Nostalgia And Memories, Warmth And Comfort

------------------------------------------------------------
3️⃣  BLIP-2 캡션 생성
------------------------------------------------------------
✅ 캡션: A family photo taken in a traditional Korean house...

------------------------------------------------------------
4️⃣  결과 JSON 저장
------------------------------------------------------------
💾 결과 저장 완료: results/image_20251112_123456.json

============================================================
✅ 전체 파이프라인 완료!
⏱️  총 처리 시간: 5.23초
============================================================
```

## 문제 해결

### 1. "Vision 서비스 로드 실패" 에러
```bash
# vision_service.py 파일 확인
ls -la /home/web-77/memory/front/backend/vision_service.py

# Vision 프로젝트 경로 확인
ls -la /home/web-77/memory/vision/test_full_pipeline.py
```

### 2. "모델 파일이 없습니다" 에러
```bash
# YOLOv8 모델 다운로드
cd /home/web-77/memory/vision
source venv/bin/activate
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

# BLIP-2 모델 캐시 확인
ls -la ~/.cache/huggingface/hub/
```

### 3. "이미지 저장 실패" 에러
```bash
# picture 폴더 권한 확인
ls -ld /home/web-77/memory/vision/picture
chmod 755 /home/web-77/memory/vision/picture
```

### 4. "분석 결과 파일이 생성되지 않았습니다" 에러
```bash
# Vision 파이프라인 직접 테스트
cd /home/web-77/memory/vision
source venv/bin/activate
python test_full_pipeline.py

# 결과 파일 확인
ls -la results/
```

### 5. 메모리 부족 오류
Vision AI 모델은 많은 메모리를 사용합니다:
- 최소 8GB RAM 권장
- GPU 사용 시 더 빠르게 처리
- 필요시 모델 크기를 줄일 수 있음:
  ```python
  # vision_service.py에서
  yolo = YOLODetector(model_size="n")  # nano (가장 작음)
  # yolo = YOLODetector(model_size="s")  # small
  # yolo = YOLODetector(model_size="m")  # medium
  ```

## 성능 최적화

### 1. 모델 크기 조절
`test_full_pipeline.py`:
```python
# 현재 (빠르지만 정확도 낮음)
yolo = YOLODetector(model_size="n")  # nano
caption_gen = CaptionGenerator(model_size="base")

# 더 정확한 분석 (느림)
yolo = YOLODetector(model_size="m")  # medium
caption_gen = CaptionGenerator(model_size="large")
```

### 2. GPU 사용
```python
# CUDA 사용 가능 여부 확인
python -c "import torch; print(torch.cuda.is_available())"

# GPU가 있으면 자동으로 사용됩니다
```

### 3. 캐싱
한 번 로드된 모델은 메모리에 유지되므로, 연속 분석 시 더 빠릅니다.

## 보안 고려사항

1. **파일 크기 제한**
   - 현재 제한 없음 (추가 필요)
   - 권장: 10MB 이하

2. **파일 형식 검증**
   - 확장자만 체크 (추가 검증 필요)
   - 악성 파일 필터링 고려

3. **업로드 폴더 권한**
   - `picture/` 폴더 실행 권한 제거
   - 웹 서버에서 직접 접근 불가능하도록 설정

## 추가 개선 사항 (선택)

1. **분석 결과를 DB에 저장**
   - `account_images` 테이블에 분석 결과 추가
   - 나중에 빠르게 조회 가능

2. **진행 상황 표시**
   - WebSocket으로 실시간 진행률 전송
   - 프론트엔드에 로딩 바 표시

3. **배치 처리**
   - 여러 이미지를 한 번에 처리
   - 백그라운드 큐 사용

4. **결과 캐싱**
   - 동일 이미지 재업로드 시 기존 결과 반환

## 참고 링크

- [YOLOv8 공식 문서](https://docs.ultralytics.com/)
- [CLIP GitHub](https://github.com/openai/CLIP)
- [BLIP-2 Paper](https://arxiv.org/abs/2301.12597)
- [Hugging Face Transformers](https://huggingface.co/docs/transformers/)

## 라이선스

이 코드는 치매 예방 서비스의 일부입니다.


