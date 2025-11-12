# Vision AI 분석 결과를 활용한 AI 대화 기능

## 기능 설명

사용자가 업로드한 이미지의 Vision AI 분석 결과를 AI 대화에 자동으로 활용하는 기능입니다.

### 작동 방식

1. 사용자가 이미지 업로드
2. Vision AI가 이미지 분석 (객체, 스타일, 감성, 캡션)
3. 분석 결과가 `vision/results/` 폴더에 JSON으로 저장
4. AI 응답 생성 시 최근 5개의 분석 결과를 자동으로 로드
5. Perplexity AI가 사진 정보를 활용하여 회상 유도 대화 생성

## 분석 결과 활용 예시

### 업로드된 이미지 분석 결과
```json
{
  "vision_analysis": {
    "raw_objects": ["bottle", "bowl", "knife", "person"],
    "era_style": "Traditional Korean Style, Casual Candid Photo",
    "emotion_vibe": "Family Bonding, Pride And Achievement, Celebration And Festivity",
    "descriptive_caption": "a photography of a man in a kitchen"
  }
}
```

### AI가 받는 시스템 프롬프트

```
대화 상대방 정보:
- 이름: 홍길동
- 성별: 남성
- 생년월일: 1945-03-15
- 고향: 경기도

업로드된 사진 분석 결과:

[사진 1]
- 사진 속 물건/사람: bottle, bowl, knife, person
- 사진 스타일: Traditional Korean Style, Casual Candid Photo
- 사진의 분위기: Family Bonding, Pride And Achievement, Celebration And Festivity
- 사진 설명: a photography of a man in a kitchen

답변은 친근하고 대화체 스타일로 작성해 주세요.
질문자는 80대 한국인이고 과거 회상 및 치매 예방을 위해 대화 중입니다.
업로드된 사진 분석 결과를 활용하여 사진 속 추억에 대해 이야기를 나누세요.
사진 속 물건, 사람, 장소, 분위기를 언급하며 과거 회상을 유도하세요.
```

### AI 응답 예시

```
사진을 보니 주방에서 정성스럽게 요리하시는 모습이 담겨있네요! 
병, 그릇, 칼이 보이는 걸 보니 특별한 음식을 준비하셨나 봐요. 
가족들과 함께 축하할 일이 있으셨나요? 어떤 음식을 만드셨는지 궁금하네요.
```

## 시스템 구성

```
1. 사용자 이미지 업로드
   ↓
2. Vision AI 분석 → vision/results/*.json 저장
   {
     "vision_analysis": {
       "raw_objects": [...],
       "era_style": "...",
       "emotion_vibe": "...",
       "descriptive_caption": "..."
     }
   }
   ↓
3. 사용자 메시지 입력
   ↓
4. AI 응답 생성 요청 (POST /api/chat/generate-ai-response)
   ↓
5. vision_service.get_latest_vision_analyses(limit=5)
   - 최근 5개의 JSON 파일 로드
   - vision_analysis 부분만 추출
   ↓
6. perplexity_service.generate_ai_response()
   - 사용자 정보 + 이미지 분석 결과를 시스템 프롬프트에 포함
   - Perplexity API 호출
   ↓
7. AI 응답을 chats 테이블에 저장 (speaker_role=1)
   ↓
8. 프론트엔드에 응답 전달
```

## 구현 파일

### 1. vision_service.py

새로운 함수 추가:

```python
def get_latest_vision_analyses(limit: int = 5) -> List[Dict[str, Any]]:
    """
    vision/results 폴더에서 최근 분석 결과들을 가져옴
    
    Returns:
        [
            {
                'image_name': 'photo1',
                'analysis': {
                    'raw_objects': [...],
                    'era_style': '...',
                    'emotion_vibe': '...',
                    'descriptive_caption': '...'
                }
            },
            ...
        ]
    """
```

### 2. app.py

`generate_ai_response_endpoint` 수정:

```python
# 3-1. Vision AI 분석 결과 가져오기
vision_analyses = []
try:
    from vision_service import get_latest_vision_analyses
    vision_analyses = get_latest_vision_analyses(limit=5)
    if vision_analyses:
        logger.info(f"이미지 분석 결과 {len(vision_analyses)}개 로드됨")
except Exception as e:
    logger.warning(f"Vision 분석 결과 로드 실패 (계속 진행): {e}")

# 4. Perplexity API로 AI 응답 생성
ai_response_text = generate_ai_response(
    user_message=recent_message.chat_content,
    user_info=user_info,
    vision_analyses=vision_analyses  # 이미지 분석 결과 추가
)
```

### 3. perplexity_service.py

#### build_system_content_with_user_info 수정:

```python
def build_system_content_with_user_info(
    user_info: Dict[str, str],
    vision_analyses: Optional[List[Dict[str, any]]] = None,  # 파라미터 추가
    reference_links: Optional[List[str]] = None
) -> str:
    # ... (기존 사용자 정보 생성)
    
    # Vision AI 분석 결과 추가
    vision_context = ""
    if vision_analyses and len(vision_analyses) > 0:
        vision_context = "\n\n업로드된 사진 분석 결과:\n"
        for idx, item in enumerate(vision_analyses, 1):
            analysis = item.get('analysis', {})
            vision_context += f"\n[사진 {idx}]\n"
            vision_context += f"- 사진 속 물건/사람: {', '.join(analysis.get('raw_objects', []))}\n"
            vision_context += f"- 사진 스타일: {analysis.get('era_style', '')}\n"
            vision_context += f"- 사진의 분위기: {analysis.get('emotion_vibe', '')}\n"
            vision_context += f"- 사진 설명: {analysis.get('descriptive_caption', '')}\n"
    
    # 사진이 있을 때 추가 지시사항
    if vision_analyses and len(vision_analyses) > 0:
        base_instruction += (
            "업로드된 사진 분석 결과를 활용하여 사진 속 추억에 대해 이야기를 나누세요. "
            "사진 속 물건, 사람, 장소, 분위기를 언급하며 과거 회상을 유도하세요. "
        )
```

#### generate_ai_response 수정:

```python
def generate_ai_response(
    user_message: str,
    user_info: Dict[str, str],
    vision_analyses: Optional[List[Dict[str, any]]] = None,  # 파라미터 추가
    api_key: Optional[str] = None
) -> str:
    # 시스템 콘텐츠 생성 (이미지 분석 결과 포함)
    system_content = build_system_content_with_user_info(
        user_info=user_info,
        vision_analyses=vision_analyses
    )
```

## 사용 예시

### 시나리오 1: 주방 사진 업로드

1. **사용자 행동**:
   - 주방에서 요리하는 사진 업로드
   - "이 사진 기억나세요?" 메시지 전송

2. **Vision AI 분석**:
   ```json
   {
     "raw_objects": ["person", "bowl", "knife", "bottle"],
     "era_style": "Traditional Korean Style",
     "emotion_vibe": "Family Bonding, Celebration",
     "descriptive_caption": "a man cooking in a kitchen"
   }
   ```

3. **AI 응답**:
   ```
   사진을 보니 주방에서 맛있는 음식을 준비하시는 모습이네요!
   그릇과 병이 보이는 걸 보니 가족 모임을 준비하셨나 봐요.
   어떤 특별한 날이었는지 기억나세요?
   ```

### 시나리오 2: 여러 사진 업로드 후 대화

1. **사용자가 5장의 가족 사진 업로드**
2. **각 사진마다 Vision AI 분석 완료**
3. **사용자**: "옛날 사진들을 보니 어떠세요?"
4. **AI**: 
   ```
   5장의 사진을 보니 참 많은 추억이 담겨있네요!
   가족들과 함께한 모습, 전통 한복을 입은 순간, 축제 분위기...
   이 중에서 가장 기억에 남는 순간은 어떤 건가요?
   ```

## 로그 예시

### 백엔드 로그

```
INFO:__main__:사용자 조회 시작: user_id=1234
INFO:__main__:사용자 찾음: 홍길동
INFO:__main__:최근 메시지: 이 사진 기억나세요?...
INFO:vision_service:✅ 5개의 이미지 분석 결과 로드
INFO:__main__:이미지 분석 결과 5개 로드됨
INFO:__main__:Perplexity API 호출 시작
INFO:__main__:Perplexity API 응답: 사진을 보니 주방에서 정성스럽게 요리하시는 모습이...
```

### 시스템 프롬프트 (실제 전송)

```
최신 웹 검색 결과와 인용 링크를 반드시 포함해 답변하되,
특히 다음 링크의 내용을 우선 참고하세요:
- http://www.100세데이케어센터.com/page/page69
- https://www.nid.or.kr/info/dementia_info.aspx

대화 상대방 정보:
- 이름: 홍길동
- 성별: 남성
- 생년월일: 1945-03-15
- 고향: 경기도

업로드된 사진 분석 결과:

[사진 1]
- 사진 속 물건/사람: bottle, bowl, knife, person
- 사진 스타일: Traditional Korean Style, Casual Candid Photo
- 사진의 분위기: Family Bonding, Pride And Achievement, Celebration And Festivity
- 사진 설명: a photography of a man in a kitchen

답변은 친근하고 대화체 스타일로 작성해 주세요.
질문자는 80대 한국인이고 과거 회상 및 치매 예방을 위해 대화 중입니다.
위 사용자 정보를 참고하여 개인화된 대화를 진행하세요.
업로드된 사진 분석 결과를 활용하여 사진 속 추억에 대해 이야기를 나누세요.
사진 속 물건, 사람, 장소, 분위기를 언급하며 과거 회상을 유도하세요.
마지막에는 상대의 회상을 불러올 수 있는 질문이나 주제를 하여 답변을 하도록 유도하세요.
응답은 80토큰 이하이며 2줄 이내의 짧고 완전한 문장으로 마무리해 주세요.
문장이 중간에 끊기지 않게 끝맺음을 자연스럽게 하세요.
```

## 장점

### 1. 자동 컨텍스트 통합
- 이미지 업로드만 하면 자동으로 분석 결과가 대화에 활용됨
- 사용자가 별도로 설정할 필요 없음

### 2. 회상 치료 효과
- 사진 속 구체적인 요소(물건, 사람, 장소)를 언급
- 시대/스타일 정보로 과거 시절 회상
- 감성/분위기로 감정 기억 자극

### 3. 다중 이미지 지원
- 최근 5개까지 자동으로 로드
- 여러 사진을 종합적으로 활용한 대화 가능

### 4. 실패 시 안전성
- Vision 결과 로드 실패 시에도 일반 대화는 계속됨
- 로그에만 경고 남기고 정상 동작

## 설정

### 최대 분석 결과 개수 변경

`app.py` 626번째 줄:

```python
vision_analyses = get_latest_vision_analyses(limit=5)  # 5개 → 원하는 개수
```

### 사진 정보 표시 형식 변경

`perplexity_service.py` 103-125번째 줄:

```python
# 현재: 모든 정보 표시
vision_context += f"- 사진 속 물건/사람: {', '.join(objects)}\n"
vision_context += f"- 사진 스타일: {era_style}\n"
vision_context += f"- 사진의 분위기: {emotion}\n"
vision_context += f"- 사진 설명: {caption}\n"

# 예시: 캡션만 표시
vision_context += f"- {caption}\n"
```

### AI 응답 길이 조절

`perplexity_service.py` 141번째 줄:

```python
"응답은 80토큰 이하이며 2줄 이내의 짧고 완전한 문장으로 마무리해 주세요."
# → "응답은 150토큰 이하이며 3-4줄로 작성해주세요."
```

## 문제 해결

### 1. Vision 결과가 로드되지 않음

```bash
# vision/results 폴더 확인
ls -la /home/web-77/memory/vision/results/

# JSON 파일 내용 확인
cat /home/web-77/memory/vision/results/*.json | jq '.vision_analysis'
```

### 2. AI가 사진 정보를 활용하지 않음

- Perplexity API 응답 확인
- 시스템 프롬프트에 vision_context가 포함되었는지 로그 확인
- API 토큰 길이 제한으로 잘릴 수 있음 (limit 줄이기)

### 3. 응답 속도가 느림

- Vision 결과 로드 개수 줄이기 (limit=5 → 3)
- 분석 결과에서 필요한 정보만 전송

## 추가 개선 사항 (선택)

### 1. 사용자별 이미지 관리
- 현재는 모든 사용자의 이미지를 공유
- 사용자별로 분리하려면 JSON에 user_id 추가 필요

### 2. 이미지-채팅 연결
- 특정 채팅에 연결된 이미지만 로드
- `chats` 테이블에 `image_id` 컬럼 추가

### 3. 분석 결과 캐싱
- 매번 파일을 읽지 않고 메모리에 캐시
- Redis나 in-memory dict 사용

### 4. 감정 기반 추천
- 사진의 emotion_vibe에 따라 질문 스타일 변경
- 긍정적 감정 → 축제/축하 질문
- 향수 감정 → 과거 회상 질문

## 테스트 시나리오

### 1. 기본 테스트

```bash
# 1. 이미지 업로드
curl -X POST http://localhost:5000/api/vision/analyze \
  -F "image=@/path/to/photo.jpg"

# 2. 결과 확인
ls -la /home/web-77/memory/vision/results/
cat /home/web-77/memory/vision/results/*.json

# 3. 채팅 메시지 전송 (프론트엔드에서)
# "이 사진 기억나세요?"

# 4. AI 응답에 사진 정보가 포함되었는지 확인
```

### 2. 다중 이미지 테스트

```bash
# 5장의 사진 연속 업로드
for i in {1..5}; do
  curl -X POST http://localhost:5000/api/vision/analyze \
    -F "image=@/path/to/photo${i}.jpg"
  sleep 2
done

# 채팅에서 "사진들을 보니 어떤 생각이 드시나요?" 전송
# AI가 여러 사진을 종합하여 응답하는지 확인
```

## 관련 문서

- [Vision AI 이미지 분석 기능](README_VISION.md)
- [채팅 자동 정리 스케줄러](README_SCHEDULER.md)
- [데이터베이스 구조](README_DATABASE.md)

## 라이선스

이 코드는 치매 예방 서비스의 일부입니다.


