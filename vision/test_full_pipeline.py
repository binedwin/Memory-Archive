"""
전체 파이프라인 통합 테스트
YOLOv8 + CLIP + BLIP-2 + JSON 저장
"""

import time
from pathlib import Path
from models.yolo_detector import YOLODetector
from models.clip_analyzer import CLIPAnalyzer
from models.caption_generator import CaptionGenerator  # ← 추가
from models.result_manager import ResultManager


def run_full_analysis(image_path: str):
    """
    전체 Vision AI 파이프라인 실행
    """
    print("=" * 60)
    print("🚀 Vision AI 전체 파이프라인 시작")
    print("=" * 60)
    
    if not Path(image_path).exists():
        print(f"❌ 이미지 파일이 없습니다: {image_path}")
        return
    
    print(f"\n📸 분석 이미지: {image_path}")
    start_time = time.time()
    
    try:
        # Step 1: YOLOv8 객체 탐지
        print("\n" + "-" * 60)
        print("1️⃣  YOLOv8 객체 탐지")
        print("-" * 60)
        yolo = YOLODetector(model_size="n")
        raw_objects = yolo.get_raw_objects(image_path)
        print(f"✅ 탐지된 객체: {raw_objects}")
        
        # Step 2: CLIP 스타일/감성 분석
        print("\n" + "-" * 60)
        print("2️⃣  CLIP 스타일/감성 분석")
        print("-" * 60)
        clip = CLIPAnalyzer()
        era_style, emotion_vibe = clip.analyze_all(image_path)
        print(f"✅ 시대/스타일: {era_style}")
        print(f"✅ 감성/분위기: {emotion_vibe}")
        
        # Step 3: BLIP-2 캡션 생성 (추가!)
        print("\n" + "-" * 60)
        print("3️⃣  BLIP-2 캡션 생성")
        print("-" * 60)
        caption_gen = CaptionGenerator(model_size="base")
        descriptive_caption = caption_gen.generate_descriptive_caption(image_path)
        print(f"✅ 캡션: {descriptive_caption}")
        
        processing_time = time.time() - start_time
        
        # Step 4: 결과 저장 (캡션 추가)
        print("\n" + "-" * 60)
        print("4️⃣  결과 JSON 저장")
        print("-" * 60)
        manager = ResultManager()
        
        # result_manager.py도 수정 필요 (아래 참고)
        saved_path = manager.save_result(
            image_path=image_path,
            raw_objects=raw_objects,
            era_style=era_style,
            emotion_vibe=emotion_vibe,
            descriptive_caption=descriptive_caption,  # ← 추가
            processing_time=processing_time
        )
        
        # Step 5: 결과 출력
        manager.print_result(saved_path)
        
        print("\n" + "=" * 60)
        print("✅ 전체 파이프라인 완료!")
        print(f"⏱️  총 처리 시간: {processing_time:.2f}초")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import sys
    
    # 명령줄 인자로 이미지 경로 받기
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        image_path = "image.png"  # 기본값
    
    run_full_analysis(image_path)