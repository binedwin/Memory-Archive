"""
Gemini API를 사용한 통합 이미지 생성 모듈
프롬프트 생성 + 이미지 생성을 하나의 파이프라인으로 처리
"""

import os
import json
import logging
from typing import Dict, Any
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GeminiImageGenerator:
    """
    Gemini API를 사용한 이미지 생성 클래스
    1. Vision 분석 데이터 읽기
    2. Gemini로 프롬프트 개선
    3. Gemini 이미지 생성 모델로 이미지 생성
    """
    
    def __init__(
        self,
        prompt_model: str = "gemini-2.5-pro",  # ← Pro 모델 사용
        image_model: str = "gemini-2.5-flash-image"
    ):
        """
        Args:
            prompt_model: 프롬프트 개선용 Gemini 모델
            image_model: 이미지 생성용 Gemini 모델
        """
        # API 키 설정
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY 환경 변수가 설정되지 않았습니다")
        
        genai.configure(api_key=api_key)
        
        # 프롬프트 개선용 모델
        self.prompt_model = genai.GenerativeModel(prompt_model)
        
        # 이미지 생성용 모델
        self.image_model = genai.GenerativeModel(image_model)
        
        logger.info(f"✅ GeminiImageGenerator 초기화")
        logger.info(f"   프롬프트 모델: {prompt_model}")
        logger.info(f"   이미지 모델: {image_model}")
    
    def load_vision_data(self, json_path: str) -> Dict[str, Any]:
        """
        Vision AI 분석 데이터를 JSON 파일에서 로드
        
        Args:
            json_path: JSON 파일 경로
            
        Returns:
            분석 데이터 딕셔너리
        """
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"📂 Vision 데이터 로드 완료: {json_path}")
            return data
            
        except FileNotFoundError:
            logger.error(f"❌ 파일을 찾을 수 없습니다: {json_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON 파싱 실패: {e}")
            raise
    
    def create_enhanced_prompt(self, vision_data: Dict[str, Any]) -> str:
        """
        Vision 분석 데이터를 바탕으로 Gemini가 프롬프트를 개선
        
        Args:
            vision_data: Vision AI 분석 결과
            
        Returns:
            개선된 이미지 생성 프롬프트
        """
        try:
            vision = vision_data["vision_analysis"]
            
            # 분석 결과 추출
            objects = ", ".join(vision.get("raw_objects", []))
            era_style = vision.get("era_style", "")
            emotion = vision.get("emotion_vibe", "")
            caption = vision.get("descriptive_caption", "")
            
            logger.info("🤖 Gemini에 프롬프트 개선 요청 중...")
            
            # Gemini에게 프롬프트 개선 요청
            request_text = f"""
You are an expert at creating prompts for AI image generation.

Based on the following image analysis data, create a detailed, vivid, and effective English prompt for generating a high-quality image:

- Objects/Elements: {objects}
- Era/Style: {era_style}
- Emotion/Vibe: {emotion}
- Description: {caption}

IMPORTANT RESTRICTIONS:
- DO NOT include any real people's names (politicians, celebrities, etc.)
- Replace specific names with generic descriptions like "two leaders", "businesspeople", "officials"
- Avoid politically sensitive content

Requirements:
1. Write in English only
2. Be specific and descriptive about VISUAL elements only
3. Include artistic style, lighting, composition details
4. Keep it concise but detailed (under 300 characters)
5. Focus on visual details that AI image generators understand well
6. Output ONLY the prompt, no explanations or extra text

Generate the optimized prompt:"""

            response = self.prompt_model.generate_content(request_text)
            enhanced_prompt = response.text.strip().strip('"\'')
            
            logger.info(f"✅ 프롬프트 생성 완료: {enhanced_prompt[:80]}...")
            
            return enhanced_prompt
            
        except KeyError as e:
            logger.error(f"❌ 필수 필드 누락: {e}")
            raise ValueError(f"Vision 데이터에 필수 필드가 없습니다: {e}")
        except Exception as e:
            logger.error(f"❌ 프롬프트 생성 실패: {e}")
            raise
    
    def generate_image(self, prompt: str) -> bytes:
        """
        Gemini 이미지 생성 모델로 이미지 생성
        
        Args:
            prompt: 이미지 생성 프롬프트
            aspect_ratio: 이미지 비율 ("1:1", "16:9", "9:16", "4:3" 등)
            
        Returns:
            생성된 이미지 바이트 데이터
        """
        try:
            logger.info(f"🎨 Gemini 이미지 생성 중...")
            logger.info(f"   프롬프트: {prompt[:100]}...")
            
            # Gemini 이미지 생성 모델 호출
            response = self.image_model.generate_content(prompt)
            
            # 응답에서 이미지 데이터 추출
            # Gemini는 response.candidates[0].content.parts에 이미지 포함
            if hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                
                if hasattr(candidate.content, 'parts'):
                    for part in candidate.content.parts:
                        # 이미지 데이터가 있는 part 찾기
                        if hasattr(part, 'inline_data') and part.inline_data:
                            if hasattr(part.inline_data, 'data'):
                                image_data = part.inline_data.data
                                
                                if image_data and len(image_data) > 0:
                                    logger.info(f"✅ 이미지 생성 완료 (크기: {len(image_data)} bytes)")
                                    return image_data
            
            # 이미지를 찾지 못한 경우
            logger.error(f"❌ 응답에서 이미지를 찾을 수 없습니다")
            logger.error(f"응답 구조: {response}")
            raise Exception("생성된 이미지를 찾을 수 없습니다")
            
        except Exception as e:
            logger.error(f"❌ 이미지 생성 실패: {e}")
            raise
    
    def generate_from_json(self, json_path: str, output_dir: str = "generated_images") -> str:
        """
        JSON 파일에서 이미지까지 전체 파이프라인 실행
        
        Args:
            json_path: Vision 분석 결과 JSON 파일 경로
            output_dir: 이미지 저장 디렉토리
            
        Returns:
            저장된 이미지 파일 경로
        """
        import time
        
        try:
            # 1. Vision 데이터 로드
            vision_data = self.load_vision_data(json_path)
            
            # 2. 프롬프트 생성
            enhanced_prompt = self.create_enhanced_prompt(vision_data)
            
            # 3. 이미지 생성
            image_data = self.generate_image(enhanced_prompt)
            
            # 4. 이미지 저장
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            image_file = output_path / f"gemini_generated_{timestamp}.png"
            
            with open(image_file, 'wb') as f:
                f.write(image_data)
            
            logger.info(f"💾 이미지 저장 완료: {image_file}")
            
            return str(image_file)
            
        except Exception as e:
            logger.error(f"❌ 전체 파이프라인 실패: {e}")
            raise


# ============ 테스트 코드 ============
if __name__ == "__main__":
    print("=" * 60)
    print("Gemini 이미지 생성 테스트")
    print("=" * 60)
    
    try:
        # GeminiImageGenerator 초기화
        generator = GeminiImageGenerator()
        
        # data.json에서 이미지 생성
        image_path = generator.generate_from_json("data.json")
        
        print("\n" + "=" * 60)
        print("✅ 이미지 생성 완료!")
        print(f"📁 저장 위치: {image_path}")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()

