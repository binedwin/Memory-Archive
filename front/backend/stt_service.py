"""
STT(Speech-to-Text) 서비스 모듈

음성을 텍스트로 변환하는 서비스
"""

import speech_recognition as sr
from pydub import AudioSegment
import os
import tempfile

def speech_to_text(audio_file_path: str) -> str:
    """
    음성 파일을 텍스트로 변환하는 함수
    
    Args:
        audio_file_path (str): 오디오 파일 경로
        
    Returns:
        str: 인식된 텍스트
    
    Raises:
        Exception: STT 변환 중 오류가 발생할 경우
    """
    try:
        wav_path = None
        
        # WebM/OGG 등 다른 포맷을 WAV로 변환
        if not audio_file_path.endswith('.wav'):
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as wav_file:
                wav_path = wav_file.name
                AudioSegment.from_file(audio_file_path).export(wav_path, format="wav")
        else:
            wav_path = audio_file_path
        
        # 음성 인식
        recognizer = sr.Recognizer()
        with sr.AudioFile(wav_path) as source:
            audio_data = recognizer.record(source)
            try:
                text = recognizer.recognize_google(audio_data, language='ko-KR')
                return text
            except sr.UnknownValueError:
                return "(음성을 인식하지 못했습니다.)"
            except sr.RequestError as e:
                raise Exception(f"Google STT 서비스에 연결할 수 없습니다: {e}")
    
    finally:
        # 임시 WAV 파일 삭제
        if wav_path and wav_path != audio_file_path and os.path.exists(wav_path):
            os.remove(wav_path)