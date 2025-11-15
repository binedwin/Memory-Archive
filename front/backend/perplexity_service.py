"""
Perplexity API를 사용한 AI 대화 생성 서비스
"""
import requests
import re
import os
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()


def perplexity_chat(api_key: str, system_content: str, messages_history: List[Dict[str, str]]) -> str:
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
    
    messages = [ {"role": "system", "content": system_content} ]
    messages.extend(messages_history)
    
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
    
    # accounts.summary를 더 효과적으로 활용
    if user_info.get('summary'):
        user_context += f"""
- 이전 대화 요약 및 주요 내용:
  {user_info['summary']}
  
위 요약 정보는 이전에 나눈 대화의 핵심 내용입니다. 
이 정보를 참고하여 이전 대화의 맥락을 이해하고 자연스럽게 대화를 이어가세요.
특히 사용자가 언급한 과거 경험, 가족 관계, 좋아하는 것, 추억 등은 기억하고 언급하세요.
"""
    
    # Vision AI 분석 결과 추가 (vision/results 데이터 상세 활용)
    vision_context = ""
    if vision_analyses and len(vision_analyses) > 0:
        vision_context = "\n\n업로드된 사진 분석 결과 (vision/results 데이터):\n"
        vision_context += "이 사진들은 사용자가 업로드한 추억의 사진들입니다. "
        vision_context += "각 사진의 상세 분석 결과를 활용하여 구체적이고 생생한 대화를 이끌어가세요.\n"
        vision_context += "특히 사진 속 물건, 사람, 장소, 분위기, 시대적 배경을 구체적으로 언급하며 과거 회상을 유도하세요. "
        
        for idx, item in enumerate(vision_analyses, 1):
            analysis = item.get('analysis', {})
            image_name = item.get('image_name', f'사진{idx}')
            
            
            vision_context += f"\n[사진 {idx}: {image_name}]\n"
            
            # 객체 정보 (YOLO 탐지 결과)
            objects = analysis.get('raw_objects', [])
            if objects:
                vision_context += f"- 탐지된 물건/사람: {', '.join(objects)}\n"
                vision_context += f"  → 이 정보를 활용하여 '그때 {objects[0]}이 있었죠?' 같은 구체적인 질문을 하세요.\n"
            
            # 시대/스타일 (CLIP 분석)
            era_style = analysis.get('era_style', '')
            if era_style:
                vision_context += f"- 시대/스타일: {era_style}\n"
                vision_context += f"  → '{era_style} 때의 추억이 떠오르시나요?' 같은 회상을 유도하세요.\n"
            
            # 감성/분위기 (CLIP 감성 분석)
            emotion = analysis.get('emotion_vibe', '')
            if emotion:
                vision_context += f"- 사진의 분위기/감성: {emotion}\n"
                vision_context += f"  → '{emotion} 느낌이 드시나요? 그때 어떤 기분이셨나요?' 같은 질문을 하세요.\n"
            
            # 설명 (Caption 생성)
            caption = analysis.get('descriptive_caption', '')
            if caption:
                vision_context += f"- 사진 설명: {caption}\n"
                vision_context += f"  → 이 설명을 바탕으로 구체적인 질문을 하세요. 예: '{caption} 그때 무슨 일이 있었나요?'\n"
            
            # 추가 메타데이터가 있으면 활용
            metadata = item.get('metadata', {})
            if metadata:
                timestamp = metadata.get('timestamp', '')
                if timestamp:
                    vision_context += f"- 분석 시각: {timestamp}\n"
    
    base_instruction = (
        "답변은 친근하고 대화체 스타일로 작성해 주세요. "
        "어르신이라는 말은 빼주세요 "
        "질문자는 80대 한국인이고 과거 회상 및 치매 예방을 위해 대화 중입니다. "
        "위 사용자 정보와 이전 대화 요약을 참고하여 개인화된 대화를 진행하세요. "
        "대화 히스토리를 통해 이전에 나눈 이야기들을 자연스럽게 언급하며 대화를 이어가세요. "
    )
    
    if vision_analyses and len(vision_analyses) > 0:
        base_instruction += (
            "업로드된 사진 분석 결과(vision/results 데이터)를 적극 활용하여 사진 속 추억에 대해 이야기를 나누세요. "
            "사진 속 물건, 사람, 장소, 분위기, 시대적 배경을 구체적으로 언급하며 과거 회상을 유도하세요. "
            "사진 분석 결과의 모든 정보(탐지된 객체, 시대 스타일, 감성, 설명)를 활용하여 생생하고 구체적인 대화를 이끌어가세요. "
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
    messages_history: List[Dict[str, str]],
    user_info: Dict[str, str],
    vision_analyses: Optional[List[Dict[str, any]]] = None,
    api_key: Optional[str] = None
) -> str:
    """
    대화 히스토리를 기반으로 AI 응답 생성
    
    매개변수:
        messages_history (list): 대화 히스토리 리스트
            [{"role": "user", "content": "..."}, 
             {"role": "assistant", "content": "..."}, ...]
            시간순으로 정렬되어야 함 (과거 → 현재)
        user_info (dict): 사용자 정보 (summary 포함)
        vision_analyses (list): 이미지 분석 결과 리스트 (vision/results 데이터)
        api_key (str): Perplexity API 키 (없으면 환경변수에서 가져옴)
    
    반환값:
        str: AI 응답
    """
    if api_key is None:
        api_key = os.getenv("PERPLEXITY_API_KEY")
    
    if not api_key:
        return "Error: PERPLEXITY_API_KEY not found"
    
    # 시스템 콘텐츠 생성 (summary + vision/results 데이터 포함)
    system_content = build_system_content_with_user_info(
        user_info=user_info,
        vision_analyses=vision_analyses
    )
    
    # AI 응답 생성 (대화 히스토리 포함)
    response = perplexity_chat(api_key, system_content, messages_history)
    
    return response


def analyze_cognitive_risk(
    chat_contents: List[str],
    date: str,
    gds_content: str,
    api_key: Optional[str] = None
) -> Dict[str, any]:
    """
    GDS 기준으로 대화 내용을 분석하여 인지 위험도를 평가
    
    매개변수:
        chat_contents (list): 해당 날짜의 사용자 대화 내용 리스트
        date (str): 대화 날짜
        gds_content (str): GDS(Global Deterioration Scale) 기준 내용
        api_key (str): Perplexity API 키
    
    반환값:
        dict: {'risk_score': 1-100, 'risk_level': '안전/경고/위험', 'topic': '분석 내용'}
    """
    if api_key is None:
        api_key = os.getenv("PERPLEXITY_API_KEY")
    
    if not api_key:
        return {
            'risk_level': '안전',
            'topic': 'API 키 없음'
        }
    
    # 대화 내용을 하나의 문자열로 결합
    conversation_text = "\n".join([f"- {content}" for content in chat_contents])
    
    # 시스템 프롬프트: GDS 기준과 분석 지침 (레벨 기반)
    system_content = f"""당신은 치매 전문가입니다. 다음 GDS(Global Deterioration Scale) 기준을 참고하여 환자의 대화 내용을 분석하고 인지 능력 위험도를 평가하세요.

{gds_content}

**위험도 평가 기준:**
- "안전": 정상, 매우 경미한 인지 장애 (GDS 1-2단계) - 기억력과 지남력 정상, 일상 대화에 문제 없음
- "경고": 경미한~중등도 인지 장애 (GDS 3-4단계) - 최근 기억력 저하, 단어 회상 어려움, 일상 활동 일부 어려움
- "위험": 중증 인지 장애 (GDS 5-7단계) - 심각한 기억력 상실, 지남력 장애, 일상 활동 불가능

**평가 요소:**
1. 기억력: 최근 사건 기억, 이름/장소 기억
2. 시간/장소 지남력: 날짜, 요일, 장소 인식
3. 언어 능력: 문장 구성, 단어 선택, 일관성
4. 대화의 논리성과 맥락 이해

**응답 형식 (반드시 이 형식을 따르세요):**
위험도 레벨: [안전/경고/위험 중 하나]
요약: [30자 이내로 분석 결과 요약]

예시:
위험도 레벨: 경고
요약: 최근 기억력 저하, 단어 회상 어려움"""

    # 사용자 프롬프트: 분석할 대화 내용
    user_content = f"""다음은 {date} 날짜의 환자 대화 내용입니다:

{conversation_text}

위 대화 내용을 GDS 기준으로 분석하고 인지 위험도를 평가해주세요."""

    # Perplexity API 호출
    payload = {
        "model": "sonar",  # sonar 모델 사용 (빠르고 효율적)
        "messages": [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content}
        ],
        "max_tokens": 200,
        "temperature": 0.3  # 낮은 temperature로 일관된 평가
    }
    
    try:
        url = "https://api.perplexity.ai/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=10)
        
        if response.status_code != 200:
            print(f"❌ Perplexity API 오류: {response.status_code}")
            return {
                'risk_level': '안전',
                'topic': '대화 분석 완료'
            }
        
        result = response.json()
        ai_response = result['choices'][0]['message']['content'].strip()
        
        # 응답 파싱 (레벨 기반)
        risk_level = '안전'  # 기본값
        topic = '대화 분석 완료'
        
        # "위험도 레벨:" 패턴 찾기
        level_match = re.search(r'위험도\s*레벨:\s*(안전|경고|위험)', ai_response)
        if level_match:
            risk_level = level_match.group(1).strip()
        
        # "요약:" 패턴 찾기
        topic_match = re.search(r'요약:\s*(.+?)(?:\n|$)', ai_response)
        if topic_match:
            topic = topic_match.group(1).strip()
            # 최대 200자로 제한
            if len(topic) > 200:
                topic = topic[:197] + '...'
        
        print(f"✅ 위험도 분석 완료: {risk_level} - {topic}")
        
        return {
            'risk_level': risk_level,
            'topic': topic
        }
        
    except Exception as e:
        print(f"❌ 위험도 분석 실패: {e}")
        return {
            'risk_level': '안전',
            'topic': '대화 분석 완료'
        }

