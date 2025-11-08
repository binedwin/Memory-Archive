"""
BLIP v1 캡션 생성 모듈 (안정 버전)
3단계: descriptive_caption 생성
"""

import torch
from transformers import BlipProcessor, BlipForConditionalGeneration
from PIL import Image
import logging
from pathlib import Path

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CaptionGenerator:
    """BLIP v1을 사용한 캡션 생성 클래스 (안정적)"""
    
    def __init__(self, model_size: str = "large"):
        """
        BLIP v1 모델 초기화
        
        Args:
            model_size: 모델 크기
                - "base": Salesforce/blip-image-captioning-base (작고 빠름)
                - "large": Salesforce/blip-image-captioning-large (추천)
        """
        self.model_size = model_size
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = None
        self.processor = None
        
        self._load_model()
        
        logger.info(f"✅ BLIP v1 모델 초기화 완료 (디바이스: {self.device})")
    
    def _load_model(self):
        """
        BLIP v1 모델과 프로세서 로드
        처음 실행시 자동으로 다운로드됩니다 (약 1GB)
        """
        try:
            # 모델 이름 매핑
            model_names = {
                "base": "Salesforce/blip-image-captioning-base",
                "large": "Salesforce/blip-image-captioning-large"
            }
            
            model_name = model_names.get(self.model_size, model_names["large"])
            
            logger.info(f"🔄 BLIP v1 모델 로딩 중: {model_name}")
            logger.info("⚠️  처음 실행시 약 1GB 다운로드됩니다 (2~5분 소요)")
            
            # BLIP v1 모델과 프로세서 로드
            self.processor = BlipProcessor.from_pretrained(model_name)
            self.model = BlipForConditionalGeneration.from_pretrained(model_name)
            
            # GPU가 있으면 GPU로 이동
            if self.device == "cuda":
                self.model = self.model.to(self.device)
            
            logger.info("✅ 모델 로딩 완료")
            
        except Exception as e:
            logger.error(f"❌ 모델 로딩 실패: {e}")
            raise
    
    def generate_caption(
        self, 
        image_path: str, 
        max_length: int = 50,
        use_prompt: bool = False
    ) -> str:
        """
        이미지에 대한 캡션 생성
        
        Args:
            image_path: 이미지 파일 경로
            max_length: 생성할 캡션의 최대 길이
            use_prompt: 프롬프트 사용 여부
            
        Returns:
            생성된 캡션 문자열
        """
        try:
            # 파일 존재 확인
            if not Path(image_path).exists():
                raise FileNotFoundError(f"이미지 파일이 없습니다: {image_path}")
            
            logger.info(f"🔍 캡션 생성 시작: {image_path}")
            
            # 이미지 로드
            image = Image.open(image_path)
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # 이미지 전처리
            if use_prompt:
                # 조건부 캡션 생성
                prompt = "a photography of"
                inputs = self.processor(image, prompt, return_tensors="pt")
            else:
                # 무조건 캡션 생성
                inputs = self.processor(image, return_tensors="pt")
            
            # GPU로 이동
            if self.device == "cuda":
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # 캡션 생성
            with torch.no_grad():
                generated_ids = self.model.generate(
                    **inputs,
                    max_length=max_length,
                    num_beams=3,  # Beam search
                    early_stopping=True
                )
            
            # 텍스트로 디코딩
            caption = self.processor.decode(
                generated_ids[0], 
                skip_special_tokens=True
            ).strip()
            
            logger.info(f"✅ 캡션 생성 완료")
            logger.info(f"📝 캡션: {caption}")
            
            return caption
            
        except Exception as e:
            logger.error(f"❌ 캡션 생성 실패: {e}")
            raise
    
    def generate_detailed_caption(self, image_path: str) -> str:
        """
        상세한 캡션 생성
        
        Args:
            image_path: 이미지 파일 경로
            
        Returns:
            상세한 캡션 문자열
        """
        # 더 긴 캡션 생성
        return self.generate_caption(image_path, max_length=75, use_prompt=True)
    
    def generate_descriptive_caption(self, image_path: str) -> str:
        """
        descriptive_caption 생성 (Rule에 맞게)
        
        Args:
            image_path: 이미지 파일 경로
            
        Returns:
            서술형 문맥 캡션
        """
        try:
            logger.info("📝 descriptive_caption 생성 시작")
            
            # 상세한 캡션 생성
            caption = self.generate_detailed_caption(image_path)
            
            logger.info(f"✅ descriptive_caption: {caption}")
            
            return caption
            
        except Exception as e:
            logger.error(f"❌ descriptive_caption 생성 실패: {e}")
            raise


# ============ 테스트 코드 ============
if __name__ == "__main__":
    """
    이 파일을 직접 실행하면 테스트됩니다.
    터미널에서: python3 models/caption_generator.py
    """
    
    print("=" * 60)
    print("BLIP v1 캡션 생성 테스트")
    print("=" * 60)
    
    # BLIP v1 초기화 (처음엔 시간이 걸립니다)
    print("\n⚠️  처음 실행시 모델 다운로드에 2~5분 소요됩니다...")
    generator = CaptionGenerator(model_size="large")
    
    # 테스트할 이미지 경로
    test_image = "image.png"
    
    if Path(test_image).exists():
        print(f"\n📸 테스트 이미지: {test_image}")
        
        # 1. 기본 캡션 생성
        print("\n" + "-" * 60)
        print("1️⃣  기본 캡션 생성")
        print("-" * 60)
        basic_caption = generator.generate_caption(test_image)
        print(f"📝 결과: {basic_caption}")
        
        # 2. 상세 캡션 생성
        print("\n" + "-" * 60)
        print("2️⃣  상세 캡션 생성")
        print("-" * 60)
        detailed_caption = generator.generate_detailed_caption(test_image)
        print(f"📝 결과: {detailed_caption}")
        
        # 3. descriptive_caption 생성
        print("\n" + "-" * 60)
        print("3️⃣  descriptive_caption 생성 (최종)")
        print("-" * 60)
        descriptive_caption = generator.generate_descriptive_caption(test_image)
        print(f"📝 결과: {descriptive_caption}")
        
        print("\n" + "=" * 60)
        print("✅ 테스트 완료!")
        print("=" * 60)
        
    else:
        print(f"\n❌ 테스트 이미지가 없습니다: {test_image}")
        print("   image.png 파일을 준비해주세요.")