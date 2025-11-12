import { useState, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import Logo from '../components/Logo'
import { SERVICE_NAME } from '../constants'
import { getApiEndpoint } from '../api'
import './Login.css'

function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const [userId, setUserId] = useState('')
  const [password, setPassword] = useState('')
  const [showLoginRequired, setShowLoginRequired] = useState(false)

  // 로그인 필요 메시지 표시 (리다이렉트된 경우)
  useEffect(() => {
    // 이전 페이지가 로그인이 필요한 페이지였는지 확인
    const from = location.state?.from
    if (from && from !== '/login' && from !== '/signup') {
      setShowLoginRequired(true)
      // 3초 후 메시지 숨김
      const timer = setTimeout(() => setShowLoginRequired(false), 3000)
      return () => clearTimeout(timer)
    }
  }, [location])

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    
    // 입력 검증
    if (!userId || !password) {
      alert('아이디와 비밀번호를 입력해주세요.')
      return
    }
    
    // 로그인 API 호출
    try {
      const response = await fetch(getApiEndpoint('/api/auth/login'), {        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: userId,
          password: password
        })
      })
      
      if (response.ok) {
        const data = await response.json()
        // 사용자 정보를 localStorage에 저장 (추후 Context API나 상태관리 라이브러리로 개선 가능)
        localStorage.setItem('user', JSON.stringify(data.user))
        alert(`${data.user.name}님, 환영합니다!`)
        navigate('/')
      } else {
        const error = await response.json()
        alert(error.detail || '로그인에 실패했습니다.')
      }
    } catch (error) {
      console.error('로그인 오류:', error)
      alert('서버와의 연결에 실패했습니다. 잠시 후 다시 시도해주세요.')
    }
  }

  const handleSignup = () => {
    navigate('/signup')
  }

  return (
    <div className="login-container">
      <div className="login-wrapper">
        <div className="logo-section">
          <Logo height={100} />
        </div>
        
        <h1 className="login-service-title">{SERVICE_NAME}</h1>

        {/* 로그인 필요 메시지 */}
        {showLoginRequired && (
          <div className="login-required-message">
            ⚠️ 로그인이 필요합니다.
          </div>
        )}
        
        <div className="login-form-container">
          <h2 className="login-form-title">로그인</h2>
          
          <form onSubmit={handleLogin} className="login-form">
            <div className="form-group">
              <label htmlFor="userId" className="form-label">아이디</label>
              <input
                type="text"
                id="userId"
                className="form-input"
                value={userId}
                onChange={(e) => setUserId(e.target.value)}
                placeholder="아이디를 입력하세요"
              />
            </div>
            
            <div className="form-group">
              <label htmlFor="password" className="form-label">비밀번호</label>
              <input
                type="password"
                id="password"
                className="form-input"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="비밀번호를 입력하세요"
              />
            </div>
            
            <div className="button-group">
              <button type="submit" className="login-button">
                로그인
              </button>
              <button type="button" className="signup-button" onClick={handleSignup}>
                회원가입
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

export default Login

