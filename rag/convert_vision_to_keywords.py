"""
Vision AI 분석 결과를 perplexity_3.py용 keywords.json으로 변환
최신 결과 파일을 자동으로 찾아서 변환합니다.
"""

import json
import os
from pathlib import Path
from typing import Dict, List

def find_latest_result(results_dir: str = "../vision/results") -> str:
    """results 디렉토리에서 가장 최신 JSON 파일 찾기"""
    results_path = Path(results_dir)
    
    if not results_path.exists():
        raise FileNotFoundError(f"결과 디렉토리를 찾을 수 없습니다: {results_dir}")
    
    json_files = list(results_path.glob("*.json"))
    
    if not json_files:
        raise FileNotFoundError(f"결과 파일이 없습니다: {results_dir}")
    
    # 가장 최신 파일 반환
    latest_file = max(json_files, key=lambda p: p.stat().st_mtime)
    return str(latest_file)


def extract_keywords_from_vision(vision_result: Dict) -> Dict[str, str]:
    """
    Vision AI 결과에서 키워드 추출
    
    반환 형식:
    {
        "object1": "bottle",
        "object2": "person",
        "style1": "professional studio photo",
        "style2": "casual candid photo",
        "emotion1": "pride and achievement",
        "emotion2": "warmth and comfort",
        "caption_keyword1": "young man",
        "caption_keyword2": "holding",
        "caption_keyword3": "mag glass"
    }
    """
    keywords = {}
    
    # 1. raw_objects 추출
    raw_objects = vision_result.get("vision_analysis", {}).get("raw_objects", [])
    for i, obj in enumerate(raw_objects, 1):
        keywords[f"object{i}"] = obj
    
    # 2. era_style 추출 (쉼표로 분리)
    era_style = vision_result.get("vision_analysis", {}).get("era_style", "")
    if era_style:
        styles = [s.strip().lower() for s in era_style.split(",")]
        for i, style in enumerate(styles, 1):
            keywords[f"style{i}"] = style
    
    # 3. emotion_vibe 추출 (쉼표로 분리)
    emotion_vibe = vision_result.get("vision_analysis", {}).get("emotion_vibe", "")
    if emotion_vibe:
        emotions = [e.strip().lower() for e in emotion_vibe.split(",")]
        for i, emotion in enumerate(emotions, 1):
            keywords[f"emotion{i}"] = emotion
    
    # 4. descriptive_caption에서 주요 단어 추출
    caption = vision_result.get("vision_analysis", {}).get("descriptive_caption", "")
    if caption:
        # 불필요한 단어 제거 (a, an, the, of, in, on 등)
        stop_words = {"a", "an", "the", "of", "in", "on", "at", "to", "is", "are", "and", "or", "with"}
        words = [w.strip().lower() for w in caption.split() if w.strip().lower() not in stop_words]
        
        for i, word in enumerate(words[:5], 1):  # 최대 5개 단어만
            keywords[f"caption_keyword{i}"] = word
    
    return keywords


def save_keywords_json(keywords: Dict[str, str], output_path: str = "keywords.json"):
    """keywords.json 파일 저장"""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(keywords, f, ensure_ascii=False, indent=4)
    
    print(f"✅ keywords.json 저장 완료: {output_path}")
    print(f"📊 총 키워드 수: {len(keywords)}")


def convert_vision_to_keywords(
    results_dir: str = "../vision/results",
    output_path: str = "keywords.json",
    verbose: bool = True
):
    """
    메인 변환 함수
    """
    try:
        # 1. 최신 결과 파일 찾기
        latest_result_path = find_latest_result(results_dir)
        if verbose:
            print(f"📂 최신 결과 파일: {latest_result_path}")
        
        # 2. JSON 파일 읽기
        with open(latest_result_path, "r", encoding="utf-8") as f:
            vision_result = json.load(f)
        
        if verbose:
            print(f"✅ 결과 파일 로드 완료")
            print(f"   - 분석 시간: {vision_result['metadata']['analysis_timestamp']}")
            print(f"   - 이미지: {vision_result['metadata']['image_name']}")
        
        # 3. 키워드 추출
        keywords = extract_keywords_from_vision(vision_result)
        
        if verbose:
            print(f"\n📋 추출된 키워드:")
            for key, value in keywords.items():
                print(f"   {key}: {value}")
        
        # 4. keywords.json 저장
        save_keywords_json(keywords, output_path)
        
        return keywords
        
    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    print("=" * 60)
    print("🔄 Vision AI 결과 → keywords.json 변환")
    print("=" * 60)
    
    keywords = convert_vision_to_keywords(
        results_dir="../vision/results",
        output_path="keywords.json",
        verbose=True
    )
    
    if keywords:
        print("\n" + "=" * 60)
        print("✅ 변환 완료!")
        print("=" * 60)