import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import Header from '../components/Header'
import { NAVIGATION_LINKS } from '../constants'
import '../App.css'
import './MyPage.css'

interface UserInfo {
  user_id: string
  name: string
  gender: string
  birth_date: string
  hometown: string | null
  summary: string | null
}

function MyPage() {
  const navigate = useNavigate()
  const [userInfo, setUserInfo] = useState<UserInfo | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // localStorage에서 사용자 정보 불러오기
    const storedUser = localStorage.getItem('user')
    
    if (!storedUser) {
      // 로그인하지 않은 경우 로그인 페이지로 리다이렉트
      navigate('/login', { replace: true, state: { from: '/mypage' } })
      return
    }

    try {
      const user = JSON.parse(storedUser)
      setUserInfo(user)
    } catch (error) {
      console.error('사용자 정보 파싱 오류:', error)
      navigate('/login', { replace: true, state: { from: '/mypage' } })
    } finally {
      setLoading(false)
    }
  }, [navigate])

  // 생년월일 포맷팅
  const formatBirthDate = (dateString: string) => {
    const date = new Date(dateString)
    return `${date.getFullYear()}년 ${date.getMonth() + 1}월 ${date.getDate()}일`
  }

  if (loading) {
    return (
      <div className="app-container">
        <Header navLinks={NAVIGATION_LINKS.MYPAGE} className="mypage-header" />
        <main className="mypage-content">
          <div className="mypage-container">
            <p>로딩 중...</p>
          </div>
        </main>
      </div>
    )
  }

  if (!userInfo) {
    return null
  }

  return (
    <div className="app-container">
      <Header navLinks={NAVIGATION_LINKS.MYPAGE} className="mypage-header" />

      {/* 메인 콘텐츠 영역 */}
      <main className="mypage-content">
        <div className="mypage-container">
          <h2 className="mypage-title">내 정보</h2>
          
          <div className="info-section">
            <div className="info-item">
              <span className="info-label">아이디:</span>
              <span className="info-value">{userInfo.user_id}</span>
            </div>
            
            <div className="info-item">
              <span className="info-label">이름:</span>
              <span className="info-value">{userInfo.name}</span>
            </div>

            <div className="info-item">
              <span className="info-label">성별:</span>
              <span className="info-value">{userInfo.gender}</span>
            </div>
          </div>

          <div className="reminiscence-section">
            <h3 className="reminiscence-title">회상 정보</h3>
            
            <div className="info-item">
              <span className="info-label">태어난 날짜:</span>
              <span className="info-value">{formatBirthDate(userInfo.birth_date)}</span>
            </div>
            
            <div className="info-item">
              <span className="info-label">자라온 고향:</span>
              <span className="info-value">{userInfo.hometown || '정보 없음'}</span>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}

export default MyPage


