"""
프롬프트 구성 로직
Vision AI 분석 결과를 이미지 생성 프롬프트로 변환
"""

from typing import Dict, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def build_prompt_from_analysis(analysis_data: Dict[str, Any]) -> str:
    """
    Vision AI 분석 결과를 바탕으로 이미지 생성 프롬프트 구성
    
    Args:
        analysis_data: Vision AI 분석 결과 딕셔너리
        
    Returns:
        Imagen 3.0에 최적화된 영어 프롬프트
    """
    try:
        vision = analysis_data["vision_analysis"]
        
        # 분석 결과 추출
        objects = ", ".join(vision.get("raw_objects", []))
        era_style = vision.get("era_style", "contemporary style")
        emotion = vision.get("emotion_vibe", "neutral mood")
        caption = vision.get("descriptive_caption", "")
        
        # 프롬프트 구성
        # 형식: "A highly detailed photorealistic image of [objects] in the style of [era], [emotion] atmosphere, [caption]"
        
        prompt_parts = []
        
        # 기본 스타일
        prompt_parts.append("A highly detailed photorealistic image")
        
        # 캡션 우선 사용
        if caption:
            prompt_parts.append(f"of {caption}")
        elif objects:
            prompt_parts.append(f"featuring {objects}")
        
        # 시대/스타일
        if era_style:
            prompt_parts.append(f"in the style of {era_style}")
        
        # 감성/분위기
        if emotion:
            prompt_parts.append(f"with {emotion} atmosphere")
        
        prompt = ", ".join(prompt_parts)
        
        logger.info(f"✅ 프롬프트 구성 완료: {prompt[:100]}...")
        return prompt
        
    except KeyError as e:
        logger.error(f"❌ 필수 필드 누락: {e}")
        raise ValueError(f"분석 데이터에 필수 필드가 없습니다: {e}")
    except Exception as e:
        logger.error(f"❌ 프롬프트 구성 실패: {e}")
        raise


# ============ 테스트 코드 ============
if __name__ == "__main__":
    print("=" * 60)
    print("PromptBuilder 테스트")
    print("=" * 60)
    
    # 테스트 데이터
    test_data = {
        "vision_analysis": {
            "raw_objects": ["person", "umbrella"],
            "era_style": "2020S Contemporary Style, Formal Posed Photo",
            "emotion_vibe": "Pride And Achievement, Hope And Optimism",
            "descriptive_caption": "a photography of two leaders shaking hands"
        }
    }
    
    prompt = build_prompt_from_analysis(test_data)
    print(f"\n생성된 프롬프트:\n{prompt}")