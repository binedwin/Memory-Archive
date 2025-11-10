"""
치매 예방 서비스 - Flask 백엔드 API 서버
CORS를 활성화하여 React 프론트엔드와 통신할 수 있도록 설정
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import io
import os
import tempfile

# TTS 서비스 import
try:
    from tts_service import text_to_speech
except ImportError:
    def text_to_speech(text):
        raise NotImplementedError("TTS 서비스가 구현되지 않았습니다. tts_service.py 파일을 확인하세요.")

# STT 서비스 import
try:
    from stt_service import speech_to_text
except ImportError:
    def speech_to_text(audio_file_path):
        raise NotImplementedError("STT 서비스가 구현되지 않았습니다. stt_service.py 파일을 확인하세요.")

app = Flask(__name__)
CORS(app)  # React 프론트엔드에서 접근 가능하도록 CORS 활성화 

@app.route('/api/health', methods=['GET'])
def health_check():
    """서버 상태 확인"""
    return jsonify({"status": "ok", "message": "백엔드 서버가 정상적으로 실행 중입니다."})

@app.route('/api/tts', methods=['POST'])
def tts_endpoint():
    """텍스트를 음성으로 변환하는 API"""
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({"error": "텍스트가 제공되지 않았습니다."}), 400
        
        text = data['text']
        
        if not text or not text.strip():
            return jsonify({"error": "텍스트가 비어있습니다."}), 400
        
        audio_data = text_to_speech(text)
        
        return send_file(
            io.BytesIO(audio_data),
            mimetype='audio/mpeg',
            as_attachment=False
        )
        
    except NotImplementedError as e:
        return jsonify({"error": str(e)}), 501
    except Exception as e:
        return jsonify({"error": f"오류가 발생했습니다: {str(e)}"}), 500


@app.route('/api/stt', methods=['POST'])
def stt_endpoint():
    """음성을 텍스트로 변환하는 API"""
    try:
        if 'audio' not in request.files:
            return jsonify({"error": "오디오 파일이 제공되지 않았습니다."}), 400
        
        audio_file = request.files['audio']
        
        if audio_file.filename == '':
            return jsonify({"error": "파일이 선택되지 않았습니다."}), 400
        
        # 임시 파일로 저장
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_file:
            temp_path = temp_file.name
            audio_file.save(temp_path)
        
        try:
            # STT 변환
            text = speech_to_text(temp_path)
            return jsonify({"text": text})
        finally:
            # 임시 파일 삭제
            if os.path.exists(temp_path):
                os.remove(temp_path)
        
    except NotImplementedError as e:
        return jsonify({"error": str(e)}), 501
    except Exception as e:
        return jsonify({"error": f"오류가 발생했습니다: {str(e)}"}), 500


# TODO: 추가 API 엔드포인트 구현
# - 이미지 업로드 및 분석 API
# - 대화 기록 저장/조회 API
# - 사용자 인증 API
# - 활동 기록 API
# 등

if __name__ == '__main__':
    print("=" * 50)
    print("치매 예방 서비스 백엔드 API 서버 시작...")
    print("=" * 50)
    print("Server: http://localhost:5000")
    print("API Endpoints:")
    print("  - GET  /api/health  : 서버 상태 확인")
    print("  - POST /api/tts     : 텍스트 음성 변환 (TTS)")
    print("  - POST /api/stt     : 음성 텍스트 변환 (STT)")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)


