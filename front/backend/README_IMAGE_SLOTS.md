# 이미지 슬롯 시스템 (5개 제한)

## 📋 시스템 개요

사용자당 최대 5개의 이미지를 슬롯(1-5번)으로 관리하는 시스템입니다.
- **사용자 업로드 이미지**: `vision/picture/` 폴더에 저장
- **Gemini 생성 이미지**: `vision/generated_images/` 폴더에 저장
- **DB 저장**: `account_images` 테이블에 `img_id` (1-5)로 관리
- **영구 저장**: 웹사이트 종료 후 재접속해도 이미지 유지

---

## 🏗️ 데이터베이스 구조

### account_images 테이블

```sql
CREATE TABLE account_images (
  img_id INT PRIMARY KEY,              -- 슬롯 번호 (1-5)
  user_id VARCHAR(20) NOT NULL,        -- 사용자 ID
  img_url VARCHAR(200) NOT NULL,       -- 파일 경로 (절대 경로)
  FOREIGN KEY (user_id) REFERENCES accounts(user_id)
);
```

**특징:**
- `img_id`는 AUTO_INCREMENT가 아닌 **수동 할당** (1-5 슬롯 번호)
- 이미지 삭제 시 해당 슬롯 번호 재사용 가능
- 예: 슬롯 2번 삭제 → 다음 업로드 시 2번에 할당

---

## 🔌 백엔드 API

### 1. 슬롯 상태 조회
```bash
GET /api/images/slots/{user_id}
```

**응답 예시:**
```json
{
  "success": true,
  "user_id": "1234",
  "total_slots": 5,
  "used_count": 3,
  "available_count": 2,
  "used_slots": [1, 2, 4],
  "available_slots": [3, 5],
  "is_full": false
}
```

---

### 2. 사용자 이미지 목록 조회
```bash
GET /api/images/{user_id}
```

**응답 예시:**
```json
{
  "success": true,
  "user_id": "1234",
  "count": 3,
  "images": [
    {
      "img_id": 1,
      "slot_number": 1,
      "img_url": "/home/web-77/memory/vision/picture/1234_1_20251113_123456.jpg",
      "api_url": "/api/images/file/1?user_id=1234",
      "user_id": "1234"
    },
    {
      "img_id": 2,
      "slot_number": 2,
      "img_url": "/home/web-77/memory/vision/generated_images/gemini_generated_20251112_230137.png",
      "api_url": "/api/images/file/2?user_id=1234",
      "user_id": "1234"
    }
  ]
}
```

**중요:**
- `img_url`: 서버 파일 시스템 경로 (내부용)
- `api_url`: 프론트엔드에서 사용하는 API 엔드포인트

---

### 3. 이미지 파일 서빙
```bash
GET /api/images/file/{img_id}?user_id={user_id}
```

**기능:**
- DB에서 `img_url`을 조회하여 실제 파일 전송
- `picture/` 또는 `generated_images/` 폴더의 이미지 모두 지원
- MIME 타입 자동 감지 (PNG, JPG, JPEG, WEBP, BMP)

**예시:**
```bash
# 슬롯 1번 이미지 (업로드한 사진)
curl http://localhost:5000/api/images/file/1?user_id=1234 -o image1.jpg

# 슬롯 2번 이미지 (Gemini 생성)
curl http://localhost:5000/api/images/file/2?user_id=1234 -o image2.png
```

---

### 4. 이미지 업로드
```bash
POST /api/images/upload
Content-Type: multipart/form-data

image: (파일)
user_id: "1234"
```

**동작:**
1. 빈 슬롯 확인 (5개 모두 사용 중이면 400 에러)
2. 가장 작은 빈 슬롯 번호 자동 할당
3. `vision/picture/` 폴더에 파일 저장 (`{user_id}_{slot}_{timestamp}.ext`)
4. Vision AI 자동 분석
5. DB에 저장 (`img_id` = 슬롯 번호)

**응답 예시:**
```json
{
  "success": true,
  "message": "이미지 업로드가 완료되었습니다.",
  "image": {
    "img_id": 1,
    "slot_number": 1,
    "img_url": "/home/web-77/memory/vision/picture/1234_1_20251113_123456.jpg",
    "api_url": "/api/images/file/1?user_id=1234",
    "user_id": "1234"
  },
  "vision_analysis": { ... }
}
```

---

### 5. 이미지 삭제
```bash
DELETE /api/images/{img_id}?user_id={user_id}
```

**동작:**
1. 슬롯 번호 검증 (1-5)
2. DB에서 이미지 정보 조회
3. 파일 시스템에서 파일 삭제
4. DB에서 레코드 삭제
5. 슬롯 번호 해제 (재사용 가능)

**응답 예시:**
```json
{
  "success": true,
  "message": "슬롯 1번 이미지가 삭제되었습니다.",
  "deleted_slot": 1
}
```

---

### 6. Gemini 이미지 생성
```bash
POST /api/generated-images/generate/{user_id}
```

**동작:**
1. 빈 슬롯 확인 (5개 모두 사용 중이면 400 에러)
2. 사용자 정보 + Vision 분석 결과로 프롬프트 생성
3. Gemini API로 이미지 생성
4. `vision/generated_images/` 폴더에 저장
5. DB에 저장 (`img_id` = 슬롯 번호)

**응답 예시:**
```json
{
  "success": true,
  "message": "이미지 생성이 완료되었습니다.",
  "image": {
    "img_id": 3,
    "slot_number": 3,
    "img_url": "/home/web-77/memory/vision/generated_images/gemini_generated_20251113_154500.png",
    "api_url": "/api/images/file/3?user_id=1234",
    "user_id": "1234"
  }
}
```

---

## 🎨 프론트엔드 통합

### ImageSlot 인터페이스

```typescript
interface ImageSlot {
  slot_number: number   // 1-5
  img_id?: number       // DB의 img_id
  img_url?: string      // API URL (http://localhost:5000/api/images/file/1?user_id=1234)
  is_empty: boolean     // 빈 슬롯 여부
}
```

### 초기 로드

```typescript
useEffect(() => {
  const loadUserImages = async () => {
    const response = await fetch(
      getApiEndpoint(`/api/images/${user_id}`)
    )
    
    if (response.ok) {
      const result = await response.json()
      
      // 슬롯 상태 업데이트
      const newSlots = [1, 2, 3, 4, 5].map(slotNum => {
        const image = result.images.find(img => img.slot_number === slotNum)
        
        if (image) {
          return {
            slot_number: slotNum,
            img_id: image.img_id,
            img_url: getApiEndpoint(image.api_url),  // API URL
            is_empty: false
          }
        } else {
          return {
            slot_number: slotNum,
            is_empty: true
          }
        }
      })
      
      setImageSlots(newSlots)
    }
  }
  
  loadUserImages()
}, [])
```

### 썸네일 표시

```tsx
<div className="thumbnail-section">
  {imageSlots.map((slot) => (
    <div key={slot.slot_number} className="thumbnail-container">
      {!slot.is_empty && slot.img_url ? (
        <>
          <img
            src={slot.img_url}  // API를 통해 로드
            alt={`슬롯 ${slot.slot_number}`}
            className={`thumbnail ${slot.img_url === mainImageUrl ? 'active' : ''}`}
            onClick={() => handleThumbnailClick(slot.img_url!)}
          />
          <button
            className="delete-thumbnail-button"
            onClick={(e) => handleDeleteImage(e, slot)}
          >
            ×
          </button>
        </>
      ) : (
        <button 
          className="add-image-button" 
          onClick={handleAddButtonClick}
          title={`슬롯 ${slot.slot_number}`}
        >
          +
        </button>
      )}
    </div>
  ))}
</div>
```

---

## 🔄 데이터 흐름

### 1. 이미지 업로드 시

```
프론트엔드
    ↓ (파일 선택)
POST /api/images/upload
    ↓
백엔드:
  1. 빈 슬롯 확인
  2. 슬롯 번호 할당 (예: 3번)
  3. 파일 저장: vision/picture/1234_3_20251113_123456.jpg
  4. Vision AI 분석
  5. DB 저장: account_images (img_id=3, img_url=경로)
    ↓
응답: { image: { img_id: 3, api_url: "/api/images/file/3?user_id=1234" } }
    ↓
프론트엔드:
  - 슬롯 3번에 이미지 표시
  - img_url = "http://localhost:5000/api/images/file/3?user_id=1234"
```

### 2. 페이지 재로드 시

```
프론트엔드 로드
    ↓
GET /api/images/1234
    ↓
백엔드:
  - DB에서 account_images 조회
  - 응답: [ { img_id: 1, api_url: ... }, { img_id: 3, api_url: ... } ]
    ↓
프론트엔드:
  - 슬롯 1, 3번에 이미지 표시
  - 슬롯 2, 4, 5번은 + 버튼 표시
```

### 3. 이미지 표시 시

```
<img src="http://localhost:5000/api/images/file/1?user_id=1234" />
    ↓
GET /api/images/file/1?user_id=1234
    ↓
백엔드:
  1. DB에서 img_url 조회
     → "/home/web-77/memory/vision/picture/1234_1_20251113_123456.jpg"
  2. 파일 읽기
  3. FileResponse로 이미지 전송
    ↓
브라우저: 이미지 표시
```

---

## 🧪 테스트 시나리오

### 시나리오 1: 처음 이미지 3개 업로드

```bash
# 초기 상태
슬롯: [ + ][ + ][ + ][ + ][ + ]
DB: 비어있음

# 이미지 3개 업로드
POST /api/images/upload (image1.jpg, user_id=1234)
→ 슬롯 1번 할당

POST /api/images/upload (image2.jpg, user_id=1234)
→ 슬롯 2번 할당

POST /api/images/upload (image3.jpg, user_id=1234)
→ 슬롯 3번 할당

# 결과
슬롯: [ 🖼️ ][ 🖼️ ][ 🖼️ ][ + ][ + ]
DB: img_id=1,2,3
```

### 시나리오 2: 중간 슬롯 삭제 및 재사용

```bash
# 현재 상태
슬롯: [ 🖼️ ][ 🖼️ ][ 🖼️ ][ + ][ + ]

# 슬롯 2번 삭제
DELETE /api/images/2?user_id=1234

# 결과
슬롯: [ 🖼️ ][ + ][ 🖼️ ][ + ][ + ]
DB: img_id=1,3

# 새 이미지 업로드
POST /api/images/upload (image4.jpg, user_id=1234)
→ 슬롯 2번 재할당 (가장 작은 빈 번호)

# 최종 결과
슬롯: [ 🖼️ ][ 🖼️ ][ 🖼️ ][ + ][ + ]
DB: img_id=1,2,3
```

### 시나리오 3: 5개 모두 사용 중

```bash
# 현재 상태
슬롯: [ 🖼️ ][ 🖼️ ][ 🖼️ ][ 🖼️ ][ 🖼️ ]
DB: img_id=1,2,3,4,5

# 새 이미지 업로드 시도
POST /api/images/upload (image6.jpg, user_id=1234)

# 응답
HTTP 400 Bad Request
{
  "detail": "최대 5개의 사진을 보유할 수 있습니다."
}

# 프론트엔드 알림
alert("최대 5개의 사진을 보유할 수 있습니다.")
```

### 시나리오 4: Gemini 이미지 생성

```bash
# 현재 상태
슬롯: [ 🖼️ ][ + ][ 🖼️ ][ + ][ + ]
DB: img_id=1,3

# Gemini 이미지 생성
POST /api/generated-images/generate/1234
→ Vision 분석 결과 + 사용자 정보 기반 생성
→ generated_images/gemini_generated_20251113_154500.png
→ 슬롯 2번 할당 (가장 작은 빈 번호)

# 결과
슬롯: [ 🖼️ ][ 🖼️ ][ 🖼️ ][ + ][ + ]
DB: img_id=1,2,3
    img_id=2는 generated_images/ 경로
```

### 시나리오 5: 웹사이트 재접속

```bash
# 사용자가 브라우저 종료 후 재접속

# 프론트엔드 로드
GET /api/images/1234

# 응답
{
  "images": [
    { "img_id": 1, "api_url": "/api/images/file/1?user_id=1234" },
    { "img_id": 2, "api_url": "/api/images/file/2?user_id=1234" },
    { "img_id": 3, "api_url": "/api/images/file/3?user_id=1234" }
  ]
}

# 결과: 이전에 업로드/생성한 이미지 모두 표시
슬롯: [ 🖼️ ][ 🖼️ ][ 🖼️ ][ + ][ + ]
```

---

## 📂 파일 구조

```
/home/web-77/memory/
├── vision/
│   ├── picture/                     # 사용자 업로드 이미지
│   │   ├── 1234_1_20251113_123456.jpg
│   │   ├── 1234_3_20251113_130000.png
│   │   └── ...
│   │
│   ├── generated_images/            # Gemini 생성 이미지
│   │   ├── gemini_generated_20251112_230137.png
│   │   ├── gemini_generated_20251113_154500.png
│   │   └── ...
│   │
│   └── results/                     # Vision AI 분석 결과
│       └── *.json
│
└── front/
    └── backend/
        ├── app.py                   # API 서버
        └── ...

MySQL Database (UserDB):
└── account_images
    ├── img_id=1, user_id=1234, img_url=.../picture/1234_1_...jpg
    ├── img_id=2, user_id=1234, img_url=.../generated_images/gemini_...png
    └── img_id=3, user_id=1234, img_url=.../picture/1234_3_...png
```

---

## 🔑 핵심 특징

1. ✅ **영구 저장**: DB에 저장되어 재접속 시에도 유지
2. ✅ **슬롯 기반**: 1-5번 고정 슬롯으로 관리
3. ✅ **자동 할당**: 가장 작은 빈 슬롯 번호 자동 할당
4. ✅ **슬롯 재사용**: 삭제 시 번호 해제 및 재사용 가능
5. ✅ **5개 제한**: 초과 시 명확한 에러 메시지
6. ✅ **다양한 소스**: 업로드 이미지 + Gemini 생성 이미지 통합
7. ✅ **API 서빙**: 파일 시스템 경로를 API URL로 변환
8. ✅ **Vision AI 통합**: 업로드 시 자동 분석

---

## 🚨 주의사항

### 1. img_id는 AUTO_INCREMENT 아님

`account_images` 테이블의 `img_id`는 슬롯 번호(1-5)를 직접 할당합니다.
따라서 `autoincrement=True`를 사용하지 않습니다.

### 2. 파일 경로는 절대 경로

`img_url`에는 절대 경로가 저장됩니다:
```
/home/web-77/memory/vision/picture/1234_1_20251113_123456.jpg
```

프론트엔드에서는 이 경로를 직접 사용할 수 없으므로, 
**반드시 API URL**을 통해 접근해야 합니다:
```
http://localhost:5000/api/images/file/1?user_id=1234
```

### 3. 슬롯 번호 충돌 방지

같은 사용자가 같은 슬롯 번호에 이미지를 저장하려고 하면 DB 에러가 발생합니다.
이를 방지하기 위해 업로드/생성 전에 반드시 빈 슬롯을 확인합니다.

---

## 🎯 API 엔드포인트 요약

| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/api/images/slots/{user_id}` | 슬롯 상태 조회 |
| GET | `/api/images/{user_id}` | 사용자 이미지 목록 |
| GET | `/api/images/file/{img_id}?user_id={user_id}` | 이미지 파일 서빙 |
| POST | `/api/images/upload` | 이미지 업로드 |
| DELETE | `/api/images/{img_id}?user_id={user_id}` | 이미지 삭제 |
| POST | `/api/generated-images/generate/{user_id}` | Gemini 이미지 생성 |

---

## 📞 문의

이미지 슬롯 시스템 관련 문의: [2025.11.13]

