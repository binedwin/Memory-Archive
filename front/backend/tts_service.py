# tts_service.py (Google Cloud TTS 버전)

from google.cloud import texttospeech
import logging

logger = logging.getLogger(__name__)

# 클라이언트를 지연 초기화 (lazy initialization)
# 환경 변수가 설정되지 않아도 import는 성공하도록 함
_client = None

def get_client():
    """클라이언트를 지연 초기화하는 함수"""
    global _client
    if _client is None:
        _client = texttospeech.TextToSpeechClient()
    return _client

def text_to_speech(text: str) -> bytes:
    """
    텍스트를 Google Cloud TTS를 사용하여 음성으로 변환하는 함수
    
    Args:
        text (str): 읽을 텍스트
        
    Returns:
        bytes: 오디오 파일 데이터 (MP3 형식)
    """
    try:
        # 1. 입력 텍스트 설정
        synthesis_input = texttospeech.SynthesisInput(text=text)

        # 2. 목소리 설정: 한국어 여성 목소리 선택
        # 'ko-KR-Wavenet-A' 또는 'ko-KR-Wavenet-B'는 여성, 'C' 또는 'D'는 남성입니다.
        # Wavenet 목소리는 더 자연스럽고 고품질입니다.
        voice = texttospeech.VoiceSelectionParams(
            language_code="ko-KR",
            name="ko-KR-Wavenet-A",  # 👈 여성 목소리 (Wavenet A)
            ssml_gender=texttospeech.SsmlVoiceGender.FEMALE
        )

        # 3. 오디오 인코딩 설정
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3
        )

        # 4. 클라이언트 가져오기 (지연 초기화)
        client = get_client()
        
        # 5. API 호출 및 응답
        response = client.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )

        # 6. 오디오 콘텐츠 (바이트 데이터) 반환
        return response.audio_content
        
    except Exception as e:
        # API 키, 인증, 인터넷 연결 문제 등
        raise Exception(f"Google Cloud TTS 생성 중 오류 발생: {e}")