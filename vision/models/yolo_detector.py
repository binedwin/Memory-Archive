"""
YOLOv8 객체 탐지 모듈
1단계: raw_objects 추출
"""

from ultralytics import YOLO
from PIL import Image
import logging
from typing import List, Dict
from pathlib import Path

# 로깅 설정 (진행 상황을 볼 수 있게)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class YOLODetector:
    """YOLOv8를 사용한 객체 탐지 클래스"""
    
    def __init__(self, model_size: str = "n"):
        """
        YOLOv8 모델 초기화
        
        Args:
            model_size: 모델 크기
                - 'n' (nano): 가장 빠름, 덜 정확 (추천: 시작용)
                - 's' (small): 균형잡힌 선택
                - 'm' (medium): 더 정확, 조금 느림
                - 'l' (large): 매우 정확, 느림
        """
        self.model_size = model_size
        self.model = None
        self._load_model()
        
        logger.info(f"✅ YOLOv8-{model_size} 모델 초기화 완료")
    
    def _load_model(self):
        """
        YOLOv8 모델 로드
        처음 실행시 자동으로 다운로드됩니다 (약 6MB)
        """
        try:
            model_name = f"yolov8{self.model_size}.pt"
            logger.info(f"🔄 YOLOv8 모델 로딩 중: {model_name}")
            
            # YOLO 모델 로드 (처음엔 자동 다운로드)
            self.model = YOLO(model_name)
            
            logger.info("✅ 모델 로딩 완료")
            
        except Exception as e:
            logger.error(f"❌ 모델 로딩 실패: {e}")
            raise
    
    def detect_objects(self, image_path: str, confidence: float = 0.25) -> List[Dict]:
        """
        이미지에서 객체 탐지
        
        Args:
            image_path: 이미지 파일 경로
            confidence: 신뢰도 임계값 (0.0~1.0)
                - 0.25: 기본값, 대부분의 물체 탐지
                - 0.5: 확실한 물체만 탐지
        
        Returns:
            탐지된 객체 리스트
            [
                {"name": "person", "confidence": 0.95},
                {"name": "chair", "confidence": 0.87}
            ]
        """
        try:
            # 파일 존재 확인
            if not Path(image_path).exists():
                raise FileNotFoundError(f"이미지 파일이 없습니다: {image_path}")
            
            logger.info(f"🔍 객체 탐지 시작: {image_path}")
            
            # YOLOv8로 객체 탐지 실행
            results = self.model(image_path, conf=confidence, verbose=False, device="cpu")
            
            # 결과 파싱
            detected_objects = []
            
            for result in results:
                # 탐지된 각 물체에 대해
                for box in result.boxes:
                    class_id = int(box.cls[0])  # 클래스 ID
                    class_name = result.names[class_id]  # 클래스 이름
                    conf = float(box.conf[0])  # 신뢰도
                    
                    detected_objects.append({
                        "name": class_name,
                        "confidence": round(conf, 3)
                    })
            
            logger.info(f"✅ {len(detected_objects)}개 객체 탐지 완료")
            
            return detected_objects
            
        except Exception as e:
            logger.error(f"❌ 객체 탐지 실패: {e}")
            raise
    
    def get_raw_objects(self, image_path: str) -> List[str]:
        """
        raw_objects 추출 (중복 제거된 객체 이름 리스트)
        
        Args:
            image_path: 이미지 파일 경로
            
        Returns:
            객체 이름 리스트 (중복 제거)
            ["person", "chair", "table"]
        """
        # 객체 탐지 실행
        detected_objects = self.detect_objects(image_path)
        
        # 중복 제거하고 이름만 추출
        raw_objects = list(set([obj["name"] for obj in detected_objects]))
        
        # 알파벳 순으로 정렬
        raw_objects.sort()
        
        return raw_objects


# ============ 테스트 코드 ============
if __name__ == "__main__":
    """
    이 파일을 직접 실행하면 테스트됩니다.
    터미널에서: python3 models/yolo_detector.py
    """
    
    print("=" * 60)
    print("YOLOv8 객체 탐지 테스트")
    print("=" * 60)
    
    # YOLOv8 초기화
    detector = YOLODetector(model_size="n")
    
    # 테스트할 이미지 경로
    test_image = "image.png"
    
    if Path(test_image).exists():
        print(f"\n📸 테스트 이미지: {test_image}")
        
        # 1. 상세 탐지 결과
        print("\n📊 상세 탐지 결과:")
        detailed_results = detector.detect_objects(test_image)
        for obj in detailed_results:
            print(f"  - {obj['name']}: {obj['confidence']:.2%}")
        
        # 2. raw_objects 추출
        print("\n📦 raw_objects (중복 제거):")
        raw_objects = detector.get_raw_objects(test_image)
        print(f"  {raw_objects}")
        
    else:
        print(f"\n❌ 테스트 이미지가 없습니다: {test_image}")
        print("   image.png 파일을 준비해주세요.")