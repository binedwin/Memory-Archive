"""
인증 서비스 모듈
비밀번호 암호화, 검증 및 인증 관련 로직
"""

from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import Optional
import os
from dotenv import load_dotenv

# 환경 변수 로드
load_dotenv()

# 비밀번호 암호화 설정 (bcrypt 사용)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    비밀번호를 bcrypt로 암호화
    
    Args:
        password: 평문 비밀번호
        
    Returns:
        str: 암호화된 비밀번호 해시
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    평문 비밀번호와 암호화된 비밀번호를 비교하여 검증
    
    Args:
        plain_password: 평문 비밀번호
        hashed_password: 암호화된 비밀번호 해시
        
    Returns:
        bool: 비밀번호가 일치하면 True, 아니면 False
    """
    return pwd_context.verify(plain_password, hashed_password)


def validate_password(password: str) -> tuple[bool, str]:
    """
    비밀번호 유효성 검증
    
    Args:
        password: 검증할 비밀번호
        
    Returns:
        tuple[bool, str]: (유효성 여부, 오류 메시지)
    """
    if len(password) < 4:
        return False, "비밀번호는 최소 4자 이상이어야 합니다."
    
    if len(password) > 20:
        return False, "비밀번호는 최대 20자까지 가능합니다."
    
    return True, ""


def validate_user_id(user_id: str) -> tuple[bool, str]:
    """
    사용자 ID 유효성 검증
    
    Args:
        user_id: 검증할 사용자 ID
        
    Returns:
        tuple[bool, str]: (유효성 여부, 오류 메시지)
    """
    if len(user_id) < 3:
        return False, "사용자 ID는 최소 3자 이상이어야 합니다."
    
    if len(user_id) > 20:
        return False, "사용자 ID는 최대 20자까지 가능합니다."
    
    # 영문, 숫자, 언더스코어만 허용
    if not user_id.replace("_", "").isalnum():
        return False, "사용자 ID는 영문, 숫자, 언더스코어(_)만 사용 가능합니다."
    
    return True, ""


def validate_name(name: str) -> tuple[bool, str]:
    """
    이름 유효성 검증
    
    Args:
        name: 검증할 이름
        
    Returns:
        tuple[bool, str]: (유효성 여부, 오류 메시지)
    """
    if not name or len(name.strip()) == 0:
        return False, "이름은 필수 입력 항목입니다."
    
    if len(name) > 20:
        return False, "이름은 최대 20자까지 가능합니다."
    
    return True, ""


def validate_gender(gender: str) -> tuple[bool, str]:
    """
    성별 유효성 검증
    
    Args:
        gender: 검증할 성별
        
    Returns:
        tuple[bool, str]: (유효성 여부, 오류 메시지)
    """
    valid_genders = ["남성", "여성", "기타", "male", "female", "other", "M", "F"]
    
    if gender not in valid_genders:
        return False, f"성별은 {', '.join(valid_genders[:3])} 중 하나여야 합니다."
    
    return True, ""


# JWT 토큰 관련 함수 (향후 구현 시 사용)
# from jose import JWTError, jwt
# 
# SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
# ALGORITHM = os.getenv("ALGORITHM", "HS256")
# ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
# 
# 
# def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
#     """
#     JWT 액세스 토큰 생성
#     
#     Args:
#         data: 토큰에 포함할 데이터 (예: {"sub": "user_id"})
#         expires_delta: 토큰 만료 시간 (기본값: 30분)
#         
#     Returns:
#         str: JWT 토큰
#     """
#     to_encode = data.copy()
#     
#     if expires_delta:
#         expire = datetime.utcnow() + expires_delta
#     else:
#         expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
#     
#     to_encode.update({"exp": expire})
#     encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
#     
#     return encoded_jwt
# 
# 
# def verify_token(token: str) -> Optional[str]:
#     """
#     JWT 토큰 검증 및 사용자 ID 추출
#     
#     Args:
#         token: JWT 토큰
#         
#     Returns:
#         Optional[str]: 사용자 ID (검증 실패 시 None)
#     """
#     try:
#         payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
#         user_id: str = payload.get("sub")
#         return user_id
#     except JWTError:
#         return None


