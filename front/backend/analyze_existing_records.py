"""
기존 records 테이블의 데이터에 대해 위험도 분석을 수행하는 스크립트
GDS 기준으로 대화 내용을 분석하여 risk_level과 topic을 업데이트합니다.
"""

import asyncio
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date, datetime
from pathlib import Path
from database import get_async_session_context, test_connection
from models import Chat, Record, Account


async def analyze_existing_records():
    """
    기존 records 테이블의 모든 데이터에 대해 위험도 분석 수행
    """
    
    # 데이터베이스 연결 확인
    connection_ok = await test_connection()
    if not connection_ok:
        print("❌ 데이터베이스 연결 실패. 프로그램을 종료합니다.")
        return
    
    # GDS 파일 읽기
    gds_file_path = Path(__file__).parent.parent.parent / "rag" / "gds.txt"
    
    if not gds_file_path.exists():
        print(f"❌ GDS 파일을 찾을 수 없습니다: {gds_file_path}")
        return
    
    with open(gds_file_path, 'r', encoding='utf-8') as f:
        gds_content = f.read()
    
    print(f"✅ GDS 파일 로드 완료")
    
    async with get_async_session_context() as session:
        try:
            from perplexity_service import analyze_cognitive_risk
            
            print("📊 기존 records 데이터 조회 중...")
            
            # 모든 records 조회
            result = await session.execute(
                select(Record).order_by(Record.record_date.desc())
            )
            records = result.scalars().all()
            
            if not records:
                print("⚠️  처리할 records가 없습니다.")
                return
            
            print(f"✅ {len(records)}개의 record를 찾았습니다.\n")
            
            # 각 record에 대해 위험도 분석
            success_count = 0
            skip_count = 0
            error_count = 0
            
            for idx, record in enumerate(records, 1):
                try:
                    print(f"[{idx}/{len(records)}] 분석 중: user_id={record.user_id}, date={record.record_date}")
                    
                    # 해당 날짜의 사용자 메시지 내용 가져오기
                    chat_result = await session.execute(
                        select(Chat.chat_content)
                        .where(
                            and_(
                                Chat.user_id == record.user_id,
                                Chat.speaker_role == 0,
                                func.date(Chat.chat_created_at) == record.record_date
                            )
                        )
                        .order_by(Chat.chat_created_at.asc())
                    )
                    chat_contents = [row[0] for row in chat_result.all()]
                    
                    if len(chat_contents) < 3:
                        print(f"  ⏭️  메시지가 {len(chat_contents)}개로 부족하여 건너뜀 (최소 3개 필요)")
                        skip_count += 1
                        continue
                    
                    # Perplexity AI로 위험도 분석
                    print(f"  🧠 위험도 분석 중... ({len(chat_contents)}개 메시지)")
                    analysis_result = analyze_cognitive_risk(
                        chat_contents=chat_contents,
                        date=str(record.record_date),
                        gds_content=gds_content
                    )
                    
                    risk_level = analysis_result.get('risk_level', '안전')
                    topic = analysis_result.get('topic', '대화 분석 완료')
                    
                    # record 업데이트
                    record.risk_level = risk_level
                    record.topic = topic
                    
                    print(f"  ✅ 완료: {risk_level} - {topic[:30]}...")
                    success_count += 1
                    
                    # 중간 저장 (10개마다)
                    if idx % 10 == 0:
                        await session.commit()
                        print(f"  💾 중간 저장 완료 ({idx}/{len(records)})\n")
                    
                    # API 호출 제한을 고려한 대기 (1초)
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    print(f"  ❌ 오류: {str(e)}")
                    error_count += 1
                    continue
            
            # 최종 커밋
            await session.commit()
            
            print("\n" + "="*60)
            print(f"✅ 위험도 분석 완료!")
            print(f"   - 성공: {success_count}개")
            print(f"   - 건너뜀: {skip_count}개 (메시지 부족)")
            print(f"   - 실패: {error_count}개")
            print(f"   - 총 처리: {len(records)}개")
            print("="*60)
            
        except Exception as e:
            await session.rollback()
            print(f"❌ 오류 발생: {str(e)}")
            import traceback
            traceback.print_exc()


async def main():
    """메인 함수"""
    print("\n" + "="*60)
    print("🧠 기존 Records 위험도 분석 스크립트")
    print("="*60)
    print("GDS 기준으로 대화 내용을 분석하여")
    print("risk_level과 topic을 업데이트합니다.")
    print("="*60 + "\n")
    
    # 사용자 확인
    response = input("계속 진행하시겠습니까? (y/n): ")
    if response.lower() != 'y':
        print("❌ 작업이 취소되었습니다.")
        return
    
    print()
    
    # 위험도 분석 실행
    await analyze_existing_records()


if __name__ == "__main__":
    asyncio.run(main())


