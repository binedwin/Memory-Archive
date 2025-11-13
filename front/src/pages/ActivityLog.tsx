import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import Header from '../components/Header'
import { ActivityRecord, RiskLevel } from '../types'
import { NAVIGATION_LINKS, RISK_LEVEL_CLASSES } from '../constants'
import { getApiEndpoint } from '../api'
import './ActivityLog.css'

function ActivityLog() {
  const navigate = useNavigate()
  const [activityRecords, setActivityRecords] = useState<ActivityRecord[]>([])
  const [conversationData, setConversationData] = useState<{ date: string; count: number }[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analyzingDates, setAnalyzingDates] = useState<Set<string>>(new Set())

  // 로그인 체크
  useEffect(() => {
    const user = localStorage.getItem('user')
    if (!user) {
      navigate('/login', { replace: true, state: { from: '/activity-log' } })
    }
  }, [navigate])

  // 활동 기록 데이터 불러오기
  useEffect(() => {
    const fetchRecords = async () => {
      try {
        // 로그인된 사용자 정보 가져오기
        const userStr = localStorage.getItem('user')
        if (!userStr) {
          console.warn('로그인된 사용자가 없습니다.')
          navigate('/login')
          return
        }

        const user = JSON.parse(userStr)
        const userId = user.user_id

        console.log('📋 활동 기록 조회 중...', userId)

        // API 호출
        const response = await fetch(getApiEndpoint(`/api/records/${userId}`))
        
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`)
        }

        const data = await response.json()
        console.log('✅ 활동 기록 조회 성공:', data)

        if (data.success && data.records) {
          // ActivityRecord 형식으로 변환
          const records: ActivityRecord[] = data.records.map((record: any) => ({
            date: record.date,
            summary: record.topic,
            conversationCount: record.conversationCount,
            riskLevel: record.riskLevel as RiskLevel
          }))

          setActivityRecords(records)

          // 차트 데이터 생성 (날짜를 MM-DD 형식으로 변환)
          const chartData = records
            .map(record => {
              const dateObj = new Date(record.date)
              const month = String(dateObj.getMonth() + 1).padStart(2, '0')
              const day = String(dateObj.getDate()).padStart(2, '0')
              return {
                date: `${month}-${day}`,
                count: record.conversationCount
              }
            })
            .reverse() // 시간순으로 정렬 (과거 -> 현재)

          setConversationData(chartData)
        }
      } catch (error) {
        console.error('❌ 활동 기록 조회 실패:', error)
      } finally {
        setIsLoading(false)
      }
    }

    fetchRecords()
  }, [navigate])

  const getRiskLevelClass = (riskLevel: RiskLevel) => {
    return RISK_LEVEL_CLASSES[riskLevel] || ''
  }

  // 개별 날짜 위험도 분석 핸들러
  const handleAnalyzeSingleDate = async (date: string) => {
    try {
      const userStr = localStorage.getItem('user')
      if (!userStr) {
        alert('로그인이 필요합니다.')
        return
      }

      const user = JSON.parse(userStr)
      const userId = user.user_id

      // 분석 중 상태로 설정
      setAnalyzingDates(prev => new Set(prev).add(date))

      console.log(`🧠 ${date} 위험도 분석 시작...`)

      const response = await fetch(getApiEndpoint(`/api/records/analyze/${userId}/${date}`), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        }
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`)
      }

      const data = await response.json()
      console.log('✅ 위험도 분석 완료:', data)

      // 해당 날짜의 record 업데이트
      setActivityRecords(prevRecords =>
        prevRecords.map(record =>
          record.date === date
            ? {
                ...record,
                summary: data.new_topic,
                riskLevel: data.new_risk_level as RiskLevel
              }
            : record
        )
      )

      alert(`${date} 위험도 분석 완료!\n\n위험도: ${data.new_risk_level}\n내용: ${data.new_topic}`)

    } catch (error: any) {
      console.error('❌ 위험도 분석 실패:', error)
      alert(error.message || '위험도 분석 중 오류가 발생했습니다.')
    } finally {
      // 분석 완료 상태로 설정
      setAnalyzingDates(prev => {
        const newSet = new Set(prev)
        newSet.delete(date)
        return newSet
      })
    }
  }

  // 전체 위험도 분석 시작 핸들러
  const handleAnalyzeRisk = async () => {
    try {
      const userStr = localStorage.getItem('user')
      if (!userStr) {
        alert('로그인이 필요합니다.')
        return
      }

      const user = JSON.parse(userStr)
      const userId = user.user_id

      if (!confirm('모든 활동 기록에 대해 위험도 분석을 시작하시겠습니까?\n(시간이 다소 걸릴 수 있습니다)')) {
        return
      }

      setIsAnalyzing(true)
      console.log('🧠 위험도 분석 시작...', userId)

      const response = await fetch(getApiEndpoint(`/api/records/analyze/${userId}`), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        }
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const data = await response.json()
      console.log('✅ 위험도 분석 완료:', data)

      alert(`위험도 분석이 완료되었습니다!\n\n분석 완료: ${data.analyzed}개\n건너뜀: ${data.skipped}개\n실패: ${data.failed}개`)

      // 데이터 다시 불러오기
      window.location.reload()

    } catch (error) {
      console.error('❌ 위험도 분석 실패:', error)
      alert('위험도 분석 중 오류가 발생했습니다.')
    } finally {
      setIsAnalyzing(false)
    }
  }

  return (
    <div className="app-container">
      <Header navLinks={NAVIGATION_LINKS.ACTIVITY_LOG} />

      {/* 메인 콘텐츠 영역 */}
      <main className="activity-log-content">
        {isLoading ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
            데이터를 불러오는 중...
          </div>
        ) : activityRecords.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
            활동 기록이 없습니다.
          </div>
        ) : (
          <>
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
                      domain={[0, 'auto']}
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
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <h2 className="table-title" style={{ margin: 0 }}>활동기록</h2>
                <button
                  onClick={handleAnalyzeRisk}
                  disabled={isAnalyzing}
                  style={{
                    padding: '10px 20px',
                    backgroundColor: isAnalyzing ? '#ccc' : '#5AA6E8',
                    color: 'white',
                    border: 'none',
                    borderRadius: '6px',
                    fontSize: '14px',
                    fontWeight: '600',
                    cursor: isAnalyzing ? 'not-allowed' : 'pointer',
                    transition: 'background-color 0.3s'
                  }}
                  onMouseEnter={(e) => {
                    if (!isAnalyzing) {
                      e.currentTarget.style.backgroundColor = '#4A92D4'
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (!isAnalyzing) {
                      e.currentTarget.style.backgroundColor = '#5AA6E8'
                    }
                  }}
                >
                  {isAnalyzing ? '🧠 전체 분석 중...' : '🧠 전체 분석'}
                </button>
              </div>
              <div className="table-container">
                <table className="activity-table">
                  <thead>
                    <tr>
                      <th>날짜</th>
                      <th>요약내용</th>
                      <th>대화<br />횟수</th>
                      <th>위험도 평가<br />(안전, 경고, 위험)</th>
                      <th style={{ width: '140px', textAlign: 'center' }}>작업</th>
                    </tr>
                  </thead>
                  <tbody>
                    {activityRecords.map((record, index) => {
                      const isAnalyzingThis = analyzingDates.has(record.date)
                      return (
                        <tr key={index}>
                          <td>{record.date}</td>
                          <td>{record.summary}</td>
                          <td>{record.conversationCount}</td>
                          <td>
                            <span className={`risk-badge ${getRiskLevelClass(record.riskLevel)}`}>
                              {record.riskLevel}
                            </span>
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            <button
                              onClick={() => handleAnalyzeSingleDate(record.date)}
                              disabled={isAnalyzingThis}
                              style={{
                                padding: '6px 12px',
                                backgroundColor: isAnalyzingThis ? '#ccc' : '#5AA6E8',
                                color: 'white',
                                border: 'none',
                                borderRadius: '4px',
                                fontSize: '12px',
                                fontWeight: '600',
                                cursor: isAnalyzingThis ? 'not-allowed' : 'pointer',
                                transition: 'background-color 0.3s',
                                whiteSpace: 'nowrap'
                              }}
                              onMouseEnter={(e) => {
                                if (!isAnalyzingThis) {
                                  e.currentTarget.style.backgroundColor = '#4A92D4'
                                }
                              }}
                              onMouseLeave={(e) => {
                                if (!isAnalyzingThis) {
                                  e.currentTarget.style.backgroundColor = '#5AA6E8'
                                }
                              }}
                            >
                              {isAnalyzingThis ? '⏳ 분석 중' : '🧠 분석'}
                            </button>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  )
}

export default ActivityLog
