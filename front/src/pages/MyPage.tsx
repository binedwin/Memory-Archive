import Header from '../components/Header'
import { NAVIGATION_LINKS } from '../constants'
import '../App.css'
import './MyPage.css'

function MyPage() {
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
              <span className="info-value">lifelee</span>
            </div>
            
            <div className="info-item">
              <span className="info-label">이름:</span>
              <span className="info-value">이달생</span>
            </div>
          </div>

          <div className="reminiscence-section">
            <h3 className="reminiscence-title">회상 정보</h3>
            
            <div className="info-item">
              <span className="info-label">태어난 년도:</span>
              <span className="info-value">1958년 6월 4일</span>
            </div>
            
            <div className="info-item">
              <span className="info-label">자라온 고향:</span>
              <span className="info-value">대구 칠곡</span>
            </div>
            
            <div className="info-item">
              <span className="info-label">가장 좋아했던 노래:</span>
              <span className="info-value">옛사랑(이문세)</span>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}

export default MyPage


