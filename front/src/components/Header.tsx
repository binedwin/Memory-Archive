import { Link, useNavigate } from 'react-router-dom'
import { Fragment } from 'react'
import Logo from './Logo'
import { SERVICE_NAME, ROUTES } from '../constants'
import '../App.css'

interface HeaderProps {
  navLinks: ReadonlyArray<{ readonly to: string; readonly label: string }>
  className?: string
}

function Header({ navLinks, className = '' }: HeaderProps) {
  const navigate = useNavigate()
  
  // 홈 페이지인지 확인 (내정보와 로그아웃만 있는 경우)
  const isHomePage = navLinks.length === 2 && 
    navLinks.some(link => link.to === '/mypage') && 
    navLinks.some(link => link.to === '/login')

  // 로그아웃 처리 함수
  const handleLogout = (e: React.MouseEvent) => {
    e.preventDefault()
    localStorage.removeItem('user')
    alert('로그아웃 되었습니다.')
    navigate('/login')
  }

  return (
    <header className={`header ${className}`.trim()}>
      <Link to={ROUTES.HOME} className="header-left" style={{ textDecoration: 'none', color: 'inherit' }}>
        <Logo height={40} />
        <h1 className="service-title">{SERVICE_NAME}</h1>
      </Link>
      <nav className="header-nav">
        {navLinks.map((link, index) => (
          <Fragment key={index}>
            {link.label === '로그아웃' ? (
              <a 
                href="#" 
                className="nav-link"
                onClick={handleLogout}
              >
                {link.label}
              </a>
            ) : (
              <Link to={link.to} className="nav-link">
                {link.label}
              </Link>
            )}
            {/* 모바일에서 내정보 다음에 활동기록 버튼 표시 */}
            {isHomePage && link.to === '/mypage' && (
              <Link to={ROUTES.ACTIVITY_LOG} className="nav-link mobile-only">
                활동기록
              </Link>
            )}
          </Fragment>
        ))}
      </nav>
    </header>
  )
}

export default Header

