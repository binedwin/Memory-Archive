# 채팅 자동 정리 스케줄러

## 기능 설명

매일 오전 12시에 자동으로 다음 작업을 수행합니다:

1. **채팅 요약 생성**
   - 모든 사용자의 채팅 내용을 AI(Perplexity)로 요약
   - 요약 내용을 `accounts.summary` 필드에 저장 (200자 이내)
   - 대화 주제, 언급된 장소/사람, 특별한 기억 등을 중심으로 요약

2. **오래된 채팅 삭제**
   - 각 사용자별로 최근 20개의 채팅만 유지
   - 20개를 초과하는 오래된 채팅은 자동 삭제
   - `chat_created_at` 기준으로 정렬

## 설치 방법

### 1. 패키지 설치

```bash
cd /home/web-77/memory/front/backend
source venv/bin/activate
pip install apscheduler==3.10.4
```

### 2. 서버 재시작

```bash
# 기존 서버 중지 (Ctrl+C)
# 서버 재시작
python app.py
```

## 사용 방법

### 자동 실행
- 서버가 시작되면 스케줄러가 자동으로 시작됩니다
- 매일 오전 12시(00:00)에 자동으로 실행됩니다
- 서버 로그에서 다음 메시지를 확인할 수 있습니다:
  ```
  📅 스케줄러 시작: 매일 오전 12시에 채팅 정리 작업 실행
  다음 실행 예정: 2025-11-13 00:00:00
  ```

### 수동 실행 (테스트용)

API를 통해 즉시 실행할 수 있습니다:

```bash
curl -X POST http://localhost:5000/api/admin/cleanup-chats-now
```

또는 브라우저에서:
```
POST http://localhost:5000/api/admin/cleanup-chats-now
```

응답 예시:
```json
{
  "success": true,
  "message": "채팅 정리 작업이 완료되었습니다."
}
```

## 로그 확인

서버 로그에서 다음과 같은 정보를 확인할 수 있습니다:

```
============================================================
🕛 채팅 요약 및 정리 작업 시작
실행 시간: 2025-11-13 00:00:00.123456
============================================================
총 5명의 사용자 처리 시작

처리 중: 사용자 1234 (홍길동)
  - 총 채팅 개수: 35개
  - 요약 생성 완료: 홍길동님은 고향인 경기도에 대한 추억을 이야기하며...
  - 오래된 채팅 15개 삭제 완료
  ✅ 사용자 1234 처리 완료

처리 중: 사용자 5678 (김철수)
  - 총 채팅 개수: 10개
  - 요약 생성 완료: 최근 가족과의 여행에 대해...
  - 채팅이 20개 이하이므로 삭제하지 않습니다.
  ✅ 사용자 5678 처리 완료

============================================================
✅ 모든 사용자 채팅 정리 완료
============================================================
```

## 작동 원리

### 1. 스케줄러 시작 (`scheduler_service.py`)
- `start_scheduler()` 함수가 서버 시작 시 호출됨
- APScheduler의 AsyncIOScheduler 사용
- CronTrigger로 매일 00:00에 실행 설정

### 2. 채팅 정리 프로세스
```
1. 모든 사용자 조회
   ↓
2. 각 사용자별 처리:
   a. 해당 사용자의 모든 채팅 조회
   b. 채팅 내용을 Perplexity AI로 요약
   c. accounts.summary 업데이트
   d. 최근 20개만 남기고 나머지 삭제
   ↓
3. 변경사항 커밋
```

### 3. AI 요약 생성
- `perplexity_service.py`의 `perplexity_chat` 함수 사용
- 사용자의 모든 채팅 내용을 전달
- 200자 이내로 핵심만 요약
- 요약 실패 시 에러 로그 남기고 계속 진행

## 설정 변경

### 스케줄 시간 변경
`scheduler_service.py` 파일에서 수정:

```python
# 현재: 매일 오전 12시
scheduler.add_job(
    summarize_and_cleanup_chats,
    CronTrigger(hour=0, minute=0),  # ← 여기 수정
    ...
)

# 예시:
# 매일 오전 2시: CronTrigger(hour=2, minute=0)
# 매일 오후 11시: CronTrigger(hour=23, minute=0)
# 매주 월요일 오전 12시: CronTrigger(day_of_week='mon', hour=0, minute=0)
```

### 유지할 채팅 개수 변경
`scheduler_service.py`의 `process_user_chats` 함수에서 수정:

```python
# 현재: 최근 20개 유지
if chat_count > 20:
    chats_to_keep = all_chats[:20]  # ← 여기 수정
    ...
    delete_count = chat_count - 20  # ← 여기도 수정
```

### 요약 길이 변경
`scheduler_service.py`의 `generate_chat_summary` 함수에서 수정:

```python
# 현재: 200자 제한
if len(summary) > 200:
    summary = summary[:197] + "..."  # ← 여기 수정
```

## 주의사항

1. **환경 변수 확인**
   - `.env` 파일에 `PERPLEXITY_API_KEY`가 설정되어 있어야 합니다
   - API 키가 없으면 요약 생성이 실패합니다

2. **데이터베이스 백업**
   - 채팅 삭제는 복구할 수 없습니다
   - 중요한 데이터는 미리 백업하세요

3. **API 사용량**
   - 사용자가 많을수록 Perplexity API 호출이 증가합니다
   - API 사용량과 비용을 확인하세요

4. **서버 리소스**
   - 사용자가 많으면 처리 시간이 길어질 수 있습니다
   - 필요시 스케줄 시간을 트래픽이 적은 시간대로 변경하세요

## 문제 해결

### 스케줄러가 시작되지 않는 경우
1. `apscheduler` 패키지 설치 확인
2. 서버 로그에서 에러 메시지 확인
3. Python 버전 확인 (3.8 이상 필요)

### 요약이 생성되지 않는 경우
1. `.env` 파일의 `PERPLEXITY_API_KEY` 확인
2. 인터넷 연결 확인
3. Perplexity API 상태 확인

### 채팅이 삭제되지 않는 경우
1. 데이터베이스 연결 확인
2. 사용자 권한 확인
3. 로그에서 SQL 에러 확인

## 파일 구조

```
backend/
├── app.py                    # FastAPI 메인 앱 (스케줄러 시작/종료)
├── scheduler_service.py      # 스케줄러 로직 (새로 추가)
├── perplexity_service.py     # AI 요약 생성
├── database.py               # 데이터베이스 연결 (세션 컨텍스트 추가)
├── models.py                 # 데이터베이스 모델
├── requirements.txt          # 패키지 목록 (apscheduler 추가)
└── README_SCHEDULER.md       # 이 문서
```

## API 엔드포인트

### 수동 실행 API
- **URL**: `/api/admin/cleanup-chats-now`
- **Method**: `POST`
- **설명**: 채팅 정리 작업을 즉시 실행 (테스트용)
- **응답**:
  ```json
  {
    "success": true,
    "message": "채팅 정리 작업이 완료되었습니다."
  }
  ```

## 테스트 방법

### 1. 테스트 데이터 준비
```sql
-- 사용자 1234에게 30개의 채팅 추가 (예시)
INSERT INTO chats (user_id, speaker_role, chat_content, chat_created_at)
VALUES 
  ('1234', 0, '안녕하세요', NOW()),
  ('1234', 1, '안녕하세요! 반갑습니다.', NOW()),
  ...
```

### 2. 수동 실행으로 테스트
```bash
curl -X POST http://localhost:5000/api/admin/cleanup-chats-now
```

### 3. 결과 확인
```sql
-- summary 업데이트 확인
SELECT user_id, summary FROM accounts WHERE user_id = '1234';

-- 채팅 개수 확인 (20개 이하여야 함)
SELECT COUNT(*) FROM chats WHERE user_id = '1234';
```

## 추가 개선 사항 (선택)

향후 추가할 수 있는 기능들:

1. **이메일 알림**: 정리 작업 완료 시 관리자에게 이메일 발송
2. **통계 저장**: 삭제된 채팅 수, 처리 시간 등을 별도 테이블에 기록
3. **선택적 요약**: 채팅 개수가 적으면 요약 생략
4. **다국어 지원**: 다른 언어 사용자를 위한 요약 생성
5. **우선순위**: VIP 사용자 먼저 처리

## 라이선스

이 코드는 치매 예방 서비스의 일부입니다.


