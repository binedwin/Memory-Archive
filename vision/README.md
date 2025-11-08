# 🎨 Vision AI Image Analysis & Regeneration

노년층을 위한 AI 딥리콜 MVP 프로젝트의 Vision AI 파이프라인
- **기간**: 2025.10.23 ~ 2025.11.18 (4주)
- **목표**: 사진 분석 → 메타데이터 추출 → AI 이미지 재생성

---

## 📋 프로젝트 개요

이 프로젝트는 두 개의 독립적인 파이프라인으로 구성되어 있습니다:

1. **Vision AI 분석 파이프라인**: 사진에서 객체, 스타일, 감성 메타데이터 추출
2. **AI 이미지 재생성 파이프라인**: 메타데이터를 기반으로 새로운 이미지 생성

```
원본 이미지 → Vision AI 분석 → JSON 메타데이터 → AI 이미지 생성 → 재생성된 이미지
```

---

## 🏗️ 아키텍처

### 파이프라인 1: Vision AI 분석
```
image.png
    ↓
[YOLOv8 객체 탐지] → raw_objects: ["person", "umbrella"]
    ↓
[CLIP 스타일 분석] → era_style: "2020S Contemporary Style"
    ↓
[CLIP 감성 분석] → emotion_vibe: "Pride And Achievement"
    ↓
[BLIP-2 캡션 생성] → descriptive_caption: "two leaders shaking hands"
    ↓
results/image_20251031_233441.json
```

### 파이프라인 2: AI 이미지 재생성
```
data.json (Vision AI 분석 결과)
    ↓
[Gemini 프롬프트 개선] → "Two leaders shaking hands, formal photography..."
    ↓
[Gemini 이미지 생성] → PNG 이미지 (1.4MB)
    ↓
generated_images/gemini_generated_20251102_160726.png
```

---

## 🚀 빠른 시작

### 1. 환경 설정

```bash
# 저장소 클론
git clone <repository-url>
cd vision

# 가상환경 생성 (선택사항)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 패키지 설치
pip install -r requirements.txt
```

### 2. API 키 설정

`.env` 파일을 생성하고 다음 내용을 추가:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

**API 키 발급**: https://aistudio.google.com/app/apikey

### 3. 실행

#### 📷 Vision AI 분석 (파이프라인 1)

```bash
python test_full_pipeline.py
```

**출력**: `results/image_YYYYMMDD_HHMMSS.json`

#### 🎨 AI 이미지 재생성 (파이프라인 2)

```bash
# data.json에 분석 결과가 있는지 확인 후 실행
python test_gemini_image.py
```

**출력**: `generated_images/gemini_generated_YYYYMMDD_HHMMSS.png`

---

## 📁 프로젝트 구조

```
vision/
├── models/                          # Vision AI 분석 모듈
│   ├── yolo_detector.py            # YOLOv8 객체 탐지
│   ├── clip_analyzer.py            # CLIP 스타일/감성 분석
│   ├── caption_generator.py        # BLIP-2 캡션 생성
│   └── result_manager.py           # JSON 결과 관리
│
├── image_models/                    # AI 이미지 생성 모듈
│   ├── gemini_image_generator.py   # Gemini 통합 생성 모듈 ⭐
│   ├── data_loader.py              # 데이터 로더
│   ├── gemini_prompt_enhancer.py   # (백업) 독립 프롬프트 개선
│   └── prompt_builder.py           # (백업) 기본 프롬프트 빌더
│
├── test_full_pipeline.py           # Vision AI 분석 실행 스크립트
├── test_gemini_image.py            # AI 이미지 생성 실행 스크립트
│
├── results/                        # Vision AI 분석 결과 (JSON)
├── generated_images/               # 생성된 이미지 (PNG)
│
├── data.json                       # 입력 데이터 (분석 결과 복사본)
├── image.png                       # 테스트용 원본 이미지
├── yolov8n.pt                      # YOLO 모델 가중치
│
├── requirements.txt
└── README.md
```

---

## 🔧 주요 모듈 설명

### Vision AI 분석 모듈 (`models/`)

#### `yolo_detector.py`
```python
from models.yolo_detector import YOLODetector

yolo = YOLODetector(model_size="n")
objects = yolo.get_raw_objects("image.png")
# 출력: ["person", "umbrella", "chair"]
```

#### `clip_analyzer.py`
```python
from models.clip_analyzer import CLIPAnalyzer

clip = CLIPAnalyzer()
era_style, emotion_vibe = clip.analyze_all("image.png")
# 출력: ("1980s Vintage", "Nostalgia, Warmth")
```

#### `caption_generator.py`
```python
from models.caption_generator import CaptionGenerator

caption_gen = CaptionGenerator(model_size="base")
caption = caption_gen.generate_descriptive_caption("image.png")
# 출력: "two people shaking hands at ceremony"
```

#### `result_manager.py`
```python
from models.result_manager import ResultManager

manager = ResultManager()
saved_path = manager.save_result(
    image_path="image.png",
    raw_objects=objects,
    era_style=era_style,
    emotion_vibe=emotion_vibe,
    descriptive_caption=caption,
    processing_time=10.24
)
# 출력: results/image_20251031_233441.json
```

### AI 이미지 생성 모듈 (`image_models/`)

#### `gemini_image_generator.py` ⭐
```python
from image_models.gemini_image_generator import GeminiImageGenerator

# 초기화
generator = GeminiImageGenerator()

# JSON 파일에서 직접 이미지 생성
image_path = generator.generate_from_json("data.json")
# 출력: generated_images/gemini_generated_20251102_160726.png
```

**내부 프로세스**:
1. `load_vision_data()`: JSON 파일 읽기
2. `create_enhanced_prompt()`: Gemini로 프롬프트 개선
3. `generate_image()`: Gemini로 이미지 생성
4. 파일 저장

---

## 📊 데이터 형식

### Vision AI 분석 결과 (JSON)

```json
{
  "metadata": {
    "image_path": "image.png",
    "image_name": "image",
    "analysis_timestamp": "2025-10-31T23:34:41.562201",
    "processing_time_seconds": 10.24
  },
  "vision_analysis": {
    "raw_objects": ["person", "umbrella"],
    "era_style": "2020S Contemporary Style, Formal Posed Photo",
    "emotion_vibe": "Pride And Achievement, Hope And Optimism, Joy And Happiness",
    "descriptive_caption": "a photography of president trump shaking hands with north korean leader kim jong"
  },
  "statistics": {
    "total_objects_detected": 2,
    "analysis_version": "1.0.0"
  }
}
```

---

## 🎯 주요 기능

### ✅ 현재 구현 완료 (Week 1-2)

- [x] YOLOv8 객체 탐지
- [x] CLIP 스타일/감성 분석
- [x] BLIP-2 캡션 생성
- [x] JSON 결과 저장
- [x] Gemini 프롬프트 개선
- [x] Gemini 이미지 생성
- [x] 정치인 이름 필터링 (콘텐츠 정책)

### 🚧 진행 중 (Week 3-4)

- [ ] FastAPI 서버 구축
- [ ] MySQL 데이터베이스 연동
- [ ] S3/GCS 클라우드 저장소 연동
- [ ] Perplexity API RAG 기능 통합
- [ ] React 프론트엔드 연동

---

## 🔑 API 키 및 모델

### 필수 API 키
- **Gemini API**: 프롬프트 개선 + 이미지 생성 (무료 할당량 사용 가능)
  - 발급: https://aistudio.google.com/app/apikey

### 사용 중인 모델
- **YOLOv8n**: 객체 탐지 (로컬 실행, `yolov8n.pt`)
- **CLIP**: 스타일/감성 분석 (Hugging Face)
- **BLIP-2**: 이미지 캡션 생성 (Hugging Face)
- **Gemini 2.5 Flash**: 프롬프트 개선
- **Gemini 2.5 Flash Image**: 이미지 생성

---

## 💡 사용 팁

### 1. 고품질 이미지 생성

`gemini_image_generator.py`의 30번 줄을 수정:

```python
# 기본 (빠르고 효율적)
prompt_model: str = "gemini-2.5-flash"

# 고품질 (더 정확한 프롬프트)
prompt_model: str = "gemini-2.5-pro"
```

### 2. 배치 처리

여러 이미지를 한 번에 처리:

```python
import glob
from image_models.gemini_image_generator import GeminiImageGenerator

generator = GeminiImageGenerator()

for json_file in glob.glob("results/*.json"):
    generator.generate_from_json(json_file)
```

### 3. 커스텀 프롬프트 수정

`gemini_image_generator.py`의 101-124번 줄에서 프롬프트 개선 로직을 커스터마이징할 수 있습니다.

---

## 🐛 문제 해결

### Q: "GEMINI_API_KEY 환경 변수가 설정되지 않았습니다"
**A**: `.env` 파일에 API 키를 추가하거나, 다음 명령어로 직접 설정:
```bash
# Windows PowerShell
$env:GEMINI_API_KEY="your_key_here"

# Linux/Mac
export GEMINI_API_KEY="your_key_here"
```

### Q: 생성된 이미지 크기가 0 bytes
**A**: Gemini 이미지 모델이 콘텐츠 정책 위반으로 거부한 것일 수 있습니다. 정치인 이름 등 민감한 내용이 포함되지 않았는지 확인하세요.

### Q: 모델 다운로드가 느림
**A**: CLIP, BLIP-2 모델은 처음 실행 시 Hugging Face에서 다운로드됩니다. 시간이 걸릴 수 있습니다.

---

## 📈 성능 지표

| 작업 | 평균 시간 | 비용 |
|------|-----------|------|
| Vision AI 분석 | ~10초 | 무료 |
| Gemini 프롬프트 개선 | ~2초 | 무료 (일 1,500회) |
| Gemini 이미지 생성 | ~8초 | 무료 (일 1,500회) |
| **전체 파이프라인** | **~20초** | **무료** |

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

프로젝트 관련 문의: [이정빈, 2025.10.22]

---

## 🗓️ 개발 일정

### ✅ Week 1 (완료)
- YOLOv8 객체 탐지 구현
- CLIP 스타일/감성 분석 구현
- 결과 JSON 저장

### ✅ Week 2 (완료)
- BLIP-2 캡션 생성 추가
- Gemini 이미지 생성 파이프라인 구축
- 통합 테스트

### 🚧 Week 3 (진행 중)
- FastAPI 서버 구축
- MySQL 연동
- S3/GCS 업로드 구현

### 📅 Week 4 (예정)
- Perplexity API 연동
- React 프론트엔드 연동
- 최종 테스트 및 배포


 source venv/bin/activate