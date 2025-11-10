"""
TTS 서비스 모듈

텍스트를 음성으로 변환하는 서비스
gTTS(Google Text-to-Speech)를 사용하여 한국어 음성을 생성합니다.
"""

from gtts import gTTS
from io import BytesIO

def text_to_speech(text: str) -> bytes:
    """
    텍스트를 음성으로 변환하는 함수
    
    Args:
        text (str): 읽을 텍스트
        
    Returns:
        bytes: 오디오 파일 데이터 (MP3 형식)
    
    Raises:
        Exception: TTS 생성 중 오류가 발생할 경우
    """
    try:
        # 1. gTTS 객체 생성: 한국어('ko')로 설정
        tts = gTTS(text=text, lang='ko')
        
        # 2. 음성 데이터를 메모리에 저장할 버퍼 생성 (파일로 저장하지 않고 바로 전달하기 위해)
        mp3_fp = BytesIO()
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)  # 버퍼의 시작점으로 포인터를 이동
        
        # 3. 음성 데이터를 bytes로 반환
        return mp3_fp.read()
        
    except Exception as e:
        # TTS 생성 중 오류가 발생할 경우 (예: 인터넷 연결 문제)
        raise Exception(f"TTS 생성 중 오류 발생: {e}")

