// 타입 정의

export interface ImageData {
  url: string
  file: File | null
  isGenerated?: boolean  // Gemini로 생성된 이미지인지 표시
}

export interface ActivityRecord {
  date: string
  summary: string
  conversationCount: number
  riskScore: number  // 1-100 점수
  riskLevel: '안전' | '경고' | '위험'
}

export type RiskLevel = '안전' | '경고' | '위험'

