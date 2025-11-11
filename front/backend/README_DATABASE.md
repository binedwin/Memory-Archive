# MySQL 데이터베이스 연결 가이드

## 📋 구성 완료 사항

### 1. 생성된 파일
- ✅ `database.py` - 데이터베이스 연결 및 세션 관리
- ✅ `models.py` - SQLAlchemy ORM 모델 정의
- ✅ `.gitignore` - 환경 변수 파일 보안
- ✅ `requirements.txt` - 필요한 패키지 목록 업데이트
- ✅ `app.py` - 데이터베이스 연결 통합

### 2. 데이터베이스 테이블
- `accounts` - 사용자 계정
- `account_images` - 사용자 이미지
- `chats` - 채팅 메시지
- `records` - 활동 기록

---

## 🚀 설정 방법

### 1단계: .env 파일 생성

백엔드 폴더(`/home/web-77/memory/front/backend/`)에 `.env` 파일을 생성하고 다음 내용을 추가하세요:

```bash
# MySQL Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=webroqkfwk2025
DB_NAME=UserDB

# Database URL
DATABASE_URL=mysql+aiomysql://root:webroqkfwk2025@localhost:3306/UserDB

# Application Settings
APP_ENV=development
DEBUG=True
```

### 2단계: Python 패키지 설치

```bash
cd /home/web-77/memory/front/backend
pip install -r requirements.txt
```

설치되는 패키지:
- `sqlalchemy` - ORM 라이브러리
- `pymysql` - MySQL 드라이버
- `aiomysql` - 비동기 MySQL 지원
- `python-dotenv` - 환경 변수 관리
- `cryptography` - 보안 암호화
- `passlib[bcrypt]` - 비밀번호 해싱

### 3단계: MySQL 서버 확인

MySQL 서버가 실행 중인지 확인:

```bash
sudo systemctl status mysql
# 또는
mysql -u root -p
```

### 4단계: 서버 실행

```bash
python app.py
```

또는

```bash
uvicorn app:app --host 0.0.0.0 --port 5000 --reload
```

---

## 🧪 테스트

### 1. 서버 및 DB 연결 확인

서버 시작 시 자동으로 데이터베이스 연결을 테스트합니다.

콘솔에 다음과 같이 표시되면 성공:
```
✅ 데이터베이스 연결 성공!
```

### 2. Health Check API 호출

브라우저에서 접속:
```
http://localhost:5000/api/health
```

또는 curl 명령:
```bash
curl http://localhost:5000/api/health
```

성공 응답:
```json
{
  "status": "ok",
  "message": "백엔드 서버가 정상적으로 실행 중입니다. DB 연결: ✅ 성공"
}
```

### 3. API 문서 확인

Swagger UI:
```
http://localhost:5000/docs
```

ReDoc:
```
http://localhost:5000/redoc
```

---

## 📊 데이터베이스 스키마

### accounts 테이블
```sql
- user_id (VARCHAR(20), PK) - 사용자 ID
- password (VARCHAR(255)) - 암호화된 비밀번호
- name (VARCHAR(20)) - 이름
- gender (VARCHAR(10)) - 성별
- birth_date (DATE) - 생년월일
- hometown (VARCHAR(100)) - 고향
- summary (VARCHAR(200)) - 요약 정보
```

### account_images 테이블
```sql
- img_id (INT, PK, AUTO_INCREMENT) - 이미지 ID
- user_id (VARCHAR(20), FK) - 사용자 ID
- img_url (VARCHAR(200)) - 이미지 경로
```

### chats 테이블
```sql
- chat_id (INT, PK, AUTO_INCREMENT) - 채팅 ID
- user_id (VARCHAR(20), FK) - 사용자 ID
- speaker_role (TINYINT) - 화자 (0:사용자, 1:AI)
- chat_content (VARCHAR(300)) - 대화 내용
- chat_created_at (DATETIME) - 생성 시간
```

### records 테이블
```sql
- record_id (INT, PK, AUTO_INCREMENT) - 기록 ID
- user_id (VARCHAR(20), FK) - 사용자 ID
- record_date (DATE) - 기록 날짜
- topic (VARCHAR(200)) - 주제
- conversation_count (INT) - 대화 수
- risk_level (VARCHAR(20)) - 위험도
```

---

## 💡 다음 구현 예정 기능

### 회원 관리
- [ ] `POST /api/auth/register` - 회원가입
- [ ] `POST /api/auth/login` - 로그인
- [ ] `GET /api/users/{user_id}` - 사용자 정보 조회
- [ ] `PUT /api/users/{user_id}` - 사용자 정보 수정
- [ ] `DELETE /api/users/{user_id}` - 회원 탈퇴

### 채팅 관리
- [ ] `POST /api/chats` - 채팅 메시지 저장
- [ ] `GET /api/chats/{user_id}` - 채팅 기록 조회
- [ ] `DELETE /api/chats/{chat_id}` - 채팅 삭제

### 활동 기록
- [ ] `POST /api/records` - 활동 기록 저장
- [ ] `GET /api/records/{user_id}` - 활동 기록 조회
- [ ] `GET /api/records/{user_id}/date/{date}` - 특정 날짜 기록 조회

### 이미지 관리
- [ ] `POST /api/images/upload` - 이미지 업로드
- [ ] `GET /api/images/{user_id}` - 사용자 이미지 목록 조회
- [ ] `DELETE /api/images/{img_id}` - 이미지 삭제

---

## 🔧 문제 해결

### 연결 오류가 발생하는 경우

1. **MySQL 서버가 실행 중인지 확인**
   ```bash
   sudo systemctl start mysql
   ```

2. **데이터베이스 존재 확인**
   ```bash
   mysql -u root -p -e "SHOW DATABASES;"
   ```

3. **사용자 권한 확인**
   ```bash
   mysql -u root -p -e "SHOW GRANTS FOR 'root'@'localhost';"
   ```

4. **포트 확인**
   ```bash
   sudo netstat -tlnp | grep 3306
   ```

### 패키지 설치 오류

```bash
# pip 업그레이드
pip install --upgrade pip

# 개별 설치
pip install sqlalchemy pymysql aiomysql python-dotenv cryptography passlib bcrypt
```

---

## 🔐 보안 권장 사항

1. **.env 파일은 절대 Git에 커밋하지 마세요**
   - 이미 `.gitignore`에 추가되어 있습니다

2. **프로덕션 환경에서는:**
   - 강력한 비밀번호 사용
   - CORS 설정을 특정 도메인으로 제한
   - HTTPS 사용
   - 환경 변수를 서버 환경 변수로 관리
   - 비밀번호는 반드시 해싱하여 저장 (bcrypt 사용)

3. **데이터베이스 백업 정기적으로 수행**

---

## 📞 추가 지원이 필요하시면

구현하고 싶은 API가 있거나 문제가 발생하면 언제든지 말씀해주세요!

