"""
Vision AI 분석 서비스
이미지를 업로드하고 test_full_pipeline.py를 실행하여 분석
"""
import os
import sys
import subprocess
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

# Vision 프로젝트 경로
VISION_DIR = Path(__file__).parent.parent.parent / "vision"
PICTURE_DIR = VISION_DIR / "picture"
RESULTS_DIR = VISION_DIR / "results"
PIPELINE_SCRIPT = VISION_DIR / "test_full_pipeline.py"
VENV_PYTHON = VISION_DIR / "venv" / "bin" / "python"


def ensure_directories():
    """필요한 디렉토리가 없으면 생성"""
    PICTURE_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    logger.info(f"✅ 디렉토리 확인 완료: {PICTURE_DIR}")


def save_uploaded_image(image_data: bytes, filename: str) -> str:
    """
    업로드된 이미지를 vision/picture 폴더에 저장
    
    Args:
        image_data: 이미지 바이트 데이터
        filename: 원본 파일명
        
    Returns:
        저장된 이미지 경로
    """
    try:
        ensure_directories()
        
        # 파일명 정리 (안전한 파일명으로 변환)
        safe_filename = "".join(c for c in filename if c.isalnum() or c in "._-")
        if not safe_filename:
            safe_filename = "uploaded_image.jpg"
        
        # 확장자 확인
        file_ext = Path(safe_filename).suffix.lower()
        if file_ext not in ['.jpg', '.jpeg', '.png', '.webp', '.bmp']:
            safe_filename += '.jpg'
        
        image_path = PICTURE_DIR / safe_filename
        
        # 같은 파일명이 있으면 타임스탬프 추가
        if image_path.exists():
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            stem = Path(safe_filename).stem
            ext = Path(safe_filename).suffix
            safe_filename = f"{stem}_{timestamp}{ext}"
            image_path = PICTURE_DIR / safe_filename
        
        # 이미지 저장
        with open(image_path, 'wb') as f:
            f.write(image_data)
        
        logger.info(f"💾 이미지 저장 완료: {image_path}")
        return str(image_path)
        
    except Exception as e:
        logger.error(f"❌ 이미지 저장 실패: {e}")
        raise


def run_vision_analysis(image_path: str) -> Dict[str, Any]:
    """
    Vision AI 파이프라인을 별도 프로세스로 실행하여 이미지 분석
    
    Args:
        image_path: 분석할 이미지 경로
        
    Returns:
        분석 결과 딕셔너리
    """
    try:
        logger.info(f"🚀 Vision AI 분석 시작: {image_path}")
        
        # Vision 가상환경의 Python 사용
        python_path = VENV_PYTHON if VENV_PYTHON.exists() else "python3"
        
        # 분석 전 결과 파일 개수 확인
        result_files_before = list(RESULTS_DIR.glob("*.json"))
        count_before = len(result_files_before)
        
        # subprocess로 test_full_pipeline.py 실행
        cmd = [
            str(python_path),
            str(PIPELINE_SCRIPT),
            image_path
        ]
        
        logger.info(f"실행 명령: {' '.join(cmd)}")
        
        # 프로세스 실행
        result = subprocess.run(
            cmd,
            cwd=str(VISION_DIR),  # vision 폴더에서 실행
            capture_output=True,
            text=True,
            timeout=120  # 2분 타임아웃
        )
        
        # 실행 로그 출력
        if result.stdout:
            logger.info(f"Vision AI 출력:\n{result.stdout}")
        
        if result.returncode != 0:
            logger.error(f"Vision AI 에러:\n{result.stderr}")
            raise Exception(f"Vision AI 실행 실패 (exit code: {result.returncode})")
        
        # 분석 후 새로 생성된 결과 파일 찾기
        result_files_after = list(RESULTS_DIR.glob("*.json"))
        
        if len(result_files_after) <= count_before:
            raise Exception("분석 결과 파일이 생성되지 않았습니다.")
        
        # 가장 최근 생성된 파일
        latest_result = max(result_files_after, key=lambda x: x.stat().st_mtime)
        
        # 결과 로드
        with open(latest_result, 'r', encoding='utf-8') as f:
            result_data = json.load(f)
        
        logger.info(f"✅ Vision AI 분석 완료: {latest_result.name}")
        return result_data
        
    except subprocess.TimeoutExpired:
        logger.error("❌ Vision AI 분석 타임아웃 (2분 초과)")
        raise Exception("이미지 분석 시간이 너무 오래 걸립니다. 이미지 크기를 줄여주세요.")
    except Exception as e:
        logger.error(f"❌ Vision AI 분석 실패: {e}", exc_info=True)
        raise


def get_latest_vision_analyses(limit: int = 5) -> List[Dict[str, Any]]:
    """
    vision/results 폴더에서 최근 분석 결과들을 가져옴
    
    Args:
        limit: 가져올 최대 개수
        
    Returns:
        vision_analysis 딕셔너리 리스트
    """
    try:
        ensure_directories()
        
        # 모든 결과 파일 조회
        result_files = list(RESULTS_DIR.glob("*.json"))
        
        if not result_files:
            logger.info("분석 결과 파일이 없습니다.")
            return []
        
        # 수정 시간 기준으로 정렬 (최신순)
        result_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        # limit 적용
        result_files = result_files[:limit]
        
        analyses = []
        for result_file in result_files:
            try:
                with open(result_file, 'r', encoding='utf-8') as f:
                    result_data = json.load(f)
                
                # vision_analysis 부분만 추출
                if 'vision_analysis' in result_data:
                    vision_analysis = result_data['vision_analysis']
                    metadata = result_data.get('metadata', {})
                    # 메타데이터도 상세히 포함 (vision/results 데이터 활용)
                    analyses.append({
                        'image_name': metadata.get('image_name', result_file.stem),
                        'metadata': metadata,  # 전체 metadata 포함 (timestamp 등)
                        'analysis': vision_analysis
                    })
            except Exception as e:
                logger.warning(f"결과 파일 읽기 실패: {result_file.name} - {e}")
                continue
        
        logger.info(f"✅ {len(analyses)}개의 이미지 분석 결과 로드")
        return analyses
        
    except Exception as e:
        logger.error(f"❌ 분석 결과 조회 실패: {e}")
        return []


def analyze_image(image_data: bytes, filename: str) -> Dict[str, Any]:
    """
    이미지를 저장하고 분석하는 통합 함수
    
    Args:
        image_data: 이미지 바이트 데이터
        filename: 원본 파일명
        
    Returns:
        분석 결과 딕셔너리
    """
    try:
        # 1. 이미지 저장
        image_path = save_uploaded_image(image_data, filename)
        
        # 2. Vision AI 분석
        result = run_vision_analysis(image_path)
        
        # 3. 결과에 이미지 정보 추가
        result['uploaded_image'] = {
            'filename': filename,
            'saved_path': image_path
        }
        
        return result
        
    except Exception as e:
        logger.error(f"❌ 이미지 분석 실패: {e}")
        raise


# 테스트용
if __name__ == "__main__":
    print("=" * 60)
    print("Vision Service 테스트")
    print("=" * 60)
    
    # 테스트 이미지 경로
    test_image = VISION_DIR / "image.png"
    
    if test_image.exists():
        print(f"\n📸 테스트 이미지: {test_image}")
        
        # 이미지 읽기
        with open(test_image, 'rb') as f:
            image_data = f.read()
        
        # 분석 실행
        result = analyze_image(image_data, "test_image.png")
        
        print("\n📊 분석 결과:")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"❌ 테스트 이미지가 없습니다: {test_image}")

