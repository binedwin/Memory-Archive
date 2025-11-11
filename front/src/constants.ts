// 상수 정의

export const SERVICE_NAME = '치매 예방 서비스'

export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  SIGNUP: '/signup',
  MYPAGE: '/mypage',
  ACTIVITY_LOG: '/activity-log',
} as const

export const NAVIGATION_LINKS = {
  HOME: [
    { to: '/mypage', label: '내정보' },
    { to: '/login', label: '로그아웃' },
  ],
  ACTIVITY_LOG: [
    { to: '/', label: '홈으로' },
    { to: '/mypage', label: '내정보' },
    { to: '/login', label: '로그아웃' },
  ],
  MYPAGE: [
    { to: '/', label: '홈으로' },
    { to: '/activity-log', label: '활동기록' },
    { to: '/login', label: '로그아웃' },
  ],
} as const

export const RISK_LEVEL_CLASSES = {
  '안전': 'risk-safe',
  '경고': 'risk-warning',
  '위험': 'risk-danger',
} as const

