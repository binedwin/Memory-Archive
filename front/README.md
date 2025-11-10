# 치매 예방 서비스 - 프론트엔드

React + TypeScript로 개발된 프론트엔드 애플리케이션입니다.

## 기술 스택

- **React 18.2** - UI 라이브러리
- **TypeScript** - 타입 안정성
- **Vite** - 빌드 도구 및 개발 서버

## 시작하기

### 설치

```bash
npm install
```

### 개발 서버 실행

```bash
npm run dev
```

개발 서버가 실행되면 브라우저에서 `http://localhost:5173`으로 접속할 수 있습니다.

### 프로덕션 빌드

```bash
npm run build
```

빌드된 파일은 `dist` 폴더에 생성됩니다.

### 빌드 미리보기

```bash
npm run preview
```

## 프로젝트 구조

```
dementia_ai/
├── src/
│   ├── App.tsx          # 메인 앱 컴포넌트
│   ├── App.css          # 앱 스타일
│   ├── main.tsx         # 진입점
│   ├── index.css        # 전역 스타일
│   └── vite-env.d.ts    # Vite 타입 정의
├── index.html           # HTML 템플릿
├── package.json         # 의존성 관리
├── tsconfig.json        # TypeScript 설정
└── vite.config.ts       # Vite 설정
```

## 개발 가이드

- 컴포넌트는 `src` 폴더 내에 작성합니다
- TypeScript를 사용하므로 타입을 명시적으로 정의하는 것을 권장합니다
- CSS 파일은 컴포넌트별로 관리하거나 CSS-in-JS 라이브러리를 사용할 수 있습니다


