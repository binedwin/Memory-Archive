"""
데이터베이스 연결 및 세션 관리
SQLAlchemy를 사용한 MySQL 비동기 연결
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
import os
from dotenv import load_dotenv

# 환경 변수 로드
load_dotenv()

# 데이터베이스 URL 구성
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "webroqkfwk2025")
DB_NAME = os.getenv("DB_NAME", "UserDB")

# MySQL 비동기 연결 URL
DATABASE_URL = f"mysql+aiomysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# SQLAlchemy 엔진 생성
engine = create_async_engine(
    DATABASE_URL,
    echo=True,  # SQL 쿼리 로깅 (개발 시 True, 프로덕션에서는 False)
    poolclass=NullPool,  # 연결 풀 비활성화 (필요시 제거)
    pool_pre_ping=True,  # 연결 상태 확인
)

# 세션 팩토리 생성
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base 클래스 생성 (모든 모델이 상속받을 클래스)
Base = declarative_base()


# 의존성 주입을 위한 세션 생성 함수
async def get_db():
    """
    FastAPI 의존성 주입용 데이터베이스 세션 생성 함수
    
    Usage:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            # db 세션 사용
            pass
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# 스케줄러용 세션 컨텍스트 매니저
def get_async_session_context():
    """
    스케줄러나 백그라운드 작업용 세션 컨텍스트 매니저
    
    Usage:
        async with get_async_session_context() as session:
            # session 사용
            pass
    """
    return AsyncSessionLocal()


# 데이터베이스 연결 테스트 함수
async def test_connection():
    """데이터베이스 연결 테스트"""
    try:
        from sqlalchemy import text
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        print("✅ 데이터베이스 연결 성공!")
        return True
    except Exception as e:
        print(f"❌ 데이터베이스 연결 실패: {str(e)}")
        return False


# 데이터베이스 초기화 함수 (선택적)
async def init_db():
    """
    데이터베이스 테이블 생성 (이미 생성되어 있으므로 필요시에만 사용)
    주의: 기존 테이블이 있으면 아무것도 하지 않음
    """
    async with engine.begin() as conn:
        # Base.metadata.drop_all()은 모든 테이블을 삭제하므로 주의!
        # await conn.run_sync(Base.metadata.drop_all)
        
        # 테이블이 없으면 생성
        await conn.run_sync(Base.metadata.create_all)
    print("✅ 데이터베이스 초기화 완료!")


# 데이터베이스 종료 함수
async def close_db():
    """데이터베이스 연결 종료"""
    await engine.dispose()
    print("✅ 데이터베이스 연결 종료!")

