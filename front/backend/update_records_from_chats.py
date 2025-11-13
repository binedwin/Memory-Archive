"""
chats 테이블의 데이터를 기반으로 records 테이블 업데이트
- chat_created_at 날짜를 record_date에 반영
- speaker_role=0인 채팅 개수를 conversation_count에 반영
"""

import asyncio
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date, datetime
from database import get_async_session_context, test_connection
from models import Chat, Record, Account


async def update_records_from_chats():
    """
    chats 테이블의 데이터를 기반으로 records 테이블을 업데이트하는 함수
    1. chat_created_at의 날짜별로 그룹화
    2. speaker_role=0인 메시지 개수 카운트
    3. records 테이블에 해당 데이터 삽입 또는 업데이트
    """
    
    # 데이터베이스 연결 확인
    connection_ok = await test_connection()
    if not connection_ok:
        print("❌ 데이터베이스 연결 실패. 프로그램을 종료합니다.")
        return
    
    async with get_async_session_context() as session:
        try:
            print("📊 chats 테이블에서 데이터 분석 중...")
            
            # 1. chats 테이블에서 날짜별, 사용자별로 speaker_role=0인 메시지 개수 집계
            # DATE(chat_created_at)로 날짜만 추출하고, user_id별로 그룹화
            query = select(
                Chat.user_id,
                func.date(Chat.chat_created_at).label('chat_date'),
                func.count(Chat.chat_id).label('user_message_count')
            ).where(
                Chat.speaker_role == 0  # 사용자 메시지만
            ).group_by(
                Chat.user_id,
                func.date(Chat.chat_created_at)
            )
            
            result = await session.execute(query)
            chat_stats = result.all()
            
            if not chat_stats:
                print("⚠️  처리할 채팅 데이터가 없습니다.")
                return
            
            print(f"✅ {len(chat_stats)}개의 날짜/사용자 조합을 찾았습니다.\n")
            
            # 2. 각 날짜/사용자 조합에 대해 records 테이블 업데이트
            created_count = 0
            updated_count = 0
            
            for user_id, chat_date, message_count in chat_stats:
                # 해당 날짜와 사용자의 record가 이미 있는지 확인
                existing_record_query = select(Record).where(
                    and_(
                        Record.user_id == user_id,
                        Record.record_date == chat_date
                    )
                )
                existing_result = await session.execute(existing_record_query)
                existing_record = existing_result.scalar_one_or_none()
                
                if existing_record:
                    # 기존 record가 있으면 conversation_count만 업데이트
                    existing_record.conversation_count = message_count
                    updated_count += 1
                    print(f"🔄 업데이트: user_id={user_id}, date={chat_date}, count={message_count}")
                else:
                    # 새로운 record 생성
                    new_record = Record(
                        user_id=user_id,
                        record_date=chat_date,
                        topic="자동 생성된 기록",  # 기본 주제
                        conversation_count=message_count,
                        risk_level="안전"  # 기본 위험도
                    )
                    session.add(new_record)
                    created_count += 1
                    print(f"➕ 생성: user_id={user_id}, date={chat_date}, count={message_count}")
            
            # 변경사항 커밋
            await session.commit()
            
            print("\n" + "="*60)
            print(f"✅ 작업 완료!")
            print(f"   - 새로 생성된 record: {created_count}개")
            print(f"   - 업데이트된 record: {updated_count}개")
            print(f"   - 총 처리: {created_count + updated_count}개")
            print("="*60)
            
        except Exception as e:
            await session.rollback()
            print(f"❌ 오류 발생: {str(e)}")
            import traceback
            traceback.print_exc()


async def show_current_data():
    """현재 데이터 상태를 보여주는 함수 (확인용)"""
    async with get_async_session_context() as session:
        try:
            # chats 테이블 요약
            chat_count_query = select(func.count(Chat.chat_id))
            chat_result = await session.execute(chat_count_query)
            total_chats = chat_result.scalar()
            
            user_chats_query = select(
                Chat.user_id,
                func.count(Chat.chat_id).label('total'),
                func.sum(func.if_(Chat.speaker_role == 0, 1, 0)).label('user_messages')
            ).group_by(Chat.user_id)
            
            user_result = await session.execute(user_chats_query)
            user_stats = user_result.all()
            
            # records 테이블 요약
            record_count_query = select(func.count(Record.record_id))
            record_result = await session.execute(record_count_query)
            total_records = record_result.scalar()
            
            print("\n" + "="*60)
            print("📊 현재 데이터베이스 상태")
            print("="*60)
            print(f"\n[Chats 테이블]")
            print(f"  총 채팅 메시지: {total_chats}개")
            print(f"\n  사용자별 통계:")
            for user_id, total, user_msgs in user_stats:
                print(f"    - {user_id}: 전체 {total}개 (사용자 메시지: {user_msgs}개)")
            
            print(f"\n[Records 테이블]")
            print(f"  총 기록: {total_records}개")
            
            # 최근 records 몇 개 보기
            recent_records_query = select(Record).order_by(Record.record_date.desc()).limit(5)
            recent_result = await session.execute(recent_records_query)
            recent_records = recent_result.scalars().all()
            
            if recent_records:
                print(f"\n  최근 기록 5개:")
                for rec in recent_records:
                    print(f"    - {rec.user_id} | {rec.record_date} | 대화수: {rec.conversation_count}")
            
            print("="*60 + "\n")
            
        except Exception as e:
            print(f"❌ 데이터 조회 오류: {str(e)}")


async def main(auto_confirm=False):
    """메인 함수"""
    print("\n" + "="*60)
    print("🔧 Records 테이블 업데이트 스크립트")
    print("="*60)
    print("chats 테이블의 chat_created_at 날짜를 기반으로")
    print("records 테이블의 record_date와 conversation_count를 업데이트합니다.")
    print("="*60 + "\n")
    
    # 현재 상태 확인
    await show_current_data()
    
    # 사용자 확인
    if not auto_confirm:
        response = input("계속 진행하시겠습니까? (y/n): ")
        if response.lower() != 'y':
            print("❌ 작업이 취소되었습니다.")
            return
    else:
        print("자동 실행 모드: 작업을 진행합니다.\n")
    
    print()
    
    # 업데이트 실행
    await update_records_from_chats()
    
    # 업데이트 후 상태 확인
    print("\n업데이트 후 상태:")
    await show_current_data()


if __name__ == "__main__":
    import sys
    # 명령줄 인자로 --auto 또는 -y가 있으면 자동 실행
    auto_confirm = '--auto' in sys.argv or '-y' in sys.argv
    asyncio.run(main(auto_confirm=auto_confirm))

