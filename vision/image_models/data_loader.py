"""
이미지 분석 데이터 로더
JSON 파일 또는 DB에서 Vision AI 분석 결과를 가져옴
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ImageDataLoader:
    """
    Vision AI 분석 결과를 JSON 또는 DB에서 로드
    """
    
    def __init__(self, source_type: str = "json", results_dir: str = "results"):
        """
        Args:
            source_type: "json" 또는 "database"
            results_dir: JSON 파일이 저장된 디렉토리
        """
        self.source_type = source_type
        self.results_dir = Path(results_dir)
        
        if source_type == "database":
            logger.warning("⚠️ DB 연동은 아직 구현되지 않았습니다. JSON 모드로 전환합니다.")
            self.source_type = "json"
        
        logger.info(f"✅ ImageDataLoader 초기화 (소스: {self.source_type})")
    
    def load_by_filename(self, filename: str) -> Dict[str, Any]:
        """
        파일명으로 분석 결과 로드
        
        Args:
            filename: JSON 파일명 (예: "image_20251031_233441.json")
            
        Returns:
            분석 결과 딕셔너리
        """
        try:
            json_path = self.results_dir / filename
            
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"✅ 데이터 로드 완료: {filename}")
            return data
            
        except FileNotFoundError:
            logger.error(f"❌ 파일을 찾을 수 없습니다: {json_path}")
            raise
        except Exception as e:
            logger.error(f"❌ 데이터 로드 실패: {e}")
            raise
    
    def load_by_id(self, record_id: int) -> Dict[str, Any]:
        """
        ID로 분석 결과 로드 (더미 데이터)
        
        TODO: DB 연동 시 photo_metadata 테이블에서 실제 조회
        
        Args:
            record_id: 레코드 ID
            
        Returns:
            분석 결과 딕셔너리
        """
        # ========== 더미 데이터 영역 (DB 연동 전) ==========
        # TODO: MySQL 쿼리로 교체
        # SELECT * FROM photo_metadata WHERE id = {record_id}
        
        if record_id == 1:
            return {
                "vision_analysis": {
                    "raw_objects": ["person", "umbrella"],
                    "era_style": "2020S Contemporary Style, Formal Posed Photo",
                    "emotion_vibe": "Pride And Achievement, Hope And Optimism",
                    "descriptive_caption": "a photography of two leaders shaking hands"
                }
            }
        else:
            raise ValueError(f"record_id {record_id}에 해당하는 데이터가 없습니다 (더미 데이터는 id=1만 지원)")
        # ================================================
    
    def get_latest(self) -> Optional[Dict[str, Any]]:
        """가장 최근 분석 결과 가져오기"""
        try:
            json_files = list(self.results_dir.glob("*.json"))
            if not json_files:
                logger.warning("⚠️ 저장된 결과가 없습니다")
                return None
            
            # 최신 파일 찾기
            latest_file = max(json_files, key=lambda x: x.stat().st_mtime)
            return self.load_by_filename(latest_file.name)
            
        except Exception as e:
            logger.error(f"❌ 최신 결과 조회 실패: {e}")
            return None


# ============ 테스트 코드 ============
if __name__ == "__main__":
    print("=" * 60)
    print("ImageDataLoader 테스트")
    print("=" * 60)
    
    loader = ImageDataLoader(source_type="json")
    
    # 특정 파일 로드
    print("\n📂 특정 파일 로드:")
    data = loader.load_by_filename("image_20251031_233441.json")
    print(f"✅ {data['metadata']['image_name']}")
    
    # ID로 로드 (더미)
    print("\n📂 ID로 로드 (더미):")
    data = loader.load_by_id(1)
    print(f"✅ {data['vision_analysis']['descriptive_caption']}")
    
    # 최신 파일 로드
    print("\n📂 최신 파일 로드:")
    latest = loader.get_latest()
    if latest:
        print(f"✅ {latest['metadata']['image_name']}")