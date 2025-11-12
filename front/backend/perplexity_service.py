"""
Perplexity API를 사용한 AI 대화 생성 서비스
"""
import requests
import re
import os
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()


def perplexity_chat(api_key: str, system_content: str, user_content: str) -> str:
    """
    Perplexity API를 호출하여 system/user 메시지를 기반으로 응답을 받는 함수.
    
    매개변수:
        api_key (str): Perplexity API 키
        system_content (str): 시스템 역할의 안내 또는 지시문
        user_content (str): 사용자의 대화 내용
    
    반환값:
        str: Perplexity API의 응답 내용 또는 오류 메시지
    """
    url = "https://api.perplexity.ai/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    messages = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content}
    ]
    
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
        return f"Error: Request failed - {e}"
    
    if response.status_code != 200:
        return f"Error: {response.status_code}, {response.text}"
    
    try:
        result = response.json()
        content = result['choices'][0]['message']['content']
        # 인용 번호 제거
        clean_content = re.sub(r"\[\d+\]", "", content)
        return clean_content.strip()
    except (KeyError, IndexError, ValueError):
        return "Error: Unexpected response format"


def build_system_content_with_user_info(
    user_info: Dict[str, str],
    vision_analyses: Optional[List[Dict[str, any]]] = None,
    reference_links: Optional[List[str]] = None
) -> str:
    """
    사용자 정보와 이미지 분석 결과를 포함한 시스템 콘텐츠 생성
    
    매개변수:
        user_info (dict): 사용자 정보 (name, gender, birth_date, hometown, summary)
        vision_analyses (list): 이미지 분석 결과 리스트
        reference_links (list): 참조 링크 목록
    
    반환값:
        str: 시스템 콘텐츠
    """
    if reference_links is None:
        reference_links = [
            "http://www.100세데이케어센터.com/page/page69",
            "https://www.nid.or.kr/info/dementia_info.aspx"
        ]
    
    joined_links = "\n".join(f"- {link}" for link in reference_links)
    
    # 사용자 정보 문자열 생성
    user_context = f"""
대화 상대방 정보:
- 이름: {user_info.get('name', '알 수 없음')}
- 성별: {user_info.get('gender', '알 수 없음')}
- 생년월일: {user_info.get('birth_date', '알 수 없음')}
- 고향: {user_info.get('hometown', '알 수 없음')}
"""
    
    if user_info.get('summary'):
        user_context += f"- 추가 정보: {user_info['summary']}\n"
    
    # Vision AI 분석 결과 추가
    vision_context = ""
    if vision_analyses and len(vision_analyses) > 0:
        vision_context = "\n\n업로드된 사진 분석 결과:\n"
        for idx, item in enumerate(vision_analyses, 1):
            analysis = item.get('analysis', {})
            vision_context += f"\n[사진 {idx}]\n"
            
            # 객체 정보
            objects = analysis.get('raw_objects', [])
            if objects:
                vision_context += f"- 사진 속 물건/사람: {', '.join(objects)}\n"
            
            # 시대/스타일
            era_style = analysis.get('era_style', '')
            if era_style:
                vision_context += f"- 사진 스타일: {era_style}\n"
            
            # 감성/분위기
            emotion = analysis.get('emotion_vibe', '')
            if emotion:
                vision_context += f"- 사진의 분위기: {emotion}\n"
            
            # 설명
            caption = analysis.get('descriptive_caption', '')
            if caption:
                vision_context += f"- 사진 설명: {caption}\n"
    
    base_instruction = (
        "답변은 친근하고 대화체 스타일로 작성해 주세요. "
        "질문자는 80대 한국인이고 과거 회상 및 치매 예방을 위해 대화 중입니다. "
        "위 사용자 정보를 참고하여 개인화된 대화를 진행하세요. "
    )
    
    if vision_analyses and len(vision_analyses) > 0:
        base_instruction += (
            "업로드된 사진 분석 결과를 활용하여 사진 속 추억에 대해 이야기를 나누세요. "
            "사진 속 물건, 사람, 장소, 분위기를 언급하며 과거 회상을 유도하세요. "
        )
    
    base_instruction += (
        "마지막에는 상대의 회상을 불러올 수 있는 질문이나 주제를 하여 답변을 하도록 유도하세요. "
        "응답은 80토큰 이하이며 2줄 이내의 짧고 완전한 문장으로 마무리해 주세요. "
        "문장이 중간에 끊기지 않게 끝맺음을 자연스럽게 하세요."
    )
    
    return (
        "최신 웹 검색 결과와 인용 링크를 반드시 포함해 답변하되, "
        "특히 다음 링크의 내용을 우선 참고하세요:\n"
        f"{joined_links}\n\n"
        f"{user_context}"
        f"{vision_context}\n\n"
        + base_instruction
    )


def generate_ai_response(
    user_message: str,
    user_info: Dict[str, str],
    vision_analyses: Optional[List[Dict[str, any]]] = None,
    api_key: Optional[str] = None
) -> str:
    """
    사용자 메시지와 정보를 기반으로 AI 응답 생성
    
    매개변수:
        user_message (str): 사용자의 메시지
        user_info (dict): 사용자 정보
        vision_analyses (list): 이미지 분석 결과 리스트
        api_key (str): Perplexity API 키 (없으면 환경변수에서 가져옴)
    
    반환값:
        str: AI 응답
    """
    if api_key is None:
        api_key = os.getenv("PERPLEXITY_API_KEY")
    
    if not api_key:
        return "Error: PERPLEXITY_API_KEY not found"
    
    # 시스템 콘텐츠 생성 (이미지 분석 결과 포함)
    system_content = build_system_content_with_user_info(
        user_info=user_info,
        vision_analyses=vision_analyses
    )
    
    # AI 응답 생성
    response = perplexity_chat(api_key, system_content, user_message)
    
    return response

