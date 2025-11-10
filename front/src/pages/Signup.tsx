import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Logo from '../components/Logo'
import { SERVICE_NAME } from '../constants'
import './Signup.css'

function Signup() {
  const navigate = useNavigate()
  const [formData, setFormData] = useState({
    userId: '',
    password: '',
    passwordConfirm: '',
    name: '',
    gender: '',
    birthDate: '',
    hometown: '',
  })

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: value
    }))
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    
    // 비밀번호 확인 검증
    if (formData.password !== formData.passwordConfirm) {
      alert('비밀번호가 일치하지 않습니다.')
      return
    }
    
    // 회원가입 로직은 추후 구현
    // 임시로 로그인 페이지로 이동
    alert('회원가입이 완료되었습니다.')
    navigate('/login')
  }

  return (
    <div className="signup-container">
      <div className="signup-wrapper">
        <div className="signup-header">
          <Logo height={100} />
          <h1 className="signup-service-title">{SERVICE_NAME}</h1>
        </div>
        
        <div className="signup-form-container">
          <h2 className="signup-form-title">회원가입</h2>
          
          <form onSubmit={handleSubmit} className="signup-form">
            {/* 아이디 및 비밀번호 섹션 */}
            <div className="form-section">
              <h3 className="section-title">아이디 및 비밀번호</h3>
              
              <div className="form-group">
                <label htmlFor="userId" className="form-label">아이디</label>
                <input
                  type="text"
                  id="userId"
                  name="userId"
                  className="form-input"
                  value={formData.userId}
                  onChange={handleChange}
                  placeholder="아이디를 입력하세요"
                  required
                />
              </div>
              
              <div className="form-group">
                <label htmlFor="password" className="form-label">비밀번호</label>
                <input
                  type="password"
                  id="password"
                  name="password"
                  className="form-input"
                  value={formData.password}
                  onChange={handleChange}
                  placeholder="비밀번호를 입력하세요"
                  required
                />
              </div>
              
              <div className="form-group">
                <label htmlFor="passwordConfirm" className="form-label">비밀번호 확인</label>
                <input
                  type="password"
                  id="passwordConfirm"
                  name="passwordConfirm"
                  className="form-input"
                  value={formData.passwordConfirm}
                  onChange={handleChange}
                  placeholder="비밀번호를 다시 입력하세요"
                  required
                />
              </div>
            </div>

            {/* 개인정보 섹션 */}
            <div className="form-section">
              <h3 className="section-title">개인정보</h3>
              
              <div className="form-group">
                <label htmlFor="name" className="form-label">이름</label>
                <input
                  type="text"
                  id="name"
                  name="name"
                  className="form-input"
                  value={formData.name}
                  onChange={handleChange}
                  placeholder="이름을 입력하세요"
                  required
                />
              </div>
              
              <div className="form-group">
                <label htmlFor="gender" className="form-label">성별</label>
                <select
                  id="gender"
                  name="gender"
                  className="form-input"
                  value={formData.gender}
                  onChange={handleChange}
                  required
                >
                  <option value="">성별을 선택하세요</option>
                  <option value="male">남성</option>
                  <option value="female">여성</option>
                  <option value="other">기타</option>
                </select>
              </div>
              
              <div className="form-group">
                <label htmlFor="birthDate" className="form-label">생년월일</label>
                <input
                  type="date"
                  id="birthDate"
                  name="birthDate"
                  className="form-input"
                  value={formData.birthDate}
                  onChange={handleChange}
                  required
                />
              </div>
              
              <div className="form-group">
                <label htmlFor="hometown" className="form-label">고향</label>
                <input
                  type="text"
                  id="hometown"
                  name="hometown"
                  className="form-input"
                  value={formData.hometown}
                  onChange={handleChange}
                  placeholder="고향을 입력하세요 (선택사항)"
                />
              </div>
            </div>

            {/* 질문지 섹션 (확장 가능) */}
            <div className="form-section" id="questionnaire-section">
              {/* 추후 질문지가 여기에 추가될 수 있습니다 */}
            </div>
            
            <div className="button-container">
              <button type="submit" className="signup-submit-button">
                회원 가입
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

export default Signup


