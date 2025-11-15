"""
Gemini 이미지 생성 서비스
사용자의 채팅 요약(summary)과 Vision 분석 결과를 활용하여 회상 이미지를 생성
"""
import os
import sys
import json
import logging
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Vision 프로젝트 경로
VISION_DIR = Path(__file__).parent.parent.parent / "vision"
GENERATED_IMAGES_DIR = VISION_DIR / "generated_images"
RESULTS_DIR = VISION_DIR / "results"
VENV_PYTHON = VISION_DIR / "venv" / "bin" / "python"

# 디렉토리 생성 확인
GENERATED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)


def ensure_directories():
    """필요한 디렉토리 생성"""
    GENERATED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def create_user_prompt_data(
    user_info: Dict[str, Any],
    vision_analyses: Optional[list] = None
) -> Dict[str, Any]:
    """
    사용자 정보와 Vision 분석 결과를 결합하여 프롬프트 데이터 생성
    
    Args:
        user_info: 사용자 정보 딕셔너리 (name, gender, birth_date, hometown, summary)
        vision_analyses: Vision 분석 결과 리스트 (선택)
        
    Returns:
        Gemini에 전달할 프롬프트 데이터
    """
    try:
        # 기본 사용자 컨텍스트 생성
        user_context = {
            "name": user_info.get("name", "알 수 없음"),
            "gender": user_info.get("gender", "알 수 없음"),
            "birth_date": str(user_info.get("birth_date", "")),
            "hometown": user_info.get("hometown", "알 수 없음"),
            "summary": user_info.get("summary", "")
        }
        
        # Vision 분석 결과가 있으면 가장 최근 것 사용
        vision_analysis = {}
        if vision_analyses and len(vision_analyses) > 0:
            latest_analysis = vision_analyses[0].get("analysis", {})
            vision_analysis = {
                "raw_objects": latest_analysis.get("raw_objects", []),
                "era_style": latest_analysis.get("era_style", ""),
                "emotion_vibe": latest_analysis.get("emotion_vibe", ""),
                "descriptive_caption": latest_analysis.get("descriptive_caption", "")
            }
        else:
            # Vision 분석 결과가 없으면 기본값
            vision_analysis = {
                "raw_objects": ["elderly person", "family", "home"],
                "era_style": "Nostalgic Korean Style, Warm Family Photo",
                "emotion_vibe": "Warmth, Family Love, Peaceful Memory",
                "descriptive_caption": f"a warm scene of {user_context['name']} with family in {user_context['hometown']}"
            }
        
        # 프롬프트 데이터 구성
        prompt_data = {
            "metadata": {
                "user_id": user_info.get("user_id", "unknown"),
                "generated_at": datetime.now().isoformat(),
                "source": "user_summary_and_vision"
            },
            "vision_analysis": vision_analysis,
            "user_context": user_context
        }
        
        logger.info(f"✅ 사용자 '{user_context['name']}' 프롬프트 데이터 생성 완료")
        return prompt_data
        
    except Exception as e:
        logger.error(f"❌ 프롬프트 데이터 생성 실패: {e}")
        raise


def generate_enhanced_prompt_with_summary(prompt_data: Dict[str, Any]) -> str:
    """
    사용자 정보를 활용한 개선된 프롬프트 생성
    
    Args:
        prompt_data: 프롬프트 데이터 (vision_analysis + user_context)
        
    Returns:
        이미지 생성용 개선된 프롬프트
    """
    try:
        vision = prompt_data["vision_analysis"]
        user = prompt_data["user_context"]
        
        # 기본 요소 추출
        objects = ", ".join(vision.get("raw_objects", []))
        era_style = vision.get("era_style", "")
        emotion = vision.get("emotion_vibe", "")
        caption = vision.get("descriptive_caption", "")
        
        # 사용자 컨텍스트 추가
        user_summary = user.get("summary", "")
        hometown = user.get("hometown", "")
        name = user.get("name", "")
        
        # 프롬프트 구성
        prompt_parts = []

         # ✅ 1순위: 사용자 컨텍스트 (summary) - 가장 중요!
        if user_summary and len(user_summary) > 10:
            # summary를 최대한 활용 (200자까지 확장)
            summary_text = user_summary[:200] if len(user_summary) > 200 else user_summary
            prompt_parts.append(f"Main scene based on memories: {summary_text}")
            logger.info(f"📝 Summary 우선 사용: {summary_text[:50]}...")
        elif caption:
            # summary가 없으면 caption 사용
            prompt_parts.append(f"Scene: {caption}")
            logger.info("📝 Summary 없음, caption 사용")
        else:
            # 둘 다 없으면 기본 장면
            prompt_parts.append(f"a warm nostalgic scene of {name} in {hometown}")
            logger.info("📝 기본 장면 사용")

        # 1. 기본 장면 설명
        if caption and user_summary:
            prompt_parts.append(f"Additional details: {caption}")
        
        # 2. 시대/스타일
        if era_style:
            prompt_parts.append(f"Style: {era_style}")
        
        # 3. 감정/분위기
        if emotion:
            prompt_parts.append(f"Mood: {emotion}")
        
        # 4. 객체/요소
        if objects:
            prompt_parts.append(f"Elements: {objects}")
        
        
        # 6. 고향 정보
        if hometown and hometown != "알 수 없음":
            prompt_parts.append(f"Location: {hometown}, Korea")
        
        # 프롬프트 조합
        enhanced_prompt = ", ".join(prompt_parts)
        
        # 공통 품질 개선 지시사항 추가
        quality_instructions = (
            "high quality, detailed, photorealistic, warm lighting, "
            "nostalgic atmosphere, Korean traditional elements"
        )
        
        final_prompt = f"{enhanced_prompt}, {quality_instructions}"
        
        logger.info(f"✅ 개선 프롬프트 생성: {final_prompt[:80]}...")
        return final_prompt
        
    except Exception as e:
        logger.error(f"❌ 프롬프트 생성 실패: {e}")
        raise


def generate_image_for_user(
    user_info: Dict[str, Any],
    vision_analyses: Optional[list] = None
) -> str:
    """
    사용자를 위한 이미지 생성 (subprocess로 Vision 환경에서 실행)
    
    Args:
        user_info: 사용자 정보
        vision_analyses: Vision 분석 결과 (선택)
        
    Returns:
        생성된 이미지 파일 경로
    """
    try:
        ensure_directories()
        
        user_id = user_info.get("user_id", "unknown")
        logger.info(f"🚀 사용자 {user_id} 이미지 생성 시작")
        
        # 1. 프롬프트 데이터 생성
        prompt_data = create_user_prompt_data(user_info, vision_analyses)
        
        # 2. 임시 JSON 파일 생성 (Vision 환경에서 읽을 수 있도록)
        temp_json_path = VISION_DIR / f"temp_user_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(temp_json_path, 'w', encoding='utf-8') as f:
            json.dump(prompt_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"📝 임시 프롬프트 파일 생성: {temp_json_path}")
        
        # 3. Vision 환경에서 Gemini 이미지 생성 스크립트 실행
        python_path = VENV_PYTHON if VENV_PYTHON.exists() else "python3"
        
        # test_gemini_image.py를 호출하되, 임시 JSON 파일 사용
        cmd = [
            str(python_path),
            "-c",
            f"""
import sys
sys.path.insert(0, '{str(VISION_DIR)}')
from image_models.gemini_image_generator import GeminiImageGenerator

generator = GeminiImageGenerator()
image_path = generator.generate_from_json('{str(temp_json_path)}', '{str(GENERATED_IMAGES_DIR)}')
print(f'IMAGE_PATH:{{image_path}}')
"""
        ]
        
        logger.info(f"실행 명령: Gemini 이미지 생성")
        
        # subprocess 실행
        result = subprocess.run(
            cmd,
            cwd=str(VISION_DIR),
            capture_output=True,
            text=True,
            timeout=120  # 2분 타임아웃
        )
        
        # 출력 로그
        if result.stdout:
            logger.info(f"Gemini 출력:\n{result.stdout}")
        
        if result.returncode != 0:
            logger.error(f"Gemini 에러:\n{result.stderr}")
            raise Exception(f"Gemini 이미지 생성 실패 (exit code: {result.returncode})")
        
        # 생성된 이미지 경로 추출
        output_lines = result.stdout.split('\n')
        image_path = None
        
        for line in output_lines:
            if 'IMAGE_PATH:' in line:
                image_path = line.split('IMAGE_PATH:')[1].strip()
                break
        
        if not image_path or not Path(image_path).exists():
            # 최근 생성된 파일 찾기
            image_files = list(GENERATED_IMAGES_DIR.glob("gemini_generated_*.png"))
            if image_files:
                image_path = str(max(image_files, key=lambda x: x.stat().st_mtime))
            else:
                raise Exception("생성된 이미지 파일을 찾을 수 없습니다.")
        
        logger.info(f"✅ 이미지 생성 완료: {image_path}")
        
        # 임시 JSON 파일 삭제
        try:
            temp_json_path.unlink()
            logger.info(f"🗑️  임시 파일 삭제: {temp_json_path}")
        except Exception as e:
            logger.warning(f"임시 파일 삭제 실패: {e}")
        
        return image_path
        
    except subprocess.TimeoutExpired:
        logger.error("❌ Gemini 이미지 생성 타임아웃 (2분 초과)")
        raise Exception("이미지 생성 시간이 너무 오래 걸립니다.")
    except Exception as e:
        logger.error(f"❌ 이미지 생성 실패: {e}", exc_info=True)
        raise


def get_generated_images_for_user(user_id: str, limit: int = 10) -> list:
    """
    사용자의 생성된 이미지 목록 조회
    
    Args:
        user_id: 사용자 ID
        limit: 최대 개수
        
    Returns:
        이미지 정보 리스트
    """
    try:
        ensure_directories()
        
        # generated_images 폴더의 모든 이미지 조회
        image_files = list(GENERATED_IMAGES_DIR.glob("gemini_generated_*.png"))
        
        if not image_files:
            logger.info(f"생성된 이미지가 없습니다.")
            return []
        
        # 수정 시간 기준으로 정렬 (최신순)
        image_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        # limit 적용
        image_files = image_files[:limit]
        
        # 이미지 정보 구성
        images_info = []
        for img_file in image_files:
            stat = img_file.stat()
            images_info.append({
                "filename": img_file.name,
                "path": str(img_file),
                "created_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "size_bytes": stat.st_size
            })
        
        logger.info(f"✅ {len(images_info)}개의 생성 이미지 조회 완료")
        return images_info
        
    except Exception as e:
        logger.error(f"❌ 이미지 조회 실패: {e}")
        return []

