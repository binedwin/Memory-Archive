import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Logo from '../components/Logo'
import { SERVICE_NAME } from '../constants'
import './Login.css'

function Login() {
  const navigate = useNavigate()
  const [userId, setUserId] = useState('')
  const [password, setPassword] = useState('')

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault()
    // 로그인 로직은 추후 구현
    // 임시로 홈으로 이동
    navigate('/')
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

