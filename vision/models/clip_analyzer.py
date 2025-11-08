"""
CLIP 스타일/감성 분석 모듈
2단계: era_style, emotion_vibe 추출
"""

import torch
from transformers import CLIPProcessor, CLIPModel
from PIL import Image
import logging
from typing import Tuple, List, Dict
from pathlib import Path

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CLIPAnalyzer:
    """CLIP을 사용한 스타일/감성 분석 클래스"""
    
    def __init__(self, model_name: str = "openai/clip-vit-base-patch32"):
        """
        CLIP 모델 초기화
        
        Args:
            model_name: 사용할 CLIP 모델
                - "openai/clip-vit-base-patch32": 기본 모델 (추천)
                - "openai/clip-vit-large-patch14": 더 정확하지만 느림
        """
        self.model_name = model_name
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = None
        self.processor = None
        
        self._load_model()
        self._setup_templates()
        
        logger.info(f"✅ CLIP 모델 초기화 완료 (디바이스: {self.device})")
    
    def _load_model(self):
        """
        CLIP 모델과 프로세서 로드
        처음 실행시 자동으로 다운로드됩니다 (약 600MB)
        """
        try:
            logger.info(f"🔄 CLIP 모델 로딩 중: {self.model_name}")
            
            # CLIP 모델과 프로세서 로드
            self.model = CLIPModel.from_pretrained(self.model_name)
            self.processor = CLIPProcessor.from_pretrained(self.model_name)
            
            # GPU가 있으면 GPU로 이동
            if self.device == "cuda":
                self.model = self.model.to(self.device)
            
            logger.info("✅ 모델 로딩 완료")
            
        except Exception as e:
            logger.error(f"❌ 모델 로딩 실패: {e}")
            raise
    
    def _setup_templates(self):
        """
        분석용 텍스트 템플릿 설정
        이 템플릿들과 이미지를 비교합니다
        """
        
        # 시대/스타일 템플릿
        self.era_style_templates = [
            "1960s vintage style",
            "1970s retro style", 
            "1980s vintage style",
            "1990s nostalgic style",
            "2000s digital style",
            "2010s modern style",
            "2020s contemporary style",
            "traditional Korean style",
            "classic black and white photo",
            "vintage sepia tone photo",
            "modern colorful photo",
            "professional studio photo",
            "casual candid photo",
            "formal posed photo",
            "outdoor natural lighting",
            "indoor warm lighting"
        ]
        
        # 감성/분위기 템플릿
        self.emotion_vibe_templates = [
            "nostalgia and memories",
            "warmth and comfort",
            "joy and happiness",
            "peace and calm",
            "love and affection",
            "celebration and festivity",
            "family bonding",
            "friendship and togetherness",
            "childhood innocence",
            "pride and achievement",
            "melancholy and longing",
            "excitement and energy",
            "serenity and tranquility",
            "romance and intimacy",
            "hope and optimism"
        ]
    
    def _calculate_similarity(self, image_path: str, text_templates: List[str], top_k: int = 3) -> List[Dict]:
        """
        이미지와 텍스트 간의 유사도 계산
        
        Args:
            image_path: 이미지 파일 경로
            text_templates: 비교할 텍스트 리스트
            top_k: 상위 몇 개를 반환할지
            
        Returns:
            유사도가 높은 상위 k개 결과
            [
                {"text": "1980s vintage", "score": 0.85},
                {"text": "nostalgia", "score": 0.78}
            ]
        """
        try:
            # 이미지 로드
            image = Image.open(image_path)
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # 이미지와 텍스트 전처리
            inputs = self.processor(
                text=text_templates,
                images=image,
                return_tensors="pt",
                padding=True
            )
            
            # GPU로 이동
            if self.device == "cuda":
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # CLIP으로 유사도 계산
            with torch.no_grad():
                outputs = self.model(**inputs)
                
                # 이미지-텍스트 유사도 (logits)
                logits_per_image = outputs.logits_per_image
                probs = logits_per_image.softmax(dim=1)  # 확률로 변환 / [0.1, 0.8, 0.05, 0.05] → 합이 1이 되도록 정규화
            
            # CPU로 이동하고 numpy로 변환
            probs = probs.cpu().numpy()[0]
            
            # 상위 k개 선택
            top_indices = probs.argsort()[-top_k:][::-1]
            
            results = []
            for idx in top_indices:
                results.append({
                    "text": text_templates[idx],
                    "score": float(probs[idx])
                })
            
            return results
            
        except Exception as e:
            logger.error(f"❌ 유사도 계산 실패: {e}")
            raise
    
    def analyze_era_style(self, image_path: str) -> str:
        """
        시대/스타일 분석
        
        Args:
            image_path: 이미지 파일 경로
            
        Returns:
            시대/스타일 문자열
            예: "1980s Vintage, Traditional Korean Style"
        """
        try:
            logger.info("🎨 시대/스타일 분석 시작")
            
            # 상위 2개 스타일 추출
            top_styles = self._calculate_similarity(
                image_path, 
                self.era_style_templates, 
                top_k=2
            )
            
            # 결과 문자열 생성
            era_style = ", ".join([
                style["text"].title() 
                for style in top_styles
            ])
            
            logger.info(f"✅ 시대/스타일: {era_style}")
            return era_style
            
        except Exception as e:
            logger.error(f"❌ 시대/스타일 분석 실패: {e}")
            raise
    
    def analyze_emotion_vibe(self, image_path: str) -> str:
        """
        감성/분위기 분석
        
        Args:
            image_path: 이미지 파일 경로
            
        Returns:
            감성/분위기 문자열
            예: "Nostalgia, Warmth, Family Bonding"
        """
        try:
            logger.info("💭 감성/분위기 분석 시작")
            
            # 상위 3개 감성 추출
            top_emotions = self._calculate_similarity(
                image_path, 
                self.emotion_vibe_templates, 
                top_k=3
            )
            
            # 결과 문자열 생성
            emotion_vibe = ", ".join([
                emotion["text"].title() 
                for emotion in top_emotions
            ])
            
            logger.info(f"✅ 감성/분위기: {emotion_vibe}")
            return emotion_vibe
            
        except Exception as e:
            logger.error(f"❌ 감성/분위기 분석 실패: {e}")
            raise
    
    def analyze_all(self, image_path: str) -> Tuple[str, str]:
        """
        시대/스타일과 감성/분위기를 한 번에 분석
        
        Args:
            image_path: 이미지 파일 경로
            
        Returns:
            (era_style, emotion_vibe) 튜플
        """
        # 파일 존재 확인
        if not Path(image_path).exists():
            raise FileNotFoundError(f"이미지 파일이 없습니다: {image_path}")
        
        logger.info(f"🔍 CLIP 분석 시작: {image_path}")
        
        # 시대/스타일 분석
        era_style = self.analyze_era_style(image_path)
        
        # 감성/분위기 분석
        emotion_vibe = self.analyze_emotion_vibe(image_path)
        
        logger.info("✅ CLIP 분석 완료")
        
        return era_style, emotion_vibe


# ============ 테스트 코드 ============
if __name__ == "__main__":
    """
    이 파일을 직접 실행하면 테스트됩니다.
    터미널에서: python3 models/clip_analyzer.py
    """
    
    print("=" * 60)
    print("CLIP 스타일/감성 분석 테스트")
    print("=" * 60)
    
    # CLIP 초기화 (처음엔 시간이 걸립니다)
    analyzer = CLIPAnalyzer()
    
    # 테스트할 이미지 경로
    test_image = "image.png"
    
    if Path(test_image).exists():
        print(f"\n📸 테스트 이미지: {test_image}")
        
        # 분석 실행
        era_style, emotion_vibe = analyzer.analyze_all(test_image)
        
        # 결과 출력
        print("\n" + "=" * 60)
        print("📊 분석 결과")
        print("=" * 60)
        print(f"\n🎨 시대/스타일 (era_style):")
        print(f"   {era_style}")
        print(f"\n💭 감성/분위기 (emotion_vibe):")
        print(f"   {emotion_vibe}")
        print("\n" + "=" * 60)
        
    else:
        print(f"\n❌ 테스트 이미지가 없습니다: {test_image}")
        print("   image.png 파일을 준비해주세요.")