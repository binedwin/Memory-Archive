/**
 * API 유틸리티 함수
 * 백엔드 API URL을 동적으로 가져옵니다.
 */

/**
 * 백엔드 API의 기본 URL을 반환합니다.
 * 
 * 환경 변수 VITE_API_URL이 설정되어 있으면 사용하고,
 * 없으면 현재 호스트의 포트 5000을 사용합니다.
 * 
 * @returns 백엔드 API의 기본 URL
 */
export function getApiUrl(): string {
  // 환경 변수에서 API URL 가져오기
  const envApiUrl = import.meta.env.VITE_API_URL;
  
  if (envApiUrl) {
    return envApiUrl;
  }
  
  // 환경 변수가 없으면 현재 호스트 기반으로 동적 생성
  // 브라우저의 현재 호스트를 사용하여 같은 호스트의 포트 5000에 연결
  const protocol = window.location.protocol;
  const hostname = window.location.hostname;
  const port = 5000;
  
  return `${protocol}//${hostname}:${port}`;
}

/**
 * API 엔드포인트의 전체 URL을 생성합니다.
 * 
 * @param endpoint API 엔드포인트 경로 (예: '/api/tts')
 * @returns 전체 API URL
 */
export function getApiEndpoint(endpoint: string): string {
  const baseUrl = getApiUrl();
  // endpoint가 이미 '/'로 시작하는지 확인
  const path = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  return `${baseUrl}${path}`;
}

