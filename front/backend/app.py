"""
치매 예방 서비스 - FastAPI 백엔드 API 서버
CORS를 활성화하여 React 프론트엔드와 통신할 수 있도록 설정
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, Request
from fastapi.responses import Response, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import os
from dotenv import load_dotenv
load_dotenv()

import tempfile
import logging
from datetime import datetime
from pathlib import Path
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response as StarletteResponse



# 데이터베이스 관련 import
from database import get_db, test_connection, close_db
from models import (
    Account, AccountImage, Chat, Record,
    AccountCreate, AccountResponse, AccountLogin,
    ChatCreate, ChatResponse
)

# 인증 서비스 import
from auth_service import (
    hash_password, verify_password,
    validate_password, validate_user_id, validate_name, validate_gender
)

# 위험도 점수 변환 함수
def calculate_risk_level(score: int) -> str:
    """
    위험도 점수를 레벨로 변환
    1-39: 안전
    40-79: 경고
    80-100: 위험
    """
    if score < 40:
        return "안전"
    elif score < 80:
        return "경고"
    else:
        return "위험"

# TTS 서비스 import
try:
    from tts_service import text_to_speech
    print("✅ TTS 서비스 import 성공")
except ImportError as e:
    print(f"⚠️  TTS 서비스 import 실패 (ImportError): {e}")
    def text_to_speech(text):
        raise NotImplementedError("TTS 서비스가 구현되지 않았습니다. tts_service.py 파일을 확인하세요.")
except Exception as e:
    print(f"❌ TTS 서비스 import 실패 (기타 에러): {e}")
    def text_to_speech(text):
        raise NotImplementedError(f"TTS 서비스 로드 실패: {str(e)}")

# STT 서비스 import
try:
    from stt_service import speech_to_text
except ImportError:
    def speech_to_text(audio_file_path):
        raise NotImplementedError("STT 서비스가 구현되지 않았습니다. stt_service.py 파일을 확인하세요.")

# FastAPI 앱 생성
app = FastAPI(
    title="치매 예방 서비스 API",
    description="음성 인식(STT) 및 텍스트 음성 변환(TTS)을 제공하는 백엔드 API",
    version="1.0.0"
)

origins = [
    "http://localhost:5173",  # React 프론트엔드의 출처를 명시합니다.
    "http://127.0.0.1:5173",
    "http://220.69.240.143:5173",
      # 로컬 환경에 따라 127.0.0.1도 추가하는 것이 안전합니다.
    # 운영 환경에서는 여기에 실제 도메인 주소를 추가해야 합니다.
]

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 요청 로깅 미들웨어
class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        logger.info(f"요청 수신: {request.method} {request.url}")
        logger.info(f"헤더: {dict(request.headers)}")
        response = await call_next(request)
        logger.info(f"응답 전송: {response.status_code}")
        return response

# 요청 로깅 미들웨어 추가 (CORS 미들웨어보다 먼저)
app.add_middleware(LoggingMiddleware)

# CORS 설정 - React 프론트엔드에서 접근 가능하도록
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # ← ["*"] 대신 origins 변수 사용
    allow_credentials=True,  # ← 이제 가능
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],  # OPTIONS 명시적 추가
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,  # preflight 요청 캐시 시간
)


# 앱 시작/종료 이벤트
@app.on_event("startup")
async def startup_event():
    """서버 시작 시 데이터베이스 연결 확인 및 스케줄러 시작"""
    print("\n" + "="*60)
    print("🚀 FastAPI 서버 시작 중...")
    print("="*60)
    
    # 데이터베이스 연결 테스트
    db_connected = await test_connection()
    if db_connected:
        print("✅ MySQL 데이터베이스 연결 성공!")
    else:
        print("⚠️  MySQL 데이터베이스 연결 실패 - 일부 기능이 제한될 수 있습니다")
    
    # 스케줄러 시작
    try:
        from scheduler_service import start_scheduler
        start_scheduler()
        print("✅ 채팅 정리 스케줄러 시작 성공!")
    except Exception as e:
        print(f"⚠️  스케줄러 시작 실패: {e}")
    
    print("="*60 + "\n")


@app.on_event("shutdown")
async def shutdown_event():
    """서버 종료 시 정리 작업"""
    print("\n" + "="*60)
    print("👋 서버를 종료합니다...")
    
    # 스케줄러 종료
    try:
        from scheduler_service import stop_scheduler
        stop_scheduler()
        print("✅ 스케줄러 종료 완료")
    except Exception as e:
        print(f"⚠️  스케줄러 종료 실패: {e}")
    
    await close_db()
    print("="*60 + "\n")


# Pydantic 모델 정의
class TTSRequest(BaseModel):
    text: str

class HealthResponse(BaseModel):
    status: str
    message: str

class STTResponse(BaseModel):
    text: str

class ErrorResponse(BaseModel):
    error: str


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """서버 상태 확인"""
    return {
        "status": "ok", 
        "message": "백엔드 서버가 정상적으로 실행 중입니다."
    }


@app.get("/api/db/status")
async def db_status(db: AsyncSession = Depends(get_db)):
    """
    데이터베이스 연결 상태 및 테이블 정보 확인
    
    Returns:
        데이터베이스 연결 상태 및 각 테이블의 레코드 수
    """
    try:
        # 각 테이블의 레코드 수 조회
        from sqlalchemy import func
        
        account_count = await db.scalar(select(func.count()).select_from(Account))
        image_count = await db.scalar(select(func.count()).select_from(AccountImage))
        chat_count = await db.scalar(select(func.count()).select_from(Chat))
        record_count = await db.scalar(select(func.count()).select_from(Record))
        
        return {
            "status": "connected",
            "message": "MySQL 데이터베이스 연결 성공! ✅",
            "database": "UserDB",
            "host": "localhost:3306",
            "tables": {
                "accounts": account_count or 0,
                "account_images": image_count or 0,
                "chats": chat_count or 0,
                "records": record_count or 0
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"데이터베이스 연결 오류: {str(e)}"
        )


@app.get("/api/db/test")
async def db_test(db: AsyncSession = Depends(get_db)):
    """
    데이터베이스 쿼리 테스트
    
    Returns:
        테스트 쿼리 결과 및 샘플 데이터
    """
    try:
        # 간단한 테스트 쿼리
        from sqlalchemy import text
        result = await db.execute(text("SELECT 1 as test, DATABASE() as db_name"))
        test_row = result.fetchone()
        
        # 사용자 목록 조회 (최대 5명)
        query = select(Account).limit(5)
        result = await db.execute(query)
        users = result.scalars().all()
        
        user_list = [
            {
                "user_id": user.user_id,
                "name": user.name,
                "gender": user.gender,
                "birth_date": str(user.birth_date)
            }
            for user in users
        ]
        
        # 전체 사용자 수
        from sqlalchemy import func
        total_users = await db.scalar(select(func.count()).select_from(Account))
        
        return {
            "status": "success",
            "message": "데이터베이스 쿼리 실행 성공! ✅",
            "test_query": {
                "result": test_row[0] if test_row else None,
                "database": test_row[1] if test_row else None
            },
            "total_users": total_users or 0,
            "sample_users": user_list
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"데이터베이스 쿼리 오류: {str(e)}"
        )


# ============================================================
# 인증 API (회원가입, 로그인)
# ============================================================

@app.post("/api/auth/register", response_model=AccountResponse, status_code=201)
async def register(account_data: AccountCreate, db: AsyncSession = Depends(get_db)):
    """
    회원가입 API
    
    Args:
        account_data: 회원가입 정보 (user_id, password, name, gender, birth_date, hometown, summary)
        db: 데이터베이스 세션
        
    Returns:
        AccountResponse: 생성된 계정 정보 (비밀번호 제외)
    """
    try:
        # 1. 입력 데이터 유효성 검증
        is_valid, error_msg = validate_user_id(account_data.user_id)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        
        is_valid, error_msg = validate_password(account_data.password)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        
        is_valid, error_msg = validate_name(account_data.name)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        
        is_valid, error_msg = validate_gender(account_data.gender)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)
        
        # 2. 중복 ID 확인
        existing_user = await db.execute(
            select(Account).where(Account.user_id == account_data.user_id)
        )
        if existing_user.scalar_one_or_none():
            raise HTTPException(
                status_code=409, 
                detail="이미 사용 중인 아이디입니다."
            )
        
        # 3. 비밀번호 암호화
        
        hashed_password = hash_password(account_data.password)
        
        # 4. 새 계정 생성
        new_account = Account(
            user_id=account_data.user_id,
            password=hashed_password,
            name=account_data.name,
            gender=account_data.gender,
            birth_date=account_data.birth_date,
            hometown=account_data.hometown,
            summary=account_data.summary
        )
        
        db.add(new_account)
        await db.commit()
        await db.refresh(new_account)
        
        # 5. 응답 반환 (비밀번호 제외)
        return AccountResponse(
            user_id=new_account.user_id,
            name=new_account.name,
            gender=new_account.gender,
            birth_date=new_account.birth_date,
            hometown=new_account.hometown,
            summary=new_account.summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"회원가입 중 오류가 발생했습니다: {str(e)}"
        )


@app.post("/api/auth/login")
async def login(login_data: AccountLogin, db: AsyncSession = Depends(get_db)):
    """
    로그인 API
    
    Args:
        login_data: 로그인 정보 (user_id, password)
        db: 데이터베이스 세션
        
    Returns:
        dict: 로그인 결과 및 사용자 정보
    """
    try:
        # 1. 사용자 조회
        result = await db.execute(
            select(Account).where(Account.user_id == login_data.user_id)
        )
        user = result.scalar_one_or_none()
        
        # 2. 사용자 존재 여부 확인
        if not user:
            raise HTTPException(
                status_code=401,
                detail="아이디 또는 비밀번호가 올바르지 않습니다."
            )
        
        # 3. 비밀번호 검증
        if not verify_password(login_data.password, user.password):
            raise HTTPException(
                status_code=401,
                detail="아이디 또는 비밀번호가 올바르지 않습니다."
            )
        
        # 4. 로그인 성공 응답
        return {
            "success": True,
            "message": "로그인에 성공했습니다.",
            "user": {
                "user_id": user.user_id,
                "name": user.name,
                "gender": user.gender,
                "birth_date": str(user.birth_date),
                "hometown": user.hometown,
                "summary": user.summary
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"로그인 중 오류가 발생했습니다: {str(e)}"
        )


@app.get("/api/auth/check-id/{user_id}")
async def check_user_id(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    아이디 중복 확인 API
    
    Args:
        user_id: 확인할 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 사용 가능 여부
    """
    try:
        # 1. ID 유효성 검증
        is_valid, error_msg = validate_user_id(user_id)
        if not is_valid:
            return {
                "available": False,
                "message": error_msg
            }
        
        # 2. 중복 확인
        result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            return {
                "available": False,
                "message": "이미 사용 중인 아이디입니다."
            }
        
        return {
            "available": True,
            "message": "사용 가능한 아이디입니다."
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"아이디 확인 중 오류가 발생했습니다: {str(e)}"
        )


@app.get("/api/auth/user/{user_id}")
async def get_user_info(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자 정보 조회 API
    
    Args:
        user_id: 조회할 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        AccountResponse: 사용자 정보 (비밀번호 제외)
    """
    try:
        result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail="사용자를 찾을 수 없습니다."
            )
        
        return AccountResponse(
            user_id=user.user_id,
            name=user.name,
            gender=user.gender,
            birth_date=user.birth_date,
            hometown=user.hometown,
            summary=user.summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"사용자 정보 조회 중 오류가 발생했습니다: {str(e)}"
        )

# ============================================================
# Records 자동 업데이트 헬퍼 함수
# ============================================================

async def update_record_for_today(user_id: str, db: AsyncSession):
    """
    채팅 저장 후 오늘 날짜의 records 테이블을 자동으로 업데이트
    - speaker_role=0인 메시지 개수를 카운트하여 conversation_count 업데이트
    - GDS 기준으로 대화 내용 분석하여 위험도 평가
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
    """
    try:
        from sqlalchemy import func, and_
        from datetime import date
        
        today = date.today()
        
        # 오늘 날짜의 사용자 메시지(speaker_role=0) 개수 카운트
        user_message_count = await db.scalar(
            select(func.count(Chat.chat_id))
            .where(
                and_(
                    Chat.user_id == user_id,
                    Chat.speaker_role == 0,
                    func.date(Chat.chat_created_at) == today
                )
            )
        )
        
        logger.info(f"📊 오늘({today}) 사용자 메시지 개수: {user_message_count}개")
        
        # 기본값 설정 (위험도 분석은 수동으로만 수행)
        risk_level = "안전"
        topic = "대화 기록"
        
        # 오늘 날짜의 record가 있는지 확인
        existing_record = await db.scalar(
            select(Record)
            .where(
                and_(
                    Record.user_id == user_id,
                    Record.record_date == today
                )
            )
        )
        
        if existing_record:
            # 기존 record 업데이트
            existing_record.conversation_count = user_message_count or 0
            existing_record.risk_level = risk_level
            existing_record.topic = topic
            logger.info(f"🔄 Records 업데이트: record_id={existing_record.record_id}, count={user_message_count}, risk={risk_level}")
        else:
            # 새로운 record 생성
            new_record = Record(
                user_id=user_id,
                record_date=today,
                topic=topic,
                conversation_count=user_message_count or 0,
                risk_level=risk_level
            )
            db.add(new_record)
            logger.info(f"➕ Records 생성: date={today}, count={user_message_count}, risk={risk_level}")
        
        await db.commit()
        logger.info(f"✅ Records 자동 업데이트 완료")
        
    except Exception as e:
        logger.error(f"❌ Records 자동 업데이트 실패: {e}")
        import traceback
        traceback.print_exc()
        # 실패해도 채팅 저장은 성공한 것으로 처리 (rollback 하지 않음)


# ============================================================
# 채팅 API
# ============================================================

@app.post("/api/chat/save", response_model=ChatResponse, status_code=201)
async def save_chat(chat_data: ChatCreate, db: AsyncSession = Depends(get_db)):
    """
    채팅 메시지 저장 API
    
    Args:
        chat_data: 채팅 데이터 (user_id, speaker_role, chat_content)
        db: 데이터베이스 세션
        
    Returns:
        ChatResponse: 저장된 채팅 정보
    """
    try:
        # 사용자 존재 여부 확인
        user_result = await db.execute(
            select(Account).where(Account.user_id == chat_data.user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail="사용자를 찾을 수 없습니다."
            )
        
        # 새 채팅 메시지 생성
        new_chat = Chat(
            user_id=chat_data.user_id,
            speaker_role=chat_data.speaker_role,
            chat_content=chat_data.chat_content,
            chat_created_at=datetime.now()
        )
        
        db.add(new_chat)
        await db.commit()
        await db.refresh(new_chat)
        
        # 📊 Records 테이블 자동 업데이트
        await update_record_for_today(chat_data.user_id, db)
        
        return ChatResponse(
            chat_id=new_chat.chat_id,
            user_id=new_chat.user_id,
            speaker_role=new_chat.speaker_role,
            chat_content=new_chat.chat_content,
            chat_created_at=new_chat.chat_created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"채팅 저장 중 오류가 발생했습니다: {str(e)}"
        )


@app.get("/api/chat/history/{user_id}")
async def get_chat_history(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자 채팅 기록 조회 API
    
    Args:
        user_id: 조회할 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        list: 채팅 기록 목록
    """
    try:
        result = await db.execute(
            select(Chat)
            .where(Chat.user_id == user_id)
            .order_by(Chat.chat_created_at.asc())
        )
        chats = result.scalars().all()
        
        return [
            {
                "chat_id": chat.chat_id,
                "speaker_role": chat.speaker_role,
                "chat_content": chat.chat_content,
                "chat_created_at": str(chat.chat_created_at)
            }
            for chat in chats
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"채팅 기록 조회 중 오류가 발생했습니다: {str(e)}"
        )


@app.post("/api/chat/generate-ai-response/{user_id}")
async def generate_ai_response_endpoint(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자 정보와 최근 메시지를 기반으로 AI 응답 생성 및 저장
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        ChatResponse: 생성된 AI 채팅 정보
    """
    try:
        # 1. 사용자 정보 조회
        logger.info(f"사용자 조회 시작: user_id={user_id}")
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            logger.error(f"사용자를 찾을 수 없음: user_id={user_id}")
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        logger.info(f"사용자 찾음: {user.name}")
        
        # 2. 전체 대화 히스토리 조회 (최근 순서, 최대 50개로 제한 - 토큰 제한 고려)
        logger.info(f"대화 히스토리 조회 시작: user_id={user_id}")
        chat_history_result = await db.execute(
            select(Chat)
            .where(Chat.user_id == user_id)
            .order_by(Chat.chat_created_at.desc())
            .limit(50)  # 최근 50개 대화 (토큰 제한 고려)
        )
        chat_history = chat_history_result.scalars().all()
        
        if not chat_history:
            logger.error(f"대화 히스토리가 없음: user_id={user_id}")
            raise HTTPException(
                status_code=404,
                detail=f"대화 히스토리가 없습니다. (user_id: {user_id})"
            )
        
        # 최근 사용자 메시지 확인 (마지막 메시지가 사용자 메시지인지)
        last_message = chat_history[0]
        if last_message.speaker_role != 0:
            logger.warning(f"마지막 메시지가 AI 메시지임: user_id={user_id}")
            # 사용자 메시지를 찾기
            user_message_found = False
            for chat in chat_history:
                if chat.speaker_role == 0:
                    user_message_found = True
                    break
            
            if not user_message_found:
                raise HTTPException(
                    status_code=404,
                    detail="사용자 메시지가 없습니다."
                )
        
        logger.info(f"대화 히스토리 {len(chat_history)}개 로드됨")
        
        # 3. 대화 히스토리를 messages 형식으로 변환 (과거 → 현재 순)
        messages_history = []
        for chat in reversed(chat_history):  # 시간순 정렬 (과거 → 현재)
            role = "user" if chat.speaker_role == 0 else "assistant"
            messages_history.append({
                "role": role,
                "content": chat.chat_content
            })
        
        # ✅ Perplexity API 요구사항: 마지막 메시지는 반드시 user여야 함
        if messages_history and messages_history[-1]['role'] != 'user':
            # 마지막이 assistant면 제거 (AI가 응답할 user 메시지가 필요)
            logger.warning("마지막 메시지가 assistant입니다. 제거합니다.")
            while messages_history and messages_history[-1]['role'] != 'user':
                removed = messages_history.pop()
                logger.info(f"제거된 메시지: {removed['role']} - {removed['content'][:50]}...")
            
            if not messages_history:
                raise HTTPException(
                    status_code=400,
                    detail="응답할 사용자 메시지가 없습니다."
                )
        
        # ✅ 연속된 같은 역할 메시지 병합 (Perplexity API 요구사항)
        cleaned_history = []
        for msg in messages_history:
            if cleaned_history and cleaned_history[-1]['role'] == msg['role']:
                # 같은 역할이 연속이면 내용 병합
                cleaned_history[-1]['content'] += "\n" + msg['content']
                logger.debug(f"연속된 {msg['role']} 메시지 병합")
            else:
                cleaned_history.append(msg)
        
        messages_history = cleaned_history
        
        logger.info(f"대화 히스토리 변환 완료: {len(messages_history)}개 메시지 (사용자: {sum(1 for m in messages_history if m['role'] == 'user')}개, AI: {sum(1 for m in messages_history if m['role'] == 'assistant')}개, 마지막: {messages_history[-1]['role'] if messages_history else '없음'})")
        
        # 4. 사용자 정보 딕셔너리 생성 (summary 포함)
        user_info = {
            "name": user.name,
            "gender": user.gender,
            "birth_date": str(user.birth_date),
            "hometown": user.hometown or "알 수 없음",
            "summary": user.summary  # ← accounts.summary 활용
        }
        
        logger.info(f"사용자 정보 로드 완료 (summary: {'있음' if user.summary else '없음'})")
        
        # 5. Vision AI 분석 결과 가져오기 (vision/results 데이터)
        vision_analyses = []
        try:
            from vision_service import get_latest_vision_analyses
            vision_analyses = get_latest_vision_analyses(limit=5)
            if vision_analyses:
                logger.info(f"Vision/results 데이터 {len(vision_analyses)}개 로드됨")
                for idx, analysis in enumerate(vision_analyses, 1):
                    image_name = analysis.get('image_name', 'unknown')
                    logger.info(f"  [{idx}] {image_name}")
        except Exception as e:
            logger.warning(f"Vision 분석 결과 로드 실패 (계속 진행): {e}")
        
        # 6. Perplexity API로 AI 응답 생성 (히스토리 + summary + vision/results 포함)
        try:
            from perplexity_service import generate_ai_response
            
            logger.info(f"Perplexity API 호출 시작 (히스토리 {len(messages_history)}개, summary {'포함' if user.summary else '없음'}, vision {len(vision_analyses)}개)")
            ai_response_text = generate_ai_response(
                messages_history=messages_history,  # ← 전체 대화 히스토리 전달
                user_info=user_info,  # ← summary 포함
                vision_analyses=vision_analyses  # ← vision/results 데이터
            )
            logger.info(f"Perplexity API 응답: {ai_response_text[:100]}...")
            
            if ai_response_text.startswith("Error"):
                logger.error(f"Perplexity API 에러: {ai_response_text}")
                raise HTTPException(
                    status_code=500,
                    detail=f"AI 응답 생성 실패: {ai_response_text}"
                )
        except ImportError as e:
            logger.error(f"perplexity_service import 실패: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Perplexity 서비스 로드 실패: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Perplexity API 호출 예외: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"AI 응답 생성 중 예외 발생: {str(e)}"
            )
        
        # 7. AI 응답을 데이터베이스에 저장 (speaker_role=1)
        new_chat = Chat(
            user_id=user_id,
            speaker_role=1,  # AI 메시지
            chat_content=ai_response_text,
            chat_created_at=datetime.now()
        )
        
        db.add(new_chat)
        await db.commit()
        await db.refresh(new_chat)
        
        # 📊 Records 테이블 자동 업데이트 (AI 응답 후에도 업데이트)
        await update_record_for_today(user_id, db)
        
        return ChatResponse(
            chat_id=new_chat.chat_id,
            user_id=new_chat.user_id,
            speaker_role=new_chat.speaker_role,
            chat_content=new_chat.chat_content,
            chat_created_at=new_chat.chat_created_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"AI 응답 생성 중 오류가 발생했습니다: {str(e)}"
        )

# ============================================================
# Vision AI 이미지 분석 API
# ============================================================

@app.post("/api/vision/analyze")
async def analyze_image_endpoint(image: UploadFile = File(...)):
    """
    이미지를 업로드하고 Vision AI로 분석하는 API
    
    Args:
        image: 업로드된 이미지 파일
        
    Returns:
        dict: Vision AI 분석 결과
    """
    try:
        if not image.filename:
            raise HTTPException(status_code=400, detail="파일이 선택되지 않았습니다.")
        
        # 지원하는 이미지 형식 확인
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.bmp']
        file_ext = os.path.splitext(image.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"지원하지 않는 이미지 형식입니다. ({', '.join(allowed_extensions)})"
            )
        
        logger.info(f"이미지 업로드 수신: {image.filename}")
        
        # 이미지 데이터 읽기
        image_data = await image.read()
        
        # Vision AI 분석 실행
        try:
            from vision_service import analyze_image
            
            result = analyze_image(image_data, image.filename)
            
            logger.info(f"✅ Vision AI 분석 완료: {image.filename}")
            
            return {
                "success": True,
                "message": "이미지 분석이 완료되었습니다.",
                "result": result
            }
            
        except ImportError as e:
            logger.error(f"vision_service import 실패: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Vision 서비스 로드 실패: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Vision AI 분석 실패: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"이미지 분석 중 오류가 발생했습니다: {str(e)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"이미지 업로드 처리 실패: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"이미지 처리 중 오류가 발생했습니다: {str(e)}"
        )


# ============================================================
# 이미지 슬롯 관리 API (최대 5개)
# ============================================================

@app.get("/api/images/slots/{user_id}")
async def get_available_slots(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자의 이미지 슬롯 상태 확인 (1-5번)
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 사용 중인 슬롯 및 사용 가능한 슬롯 정보
    """
    try:
        logger.info(f"📊 이미지 슬롯 조회: user_id={user_id}")
        
        # 사용자 존재 여부 확인
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        # 현재 사용 중인 이미지 조회 (img_id 1-5)
        result = await db.execute(
            select(AccountImage).where(AccountImage.user_id == user_id)
        )
        user_images = result.scalars().all()
        
        # 사용 중인 슬롯 번호
        used_slots = [img.img_id for img in user_images if 1 <= img.img_id <= 5]
        
        # 사용 가능한 슬롯 번호
        available_slots = [i for i in range(1, 6) if i not in used_slots]
        
        logger.info(f"✅ 슬롯 조회 완료: 사용 중={len(used_slots)}, 사용 가능={len(available_slots)}")
        
        return {
            "success": True,
            "user_id": user_id,
            "total_slots": 5,
            "used_count": len(used_slots),
            "available_count": len(available_slots),
            "used_slots": sorted(used_slots),
            "available_slots": sorted(available_slots),
            "is_full": len(used_slots) >= 5
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"슬롯 조회 실패: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"슬롯 조회 중 오류가 발생했습니다: {str(e)}"
        )


@app.get("/api/images/{user_id}")
async def get_user_images(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자의 이미지 목록 조회 (슬롯 1-5)
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        list: 이미지 목록 (슬롯 순서대로)
    """
    try:
        logger.info(f"🖼️  사용자 이미지 조회: user_id={user_id}")
        
        # 사용자 존재 여부 확인
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        # 이미지 조회 (슬롯 번호 순서대로)
        result = await db.execute(
            select(AccountImage)
            .where(AccountImage.user_id == user_id)
            .order_by(AccountImage.img_id.asc())
        )
        images = result.scalars().all()
        
        # 이미지 정보 구성 (API URL 포함)
        image_list = [
            {
                "img_id": img.img_id,
                "slot_number": img.img_id,  # 슬롯 번호
                "img_url": img.img_url,  # 원본 경로 (서버 내부용)
                "api_url": f"/api/images/file/{img.img_id}?user_id={user_id}",  # API URL
                "user_id": img.user_id
            }
            for img in images if 1 <= img.img_id <= 5
        ]
        
        logger.info(f"✅ {len(image_list)}개의 이미지 조회 완료")
        
        return {
            "success": True,
            "user_id": user_id,
            "count": len(image_list),
            "images": image_list
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"이미지 조회 실패: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"이미지 조회 중 오류가 발생했습니다: {str(e)}"
        )


@app.get("/api/images/file/{img_id}")
async def get_image_file(
    img_id: int,
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    이미지 파일 서빙 (picture/ 또는 generated_images/)
    
    Args:
        img_id: 이미지 슬롯 번호 (1-5)
        user_id: 사용자 ID (쿼리 파라미터)
        db: 데이터베이스 세션
        
    Returns:
        FileResponse: 이미지 파일
    """
    try:
        logger.info(f"📷 이미지 파일 요청: img_id={img_id}, user_id={user_id}")
        
        # 슬롯 번호 검증
        if not (1 <= img_id <= 5):
            raise HTTPException(
                status_code=400,
                detail="유효하지 않은 슬롯 번호입니다. (1-5만 허용)"
            )
        
        # 이미지 정보 조회
        result = await db.execute(
            select(AccountImage).where(
                AccountImage.img_id == img_id,
                AccountImage.user_id == user_id
            )
        )
        image = result.scalar_one_or_none()
        
        if not image:
            raise HTTPException(
                status_code=404,
                detail=f"이미지를 찾을 수 없습니다. (img_id: {img_id})"
            )
        
        # 이미지 파일 경로
        file_path = Path(image.img_url)
        
        # 파일 존재 여부 확인
        if not file_path.exists():
            logger.warning(f"⚠️  이미지 파일이 존재하지 않음: {file_path}")
            raise HTTPException(
                status_code=404,
                detail=f"이미지 파일을 찾을 수 없습니다: {file_path.name}"
            )
        
        # MIME 타입 결정
        file_ext = file_path.suffix.lower()
        mime_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.webp': 'image/webp',
            '.bmp': 'image/bmp'
        }
        media_type = mime_types.get(file_ext, 'image/png')
        
        logger.info(f"✅ 이미지 파일 전송: {file_path.name}")
        
        # 이미지 파일 응답
        return FileResponse(
            path=str(file_path),
            media_type=media_type,
            filename=file_path.name
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"이미지 파일 전송 실패: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"이미지 파일 전송 중 오류가 발생했습니다: {str(e)}"
        )


@app.post("/api/images/upload")
async def upload_user_image(
    image: UploadFile = File(...),
    user_id: str = File(...),
    db: AsyncSession = Depends(get_db)
):
    """
    이미지 업로드 및 슬롯 할당 (Vision AI 분석 포함)
    
    Args:
        image: 업로드된 이미지 파일
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 업로드된 이미지 정보 (슬롯 번호 포함)
    """
    try:
        logger.info(f"📤 이미지 업로드 요청: user_id={user_id}, filename={image.filename}")
        
        if not image.filename:
            raise HTTPException(status_code=400, detail="파일이 선택되지 않았습니다.")
        
        # 1. 사용자 존재 여부 확인
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        # 2. 사용 가능한 슬롯 확인 (1-5번)
        result = await db.execute(
            select(AccountImage).where(AccountImage.user_id == user_id)
        )
        user_images = result.scalars().all()
        used_slots = [img.img_id for img in user_images if 1 <= img.img_id <= 5]
        
        if len(used_slots) >= 5:
            logger.warning(f"⚠️  슬롯 부족: user_id={user_id}, 사용 중={len(used_slots)}")
            raise HTTPException(
                status_code=400,
                detail="최대 5개의 사진을 보유할 수 있습니다."
            )
        
        # 3. 사용 가능한 슬롯 번호 찾기
        available_slots = [i for i in range(1, 6) if i not in used_slots]
        slot_number = min(available_slots)  # 가장 작은 번호 사용
        
        logger.info(f"✅ 슬롯 할당: slot_number={slot_number}")
        
        # 4. 이미지 파일 검증
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.bmp']
        file_ext = os.path.splitext(image.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"지원하지 않는 이미지 형식입니다. ({', '.join(allowed_extensions)})"
            )
        
        # 5. 이미지 데이터 읽기
        image_data = await image.read()
        
        # 6. 파일명 생성 (타임스탬프 추가)
        vision_picture_dir = Path(__file__).parent.parent.parent / "vision" / "picture"
        vision_picture_dir.mkdir(parents=True, exist_ok=True)
        
        # 원본 파일명에서 확장자 제거
        original_basename = os.path.splitext(image.filename)[0]
        
        # 타임스탬프 추가한 파일명 생성: 원본명_YYYYMMDD_HHMMSS.ext
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_filename = f"{original_basename}_{timestamp}{file_ext}"
        file_path = vision_picture_dir / new_filename
        
        # 이미지 파일 저장
        with open(file_path, 'wb') as f:
            f.write(image_data)
        
        logger.info(f"✅ 이미지 파일 저장: {file_path}")
        
        # 7. Vision AI 분석 실행 (저장된 파일 경로로)
        try:
            from vision_service import run_vision_analysis
            
            vision_result = run_vision_analysis(str(file_path))
            logger.info(f"✅ Vision AI 분석 완료: {new_filename}")
            
        except Exception as e:
            logger.error(f"Vision AI 분석 실패: {e}")
            # Vision 분석 실패해도 업로드는 진행
            vision_result = None
        
        # 8. 데이터베이스에 이미지 정보 저장 (슬롯 번호로)
        # 기존 레코드가 있는지 확인 (같은 user_id와 img_id 조합)
        from sqlalchemy import and_
        existing_image = await db.scalar(
            select(AccountImage).where(
                and_(
                    AccountImage.user_id == user_id,
                    AccountImage.img_id == slot_number
                )
            )
        )
        
        if existing_image:
            # 기존 레코드 업데이트
            existing_image.img_url = str(file_path)
            await db.commit()
            await db.refresh(existing_image)
            new_image = existing_image
            logger.info(f"🔄 기존 이미지 업데이트: slot={slot_number}, path={file_path}")
        else:
            # 새 레코드 생성
            new_image = AccountImage(
                img_id=slot_number,  # 슬롯 번호 (1-5) 직접 할당
                user_id=user_id,
                img_url=str(file_path)
            )
            db.add(new_image)
            await db.commit()
            await db.refresh(new_image)
            logger.info(f"➕ 새 이미지 생성: slot={slot_number}, path={file_path}")
        
        logger.info(f"✅ 이미지 업로드 완료: slot={slot_number}, path={file_path}")
        
        return {
            "success": True,
            "message": "이미지 업로드가 완료되었습니다.",
            "image": {
                "img_id": new_image.img_id,
                "slot_number": slot_number,
                "img_url": new_image.img_url,  # 원본 경로
                "api_url": f"/api/images/file/{new_image.img_id}?user_id={user_id}",  # API URL
                "user_id": new_image.user_id
            },
            "vision_analysis": vision_result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"이미지 업로드 실패: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"이미지 업로드 중 오류가 발생했습니다: {str(e)}"
        )


@app.delete("/api/images/{img_id}")
async def delete_user_image(
    img_id: int,
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    이미지 삭제 (슬롯 번호 해제)
    
    Args:
        img_id: 이미지 슬롯 번호 (1-5)
        user_id: 사용자 ID (쿼리 파라미터)
        db: 데이터베이스 세션
        
    Returns:
        dict: 삭제 결과
    """
    try:
        logger.info(f"🗑️  이미지 삭제 요청: img_id={img_id}, user_id={user_id}")
        
        # 슬롯 번호 검증
        if not (1 <= img_id <= 5):
            raise HTTPException(
                status_code=400,
                detail="유효하지 않은 슬롯 번호입니다. (1-5만 허용)"
            )
        
        # 이미지 조회
        result = await db.execute(
            select(AccountImage).where(
                AccountImage.img_id == img_id,
                AccountImage.user_id == user_id
            )
        )
        image = result.scalar_one_or_none()
        
        if not image:
            raise HTTPException(
                status_code=404,
                detail=f"이미지를 찾을 수 없습니다. (img_id: {img_id})"
            )
        
        # 파일 삭제 시도
        try:
            file_path = Path(image.img_url)
            if file_path.exists():
                file_path.unlink()
                logger.info(f"✅ 이미지 파일 삭제: {file_path}")
                
                # picture 폴더의 이미지인 경우, 연관된 results JSON도 삭제
                if "picture" in str(file_path):
                    import os
                    import unicodedata
                    
                    # results 폴더 경로
                    vision_dir = file_path.parent.parent
                    results_dir = vision_dir / "results"
                    
                    if results_dir.exists():
                        # 이미지 파일명 (확장자 제거, 유니코드 정규화)
                        # 예: 다운로드_20251113_164136.jpeg -> 다운로드_20251113_164136
                        image_basename = unicodedata.normalize('NFC', file_path.stem)
                        
                        logger.info(f"🔍 JSON 검색 기준: {image_basename}")
                        
                        # results 폴더의 모든 JSON 파일 검색
                        matching_jsons = []
                        for json_file in os.listdir(str(results_dir)):
                            if json_file.endswith('.json'):
                                # 파일명을 정규화하여 비교
                                normalized_filename = unicodedata.normalize('NFC', json_file)
                                
                                # JSON 파일이 이미지 파일명으로 시작하는지 확인
                                # 예: 다운로드_20251113_164136_20251113_164140.json
                                #     → 다운로드_20251113_164136으로 시작함 ✅
                                if normalized_filename.startswith(image_basename):
                                    matching_jsons.append(results_dir / json_file)
                                    logger.info(f"  ✅ 매칭: {json_file}")
                        
                        # 찾은 JSON 파일들 삭제
                        for json_file in matching_jsons:
                            try:
                                json_file.unlink()
                                logger.info(f"✅ Vision 분석 결과 삭제: {json_file.name}")
                            except Exception as json_err:
                                logger.warning(f"⚠️  JSON 파일 삭제 실패: {json_file.name} - {json_err}")
                        
                        if matching_jsons:
                            logger.info(f"✅ 총 {len(matching_jsons)}개의 Vision 분석 결과 삭제 완료")
                        else:
                            logger.info(f"ℹ️  연관된 Vision 분석 결과가 없습니다: {image_basename}")
                            
        except Exception as e:
            logger.warning(f"⚠️  파일 삭제 실패 (계속 진행): {e}")
        
        # 데이터베이스에서 삭제
        await db.delete(image)
        await db.commit()
        
        logger.info(f"✅ 이미지 삭제 완료: slot={img_id}")
        
        return {
            "success": True,
            "message": f"슬롯 {img_id}번 이미지가 삭제되었습니다.",
            "deleted_slot": img_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"이미지 삭제 실패: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"이미지 삭제 중 오류가 발생했습니다: {str(e)}"
        )


# ============================================================
# Gemini 이미지 생성 API
# ============================================================

@app.post("/api/generated-images/generate/{user_id}")
async def generate_image_endpoint(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자를 위한 Gemini 이미지 생성 API
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 생성된 이미지 정보
    """
    try:
        logger.info(f"🎨 이미지 생성 요청: user_id={user_id}")
        
        # 1. 사용자 정보 조회
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        # 2. 사용자 정보 딕셔너리 생성
        user_info = {
            "user_id": user.user_id,
            "name": user.name,
            "gender": user.gender,
            "birth_date": str(user.birth_date),
            "hometown": user.hometown or "알 수 없음",
            "summary": user.summary
        }
        
        # 3. Vision AI 분석 결과 가져오기 (최근 3개)
        vision_analyses = []
        try:
            from vision_service import get_latest_vision_analyses
            vision_analyses = get_latest_vision_analyses(limit=3)
            if vision_analyses:
                logger.info(f"Vision 분석 결과 {len(vision_analyses)}개 로드됨")
        except Exception as e:
            logger.warning(f"Vision 분석 결과 로드 실패 (계속 진행): {e}")
        
        # 4. 사용 가능한 슬롯 확인 (1-5번)
        result = await db.execute(
            select(AccountImage).where(AccountImage.user_id == user_id)
        )
        user_images = result.scalars().all()
        used_slots = [img.img_id for img in user_images if 1 <= img.img_id <= 5]
        
        if len(used_slots) >= 5:
            logger.warning(f"⚠️  슬롯 부족: user_id={user_id}, 사용 중={len(used_slots)}")
            raise HTTPException(
                status_code=400,
                detail="최대 5개의 사진을 보유할 수 있습니다. 기존 이미지를 삭제한 후 다시 시도해주세요."
            )
        
        # 5. 사용 가능한 슬롯 번호 찾기
        available_slots = [i for i in range(1, 6) if i not in used_slots]
        slot_number = min(available_slots)  # 가장 작은 번호 사용
        
        logger.info(f"✅ Gemini 이미지 슬롯 할당: slot_number={slot_number}")
        
        # 6. Gemini 이미지 생성
        try:
            from gemini_image_service import generate_image_for_user
            
            logger.info(f"Gemini 이미지 생성 시작...")
            image_path = generate_image_for_user(user_info, vision_analyses)
            
            logger.info(f"✅ Gemini 이미지 생성 완료: {image_path}")
            
            # 7. 데이터베이스에 이미지 정보 저장 (슬롯 번호로)
            # 기존 레코드가 있는지 확인 (같은 user_id와 img_id 조합)
            from sqlalchemy import and_
            existing_image = await db.scalar(
                select(AccountImage).where(
                    and_(
                        AccountImage.user_id == user_id,
                        AccountImage.img_id == slot_number
                    )
                )
            )
            
            if existing_image:
                # 기존 레코드 업데이트
                existing_image.img_url = image_path
                await db.commit()
                await db.refresh(existing_image)
                new_image = existing_image
                logger.info(f"🔄 기존 Gemini 이미지 업데이트: slot={slot_number}, path={image_path}")
            else:
                # 새 레코드 생성
                new_image = AccountImage(
                    img_id=slot_number,  # 슬롯 번호 (1-5) 직접 할당
                    user_id=user_id,
                    img_url=image_path  # generated_images/ 경로
                )
                db.add(new_image)
                await db.commit()
                await db.refresh(new_image)
                logger.info(f"➕ 새 Gemini 이미지 생성: slot={slot_number}, path={image_path}")
            
            logger.info(f"✅ DB 저장 완료: slot={slot_number}, img_id={new_image.img_id}")
            
            return {
                "success": True,
                "message": "이미지 생성이 완료되었습니다.",
                "image": {
                    "img_id": new_image.img_id,
                    "slot_number": slot_number,
                    "img_url": new_image.img_url,
                    "api_url": f"/api/images/file/{new_image.img_id}?user_id={user_id}",
                    "user_id": new_image.user_id
                },
                "user_id": user_id
            }
            
        except ImportError as e:
            logger.error(f"gemini_image_service import 실패: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Gemini 서비스 로드 실패: {str(e)}"
            )
        except Exception as e:
            await db.rollback()
            logger.error(f"Gemini 이미지 생성 실패: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"API 비용 문제로 이미지 생성은 잠시 중단되었습니다. 관리자에게 문의해주세요: {str(e)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"이미지 생성 요청 처리 실패: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"이미지 생성 요청 처리 중 오류가 발생했습니다: {str(e)}"
        )


@app.get("/api/generated-images/list/{user_id}")
async def get_generated_images_list(user_id: str, limit: int = 10, db: AsyncSession = Depends(get_db)):
    """
    사용자의 생성된 이미지 목록 조회 API
    
    Args:
        user_id: 사용자 ID
        limit: 최대 개수 (기본값: 10)
        db: 데이터베이스 세션
        
    Returns:
        dict: 이미지 목록
    """
    try:
        logger.info(f"📋 생성 이미지 목록 조회: user_id={user_id}, limit={limit}")
        
        # 1. 사용자 존재 여부 확인
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        # 2. 생성된 이미지 목록 조회
        try:
            from gemini_image_service import get_generated_images_for_user
            
            images = get_generated_images_for_user(user_id, limit)
            
            logger.info(f"✅ {len(images)}개의 이미지 조회 완료")
            
            return {
                "success": True,
                "user_id": user_id,
                "count": len(images),
                "images": images
            }
            
        except ImportError as e:
            logger.error(f"gemini_image_service import 실패: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Gemini 서비스 로드 실패: {str(e)}"
            )
        except Exception as e:
            logger.error(f"이미지 목록 조회 실패: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"이미지 목록 조회 중 오류가 발생했습니다: {str(e)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"이미지 목록 조회 요청 처리 실패: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"이미지 목록 조회 요청 처리 중 오류가 발생했습니다: {str(e)}"
        )


@app.get("/api/generated-images/{filename}")
async def get_generated_image_file(filename: str):
    """
    생성된 이미지 파일 다운로드 API
    
    Args:
        filename: 이미지 파일명 (예: gemini_generated_20251112_230000.png)
        
    Returns:
        Response: PNG 이미지 파일
    """
    try:
        logger.info(f"📷 이미지 파일 요청: {filename}")
        
        # 파일명 검증 (보안: 경로 조작 방지)
        if '..' in filename or '/' in filename or '\\' in filename:
            raise HTTPException(
                status_code=400,
                detail="잘못된 파일명입니다."
            )
        
        # 이미지 파일 경로
        vision_dir = Path(__file__).parent.parent.parent / "vision"
        image_path = vision_dir / "generated_images" / filename
        
        # 파일 존재 여부 확인
        if not image_path.exists():
            logger.warning(f"❌ 이미지 파일을 찾을 수 없음: {filename}")
            raise HTTPException(
                status_code=404,
                detail=f"이미지 파일을 찾을 수 없습니다: {filename}"
            )
        
        # 파일 형식 확인
        if not filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            raise HTTPException(
                status_code=400,
                detail="지원하지 않는 이미지 형식입니다."
            )
        
        logger.info(f"✅ 이미지 파일 전송: {filename}")
        
        # 이미지 파일 응답
        return FileResponse(
            path=str(image_path),
            media_type="image/png",
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"이미지 파일 전송 실패: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"이미지 파일 전송 중 오류가 발생했습니다: {str(e)}"
        )


# ============================================================
# 스케줄러 테스트 API
# ============================================================

@app.post("/api/admin/cleanup-chats-now")
async def trigger_cleanup_now():
    """
    관리자용: 채팅 정리 작업을 즉시 실행하는 API
    (테스트용으로만 사용)
    
    Returns:
        dict: 실행 결과
    """
    try:
        from scheduler_service import run_cleanup_now
        
        logger.info("수동으로 채팅 정리 작업 실행 요청")
        await run_cleanup_now()
        
        return {
            "success": True,
            "message": "채팅 정리 작업이 완료되었습니다."
        }
    except Exception as e:
        logger.error(f"채팅 정리 작업 실패: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"채팅 정리 작업 중 오류가 발생했습니다: {str(e)}"
        )


# ============================================================
# TTS/STT API
# ============================================================

@app.post("/api/tts", responses={
    200: {"content": {"audio/mpeg": {}}, "description": "음성 파일"},
    400: {"model": ErrorResponse},
    500: {"model": ErrorResponse},
    501: {"model": ErrorResponse}
})
async def tts_endpoint(request: TTSRequest):
    """텍스트를 음성으로 변환하는 API
    
    Args:
        request: TTSRequest 객체 (text 필드 포함)
        
    Returns:
        Response: MP3 형식의 음성 데이터
    """
    try:
        if not request.text or not request.text.strip():
            raise HTTPException(status_code=400, detail="텍스트가 비어있습니다.")
        
        logger.info(f"🎤 TTS 요청: {len(request.text)} 글자")
        audio_data = text_to_speech(request.text)
        logger.info(f"✅ TTS 생성 완료: {len(audio_data)} bytes")
        
        return Response(
            content=audio_data,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "inline"
            }
        )
        
    except NotImplementedError as e:
        logger.error(f"❌ TTS NotImplementedError: {e}")
        raise HTTPException(status_code=501, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ TTS 에러: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"TTS 오류가 발생했습니다: {str(e)}")


@app.post("/api/stt", response_model=STTResponse, responses={
    400: {"model": ErrorResponse},
    500: {"model": ErrorResponse},
    501: {"model": ErrorResponse}
})
async def stt_endpoint(audio: UploadFile = File(...)):
    """음성을 텍스트로 변환하는 API
    
    Args:
        audio: 업로드된 오디오 파일
        
    Returns:
        STTResponse: 인식된 텍스트
    """
    try:
        if not audio.filename:
            raise HTTPException(status_code=400, detail="파일이 선택되지 않았습니다.")
        
        # 임시 파일로 저장
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_file:
            temp_path = temp_file.name
            content = await audio.read()
            temp_file.write(content)
        
        try:
            # STT 변환
            text = speech_to_text(temp_path)
            return {"text": text}
        finally:
            # 임시 파일 삭제
            if os.path.exists(temp_path):
                os.remove(temp_path)
        
    except NotImplementedError as e:
        raise HTTPException(status_code=501, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"오류가 발생했습니다: {str(e)}")


# ============================================================
# Records 조회 및 분석 API
# ============================================================

@app.post("/api/records/analyze/{user_id}")
async def analyze_user_records(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자의 모든 활동 기록에 대해 위험도 분석 수행 (수동 트리거)
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 분석 결과
    """
    try:
        logger.info(f"🧠 위험도 분석 요청: user_id={user_id}")
        
        # 사용자 존재 여부 확인
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        # GDS 파일 읽기
        from pathlib import Path
        gds_file_path = Path(__file__).parent.parent.parent / "rag" / "gds.txt"
        
        if not gds_file_path.exists():
            raise HTTPException(
                status_code=500,
                detail="GDS 파일을 찾을 수 없습니다."
            )
        
        with open(gds_file_path, 'r', encoding='utf-8') as f:
            gds_content = f.read()
        
        # 모든 records 조회 - 직접 SQL 사용
        from sqlalchemy import text
        records_query = text("""
            SELECT record_id, user_id, record_date, topic, conversation_count, risk_level
            FROM records 
            WHERE user_id = :user_id 
            ORDER BY record_date DESC
        """)
        records_result = await db.execute(records_query, {"user_id": user_id})
        records_rows = records_result.fetchall()
        
        if not records_rows:
            raise HTTPException(
                status_code=404,
                detail="분석할 활동 기록이 없습니다."
            )
        
        logger.info(f"📊 {len(records_rows)}개의 record 분석 시작")
        
        from perplexity_service import analyze_cognitive_risk
        
        success_count = 0
        skip_count = 0
        error_count = 0
        
        # 각 record에 대해 위험도 분석
        for row in records_rows:
            record_id, user_id_db, record_date, topic, conversation_count, risk_level = row
            
            try:
                # 해당 날짜의 사용자 메시지 내용 가져오기
                from sqlalchemy import func, and_
                chat_query = text("""
                    SELECT chat_content 
                    FROM chats 
                    WHERE user_id = :user_id 
                      AND speaker_role = 0 
                      AND DATE(chat_created_at) = :record_date
                    ORDER BY chat_created_at ASC
                """)
                chat_result = await db.execute(chat_query, {
                    "user_id": user_id,
                    "record_date": record_date
                })
                chat_contents = [row[0] for row in chat_result.fetchall()]
                
                if len(chat_contents) < 3:
                    logger.info(f"  ⏭️  {record_date}: 메시지 {len(chat_contents)}개로 부족 (최소 3개)")
                    skip_count += 1
                    continue
                
                # Perplexity AI로 위험도 분석
                logger.info(f"  🧠 {record_date}: {len(chat_contents)}개 메시지 분석 중...")
                
                analysis_result = analyze_cognitive_risk(
                    chat_contents=chat_contents,
                    date=str(record_date),
                    gds_content=gds_content
                )
                
                # record 업데이트 (레벨만)
                new_risk_level = analysis_result.get('risk_level', '안전')
                new_topic = analysis_result.get('topic', '대화 분석 완료')
                
                update_query = text("""
                    UPDATE records 
                    SET risk_level = :risk_level, topic = :topic
                    WHERE record_id = :record_id
                """)
                await db.execute(update_query, {
                    "risk_level": new_risk_level,
                    "topic": new_topic,
                    "record_id": record_id
                })
                
                logger.info(f"  ✅ {record_date}: {new_risk_level} - {new_topic[:30]}...")
                success_count += 1
                
                # API 호출 제한 고려 (0.5초 대기)
                import asyncio
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(f"  ❌ {record_date}: {str(e)}")
                error_count += 1
                continue
        
        # 변경사항 커밋
        await db.commit()
        
        logger.info(f"✅ 위험도 분석 완료: 성공={success_count}, 건너뜀={skip_count}, 실패={error_count}")
        
        return {
            "success": True,
            "message": "위험도 분석이 완료되었습니다.",
            "user_id": user_id,
            "total": len(records_rows),
            "analyzed": success_count,
            "skipped": skip_count,
            "failed": error_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"위험도 분석 실패: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"위험도 분석 중 오류가 발생했습니다: {str(e)}"
        )


@app.post("/api/records/analyze/{user_id}/{record_date}")
async def analyze_single_record(user_id: str, record_date: str, db: AsyncSession = Depends(get_db)):
    """
    특정 날짜의 활동 기록에 대해 위험도 분석 수행
    
    Args:
        user_id: 사용자 ID
        record_date: 분석할 날짜 (YYYY-MM-DD)
        db: 데이터베이스 세션
        
    Returns:
        dict: 분석 결과
    """
    try:
        from datetime import datetime as dt
        from pathlib import Path
        
        logger.info(f"🧠 단일 날짜 위험도 분석 요청: user_id={user_id}, date={record_date}")
        
        # 날짜 파싱
        try:
            target_date = dt.strptime(record_date, '%Y-%m-%d').date()
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="잘못된 날짜 형식입니다. (YYYY-MM-DD 형식 필요)"
            )
        
        # GDS 파일 읽기
        gds_file_path = Path(__file__).parent.parent.parent / "rag" / "gds.txt"
        
        if not gds_file_path.exists():
            raise HTTPException(
                status_code=500,
                detail="GDS 파일을 찾을 수 없습니다."
            )
        
        with open(gds_file_path, 'r', encoding='utf-8') as f:
            gds_content = f.read()
        
        # 해당 날짜의 record 조회 - 직접 SQL 사용
        from sqlalchemy import text
        record_query = text("""
            SELECT record_id, user_id, record_date, topic, conversation_count, risk_level
            FROM records 
            WHERE user_id = :user_id AND record_date = :record_date
        """)
        record_result = await db.execute(record_query, {
            "user_id": user_id,
            "record_date": target_date
        })
        record_row = record_result.fetchone()
        
        if not record_row:
            raise HTTPException(
                status_code=404,
                detail=f"해당 날짜의 활동 기록을 찾을 수 없습니다. (date: {record_date})"
            )
        
        record_id, _, _, old_topic, _, old_risk = record_row
        
        # 해당 날짜의 사용자 메시지 내용 가져오기 - 직접 SQL 사용
        chat_query = text("""
            SELECT chat_content 
            FROM chats 
            WHERE user_id = :user_id 
              AND speaker_role = 0 
              AND DATE(chat_created_at) = :record_date
            ORDER BY chat_created_at ASC
        """)
        chat_result = await db.execute(chat_query, {
            "user_id": user_id,
            "record_date": target_date
        })
        chat_contents = [row[0] for row in chat_result.fetchall()]
        
        if len(chat_contents) < 3:
            raise HTTPException(
                status_code=400,
                detail=f"메시지가 {len(chat_contents)}개로 부족합니다. (최소 3개 필요)"
            )
        
        # Perplexity AI로 위험도 분석
        from perplexity_service import analyze_cognitive_risk
        
        logger.info(f"  🧠 {record_date}: {len(chat_contents)}개 메시지 분석 중...")
        
        analysis_result = analyze_cognitive_risk(
            chat_contents=chat_contents,
            date=str(target_date),
            gds_content=gds_content
        )
        
        # record 업데이트 (레벨만)
        new_risk_level = analysis_result.get('risk_level', '안전')
        new_topic = analysis_result.get('topic', '대화 분석 완료')
        
        update_query = text("""
            UPDATE records 
            SET risk_level = :risk_level, topic = :topic
            WHERE record_id = :record_id
        """)
        await db.execute(update_query, {
            "risk_level": new_risk_level,
            "topic": new_topic,
            "record_id": record_id
        })
        
        await db.commit()
        
        logger.info(f"  ✅ {record_date}: {new_risk_level} - {new_topic[:30]}...")
        
        return {
            "success": True,
            "message": "위험도 분석이 완료되었습니다.",
            "date": record_date,
            "old_risk_level": old_risk,
            "new_risk_level": new_risk_level,
            "old_topic": old_topic,
            "new_topic": new_topic,
            "message_count": len(chat_contents)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"위험도 분석 실패: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"위험도 분석 중 오류가 발생했습니다: {str(e)}"
        )


@app.get("/api/records/{user_id}")
async def get_user_records(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자의 활동 기록 조회 API
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        list: 활동 기록 목록 (날짜 역순)
    """
    try:
        logger.info(f"📋 활동 기록 조회: user_id={user_id}")
        
        # 사용자 존재 여부 확인
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        # 활동 기록 조회 (최신순) - 직접 SQL 사용 (risk_score 컬럼이 없으므로)
        from sqlalchemy import text
        sql_query = text("""
            SELECT record_id, user_id, record_date, topic, conversation_count, risk_level
            FROM records 
            WHERE user_id = :user_id 
            ORDER BY record_date DESC
        """)
        result = await db.execute(sql_query, {"user_id": user_id})
        rows = result.fetchall()
        # 수동으로 Record 객체 생성
        records = []
        for row in rows:
            record = Record()
            record.record_id = row[0]
            record.user_id = row[1]
            record.record_date = row[2]
            record.topic = row[3]
            record.conversation_count = row[4]
            record.risk_level = row[5]
            records.append(record)
        
        # risk_level에서 점수 계산 (안전: 0, 경고: 50, 위험: 100)
        def get_risk_score_from_level(level: str) -> int:
            if level == '안전':
                return 0
            elif level == '경고':
                return 50
            elif level == '위험':
                return 100
            return 0
        
        records_list = [
            {
                "record_id": record.record_id,
                "date": str(record.record_date),
                "topic": record.topic,
                "conversationCount": record.conversation_count,
                "riskScore": get_risk_score_from_level(record.risk_level),
                "riskLevel": record.risk_level
            }
            for record in records
        ]
        
        logger.info(f"✅ {len(records_list)}개의 활동 기록 조회 완료")
        
        return {
            "success": True,
            "user_id": user_id,
            "count": len(records_list),
            "records": records_list
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"활동 기록 조회 실패: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"활동 기록 조회 중 오류가 발생했습니다: {str(e)}"
        )


# ============================================================
# Summary 생성 API
# ============================================================

@app.post("/api/summary/generate/{user_id}")
async def generate_summary_endpoint(user_id: str, db: AsyncSession = Depends(get_db)):
    """
    사용자의 채팅 내용을 기반으로 summary 생성
    
    Args:
        user_id: 사용자 ID
        db: 데이터베이스 세션
        
    Returns:
        dict: 생성된 summary 정보
    """
    try:
        logger.info(f"📝 Summary 생성 요청: user_id={user_id}")
        
        # 1. 사용자 정보 조회
        user_result = await db.execute(
            select(Account).where(Account.user_id == user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=404,
                detail=f"사용자를 찾을 수 없습니다. (user_id: {user_id})"
            )
        
        # 2. 사용자의 채팅 내역 조회
        chat_result = await db.execute(
            select(Chat)
            .where(Chat.user_id == user_id)
            .order_by(Chat.chat_created_at.desc())
        )
        all_chats = chat_result.scalars().all()
        
        chat_count = len(all_chats)
        logger.info(f"📊 총 채팅 개수: {chat_count}개")
        
        if chat_count == 0:
            raise HTTPException(
                status_code=400,
                detail="채팅 내역이 없어 summary를 생성할 수 없습니다."
            )
        
        # 3. summary 생성
        try:
            from scheduler_service import generate_chat_summary
            
            logger.info("Summary 생성 중...")
            summary_text = await generate_chat_summary(all_chats, user)
            
            if summary_text and not summary_text.startswith("Error"):
                # 4. DB에 summary 업데이트
                user.summary = summary_text
                await db.commit()
                
                logger.info(f"✅ Summary 생성 완료: {summary_text[:50]}...")
                
                return {
                    "success": True,
                    "message": "Summary가 성공적으로 생성되었습니다.",
                    "summary": summary_text,
                    "user_id": user_id,
                    "chat_count": chat_count
                }
            else:
                logger.error(f"Summary 생성 실패: {summary_text}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Summary 생성에 실패했습니다: {summary_text}"
                )
                
        except ImportError as e:
            logger.error(f"scheduler_service import 실패: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Summary 서비스 로드 실패: {str(e)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Summary 생성 요청 처리 실패: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Summary 생성 중 오류가 발생했습니다: {str(e)}"
        )


# TODO: 추가 API 엔드포인트 구현
# - 이미지 업로드 및 분석 API
# - 대화 기록 저장/조회 API
# - 사용자 인증 API
# - 활동 기록 API
# 등

if __name__ == '__main__':
    import uvicorn
    print("=" * 50)
    print("치매 예방 서비스 백엔드 API 서버 시작...")
    print("=" * 50)
    print("Server: http://localhost:5000")
    print("API 문서 (Swagger UI): http://localhost:5000/docs")
    print("API 문서 (ReDoc): http://localhost:5000/redoc")
    print("API Endpoints:")
    print("  - GET  /api/health              : 서버 상태 확인")
    print("  - GET  /api/db/status           : DB 연결 상태 확인")
    print("  - GET  /api/db/test             : DB 쿼리 테스트")
    print("  - POST /api/auth/register       : 회원가입")
    print("  - POST /api/auth/login          : 로그인")
    print("  - GET  /api/auth/check-id/{id}  : ID 중복 확인")
    print("  - GET  /api/auth/user/{id}      : 사용자 정보 조회")
    print("  - POST /api/chat/save           : 채팅 메시지 저장 (자동 위험도 분석)")
    print("  - GET  /api/chat/history/{id}   : 채팅 기록 조회")
    print("  - POST /api/chat/generate-ai-response/{id} : AI 응답 생성")
    print("  - GET  /api/records/{id}        : 활동 기록 조회")
    print("  - POST /api/vision/analyze      : 이미지 분석 (Vision AI)")
    print("  - POST /api/generated-images/generate/{id} : Gemini 이미지 생성")
    print("  - GET  /api/generated-images/list/{id}     : 생성 이미지 목록 조회")
    print("  - GET  /api/generated-images/{filename}    : 생성 이미지 파일 다운로드")
    print("  - POST /api/admin/generate-images-now      : 즉시 이미지 생성 (테스트용)")
    print("  - POST /api/tts                 : 텍스트 음성 변환 (TTS)")
    print("  - POST /api/stt                 : 음성 텍스트 변환 (STT)")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=5000)
