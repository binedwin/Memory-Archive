// 타입 정의

export interface ImageData {
  url: string
  file: File
}

export interface ActivityRecord {
  date: string
  summary: string
  conversationCount: number
  riskLevel: '안전' | '경고' | '위험'
}

export type RiskLevel = '안전' | '경고' | '위험'

