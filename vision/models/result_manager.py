"""
결과 관리 모듈
분석 결과를 JSON 파일로 저장/로드
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ResultManager:
    """분석 결과 저장 및 관리 클래스"""
    
    def __init__(self, results_dir: str = "results"):
        """
        ResultManager 초기화
        
        Args:
            results_dir: 결과를 저장할 폴더명
        """
        self.results_dir = Path(results_dir)
        self._create_results_dir()
        
        logger.info(f"✅ ResultManager 초기화 (저장 경로: {self.results_dir})")
    
    def _create_results_dir(self):
        """results 폴더가 없으면 생성"""
        if not self.results_dir.exists():
            self.results_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"📁 결과 폴더 생성: {self.results_dir}")
    
    def save_result(
        self, 
        image_path: str,
        raw_objects: List[str],
        era_style: str,
        emotion_vibe: str,
        descriptive_caption: str = "",
        processing_time: float = 0.0
    ) -> str:
        """
        분석 결과를 JSON 파일로 저장
        
        Args:
            image_path: 분석한 이미지 경로
            raw_objects: YOLOv8 객체 탐지 결과
            era_style: CLIP 시대/스타일 분석 결과
            emotion_vibe: CLIP 감성/분위기 분석 결과
            processing_time: 처리 시간 (초)
            
        Returns:
            저장된 JSON 파일 경로
        """
        try:
            # 타임스탬프 생성
            timestamp = datetime.now()
            timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
            
            # 이미지 파일명에서 확장자 제거
            image_name = Path(image_path).stem
            
            # JSON 파일명 생성
            json_filename = f"{image_name}_{timestamp_str}.json"
            json_path = self.results_dir / json_filename
            
            # 저장할 데이터 구조
            result_data = {
                "metadata": {
                    "image_path": str(image_path),
                    "image_name": image_name,
                    "analysis_timestamp": timestamp.isoformat(),
                    "processing_time_seconds": round(processing_time, 3)
                },
                "vision_analysis": {
                    "raw_objects": raw_objects,
                    "era_style": era_style,
                    "emotion_vibe": emotion_vibe,
                    "descriptive_caption": descriptive_caption
                },
                "statistics": {
                    "total_objects_detected": len(raw_objects),
                    "analysis_version": "1.0.0"
                }
            }
            
            # JSON 파일로 저장
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(result_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"💾 결과 저장 완료: {json_path}")
            
            return str(json_path)
            
        except Exception as e:
            logger.error(f"❌ 결과 저장 실패: {e}")
            raise
    
    def load_result(self, json_path: str) -> Dict[str, Any]:
        """
        저장된 JSON 파일 로드
        
        Args:
            json_path: JSON 파일 경로
            
        Returns:
            분석 결과 딕셔너리
        """
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                result_data = json.load(f)
            
            logger.info(f"📂 결과 로드 완료: {json_path}")
            return result_data
            
        except Exception as e:
            logger.error(f"❌ 결과 로드 실패: {e}")
            raise
    
    def list_results(self, limit: int = 10) -> List[str]:
        """
        저장된 결과 파일 목록 조회
        
        Args:
            limit: 반환할 최대 개수
            
        Returns:
            JSON 파일 경로 리스트 (최신순)
        """
        try:
            # results 폴더의 모든 JSON 파일
            json_files = list(self.results_dir.glob("*.json"))
            
            # 수정 시간 기준으로 정렬 (최신순)
            json_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            # limit 적용
            json_files = json_files[:limit]
            
            return [str(f) for f in json_files]
            
        except Exception as e:
            logger.error(f"❌ 결과 목록 조회 실패: {e}")
            return []
    
    def print_result(self, json_path: str):
        """
        저장된 결과를 예쁘게 출력
        
        Args:
            json_path: JSON 파일 경로
        """
        try:
            result = self.load_result(json_path)
            
            print("\n" + "=" * 60)
            print("📊 분석 결과")
            print("=" * 60)
            
            # 메타데이터
            meta = result["metadata"]
            print(f"\n📸 이미지: {meta['image_name']}")
            print(f"⏱️  분석 시간: {meta['analysis_timestamp']}")
            print(f"⚡ 처리 시간: {meta['processing_time_seconds']}초")
            
            # Vision 분석 결과
            vision = result["vision_analysis"]
            print(f"\n📦 객체 탐지 (raw_objects):")
            for obj in vision["raw_objects"]:
                print(f"   - {obj}")
            
            print(f"\n🎨 시대/스타일 (era_style):")
            print(f"   {vision['era_style']}")
            
            print(f"\n💭 감성/분위기 (emotion_vibe):")
            print(f"   {vision['emotion_vibe']}")
            print(f"\n📝 서술형 캡션 (descriptive_caption):")
            print(f"   {vision.get('descriptive_caption', 'N/A')}")
            
            # 통계
            stats = result["statistics"]
            print(f"\n📊 통계:")
            print(f"   총 객체 수: {stats['total_objects_detected']}개")
            print(f"   분석 버전: {stats['analysis_version']}")
            
            print("\n" + "=" * 60)
            
        except Exception as e:
            logger.error(f"❌ 결과 출력 실패: {e}")


# ============ 테스트 코드 ============
if __name__ == "__main__":
    """
    이 파일을 직접 실행하면 테스트됩니다.
    터미널에서: python3 models/result_manager.py
    """
    
    print("=" * 60)
    print("ResultManager 테스트")
    print("=" * 60)
    
    # ResultManager 초기화
    manager = ResultManager()
    
    # 테스트 데이터
    test_data = {
        "image_path": "image.png",
        "raw_objects": ["person", "chair", "table", "book"],
        "era_style": "Traditional Korean Style, Formal Posed Photo",
        "emotion_vibe": "Nostalgia And Memories, Warmth And Comfort, Love And Affection",
        "processing_time": 2.5
    }
    
    # 결과 저장
    print("\n💾 결과 저장 중...")
    saved_path = manager.save_result(**test_data)
    print(f"✅ 저장 완료: {saved_path}")
    
    # 결과 로드 및 출력
    print("\n📂 저장된 결과 로드 중...")
    manager.print_result(saved_path)
    
    # 결과 목록 조회
    print("\n📋 저장된 결과 목록:")
    result_files = manager.list_results(limit=5)
    for i, file in enumerate(result_files, 1):
        print(f"   {i}. {Path(file).name}")