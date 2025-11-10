import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom'
import Home from './pages/Home'
import MyPage from './pages/MyPage'
import Login from './pages/Login'
import Signup from './pages/Signup'
import ActivityLog from './pages/ActivityLog'
import backgroundLeftImage from './assets/background-left.png'
import backgroundRightImage from './assets/background-right.png'
import './App.css'

function AppContent() {
  const location = useLocation()
  
  // 메인 화면(Home)인지 확인
  const isHomePage = location.pathname === '/'
  
  return (
    <div 
      className="app-wrapper"
      style={!isHomePage ? {
        backgroundImage: `url(${backgroundLeftImage}), url(${backgroundRightImage})`,
        backgroundPosition: 'left center, right center',
        backgroundRepeat: 'no-repeat, no-repeat',
        backgroundSize: 'auto 100%, auto 100%',
      } as React.CSSProperties : undefined}
    >
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route path="/" element={<Home />} />
        <Route path="/mypage" element={<MyPage />} />
        <Route path="/activity-log" element={<ActivityLog />} />
      </Routes>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}

export default App
