import logoImage from '../assets/logo.png'

interface LogoProps {
  className?: string
  height?: number
}

function Logo({ className = '', height = 100 }: LogoProps) {
  return (
    <img 
      src={logoImage} 
      alt="로고" 
      className={`logo ${className}`.trim()}
      style={{ height: `${height}px` }}
    />
  )
}

export default Logo


