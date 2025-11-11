"""
MySQL 데이터베이스 연결 설정
"""
import pymysql
from contextlib import contextmanager
import os
from dotenv import load_dotenv

load_dotenv()

# 데이터베이스 설정
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'dementia_user'),
    'password': os.getenv('DB_PASSWORD', 'dementia2024!'),
    'database': os.getenv('DB_NAME', 'dementia_db'),
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

@contextmanager
def get_db_connection():
    """
    데이터베이스 연결을 관리하는 컨텍스트 매니저
    
    사용 예시:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM conversations")
                result = cursor.fetchall()
    """
    connection = None
    try:
        connection = pymysql.connect(**DB_CONFIG)
        yield connection
        connection.commit()
    except Exception as e:
        if connection:
            connection.rollback()
        raise e
    finally:
        if connection:
            connection.close()


def test_connection():
    """데이터베이스 연결 테스트"""
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                print("✅ 데이터베이스 연결 성공!")
                return True
    except Exception as e:
        print(f"❌ 데이터베이스 연결 실패: {e}")
        return False


if __name__ == "__main__":
    test_connection()