"""
SQLAlchemy 데이터베이스 모델 정의
UserDB의 모든 테이블 구조를 Python 클래스로 정의
"""

from sqlalchemy import Column, Integer, String, Date, DateTime, SmallInteger, ForeignKey, Index
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime


class Account(Base):
    """사용자 계정 테이블"""
    __tablename__ = "accounts"
    
    user_id = Column(String(20), primary_key=True, nullable=False, comment="사용자 ID")
    password = Column(String(255), nullable=False, comment="비밀번호 (암호화됨)")
    name = Column(String(20), nullable=False, comment="이름")
    gender = Column(String(10), nullable=False, comment="성별")
    birth_date = Column(Date, nullable=False, comment="생년월일 (YYYY-MM-DD)")
    hometown = Column(String(100), nullable=True, comment="고향")
    summary = Column(String(200), nullable=True, comment="요약 정보")
    
    # 관계 설정 (cascade 옵션 포함)
    images = relationship("AccountImage", back_populates="account", cascade="all, delete-orphan")
    chats = relationship("Chat", back_populates="account", cascade="all, delete-orphan")
    records = relationship("Record", back_populates="account", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Account(user_id='{self.user_id}', name='{self.name}')>"


class AccountImage(Base):
    """사용자 이미지 테이블"""
    __tablename__ = "account_images"
    
    user_id = Column(String(20), ForeignKey("accounts.user_id", ondelete="CASCADE", onupdate="CASCADE"), 
                     primary_key=True, nullable=False, comment="사용자 ID (FK)")
    img_id = Column(Integer, primary_key=True, nullable=False, comment="이미지 슬롯 번호 (1-5)")
    img_url = Column(String(200), nullable=False, comment="이미지 파일 경로")
    
    # 관계 설정
    account = relationship("Account", back_populates="images")
    
    # 인덱스 설정
    __table_args__ = (
        Index('idx_user_id', 'user_id'),
    )
    
    def __repr__(self):
        return f"<AccountImage(img_id={self.img_id}, user_id='{self.user_id}')>"


class Chat(Base):
    """채팅 메시지 테이블"""
    __tablename__ = "chats"
    
    chat_id = Column(Integer, primary_key=True, autoincrement=True, nullable=False, comment="채팅 메시지 고유 번호")
    user_id = Column(String(20), ForeignKey("accounts.user_id", ondelete="CASCADE", onupdate="CASCADE"), 
                     nullable=False, comment="사용자 ID (FK)")
    speaker_role = Column(SmallInteger, nullable=False, comment="화자 (0:사용자, 1:AI)")
    chat_content = Column(String(300), nullable=False, comment="대화 내용")
    chat_created_at = Column(DateTime, nullable=False, default=datetime.now, comment="대화 일시")
    
    # 관계 설정
    account = relationship("Account", back_populates="chats")
    
    # 인덱스 설정
    __table_args__ = (
        Index('idx_user_chat_time', 'user_id', 'chat_created_at'),
    )
    
    def __repr__(self):
        return f"<Chat(chat_id={self.chat_id}, user_id='{self.user_id}', role={self.speaker_role})>"


class Record(Base):
    """활동 기록 테이블"""
    __tablename__ = "records"
    
    record_id = Column(Integer, primary_key=True, autoincrement=True, nullable=False, comment="기록 고유 번호")
    user_id = Column(String(20), ForeignKey("accounts.user_id", ondelete="CASCADE", onupdate="CASCADE"), 
                     nullable=False, comment="사용자 ID (FK)")
    record_date = Column(Date, nullable=False, comment="기록 날짜")
    topic = Column(String(200), nullable=False, comment="주제")
    conversation_count = Column(Integer, nullable=False, default=0, comment="대화 문장 수")
    risk_level = Column(String(20), nullable=False, default="안전", comment="위험도 수준 (안전/경고/위험)")
    
    # 관계 설정
    account = relationship("Account", back_populates="records")
    
    # 인덱스 설정
    __table_args__ = (
        Index('idx_user_record_date', 'user_id', 'record_date'),
    )
    
    def __repr__(self):
        return f"<Record(record_id={self.record_id}, user_id='{self.user_id}', topic='{self.topic}')>"


# Pydantic 스키마 (API 요청/응답용)
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date


# Account 관련 스키마
class AccountBase(BaseModel):
    """계정 기본 스키마"""
    user_id: str = Field(..., max_length=20, description="사용자 ID")
    name: str = Field(..., max_length=20, description="이름")
    gender: str = Field(..., max_length=10, description="성별")
    birth_date: date = Field(..., description="생년월일")
    hometown: Optional[str] = Field(None, max_length=100, description="고향")
    summary: Optional[str] = Field(None, max_length=200, description="요약")


class AccountCreate(AccountBase):
    """계정 생성 요청 스키마"""
    password: str = Field(..., min_length=4, max_length=20, description="비밀번호")


class AccountLogin(BaseModel):
    """로그인 요청 스키마"""
    user_id: str = Field(..., max_length=20, description="사용자 ID")
    password: str = Field(..., description="비밀번호")


class AccountResponse(AccountBase):
    """계정 응답 스키마"""
    class Config:
        from_attributes = True


# AccountImage 관련 스키마
class AccountImageBase(BaseModel):
    """이미지 기본 스키마"""
    user_id: str = Field(..., max_length=20, description="사용자 ID")
    img_url: str = Field(..., max_length=200, description="이미지 URL")


class AccountImageCreate(BaseModel):
    """이미지 생성 요청 스키마"""
    img_url: str = Field(..., max_length=200, description="이미지 URL")


class AccountImageResponse(AccountImageBase):
    """이미지 응답 스키마"""
    img_id: int = Field(..., description="이미지 ID")
    
    class Config:
        from_attributes = True


# Chat 관련 스키마
class ChatBase(BaseModel):
    """채팅 기본 스키마"""
    speaker_role: int = Field(..., ge=0, le=1, description="화자 (0:사용자, 1:AI)")
    chat_content: str = Field(..., max_length=300, description="대화 내용")


class ChatCreate(ChatBase):
    """채팅 생성 요청 스키마"""
    user_id: str = Field(..., max_length=20, description="사용자 ID")


class ChatResponse(ChatBase):
    """채팅 응답 스키마"""
    chat_id: int = Field(..., description="채팅 ID")
    user_id: str = Field(..., description="사용자 ID")
    chat_created_at: datetime = Field(..., description="생성 시간")
    
    class Config:
        from_attributes = True


# Record 관련 스키마
class RecordBase(BaseModel):
    """기록 기본 스키마"""
    topic: str = Field(..., max_length=200, description="주제")
    conversation_count: int = Field(default=0, description="대화 문장 수")
    risk_level: str = Field(default="안전", max_length=20, description="위험도")


class RecordCreate(RecordBase):
    """기록 생성 요청 스키마"""
    user_id: str = Field(..., max_length=20, description="사용자 ID")
    record_date: date = Field(..., description="기록 날짜")


class RecordResponse(RecordBase):
    """기록 응답 스키마"""
    record_id: int = Field(..., description="기록 ID")
    user_id: str = Field(..., description="사용자 ID")
    record_date: date = Field(..., description="기록 날짜")
    
    class Config:
        from_attributes = True

