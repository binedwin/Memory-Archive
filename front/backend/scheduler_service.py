"""
매일 오전 12시에 실행되는 스케줄러 서비스
- 채팅 내용 요약 및 summary 업데이트
- 오래된 채팅 데이터 삭제 (최근 20개만 유지)
- Gemini 이미지 생성 (사용자별로 회상 이미지 생성)
"""
import logging
from datetime import datetime
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from database import get_async_session_context
from models import Account, Chat
from perplexity_service import generate_ai_response

logger = logging.getLogger(__name__)

# 스케줄러 인스턴스
scheduler = AsyncIOScheduler()


async def summarize_and_cleanup_chats():
    """
    모든 사용자의 채팅을 요약하고 오래된 데이터를 정리하는 함수
    매일 오전 12시에 실행됨
    """
    logger.info("="*60)
    logger.info("🕛 채팅 요약 및 정리 작업 시작")
    logger.info(f"실행 시간: {datetime.now()}")
    logger.info("="*60)
    
    try:
        async with get_async_session_context() as db:
            # 모든 사용자 조회
            result = await db.execute(select(Account))
            users = result.scalars().all()
            
            logger.info(f"총 {len(users)}명의 사용자 처리 시작")
            
            for user in users:
                try:
                    await process_user_chats(db, user)
                except Exception as e:
                    logger.error(f"사용자 {user.user_id} 처리 중 오류: {e}", exc_info=True)
                    continue
            
            logger.info("="*60)
            logger.info("✅ 모든 사용자 채팅 정리 완료")
            logger.info("="*60)
            
    except Exception as e:
        logger.error(f"채팅 요약 및 정리 작업 실패: {e}", exc_info=True)


async def process_user_chats(db: AsyncSession, user: Account):
    """
    개별 사용자의 채팅을 처리하는 함수
    
    Args:
        db: 데이터베이스 세션
        user: 사용자 객체
    """
    user_id = user.user_id
    logger.info(f"\n처리 중: 사용자 {user_id} ({user.name})")
    
    # 1. 해당 사용자의 모든 채팅 조회 (시간순 정렬)
    chat_result = await db.execute(
        select(Chat)
        .where(Chat.user_id == user_id)
        .order_by(Chat.chat_created_at.desc())
    )
    all_chats = chat_result.scalars().all()
    
    chat_count = len(all_chats)
    logger.info(f"  - 총 채팅 개수: {chat_count}개")
    
    if chat_count == 0:
        logger.info(f"  - 채팅이 없어 건너뜁니다.")
        return
    
    # 2. 채팅 내용 요약 생성
    summary_text = await generate_chat_summary(all_chats, user)
    
    if summary_text and not summary_text.startswith("Error"):
        # 3. summary 업데이트
        user.summary = summary_text
        logger.info(f"  - 요약 생성 완료: {summary_text[:50]}...")
    else:
        logger.warning(f"  - 요약 생성 실패: {summary_text}")
    
    # 4. 최근 20개만 남기고 오래된 채팅 삭제
    if chat_count > 20:
        # 최근 20개를 제외한 나머지 (오래된 순서)
        chats_to_keep = all_chats[:20]  # 이미 desc 정렬되어 있으므로 최근 20개
        chat_ids_to_keep = [chat.chat_id for chat in chats_to_keep]
        
        # 삭제할 채팅 개수
        delete_count = chat_count - 20
        
        # 삭제 실행
        delete_stmt = delete(Chat).where(
            Chat.user_id == user_id,
            Chat.chat_id.not_in(chat_ids_to_keep)
        )
        result = await db.execute(delete_stmt)
        
        logger.info(f"  - 오래된 채팅 {delete_count}개 삭제 완료")
    else:
        logger.info(f"  - 채팅이 20개 이하이므로 삭제하지 않습니다.")
    
    # 5. 변경사항 커밋
    await db.commit()
    logger.info(f"  ✅ 사용자 {user_id} 처리 완료")


async def generate_chat_summary(chats: List[Chat], user: Account) -> str:
    """
    채팅 내용을 AI로 요약하는 함수
    
    Args:
        chats: 채팅 목록
        user: 사용자 객체
    
    Returns:
        str: 요약된 텍스트
    """
    try:
        # 채팅 내용을 시간순으로 정렬 (오래된 것부터)
        sorted_chats = sorted(chats, key=lambda x: x.chat_created_at)
        
        # 채팅 내용을 텍스트로 결합
        chat_texts = []
        for chat in sorted_chats:
            role = "사용자" if chat.speaker_role == 0 else "AI"
            chat_texts.append(f"[{role}] {chat.chat_content}")
        
        conversation_text = "\n".join(chat_texts)
        
        # 요약 요청 메시지 생성
        summary_request = f"""
다음은 {user.name}님과의 대화 내용입니다. 이 대화를 200자 이내로 요약해주세요.
주요 대화 주제, 언급된 장소나 사람, 특별한 기억 등을 중심으로 요약하세요.

대화 내용:
{conversation_text[:2000]}  # 너무 길면 앞부분만 전송

요약 형식: 간결한 문장으로 핵심만 요약
"""
        
        # 사용자 정보 구성
        user_info = {
            "name": user.name,
            "gender": user.gender,
            "birth_date": str(user.birth_date),
            "hometown": user.hometown or "알 수 없음",
            "summary": user.summary
        }
        
        # Perplexity API를 사용하여 요약 생성
        # 기존 generate_ai_response 함수 사용
        import os
        from perplexity_service import perplexity_chat
        
        api_key = os.getenv("PERPLEXITY_API_KEY")
        if not api_key:
            return "Error: PERPLEXITY_API_KEY not found"
        
        # 요약 전용 시스템 프롬프트
        system_content = (
            "당신은 대화 내용을 간결하게 요약하는 전문가입니다. "
            "주어진 대화에서 핵심 주제, 언급된 장소, 사람, 특별한 기억을 중심으로 "
            "200자 이내로 요약해주세요. 완전한 문장으로 작성하세요."
        )
        
        summary = perplexity_chat(api_key, system_content, summary_request)
        
        # 200자로 제한
        if len(summary) > 200:
            summary = summary[:197] + "..."
        
        return summary
        
    except Exception as e:
        logger.error(f"채팅 요약 생성 중 오류: {e}", exc_info=True)
        return f"Error: {str(e)}"


async def generate_images_for_all_users():
    """
    모든 사용자에 대해 Gemini 이미지 생성
    매일 오전 12시에 실행됨
    """
    logger.info("="*60)
    logger.info("🎨 Gemini 이미지 생성 작업 시작")
    logger.info(f"실행 시간: {datetime.now()}")
    logger.info("="*60)
    
    try:
        # gemini_image_service import (지연 import)
        try:
            from gemini_image_service import generate_image_for_user
            from vision_service import get_latest_vision_analyses
        except ImportError as e:
            logger.error(f"❌ 서비스 import 실패: {e}")
            return
        
        async with get_async_session_context() as db:
            # 모든 사용자 조회
            result = await db.execute(select(Account))
            users = result.scalars().all()
            
            logger.info(f"총 {len(users)}명의 사용자 이미지 생성 시작")
            
            for user in users:
                try:
                    logger.info(f"\n처리 중: 사용자 {user.user_id} ({user.name})")
                    
                    # 사용자 정보 구성
                    user_info = {
                        "user_id": user.user_id,
                        "name": user.name,
                        "gender": user.gender,
                        "birth_date": str(user.birth_date),
                        "hometown": user.hometown or "알 수 없음",
                        "summary": user.summary or ""
                    }
                    
                    # Vision 분석 결과 가져오기 (있으면)
                    vision_analyses = get_latest_vision_analyses(limit=3)
                    
                    # 이미지 생성 (비동기 함수이므로 asyncio.to_thread 사용)
                    import asyncio
                    image_path = await asyncio.to_thread(
                        generate_image_for_user,
                        user_info,
                        vision_analyses
                    )
                    
                    logger.info(f"  ✅ 이미지 생성 완료: {image_path}")
                    
                except Exception as e:
                    logger.error(f"  ❌ 사용자 {user.user_id} 이미지 생성 실패: {e}", exc_info=True)
                    continue
            
            logger.info("="*60)
            logger.info("✅ 모든 사용자 이미지 생성 완료")
            logger.info("="*60)
            
    except Exception as e:
        logger.error(f"❌ 이미지 생성 작업 중 오류: {e}", exc_info=True)


def start_scheduler():
    """
    스케줄러를 시작하는 함수
    매일 오전 12시(00:00)에 채팅 정리 작업 및 이미지 생성 실행
    """
    # 매일 오전 12시에 채팅 정리 실행
    scheduler.add_job(
        summarize_and_cleanup_chats,
        CronTrigger(hour=0, minute=0),  # 매일 00:00
        id='daily_chat_cleanup',
        name='채팅 요약 및 정리',
        replace_existing=True
    )
    
    # 매일 오전 12시에 이미지 생성 실행
    scheduler.add_job(
        generate_images_for_all_users,
        CronTrigger(hour=0, minute=0),  # 매일 00:00
        id='daily_image_generation',
        name='Gemini 이미지 생성',
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("📅 스케줄러 시작")
    logger.info("   - 매일 오전 12시: 채팅 정리 작업 실행")
    logger.info("   - 매일 오전 12시: Gemini 이미지 생성 실행")
    
    # 다음 실행 시간 출력
    chat_job = scheduler.get_job('daily_chat_cleanup')
    if chat_job:
        logger.info(f"   채팅 정리 다음 실행: {chat_job.next_run_time}")
    
    image_job = scheduler.get_job('daily_image_generation')
    if image_job:
        logger.info(f"   이미지 생성 다음 실행: {image_job.next_run_time}")


def stop_scheduler():
    """
    스케줄러를 중지하는 함수
    """
    if scheduler.running:
        scheduler.shutdown()
        logger.info("📅 스케줄러 중지됨")


# 테스트용: 즉시 실행 함수
async def run_cleanup_now():
    """
    테스트를 위해 즉시 정리 작업을 실행하는 함수
    """
    logger.info("🧪 테스트: 채팅 정리 작업을 즉시 실행합니다.")
    await summarize_and_cleanup_chats()


async def run_image_generation_now():
    """
    테스트를 위해 즉시 이미지 생성 작업을 실행하는 함수
    """
    logger.info("🧪 테스트: 이미지 생성 작업을 즉시 실행합니다.")
    await generate_images_for_all_users()


