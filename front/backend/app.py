"""
치매 예방 서비스 - FastAPI 백엔드 API 서버
CORS를 활성화하여 React 프론트엔드와 통신할 수 있도록 설정
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import os
import tempfile
import logging
from datetime import datetime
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

# TTS 서비스 import
try:
    from tts_service import text_to_speech
except ImportError:
    def text_to_speech(text):
        raise NotImplementedError("TTS 서비스가 구현되지 않았습니다. tts_service.py 파일을 확인하세요.")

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
        
        # 2. 가장 최근 사용자 메시지 조회 (speaker_role=0)
        logger.info(f"최근 메시지 조회 시작: user_id={user_id}")
        recent_message_result = await db.execute(
            select(Chat)
            .where(Chat.user_id == user_id, Chat.speaker_role == 0)
            .order_by(Chat.chat_created_at.desc())
            .limit(1)
        )
        recent_message = recent_message_result.scalar_one_or_none()
        
        if not recent_message:
            logger.error(f"사용자 메시지가 없음: user_id={user_id}")
            raise HTTPException(
                status_code=404,
                detail=f"사용자 메시지가 없습니다. (user_id: {user_id})"
            )
        
        logger.info(f"최근 메시지: {recent_message.chat_content[:50]}...")
        
        # 3. 사용자 정보 딕셔너리 생성
        user_info = {
            "name": user.name,
            "gender": user.gender,
            "birth_date": str(user.birth_date),
            "hometown": user.hometown or "알 수 없음",
            "summary": user.summary
        }
        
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
        try:
            from perplexity_service import generate_ai_response
            
            logger.info(f"Perplexity API 호출 시작")
            ai_response_text = generate_ai_response(
                user_message=recent_message.chat_content,
                user_info=user_info,
                vision_analyses=vision_analyses  # 이미지 분석 결과 추가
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
        
        # 5. AI 응답을 데이터베이스에 저장 (speaker_role=1)
        new_chat = Chat(
            user_id=user_id,
            speaker_role=1,  # AI 메시지
            chat_content=ai_response_text,
            chat_created_at=datetime.now()
        )
        
        db.add(new_chat)
        await db.commit()
        await db.refresh(new_chat)
        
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
        
        audio_data = text_to_speech(request.text)
        
        return Response(
            content=audio_data,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "inline"
            }
        )
        
    except NotImplementedError as e:
        raise HTTPException(status_code=501, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"오류가 발생했습니다: {str(e)}")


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
    print("  - POST /api/chat/save           : 채팅 메시지 저장")
    print("  - GET  /api/chat/history/{id}   : 채팅 기록 조회")
    print("  - POST /api/chat/generate-ai-response/{id} : AI 응답 생성")
    print("  - POST /api/vision/analyze      : 이미지 분석 (Vision AI)")
    print("  - POST /api/generated-images/generate/{id} : Gemini 이미지 생성")
    print("  - GET  /api/generated-images/list/{id}     : 생성 이미지 목록 조회")
    print("  - GET  /api/generated-images/{filename}    : 생성 이미지 파일 다운로드")
    print("  - POST /api/admin/generate-images-now      : 즉시 이미지 생성 (테스트용)")
    print("  - POST /api/tts                 : 텍스트 음성 변환 (TTS)")
    print("  - POST /api/stt                 : 음성 텍스트 변환 (STT)")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=5000)
