# Gemini 이미지 생성 기능 테스트 가이드

## 사전 준비

### 1. Gemini API 키 설정

```bash
# Vision 폴더의 .env 파일 확인
cat /home/web-77/memory/vision/.env

# GEMINI_API_KEY가 없으면 추가
echo "GEMINI_API_KEY=your_api_key_here" >> /home/web-77/memory/vision/.env
```

**API 키 발급:**
1. https://aistudio.google.com/app/apikey 방문
2. "Create API Key" 클릭
3. 생성된 키 복사

### 2. 백엔드 서버 재시작

```bash
cd /home/web-77/memory/front/backend
source venv/bin/activate
python app.py
```

**확인 메시지:**
```
📅 스케줄러 시작
   - 매일 오전 12시: 채팅 정리 작업 실행
   - 매일 오전 12시: Gemini 이미지 생성 실행
   이미지 생성 다음 실행: 2025-11-13 00:00:00
```

### 3. 프론트엔드 서버 시작

```bash
cd /home/web-77/memory/front
npm run dev
```

## 테스트 시나리오

### 테스트 1: 수동 이미지 생성 (API)

#### 1-1. 단일 사용자 이미지 생성

```bash
# 사용자 ID '1234'의 이미지 생성
curl -X POST http://localhost:5000/api/generated-images/generate/1234
```

**예상 응답:**
```json
{
  "success": true,
  "message": "이미지 생성이 완료되었습니다.",
  "image_path": "vision/generated_images/gemini_generated_20251112_150000.png",
  "user_id": "1234"
}
```

**백엔드 로그 확인:**
```
사용자 '이정빈' 이미지 생성 요청
INFO:vision_service:✅ 3개의 이미지 분석 결과 로드
INFO:gemini_image_service:🚀 사용자 1234 이미지 생성 시작
INFO:gemini_image_generator:✅ GeminiImageGenerator 초기화
INFO:gemini_image_generator:🎨 Gemini 이미지 생성 중...
INFO:gemini_image_generator:✅ 이미지 생성 완료
```

#### 1-2. 생성된 이미지 확인

```bash
# 파일 시스템에서 확인
ls -la /home/web-77/memory/vision/generated_images/

# 예상 출력:
# gemini_generated_20251112_150000.png
```

#### 1-3. API로 이미지 목록 조회

```bash
curl http://localhost:5000/api/generated-images/list/1234
```

**예상 응답:**
```json
{
  "success": true,
  "user_id": "1234",
  "count": 1,
  "images": [
    {
      "filename": "gemini_generated_20251112_150000.png",
      "path": "vision/generated_images/gemini_generated_20251112_150000.png",
      "created_at": "2025-11-12T15:00:00",
      "size_bytes": 524288
    }
  ]
}
```

#### 1-4. 브라우저에서 이미지 다운로드

```
http://localhost:5000/api/generated-images/gemini_generated_20251112_150000.png
```

**결과:** PNG 이미지 파일이 브라우저에 표시됨

---

### 테스트 2: 프론트엔드 통합

#### 2-1. 로그인

1. http://localhost:5173/ 접속
2. 로그인 (ID: 1234, PW: 1234)

#### 2-2. 생성된 이미지 자동 로드 확인

**브라우저 개발자 도구 (F12) → Console 확인:**

```
생성된 이미지 1개 로드됨
```

**화면 확인:**
- 왼쪽 패널 → 썸네일 섹션
- 생성된 이미지가 썸네일로 표시됨
- 클릭하면 메인 이미지로 확대

#### 2-3. 이미지 업로드 후 새 이미지 생성

1. **"+" 버튼** 클릭
2. 가족 사진 업로드 (예: 주방에서 요리하는 사진)
3. Vision AI 분석 완료 대기
4. API로 새 이미지 생성:

```bash
curl -X POST http://localhost:5000/api/generated-images/generate/1234
```

5. **새로고침 (F5)**
6. 새로 생성된 이미지가 썸네일에 추가됨

---

### 테스트 3: 즉시 전체 생성 (관리자 테스트)

#### 3-1. 모든 사용자 이미지 생성

```bash
curl -X POST http://localhost:5000/api/admin/generate-images-now
```

**예상 응답:**
```json
{
  "success": true,
  "message": "이미지 생성 작업이 시작되었습니다. 백엔드 로그를 확인하세요."
}
```

#### 3-2. 백엔드 로그 실시간 확인

```bash
tail -f /home/web-77/memory/front/backend/server.log
```

**예상 로그:**
```
============================================================
🎨 Gemini 이미지 생성 작업 시작
============================================================
총 3명의 사용자 이미지 생성 시작

처리 중: 사용자 1234 (이정빈)
  ✅ 이미지 생성 완료: vision/generated_images/gemini_generated_20251112_160001.png

처리 중: 사용자 5678 (홍길동)
  ✅ 이미지 생성 완료: vision/generated_images/gemini_generated_20251112_160032.png

============================================================
✅ 모든 사용자 이미지 생성 완료
============================================================
```

#### 3-3. 생성된 모든 이미지 확인

```bash
ls -la /home/web-77/memory/vision/generated_images/
```

---

### 테스트 4: 스케줄러 작동 확인

#### 4-1. 다음 실행 시간 확인

백엔드 시작 시 로그:

```
📅 스케줄러 시작
   이미지 생성 다음 실행: 2025-11-13 00:00:00
```

#### 4-2. 시간 변경하여 테스트 (선택)

**`scheduler_service.py` 수정:**

```python
# 테스트를 위해 1분 후 실행되도록 변경
from datetime import datetime, timedelta

now = datetime.now()
test_time = now + timedelta(minutes=1)

scheduler.add_job(
    generate_images_for_all_users,
    CronTrigger(hour=test_time.hour, minute=test_time.minute),
    id='daily_image_generation',
    name='Gemini 이미지 생성 (테스트)',
    replace_existing=True
)
```

**백엔드 재시작:**

```bash
# Ctrl+C로 중지
python app.py
```

**1분 후 로그 확인:**

```
🎨 Gemini 이미지 생성 작업 시작
...
✅ 모든 사용자 이미지 생성 완료
```

---

### 테스트 5: Summary 데이터 활용 확인

#### 5-1. 사용자 Summary 업데이트

```sql
-- MySQL 접속
mysql -h 220.69.240.143 -u web77 -p UserDB

-- 사용자 1234의 summary 업데이트
UPDATE accounts 
SET summary = '가족들과 명절에 고향에서 떡을 만들었던 추억. 할머니께서 직접 만드신 송편이 정말 맛있었다.'
WHERE user_id = '1234';

-- 확인
SELECT user_id, name, summary FROM accounts WHERE user_id = '1234';
```

#### 5-2. Summary가 반영된 이미지 생성

```bash
curl -X POST http://localhost:5000/api/generated-images/generate/1234
```

#### 5-3. 생성된 프롬프트 확인 (백엔드 로그)

```
INFO:gemini_image_service:✅ 개선 프롬프트 생성: 
Traditional Korean kitchen scene with family making rice cakes,
grandmother and family members, warm lighting, nostalgic 1970s style,
Based on memories: 가족들과 명절에 고향에서 떡을 만들었던 추억. 할머니께서 직접 만드신 송편이 정말 맛있었다.,
high quality, detailed, photorealistic...
```

**확인 포인트:**
- "grandmother" (할머니)
- "rice cakes" (떡)
- Summary 내용이 프롬프트에 포함됨

---

## 문제 해결

### ❌ 오류 1: "GEMINI_API_KEY not found"

**원인:** API 키가 설정되지 않음

**해결:**
```bash
# 1. Vision 폴더의 .env 파일 확인
cat /home/web-77/memory/vision/.env

# 2. API 키 추가
echo "GEMINI_API_KEY=your_api_key_here" >> /home/web-77/memory/vision/.env

# 3. 백엔드 재시작
```

---

### ❌ 오류 2: "ModuleNotFoundError: No module named 'google.generativeai'"

**원인:** Vision 환경에 패키지가 설치되지 않음

**해결:**
```bash
cd /home/web-77/memory/vision
source venv/bin/activate
pip install google-generativeai
```

---

### ❌ 오류 3: "subprocess timeout"

**원인:** Gemini API 응답이 느림 (2분 초과)

**해결:**
```python
# gemini_image_service.py 수정 (라인 ~240)
result = subprocess.run(
    cmd,
    timeout=300  # 120 → 300 (5분으로 증가)
)
```

---

### ❌ 오류 4: 프론트엔드에서 이미지가 표시되지 않음

**원인 1:** CORS 오류

**해결:**
```python
# app.py의 CORS 설정 확인
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://220.69.240.143:5173",  # 추가
]
```

**원인 2:** 이미지 파일이 없음

**해결:**
```bash
# 이미지 파일 확인
ls -la /home/web-77/memory/vision/generated_images/

# 이미지가 없으면 생성
curl -X POST http://localhost:5000/api/generated-images/generate/1234
```

**원인 3:** API 엔드포인트 오류

**해결:**
```javascript
// 브라우저 개발자 도구 → Console 확인
// Network 탭에서 API 요청 확인

// 예상 URL:
// http://localhost:5000/api/generated-images/list/1234
// http://localhost:5000/api/generated-images/gemini_generated_*.png
```

---

### ❌ 오류 5: "생성된 이미지 파일을 찾을 수 없습니다"

**원인:** subprocess 출력에서 이미지 경로를 찾지 못함

**해결:**
```bash
# 1. Vision 환경에서 직접 테스트
cd /home/web-77/memory/vision
source venv/bin/activate
python test_gemini_image.py

# 2. 생성된 이미지 확인
ls -la generated_images/

# 3. 백엔드 로그에서 subprocess 출력 확인
```

---

## 성능 테스트

### 1. 이미지 생성 시간 측정

```bash
time curl -X POST http://localhost:5000/api/generated-images/generate/1234
```

**예상 결과:**
```
real    0m45.123s   # 약 30~60초
user    0m0.010s
sys     0m0.005s
```

### 2. 전체 사용자 생성 시간 측정

```bash
time curl -X POST http://localhost:5000/api/admin/generate-images-now
```

**예상 결과 (사용자 3명):**
```
real    2m30.456s   # 약 50초 x 3명 = 2분 30초
```

### 3. API 응답 시간 측정

```bash
time curl http://localhost:5000/api/generated-images/list/1234
```

**예상 결과:**
```
real    0m0.123s   # 1초 미만
```

---

## 체크리스트

### ✅ 기본 설정
- [ ] Gemini API 키 설정 완료
- [ ] 백엔드 서버 실행 중
- [ ] 프론트엔드 서버 실행 중
- [ ] MySQL 데이터베이스 연결됨

### ✅ API 테스트
- [ ] POST /api/generated-images/generate/{user_id} 작동
- [ ] GET /api/generated-images/list/{user_id} 작동
- [ ] GET /api/generated-images/{filename} 작동
- [ ] POST /api/admin/generate-images-now 작동

### ✅ 프론트엔드 테스트
- [ ] 로그인 후 생성된 이미지 자동 로드
- [ ] 썸네일 클릭 시 메인 이미지로 확대
- [ ] 새로고침 후에도 이미지 유지

### ✅ 스케줄러 테스트
- [ ] 스케줄러 시작 로그 확인
- [ ] 다음 실행 시간 확인
- [ ] 예약 시간에 자동 실행 (또는 시간 변경 테스트)

### ✅ Summary 활용 테스트
- [ ] Summary 데이터가 프롬프트에 포함됨
- [ ] Vision 분석 결과가 프롬프트에 포함됨
- [ ] 생성된 이미지가 사용자 맥락에 맞음

---

## 참고 문서

- [Gemini 이미지 생성 기능 가이드](README_GEMINI_IMAGE.md)
- [Vision AI 분석](README_VISION.md)
- [스케줄러 서비스](README_SCHEDULER.md)

---

## 완료 기준

모든 체크리스트 항목이 ✅ 표시되면 테스트 완료!

**성공 시나리오:**
1. 백엔드 서버 실행 → 스케줄러 시작 로그 확인
2. API로 이미지 생성 → 생성 완료 응답 및 파일 확인
3. 프론트엔드 로그인 → 생성된 이미지 썸네일 표시
4. 매일 오전 12시 자동 생성 (또는 테스트 시간으로 변경)

**축하합니다! Gemini 이미지 생성 기능이 정상적으로 작동합니다! 🎉**

