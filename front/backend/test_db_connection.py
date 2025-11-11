"""
데이터베이스 연결 테스트 스크립트
간단하게 DB 연결을 확인할 수 있습니다.
"""

import asyncio
from database import test_connection, engine
from sqlalchemy import text


async def main():
    print("=" * 60)
    print("📊 MySQL 데이터베이스 연결 테스트")
    print("=" * 60)
    
    # 1. 기본 연결 테스트
    print("\n1️⃣ 기본 연결 테스트...")
    result = await test_connection()
    
    if result:
        print("\n2️⃣ 데이터베이스 정보 확인...")
        try:
            async with engine.begin() as conn:
                # 데이터베이스 버전 확인
                version = await conn.execute(text("SELECT VERSION()"))
                db_version = version.scalar()
                print(f"   MySQL 버전: {db_version}")
                
                # 현재 데이터베이스 확인
                db_name = await conn.execute(text("SELECT DATABASE()"))
                current_db = db_name.scalar()
                print(f"   현재 데이터베이스: {current_db}")
                
                # 테이블 목록 확인
                tables = await conn.execute(text("SHOW TABLES"))
                table_list = [row[0] for row in tables]
                print(f"   테이블 목록: {', '.join(table_list)}")
                
                # 각 테이블의 레코드 수 확인
                print("\n3️⃣ 테이블별 레코드 수:")
                for table in table_list:
                    count_result = await conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = count_result.scalar()
                    print(f"   - {table}: {count}개")
        
        except Exception as e:
            print(f"   ❌ 오류: {str(e)}")
    
    print("\n" + "=" * 60)
    print("✅ 테스트 완료!")
    print("=" * 60)
    
    # 연결 종료
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

