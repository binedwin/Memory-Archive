import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Logo from '../components/Logo'
import { SERVICE_NAME } from '../constants'
import { getApiEndpoint } from '../api'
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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    // 디버깅: 현재 폼 데이터 확인
    console.log('현재 폼 데이터:', formData)
    
    // ===== 검증 추가 =====
    // 아이디 길이 검증
    if (formData.userId.length > 20) {
      alert('아이디는 20자 이하로 입력해주세요.')
      return
    }
    
    // 비밀번호 길이 검증
    if (formData.password.length < 4 || formData.password.length > 20) {
      alert('비밀번호는 4자 이상 20자 이하로 입력해주세요.')
      return
    }
    
    // 비밀번호 확인 검증
    if (formData.password !== formData.passwordConfirm) {
      alert('비밀번호가 일치하지 않습니다.')
      return
    }
    
    // 이름 검증
    if (!formData.name || formData.name.trim().length === 0) {
      alert('이름을 입력해주세요.')
      return
    }
    
    if (formData.name.length > 20) {
      alert('이름은 20자 이하로 입력해주세요.')
      return
    }
    
    // 성별 선택 검증
    if (!formData.gender) {
      alert('성별을 선택해주세요.')
      return
    }
    
    // 생년월일 검증
    if (!formData.birthDate) {
      alert('생년월일을 입력해주세요.')
      return
    }
    // ===== 검증 끝 =====
    
    // 회원가입 API 호출
    try {
      // 성별 값 변환 (영문 -> 한글)
      const genderMap: { [key: string]: string } = {
        'male': '남성',
        'female': '여성',
        'other': '기타'
      }
      
      // 전송할 데이터 준비
      const requestData = {
        user_id: formData.userId.trim(),
        password: formData.password,
        name: formData.name.trim(),
        gender: genderMap[formData.gender] || formData.gender,
        birth_date: formData.birthDate,
        hometown: formData.hometown?.trim() || null,
        summary: null
      }
      
      // 디버깅: 전송할 데이터 확인
      console.log('전송할 데이터:', requestData)
      
      const response = await fetch(getApiEndpoint('/api/auth/register'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestData)
      })
      
      if (response.ok) {
        const data = await response.json()
        alert('회원가입이 완료되었습니다.')
        navigate('/login')
      } else {
        const error = await response.json()
        
        // 422 에러인 경우 상세 정보 표시
        if (response.status === 422 && error.detail) {
          if (Array.isArray(error.detail)) {
            const messages = error.detail.map((err: any) => 
              `${err.loc[1]}: ${err.msg}`
            ).join('\n')
            alert(`입력 값 오류:\n${messages}`)
          } else {
            alert(`회원가입 실패: ${error.detail}`)
          }
        } else {
          alert(`회원가입 실패: ${error.detail || '알 수 없는 오류가 발생했습니다.'}`)
        }
      }
    } catch (error) {
      console.error('회원가입 오류 상세:', error)
      console.error('에러 타입:', error instanceof TypeError ? 'TypeError' : typeof error)
      
      // 네트워크 에러인지 확인
      if (error instanceof TypeError) {
        alert('서버에 연결할 수 없습니다. 백엔드 서버가 실행 중인지 확인해주세요.')
      } else {
        alert('서버와의 연결에 실패했습니다. 잠시 후 다시 시도해주세요.')
      }
    }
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
                  placeholder="아이디를 입력하세요 (최대 20자)"
                  maxLength={20}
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
                  placeholder="비밀번호를 입력하세요 (4~20자)"
                  minLength={4}
                  maxLength={20}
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
                  placeholder="이름을 입력하세요 (최대 20자)"
                  maxLength={20}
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
                  maxLength={100}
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