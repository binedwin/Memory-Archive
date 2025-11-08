"""
Gemini API를 사용한 프롬프트 개선 모듈
Vision AI 분석 결과 → Gemini 프롬프트 최적화 → 이미지 생성용 프롬프트
"""

import os
import logging
from typing import Dict, Any
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GeminiPromptEnhancer:
    """
    Gemini API를 사용하여 이미지 생성 프롬프트를 개선하는 클래스
    """
    
    def __init__(self, model_name: str = "gemini-2.5-flash"):
        """
        Args:
            model_name: 사용할 Gemini 모델 (기본값: gemini-2.5-flash)
        """
        # API 키 설정
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY 환경 변수가 설정되지 않았습니다")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        
        logger.info(f"✅ GeminiPromptEnhancer 초기화 (모델: {model_name})")
    
    def enhance_prompt_from_analysis(self, analysis_data: Dict[str, Any]) -> str:
        """
        Vision AI 분석 결과를 바탕으로 Gemini가 최적화된 프롬프트 생성
        
        Args:
            analysis_data: Vision AI 분석 결과 딕셔너리
            
        Returns:
            이미지 생성에 최적화된 영어 프롬프트
        """
        try:
            vision = analysis_data["vision_analysis"]
            
            # 분석 결과 추출
            objects = ", ".join(vision.get("raw_objects", []))
            era_style = vision.get("era_style", "")
            emotion = vision.get("emotion_vibe", "")
            caption = vision.get("descriptive_caption", "")
            
            # Gemini에게 프롬프트 개선 요청
            request_text = f"""
You are an expert at creating prompts for AI image generation models like DALL-E and Stable Diffusion.

Based on the following image analysis data, create a detailed, vivid, and effective English prompt for generating a high-quality image:

- Objects/Elements: {objects}
- Era/Style: {era_style}
- Emotion/Vibe: {emotion}
- Description: {caption}

Requirements:
1. Write in English only
2. Be specific and descriptive
3. Include artistic style, lighting, composition details
4. Keep it under 300 characters
5. Focus on visual details that AI image generators understand well
6. Output ONLY the prompt, no explanations

Generate the optimized prompt:"""

            logger.info("🤖 Gemini에 프롬프트 개선 요청 중...")
            
            # Gemini API 호출
            response = self.model.generate_content(request_text)
            enhanced_prompt = response.text.strip()
            
            # 불필요한 따옴표 제거
            enhanced_prompt = enhanced_prompt.strip('"\'')
            
            logger.info(f"✅ Gemini 프롬프트 개선 완료: {enhanced_prompt[:80]}...")
            
            return enhanced_prompt
            
        except KeyError as e:
            logger.error(f"❌ 필수 필드 누락: {e}")
            raise ValueError(f"분석 데이터에 필수 필드가 없습니다: {e}")
        except Exception as e:
            logger.error(f"❌ Gemini 프롬프트 개선 실패: {e}")
            raise
    
    def enhance_custom_prompt(self, user_prompt: str) -> str:
        """
        사용자 정의 프롬프트를 Gemini로 개선
        
        Args:
            user_prompt: 사용자가 입력한 기본 프롬프트
            
        Returns:
            개선된 프롬프트
        """
        try:
            request_text = f"""
You are an expert at creating prompts for AI image generation models.

Improve the following prompt to make it more detailed, vivid, and effective for image generation:

Original prompt: "{user_prompt}"

Requirements:
1. Write in English
2. Add specific details about style, lighting, composition
3. Keep it under 300 characters
4. Output ONLY the improved prompt, no explanations

Improved prompt:"""

            logger.info("🤖 Gemini에 커스텀 프롬프트 개선 요청 중...")
            
            response = self.model.generate_content(request_text)
            enhanced_prompt = response.text.strip().strip('"\'')
            
            logger.info(f"✅ 커스텀 프롬프트 개선 완료")
            
            return enhanced_prompt
            
        except Exception as e:
            logger.error(f"❌ 프롬프트 개선 실패: {e}")
            raise


# ============ 테스트 코드 ============
if __name__ == "__main__":
    print("=" * 60)
    print("Gemini 프롬프트 개선 테스트")
    print("=" * 60)
    
    # GeminiPromptEnhancer 초기화
    enhancer = GeminiPromptEnhancer()
    
    # 테스트 데이터 1: Vision AI 분석 결과
    test_analysis = {
        "vision_analysis": {
            "raw_objects": ["person", "umbrella"],
            "era_style": "2020S Contemporary Style, Formal Posed Photo",
            "emotion_vibe": "Pride And Achievement, Hope And Optimism",
            "descriptive_caption": "a photography of two leaders shaking hands"
        }
    }
    
    print("\n📊 Vision AI 분석 결과로부터 프롬프트 생성:")
    enhanced = enhancer.enhance_prompt_from_analysis(test_analysis)
    print(f"\n개선된 프롬프트:\n{enhanced}")
    
    # 테스트 데이터 2: 커스텀 프롬프트
    print("\n" + "-" * 60)
    print("\n🎨 커스텀 프롬프트 개선:")
    custom_prompt = "old photo studio with rotary phone, 1970s style"
    improved = enhancer.enhance_custom_prompt(custom_prompt)
    print(f"\n원본: {custom_prompt}")
    print(f"개선: {improved}")