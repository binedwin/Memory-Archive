"""
Gemini 통합 이미지 생성 테스트
data.json → Gemini 프롬프트 → Gemini 이미지 생성
"""

from image_models.gemini_image_generator import GeminiImageGenerator


def main():
    print("=" * 60)
    print("🚀 Gemini 통합 이미지 생성 파이프라인")
    print("=" * 60)
    
    try:
        # Step 1: Generator 초기화
        print("\n" + "-" * 60)
        print("1️⃣  GeminiImageGenerator 초기화")
        print("-" * 60)
        
        generator = GeminiImageGenerator()
        
        # Step 2: data.json에서 이미지 생성
        print("\n" + "-" * 60)
        print("2️⃣  data.json 읽기 및 처리")
        print("-" * 60)
        
        image_path = generator.generate_from_json("data.json")
        
        # Step 3: 완료
        print("\n" + "=" * 60)
        print("✅ 이미지 생성 완료!")
        print(f"📁 저장 위치: {image_path}")
        print("=" * 60)
        
    except ValueError as e:
        print(f"\n❌ 설정 오류: {e}")
        print("\n💡 .env 파일에 GEMINI_API_KEY를 설정하세요")
        
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

