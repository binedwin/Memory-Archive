import requests
import re
import json
import os
from typing import List
from dotenv import load_dotenv


"""
    Perplexity API를 호출하여 system/user 메시지를 기반으로 응답을 받는 함수.

    매개변수:
        api_key (str): Perplexity API 키
        system_content (str): 시스템 역할의 안내 또는 지시문 (참고 링크 포함 가능)
        user_content (str): 사용자의 대화 내용

    반환값:
        str: Perplexity API의 응답 내용 또는 오류 메시지
"""

def perplexity_chat(api_key: str, system_content: str, user_content: str):
    url = "https://api.perplexity.ai/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    # ai응답 기준 설정과 사용자 질문 설정
    messages = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content}
    ]

    # 사용 모델, messages(대화의 맥락) 토큰, 응답의 무작위성, 응답 개수 설정
    payload = {
        "model": "sonar-pro",
        "messages": messages,
        "max_tokens": 300,
        "temperature": 0.6,
        "n": 1
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
    except requests.exceptions.RequestException as e:
        return f"Request failed: {e}"

    if response.status_code != 200:
        return f"Error: {response.status_code}, {response.text}"

    try:
        result = response.json()
        content = result['choices'][0]['message']['content']
        clean_content = re.sub(r"\[\d+\]", "", content)
        return clean_content.strip()
    except (KeyError, IndexError, ValueError):
        return "Error: Unexpected response format"


"""
    응답 생성 규칙, 참조 link, 이미지 키워드, 합치는 함수
    
    매개변수:
        base_instruction (str): 챗 봇의 응답 생성 기준 및 규칙 설정 문장
        reference_links (List[str]): 참조 링크
        keyword_json_path (str): 이미지 키워드 정보

    반환값
        str: 봇 응답 기준 설정 문장
"""

def build_system_content(base_instruction: str, reference_links: List[str], keyword_json_path: str) -> str:

    joined_links = "\n".join(f"- {link}" for link in reference_links)

    try:
        with open(keyword_json_path, "r", encoding="utf-8") as f:
            keyword_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        keyword_data = {}

    keywords = [v for k, v in keyword_data.items() if v]

    if keywords:
        keyword_sentence = f"대화의 시작 키워드는 '{', '.join(keywords)}'입니다.\n"
    else:
        keyword_sentence = "대화의 시작 키워드는 없습니다.\n"

    return (
        #"답변 처음에 키워드라면서 다음 내용을 출력하라. '{', '.join(keywords)}' "
        "최신 웹 검색 결과와 인용 링크를 반드시 포함해 답변하되, "
        "특히 다음 링크의 내용을 우선 참고하세요:\n"
        f"{joined_links}\n"
        f"{keyword_sentence}"
        + base_instruction
    )



"""
    대화 저장 함수(MySQL)

    매개변수:
        user_text (str) : 사용자의 대화 내용
        bot_text (str) : perplexity 응답
        keywords_data (dict) : 키워드 정보 (선택)
    
"""

def save_conversation(user_text: str, bot_text: str, keywords_data: dict = None):
    """
    대화를 MySQL 데이터베이스에 저장
    """
    from db_config import get_db_connection
    import json
    
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                # keywords를 JSON 문자열로 변환
                keywords_json = json.dumps(keywords_data, ensure_ascii=False) if keywords_data else None
                
                sql = """
                INSERT INTO conversations (user_content, bot_response, keywords)
                VALUES (%s, %s, %s)
                """
                
                cursor.execute(sql, (user_text, bot_text, keywords_json))
                
                # 삽입된 ID 가져오기
                conversation_id = cursor.lastrowid
                
                print(f"✅ 대화 저장 완료 (ID: {conversation_id})")
                return conversation_id
                
    except Exception as e:
        print(f"❌ 대화 저장 실패: {e}")
        return None


def get_conversations(limit: int = 10):
    """
    최근 대화 내역 조회
    
    매개변수:
        limit (int): 조회할 대화 개수
    
    반환값:
        list: 대화 내역 리스트
    """
    from db_config import get_db_connection
    
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                SELECT id, user_content, bot_response, keywords, created_at
                FROM conversations
                ORDER BY created_at DESC
                LIMIT %s
                """
                
                cursor.execute(sql, (limit,))
                conversations = cursor.fetchall()
                
                return conversations
                
    except Exception as e:
        print(f"❌ 대화 조회 실패: {e}")
        return []


def print_recent_conversations(limit: int = 5):
    """최근 대화 내역 출력"""
    conversations = get_conversations(limit)
    
    if not conversations:
        print("저장된 대화가 없습니다.")
        return
    
    print(f"\n{'='*60}")
    print(f"📚 최근 {len(conversations)}개 대화 내역")
    print(f"{'='*60}\n")
    
    for conv in conversations:
        print(f"ID: {conv['id']} | {conv['created_at']}")
        print(f"👤 사용자: {conv['user_content'][:50]}...")
        print(f"🤖 봇: {conv['bot_response'][:50]}...")
        print("-" * 60)


"""
    main

    흐름 설명
        API_Key : Perplexity APIKEY 설정
        reference_links : 참조 링크들 설정
        base_instruction : 응답 생성 기준 설정
            -> system_content : 위 설정 값들로 봇 설정문 저장
        
        user_content : 사용자 질의 대입
            -> result : Perplexity API의 응답 내용 또는 오류 메시지 저장
    
        if not result.startswith("Error") : 응답 정상시 로그 저장
"""
if __name__ == "__main__":
    # keywords.json 자동 생성
    load_dotenv()
    API_KEY = os.getenv("PERPLEXITY_API_KEY")
    
    from convert_vision_to_keywords import convert_vision_to_keywords
    
    print("🔄 Vision 결과를 키워드로 변환 중...")
    convert_vision_to_keywords(
        results_dir="../vision/results",
        output_path="keywords.json",
        verbose=False
    )
    
    # 키워드 데이터 로드
    try:
        with open("keywords.json", "r", encoding="utf-8") as f:
            keywords_data = json.load(f)
    except:
        keywords_data = {}

    reference_links = [
        "http://www.100세데이케어센터.com/page/page69",
        "https://www.nid.or.kr/info/dementia_info.aspx"
    ]

    keyword_json_path = "keywords.json"

    base_instruction = (
        "답변은 친근하고 대화체 스타일로 작성해 주세요. "
        "질문자는 80대 한국인 이고 과거 회상 및 치매 예방을 위해 대화 중입니다. "
        "마지막에는 상대의 회상을 불러올 수 있는 질문이나 주제를 하여 답변을 하도록 유도하세요. "
        "응답은 80토큰 이하이며 2줄 이내의 짧고 완전한 문장으로 마무리해 주세요. "
        "문장이 중간에 끊기지 않게 끝맺음을 자연스럽게 하세요."
    )

    # 참고 링크 포함 system_content 생성
    system_content = build_system_content(base_instruction, reference_links, keyword_json_path)

    # 사용자 질의 user_content
    user_content = """내가 50년 전에 자전거 타고 다닐 때 기분이 좋았어. 그땐 안동에서 친구들이랑 논두렁길을 달렸지."""

    # 질의 및 응답 처리
    result = perplexity_chat(API_KEY, system_content, user_content)
    print(result)

    # 응답 정상 시 MySQL에 저장
    if not result.startswith("Error"):
        save_conversation(user_content, result, keywords_data)
        
        # 저장된 대화 확인
        print("\n")
        print_recent_conversations(limit=3)