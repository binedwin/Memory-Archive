"""
치매 예방 서비스 - FastAPI 백엔드 API 서버
CORS를 활성화하여 React 프론트엔드와 통신할 수 있도록 설정
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import os
import tempfile

# 데이터베이스 관련 import
from database import get_db, test_connection, close_db
from models import (
    Account, AccountImage, Chat, Record,
    AccountCreate, AccountResponse, AccountLogin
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

# CORS 설정 - React 프론트엔드에서 접근 가능하도록
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 특정 도메인으로 제한 권장
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 앱 시작/종료 이벤트
@app.on_event("startup")
async def startup_event():
    """서버 시작 시 데이터베이스 연결 확인"""
    print("\n" + "="*60)
    print("🚀 FastAPI 서버 시작 중...")
    print("="*60)
    
    # 데이터베이스 연결 테스트
    db_connected = await test_connection()
    if db_connected:
        print("✅ MySQL 데이터베이스 연결 성공!")
    else:
        print("⚠️  MySQL 데이터베이스 연결 실패 - 일부 기능이 제한될 수 있습니다")
    
    print("="*60 + "\n")


@app.on_event("shutdown")
async def shutdown_event():
    """서버 종료 시 정리 작업"""
    print("\n" + "="*60)
    print("👋 서버를 종료합니다...")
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
    print("  - POST /api/tts                 : 텍스트 음성 변환 (TTS)")
    print("  - POST /api/stt                 : 음성 텍스트 변환 (STT)")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=5000)
