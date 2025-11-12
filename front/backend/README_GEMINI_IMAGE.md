# Gemini 이미지 생성 기능

## 기능 설명

사용자의 채팅 요약(summary)과 Vision AI 분석 결과를 활용하여 매일 오전 12시에 Gemini가 회상 이미지를 자동으로 생성합니다.

### 작동 방식

```
1. 매일 오전 12시 스케줄러 실행
   ↓
2. 모든 사용자 조회
   ↓
3. 각 사용자별로:
   - accounts.summary (채팅 요약) 조회
   - vision/results/*.json (Vision AI 분석 결과) 조회
   ↓
4. Gemini API로 프롬프트 생성:
   - 사용자 정보 (이름, 성별, 생년월일, 고향, 요약)
   - Vision 분석 결과 (객체, 스타일, 감성, 캡션)
   → 회상을 유도하는 이미지 프롬프트 생성
   ↓
5. Gemini 이미지 생성 API로 이미지 생성
   ↓
6. vision/generated_images/ 폴더에 저장
   ↓
7. 프론트엔드에서 자동으로 로드하여 썸네일로 표시
```

## 시스템 구성

### 1. 백엔드 서비스

#### `gemini_image_service.py`

```python
def create_user_prompt_data(user_info, vision_analyses):
    """
    사용자 정보 + Vision 분석 결과를 결합하여 프롬프트 데이터 생성
    
    예시 프롬프트:
    - 사용자: 홍길동 (남성, 1945년생, 고향: 경기도)
    - 요약: 가족들과 명절에 고향에서 떡을 만들었던 추억
    - Vision: 주방, 그릇, 전통 한식 스타일, 가족 분위기
    
    → "Traditional Korean kitchen scene with family making rice cakes, 
       warm lighting, nostalgic 1970s style, Gyeonggi-do hometown"
    """
```

주요 함수:
- `create_user_prompt_data()`: 사용자 정보와 Vision 결과 결합
- `generate_enhanced_prompt_with_summary()`: 프롬프트 개선
- `generate_image_for_user()`: 이미지 생성 (subprocess로 Vision 환경 실행)
- `get_generated_images_for_user()`: 생성된 이미지 목록 조회

#### `scheduler_service.py`

매일 오전 12시에 실행되는 작업:

```python
async def generate_images_for_all_users():
    """
    1. 모든 사용자 조회
    2. 각 사용자별로 이미지 생성:
       - summary 활용
       - Vision 분석 결과 활용 (최근 3개)
    3. generated_images/ 폴더에 저장
    """
```

### 2. API 엔드포인트

#### 1️⃣ 이미지 생성 (POST)

```bash
POST /api/generated-images/generate/{user_id}
```

**요청 예시:**
```bash
curl -X POST http://localhost:5000/api/generated-images/generate/1234
```

**응답:**
```json
{
  "success": true,
  "message": "이미지 생성이 완료되었습니다.",
  "image_path": "vision/generated_images/gemini_generated_20251112_230000.png",
  "user_id": "1234"
}
```

#### 2️⃣ 이미지 목록 조회 (GET)

```bash
GET /api/generated-images/list/{user_id}?limit=10
```

**응답:**
```json
{
  "success": true,
  "user_id": "1234",
  "count": 5,
  "images": [
    {
      "filename": "gemini_generated_20251112_230000.png",
      "path": "vision/generated_images/gemini_generated_20251112_230000.png",
      "created_at": "2025-11-12T23:00:00",
      "size_bytes": 524288
    },
    ...
  ]
}
```

#### 3️⃣ 이미지 파일 다운로드 (GET)

```bash
GET /api/generated-images/{filename}
```

**응답:** PNG 이미지 파일

#### 4️⃣ 즉시 생성 실행 (POST, 테스트용)

```bash
POST /api/admin/generate-images-now
```

**용도:** 스케줄러를 기다리지 않고 즉시 모든 사용자 이미지 생성

### 3. 프론트엔드 통합

#### `Home.tsx`

```typescript
// 페이지 로드 시 생성된 이미지 자동 로드
useEffect(() => {
  const loadGeneratedImages = async () => {
    const response = await fetch(
      getApiEndpoint(`/api/generated-images/list/${user_id}?limit=10`)
    )
    
    if (response.ok) {
      const result = await response.json()
      
      // ImageData 형식으로 변환
      const generatedImages = result.images.map(img => ({
        url: getApiEndpoint(`/api/generated-images/${img.filename}`),
        file: null,
        isGenerated: true  // 생성된 이미지 표시
      }))
      
      // 썸네일에 추가
      setUploadedImages([...generatedImages, ...prevImages])
    }
  }
  
  loadGeneratedImages()
}, [])
```

썸네일 섹션에 자동으로 표시:
- 생성된 이미지가 먼저 표시됨
- 사용자가 업로드한 이미지와 함께 표시
- 클릭하면 메인 이미지로 확대

## 설정

### 1. 환경 변수 설정

`.env` 파일에 Gemini API 키 추가:

```bash
# Vision 폴더의 .env
GEMINI_API_KEY=your_gemini_api_key_here
```

**Gemini API 키 발급:**
1. https://aistudio.google.com/app/apikey 방문
2. API 키 생성
3. `.env` 파일에 추가

### 2. 스케줄러 시간 변경

`scheduler_service.py`:

```python
# 매일 오전 12시 (기본값)
scheduler.add_job(
    generate_images_for_all_users,
    CronTrigger(hour=0, minute=0),  # 00:00
    ...
)

# 예시: 매일 오후 6시로 변경
scheduler.add_job(
    generate_images_for_all_users,
    CronTrigger(hour=18, minute=0),  # 18:00
    ...
)
```

### 3. Vision 분석 결과 개수 조절

`gemini_image_service.py`:

```python
# 기본값: 최근 3개
vision_analyses = get_latest_vision_analyses(limit=3)

# 예시: 최근 5개로 변경
vision_analyses = get_latest_vision_analyses(limit=5)
```

## 사용 예시

### 시나리오 1: 자동 생성 (매일 오전 12시)

```
1. 2025-11-13 00:00:00 - 스케줄러 실행

2. 사용자 "1234" (홍길동) 처리:
   - summary: "가족들과 명절에 고향에서 떡을 만들었던 추억. 
              할머니께서 직접 만드신 송편이 정말 맛있었다."
   - Vision 분석: 주방, 그릇, 전통 한식, 가족 분위기
   
3. Gemini 프롬프트 생성:
   "Traditional Korean kitchen scene with family making rice cakes,
    grandmother and family members, warm lighting, nostalgic 1970s style,
    Gyeonggi-do traditional house, Song-pyeon (half-moon shaped rice cakes),
    Family Bonding atmosphere, high quality, photorealistic"
   
4. Gemini 이미지 생성
   → vision/generated_images/gemini_generated_20251113_000030.png

5. 프론트엔드에서 자동으로 로드하여 표시
```

### 시나리오 2: 수동 생성 (API 호출)

```bash
# 특정 사용자 이미지 생성
curl -X POST http://localhost:5000/api/generated-images/generate/1234

# 응답:
{
  "success": true,
  "message": "이미지 생성이 완료되었습니다.",
  "image_path": "vision/generated_images/gemini_generated_20251112_150000.png",
  "user_id": "1234"
}

# 프론트엔드에서 새로고침하면 새 이미지 표시됨
```

### 시나리오 3: 즉시 전체 생성 (테스트)

```bash
# 모든 사용자 이미지 즉시 생성
curl -X POST http://localhost:5000/api/admin/generate-images-now

# 백엔드 로그 확인:
# 🎨 Gemini 이미지 생성 작업 시작
# 총 3명의 사용자 이미지 생성 시작
# 처리 중: 사용자 1234 (홍길동)
#   ✅ 이미지 생성 완료: ...
# 처리 중: 사용자 5678 (김영희)
#   ✅ 이미지 생성 완료: ...
# ✅ 모든 사용자 이미지 생성 완료
```

## 프롬프트 개선 예시

### 입력 데이터

```json
{
  "user_context": {
    "name": "홍길동",
    "gender": "남성",
    "birth_date": "1945-03-15",
    "hometown": "경기도",
    "summary": "가족들과 명절에 고향에서 떡을 만들었던 추억"
  },
  "vision_analysis": {
    "raw_objects": ["person", "bowl", "knife", "bottle"],
    "era_style": "Traditional Korean Style, Casual Candid Photo",
    "emotion_vibe": "Family Bonding, Pride And Achievement, Celebration",
    "descriptive_caption": "a photography of a man in a kitchen"
  }
}
```

### 생성된 프롬프트

```
a photography of a man in a kitchen, 
Style: Traditional Korean Style, Casual Candid Photo, 
Mood: Family Bonding, Pride And Achievement, Celebration, 
Elements: person, bowl, knife, bottle, 
Based on memories: 가족들과 명절에 고향에서 떡을 만들었던 추억, 
Location: 경기도, Korea, 
high quality, detailed, photorealistic, warm lighting, 
nostalgic atmosphere, Korean traditional elements
```

## 로그 예시

### 백엔드 로그 (스케줄러 실행)

```
============================================================
🎨 Gemini 이미지 생성 작업 시작
실행 시간: 2025-11-13 00:00:00
============================================================
총 3명의 사용자 이미지 생성 시작

처리 중: 사용자 1234 (홍길동)
INFO:vision_service:✅ 3개의 이미지 분석 결과 로드
INFO:gemini_image_service:✅ 사용자 '홍길동' 프롬프트 데이터 생성 완료
INFO:gemini_image_service:🚀 사용자 1234 이미지 생성 시작
INFO:gemini_image_service:📝 임시 프롬프트 파일 생성: temp_user_1234_20251113_000001.json
INFO:gemini_image_service:실행 명령: Gemini 이미지 생성
INFO:gemini_image_generator:✅ GeminiImageGenerator 초기화
INFO:gemini_image_generator:📂 Vision 데이터 로드 완료
INFO:gemini_image_generator:🤖 Gemini에 프롬프트 개선 요청 중...
INFO:gemini_image_generator:✅ 프롬프트 생성 완료: Traditional Korean kitchen scene...
INFO:gemini_image_generator:🎨 Gemini 이미지 생성 중...
INFO:gemini_image_generator:✅ 이미지 생성 완료 (크기: 524288 bytes)
INFO:gemini_image_generator:💾 이미지 저장 완료: generated_images/gemini_generated_20251113_000030.png
INFO:gemini_image_service:✅ 이미지 생성 완료: vision/generated_images/gemini_generated_20251113_000030.png
  ✅ 이미지 생성 완료: vision/generated_images/gemini_generated_20251113_000030.png

============================================================
✅ 모든 사용자 이미지 생성 완료
============================================================
```

### 프론트엔드 로그

```
생성된 이미지 5개 로드됨
Vision AI 분석 결과: {...}
✅ 분석 완료:
- 객체: ['bottle', 'bowl', 'knife', 'person']
- 시대/스타일: Traditional Korean Style
- 감성: Family Bonding, Celebration
- 캡션: a photography of a man in a kitchen
```

## 문제 해결

### 1. 이미지가 생성되지 않음

**원인:**
- Gemini API 키가 없거나 잘못됨
- Vision 환경 설정 오류
- 네트워크 연결 문제

**해결:**
```bash
# 1. API 키 확인
cat /home/web-77/memory/vision/.env | grep GEMINI_API_KEY

# 2. Vision 환경 테스트
cd /home/web-77/memory/vision
source venv/bin/activate
python test_gemini_image.py

# 3. 백엔드 로그 확인
tail -f /home/web-77/memory/front/backend/server.log
```

### 2. 프론트엔드에서 이미지가 표시되지 않음

**원인:**
- API 엔드포인트 오류
- CORS 설정 문제
- 이미지 파일 경로 오류

**해결:**
```bash
# 1. API 테스트
curl http://localhost:5000/api/generated-images/list/1234

# 2. 생성된 이미지 확인
ls -la /home/web-77/memory/vision/generated_images/

# 3. 브라우저 개발자 도구 → Network 탭 확인
```

### 3. 스케줄러가 실행되지 않음

**원인:**
- 스케줄러 서비스가 시작되지 않음
- 작업이 등록되지 않음

**해결:**
```bash
# 백엔드 로그에서 다음 메시지 확인:
📅 스케줄러 시작
   - 매일 오전 12시: 채팅 정리 작업 실행
   - 매일 오전 12시: Gemini 이미지 생성 실행
   이미지 생성 다음 실행: 2025-11-13 00:00:00

# 수동 실행 테스트:
curl -X POST http://localhost:5000/api/admin/generate-images-now
```

### 4. subprocess 타임아웃 오류

**원인:**
- Gemini API 응답이 느림
- 이미지 생성이 2분 초과

**해결:**
```python
# gemini_image_service.py의 타임아웃 증가:
result = subprocess.run(
    cmd,
    timeout=300  # 120 → 300 (5분)
)
```

## 성능 최적화

### 1. 이미지 생성 속도 개선

- Vision 분석 결과 개수 줄이기 (limit=3 → 1)
- 프롬프트 길이 줄이기
- Gemini 모델 변경 (flash 버전 사용)

### 2. 메모리 사용량 줄이기

- 오래된 이미지 자동 삭제 (30일 이상)
- 이미지 압축

### 3. API 응답 속도 개선

- 이미지 생성을 백그라운드 작업으로 실행
- 생성 완료 시 WebSocket으로 알림

## 추가 기능 (향후 개발)

### 1. 사용자별 이미지 선호도 학습
- 생성된 이미지 중 사용자가 자주 보는 이미지 스타일 학습
- 선호 스타일로 다음 이미지 생성

### 2. 이미지 편집 기능
- 생성된 이미지 밝기/대비 조절
- 프레임 추가
- 텍스트 오버레이

### 3. 이미지 공유 기능
- 가족 구성원에게 이미지 공유
- SNS 공유

### 4. 이미지 앨범 생성
- 월별/주제별 이미지 자동 분류
- PDF 앨범 생성

## 관련 문서

- [Vision AI 이미지 분석](README_VISION.md)
- [Vision AI + 채팅 통합](README_VISION_CHAT.md)
- [채팅 자동 정리 스케줄러](README_SCHEDULER.md)
- [데이터베이스 구조](README_DATABASE.md)

## 라이선스

이 코드는 치매 예방 서비스의 일부입니다.

