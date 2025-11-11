import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom'
import Home from './pages/Home'
import MyPage from './pages/MyPage'
import Login from './pages/Login'
import Signup from './pages/Signup'
import ActivityLog from './pages/ActivityLog'
import './App.css'

function AppContent() {
  const location = useLocation()
  
  // 메인 화면(Home)인지 확인
  const isHomePage = location.pathname === '/'
  
  return (
    <div 
      className={`app-wrapper ${!isHomePage ? 'with-background' : ''}`}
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
