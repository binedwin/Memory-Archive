import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import Header from '../components/Header'
import { ActivityRecord, RiskLevel } from '../types'
import { NAVIGATION_LINKS, RISK_LEVEL_CLASSES } from '../constants'
import './ActivityLog.css'

// 예시 데이터
const conversationData = [
  { date: '11-01', count: 10 },
  { date: '11-03', count: 12 },
  { date: '11-05', count: 8 },
  { date: '11-07', count: 15 },
  { date: '11-09', count: 18 },
  { date: '11-11', count: 12 },
  { date: '11-13', count: 28 },
  { date: '11-15', count: 22 },
  { date: '11-17', count: 25 },
  { date: '11-19', count: 30 },
  { date: '11-21', count: 32 },
  { date: '11-23', count: 28 },
  { date: '11-25', count: 23 },
  { date: '11-27', count: 28 },
  { date: '11-29', count: 37 },
]

const activityRecords: ActivityRecord[] = [
  { date: '2025-11-30', summary: '친구들과 팽이놀이', conversationCount: 40, riskLevel: '경고' },
  { date: '2025-11-29', summary: '친구들과 말뚝박기', conversationCount: 37, riskLevel: '안전' },
  { date: '2025-11-28', summary: '가족사진', conversationCount: 30, riskLevel: '안전' },
  { date: '2025-11-27', summary: '놀이터에서 친구들과', conversationCount: 28, riskLevel: '경고' },
  { date: '2025-11-26', summary: '마트앞 뽑기놀이', conversationCount: 25, riskLevel: '경고' },
  { date: '2025-11-25', summary: '국민학교 소풍', conversationCount: 23, riskLevel: '위험' },
  { date: '2025-11-24', summary: '군대 전역 사진', conversationCount: 20, riskLevel: '위험' },
]

function ActivityLog() {
  const navigate = useNavigate()

  // 로그인 체크
  useEffect(() => {
    const user = localStorage.getItem('user')
    if (!user) {
      navigate('/login', { replace: true, state: { from: '/activity-log' } })
    }
  }, [navigate])

  const getRiskLevelClass = (riskLevel: RiskLevel) => {
    return RISK_LEVEL_CLASSES[riskLevel] || ''
  }

  return (
    <div className="app-container">
      <Header navLinks={NAVIGATION_LINKS.ACTIVITY_LOG} />

      {/* 메인 콘텐츠 영역 */}
      <main className="activity-log-content">
        {/* 대화횟수 추이 그래프 */}
        <div className="chart-section">
          <h2 className="chart-title">대화횟수 추이</h2>
          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={conversationData} margin={{ top: 5, right: 20, left: 10, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E5DC" />
                <XAxis 
                  dataKey="date" 
                  stroke="#666"
                  angle={-45}
                  textAnchor="end"
                  height={50}
                  tick={{ fontSize: 12 }}
                />
                <YAxis 
                  stroke="#666"
                  domain={[0, 40]}
                  ticks={[0, 10, 20, 30, 40]}
                  tick={{ fontSize: 12 }}
                  label={{ value: '대화횟수', angle: -90, position: 'insideLeft', offset: 0 }}
                />
                <Tooltip 
                  contentStyle={{ 
                    backgroundColor: '#FFF', 
                    border: '1px solid #D0D0D0',
                    borderRadius: '6px'
                  }}
                />
                <Line 
                  type="monotone" 
                  dataKey="count" 
                  stroke="#5AA6E8" 
                  strokeWidth={2}
                  dot={{ fill: '#5AA6E8', r: 4 }}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 활동기록 테이블 */}
        <div className="table-section">
          <h2 className="table-title">활동기록</h2>
          <div className="table-container">
            <table className="activity-table">
              <thead>
                <tr>
                  <th>날짜</th>
                  <th>요약내용</th>
                  <th>대화<br />횟수</th>
                  <th>위험도 평가<br />(안전, 경고, 위험)</th>
                </tr>
              </thead>
              <tbody>
                {activityRecords.map((record, index) => (
                  <tr key={index}>
                    <td>{record.date}</td>
                    <td>{record.summary}</td>
                    <td>{record.conversationCount}</td>
                    <td>
                      <span className={`risk-badge ${getRiskLevelClass(record.riskLevel)}`}>
                        {record.riskLevel}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  )
}

export default ActivityLog


