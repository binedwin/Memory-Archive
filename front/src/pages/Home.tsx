import { useRef, useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Header from '../components/Header'
import { ImageData } from '../types'
import { NAVIGATION_LINKS } from '../constants'
import { getApiEndpoint } from '../api'
import '../App.css'

interface ChatMessage {
  id: number
  text: string
  isAI: boolean
}

interface ImageSlot {
  slot_number: number
  img_id?: number
  img_url?: string
  is_empty: boolean
}

function Home() {
  const navigate = useNavigate()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const chatContentRef = useRef<HTMLDivElement>(null)
  const messageInputRef = useRef<HTMLInputElement>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  
  const [imageSlots, setImageSlots] = useState<ImageSlot[]>([
    { slot_number: 1, is_empty: true },
    { slot_number: 2, is_empty: true },
    { slot_number: 3, is_empty: true },
    { slot_number: 4, is_empty: true },
    { slot_number: 5, is_empty: true },
  ])
  const [mainImageUrl, setMainImageUrl] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isRecording, setIsRecording] = useState(false)
  const [messageInput, setMessageInput] = useState('')
  const [uploadingSlot, setUploadingSlot] = useState<number | null>(null)
  const [isGeneratingImage, setIsGeneratingImage] = useState(false)
  const [isGeneratingSummary, setIsGeneratingSummary] = useState(false)

  // 로그인 체크, 채팅 기록 및 생성된 이미지 불러오기
  useEffect(() => {
    const user = localStorage.getItem('user')
    if (!user) {
      navigate('/login', { replace: true, state: { from: '/' } })
      return
    }
    
    const userData = JSON.parse(user)
    
    // 채팅 기록 불러오기
    const loadChatHistory = async () => {
      try {
        const response = await fetch(getApiEndpoint(`/api/chat/history/${userData.user_id}`))
        
        if (response.ok) {
          const chatHistory = await response.json()
          // 데이터베이스에서 불러온 채팅 기록을 화면에 표시
          const loadedMessages = chatHistory.map((chat: any) => ({
            id: chat.chat_id,
            text: chat.chat_content,
            isAI: chat.speaker_role === 1
          }))
          setMessages(loadedMessages)
        }
      } catch (error) {
        console.error('채팅 기록 불러오기 오류:', error)
      }
    }
    
    // 사용자 이미지 불러오기 (슬롯 1-5)
    const loadUserImages = async () => {
      try {
        const response = await fetch(getApiEndpoint(`/api/images/${userData.user_id}`))
        
        if (response.ok) {
          const result = await response.json()
          
          if (result.success && result.images) {
            console.log(`사용자 이미지 ${result.count}개 로드됨`)
            
            // 캐시 버스터 추가 (타임스탬프)
            const timestamp = new Date().getTime()
            
            // 슬롯 상태 업데이트
            const newSlots: ImageSlot[] = [1, 2, 3, 4, 5].map(slotNum => {
              const image = result.images.find((img: any) => img.slot_number === slotNum)
              
              if (image) {
                // API URL을 사용하여 이미지를 로드 (캐시 버스터 추가)
                const imageUrl = getApiEndpoint(image.api_url) + `&t=${timestamp}`
                
                return {
                  slot_number: slotNum,
                  img_id: image.img_id,
                  img_url: imageUrl,  // API를 통해 접근 가능한 URL
                  is_empty: false
                }
              } else {
                return {
                  slot_number: slotNum,
                  is_empty: true
                }
              }
            })
            
            setImageSlots(newSlots)
            
            // 첫 번째 이미지를 메인 이미지로 설정
            const firstImage = newSlots.find(slot => !slot.is_empty)
            if (firstImage && firstImage.img_url) {
              setMainImageUrl(firstImage.img_url)
            }
          }
        }
      } catch (error) {
        console.error('사용자 이미지 불러오기 오류:', error)
      }
    }
    
    loadChatHistory()
    loadUserImages()
  }, [navigate])

  // 채팅창이 업데이트될 때마다 맨 아래로 스크롤
  useEffect(() => {
    if (chatContentRef.current) {
      chatContentRef.current.scrollTop = chatContentRef.current.scrollHeight
    }
  }, [messages])

  // TTS 재생 함수
  const handleSpeak = async (text: string) => {
    try {
      // 백엔드 TTS API 호출 (동적 API URL 사용)
      const apiUrl = getApiEndpoint('/api/tts')
      const response = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ text }),
      })

      if (!response.ok) {
        throw new Error('TTS 요청 실패')
      }

      // 오디오 데이터를 Blob으로 변환
      const audioBlob = await response.blob()
      const audioUrl = URL.createObjectURL(audioBlob)
      
      // 오디오 재생
      const audio = new Audio(audioUrl)
      audio.play()

      // 재생 완료 후 URL 정리
      audio.onended = () => {
        URL.revokeObjectURL(audioUrl)
      }
    } catch (error) {
      console.error('TTS 재생 오류:', error)
      alert('음성 재생에 실패했습니다. 백엔드 서버가 실행 중인지 확인하세요.')
    }
  }

  // STT 녹음 시작 함수
  const handleStartRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mediaRecorder = new MediaRecorder(stream)
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        
        // 백엔드로 오디오 전송
        const formData = new FormData()
        formData.append('audio', audioBlob, 'audio.webm')

        try {
          const apiUrl = getApiEndpoint('/api/stt')
          const response = await fetch(apiUrl, {
            method: 'POST',
            body: formData
          })

          if (!response.ok) {
            throw new Error('STT 요청 실패')
          }

          const result = await response.json()
          
          // 인식된 텍스트를 input에 설정
          if (result.text && result.text !== '(음성을 인식하지 못했습니다.)') {
            setMessageInput(result.text)
            if (messageInputRef.current) {
              messageInputRef.current.value = result.text
            }
          } else {
            alert('음성을 인식하지 못했습니다. 다시 시도해주세요.')
          }
        } catch (error) {
          console.error('STT 변환 오류:', error)
          alert('음성 인식에 실패했습니다. 백엔드 서버가 실행 중인지 확인하세요.')
        }

        // 스트림 정리
        stream.getTracks().forEach(track => track.stop())
      }

      mediaRecorder.start()
      setIsRecording(true)
    } catch (error) {
      console.error('녹음 시작 오류:', error)
      alert('마이크 접근에 실패했습니다. 마이크 권한을 확인해주세요.')
    }
  }

  // STT 녹음 종료 함수
  const handleStopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop()
      setIsRecording(false)
    }
  }

  // 메시지 전송 함수
  const handleSendMessage = async () => {
    if (!messageInput.trim()) {
      alert('메시지를 입력해주세요.')
      return
    }
    
    try {
      // localStorage에서 사용자 정보 가져오기
      const userStr = localStorage.getItem('user')
      if (!userStr) {
        alert('로그인이 필요합니다.')
        navigate('/login')
        return
      }
      
      const user = JSON.parse(userStr)
      
      // 백엔드 API로 메시지 저장
      const response = await fetch(getApiEndpoint('/api/chat/save'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: user.user_id,
          speaker_role: 0,  // 사용자 메시지
          chat_content: messageInput.trim()
        })
      })
      
      if (response.ok) {
        const savedChat = await response.json()
        console.log('메시지 저장 성공:', savedChat)
        
        // 사용자 메시지를 화면에 추가
        setMessages(prev => [...prev, {
          id: savedChat.chat_id,
          text: savedChat.chat_content,
          isAI: false
        }])
        
        // 입력창 초기화
        setMessageInput('')
        
        // 데이터베이스 커밋 완료를 위한 짧은 지연
        await new Promise(resolve => setTimeout(resolve, 100))
        
        // Perplexity AI 응답 생성 및 저장
        try {
          console.log('AI 응답 요청 시작:', user.user_id)
          const aiResponse = await fetch(getApiEndpoint(`/api/chat/generate-ai-response/${user.user_id}`), {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            }
          })
          
          if (aiResponse.ok) {
            const aiChat = await aiResponse.json()
            console.log('AI 응답 생성 성공:', aiChat)
            
            // AI 메시지를 화면에 추가
            setMessages(prev => [...prev, {
              id: aiChat.chat_id,
              text: aiChat.chat_content,
              isAI: true
            }])
          } else {
            const aiError = await aiResponse.json()
            console.error('AI 응답 생성 실패:', aiError)
            // AI 응답 실패 시 사용자에게 알리지 않고 로그만 남김
          }
        } catch (aiError) {
          console.error('AI 응답 생성 오류:', aiError)
        }
      } else {
        const error = await response.json()
        console.error('메시지 저장 실패:', error)
        alert(`메시지 저장 실패: ${error.detail}`)
      }
    } catch (error) {
      console.error('메시지 전송 오류:', error)
      alert('메시지 전송에 실패했습니다.')
    }
  }

  // Enter 키로도 전송 가능하게
  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  // 음성 버튼 클릭 핸들러
  const handleVoiceButtonClick = () => {
    if (isRecording) {
      handleStopRecording()
    } else {
      handleStartRecording()
    }
  }

  const handleAddButtonClick = () => {
    // 빈 슬롯이 있는지 확인
    const emptySlots = imageSlots.filter(slot => slot.is_empty)
    
    if (emptySlots.length === 0) {
      alert('최대 5개의 사진을 보유할 수 있습니다.')
      return
    }
    
    fileInputRef.current?.click()
  }

  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files
    if (!files || files.length === 0) return
    
    // localStorage에서 사용자 정보 가져오기
    const userStr = localStorage.getItem('user')
    if (!userStr) {
      alert('로그인이 필요합니다.')
      navigate('/login')
      return
    }
    
    const user = JSON.parse(userStr)
    
    // 빈 슬롯 확인
    const emptySlots = imageSlots.filter(slot => slot.is_empty)
    
    if (emptySlots.length === 0) {
      alert('최대 5개의 사진을 보유할 수 있습니다.')
      event.target.value = ''
      return
    }
    
    // 업로드할 파일 수 제한
    const filesToUpload = Array.from(files).slice(0, emptySlots.length)
    
    // 각 파일 업로드
    for (const file of filesToUpload) {
      try {
        console.log(`이미지 업로드 중: ${file.name}`)
        
        const formData = new FormData()
        formData.append('image', file)
        formData.append('user_id', user.user_id)
        
        const response = await fetch(getApiEndpoint('/api/images/upload'), {
          method: 'POST',
          body: formData
        })
        
        if (response.ok) {
          const result = await response.json()
          console.log('✅ 이미지 업로드 완료:', result)
          
          // 전체 이미지 목록 다시 불러오기 (DB와 동기화)
          try {
            const imagesResponse = await fetch(
              getApiEndpoint(`/api/images/${user.user_id}`)
            )
            if (imagesResponse.ok) {
              const imagesData = await imagesResponse.json()
              if (imagesData.success && imagesData.images) {
                // 캐시 버스터 추가 (타임스탬프)
                const timestamp = new Date().getTime()
                
                // 이미지 슬롯 상태 업데이트
                const updatedSlots: ImageSlot[] = [1, 2, 3, 4, 5].map(slotNum => {
                  const image = imagesData.images.find((img: any) => img.slot_number === slotNum)
                  
                  if (image) {
                    const imageUrl = getApiEndpoint(image.api_url) + `&t=${timestamp}`
                    return {
                      slot_number: slotNum,
                      img_id: image.img_id,
                      img_url: imageUrl,
                      is_empty: false
                    }
                  } else {
                    return {
                      slot_number: slotNum,
                      is_empty: true
                    }
                  }
                })
                
                setImageSlots(updatedSlots)
                
                // 첫 이미지면 메인 이미지로 설정
                const firstImage = updatedSlots.find(slot => !slot.is_empty)
                if (firstImage && firstImage.img_url && !mainImageUrl) {
                  setMainImageUrl(firstImage.img_url)
                }
              }
            }
          } catch (refreshError) {
            console.error('이미지 목록 새로고침 실패:', refreshError)
            // 실패해도 로컬 상태 업데이트는 진행
            const timestamp = new Date().getTime()
            const imageUrl = getApiEndpoint(result.image.api_url) + `&t=${timestamp}`
            
            setImageSlots(prevSlots => {
              const newSlots = [...prevSlots]
              const slotIndex = result.image.slot_number - 1
              
              newSlots[slotIndex] = {
                slot_number: result.image.slot_number,
                img_id: result.image.img_id,
                img_url: imageUrl,
                is_empty: false
              }
              
              return newSlots
            })
            
            if (!mainImageUrl) {
              setMainImageUrl(imageUrl)
            }
          }
          
          // Vision 분석 결과 표시
          if (result.vision_analysis) {
            const analysis = result.vision_analysis.vision_analysis
            console.log('✅ Vision AI 분석 완료:')
            console.log('- 캡션:', analysis.descriptive_caption)
          }
          
        } else {
          const error = await response.json()
          console.error('이미지 업로드 실패:', error)
          alert(error.detail || '이미지 업로드에 실패했습니다.')
        }
        
      } catch (error) {
        console.error('이미지 업로드 오류:', error)
        alert('이미지 업로드에 실패했습니다. 네트워크 연결을 확인해주세요.')
      }
    }
    
    // 같은 파일을 다시 선택할 수 있도록 초기화
    event.target.value = ''
  }

  const handleThumbnailClick = (imageUrl: string) => {
    setMainImageUrl(imageUrl)
  }

  const handleDeleteImage = async (event: React.MouseEvent, slot: ImageSlot) => {
    // 썸네일 클릭 이벤트가 발생하지 않도록 전파 중지
    event.stopPropagation()
    
    if (slot.is_empty || !slot.img_id) return
    
    // localStorage에서 사용자 정보 가져오기
    const userStr = localStorage.getItem('user')
    if (!userStr) {
      alert('로그인이 필요합니다.')
      return
    }
    
    const user = JSON.parse(userStr)
    
    // 확인 메시지
    if (!confirm(`슬롯 ${slot.slot_number}번 이미지를 삭제하시겠습니까?`)) {
      return
    }
    
    try {
      console.log(`이미지 삭제 중: img_id=${slot.img_id}`)
      
      const response = await fetch(
        getApiEndpoint(`/api/images/${slot.img_id}?user_id=${user.user_id}`),
        {
          method: 'DELETE'
        }
      )
      
      if (response.ok) {
        const result = await response.json()
        console.log('✅ 이미지 삭제 완료:', result)
        
        // 슬롯 상태 업데이트 (빈 슬롯으로)
        setImageSlots(prevSlots => {
          const newSlots = [...prevSlots]
          const slotIndex = slot.slot_number - 1
          
          newSlots[slotIndex] = {
            slot_number: slot.slot_number,
            is_empty: true
          }
          
          return newSlots
        })
        
        // 삭제된 이미지가 현재 메인 이미지였다면
        if (mainImageUrl === slot.img_url) {
          // 남은 이미지 중 첫 번째를 메인 이미지로 설정
          const remainingSlots = imageSlots.filter(s => !s.is_empty && s.slot_number !== slot.slot_number)
          if (remainingSlots.length > 0 && remainingSlots[0].img_url) {
            setMainImageUrl(remainingSlots[0].img_url)
          } else {
            setMainImageUrl(null)
          }
        }
        
      } else {
        const error = await response.json()
        console.error('이미지 삭제 실패:', error)
        alert(error.detail || '이미지 삭제에 실패했습니다.')
      }
      
    } catch (error) {
      console.error('이미지 삭제 오류:', error)
      alert('이미지 삭제에 실패했습니다. 네트워크 연결을 확인해주세요.')
    }
  }

  const handleGenerateImage = async () => {
    // localStorage에서 사용자 정보 가져오기
    const userStr = localStorage.getItem('user')
    if (!userStr) {
      alert('로그인이 필요합니다.')
      navigate('/login')
      return
    }
    
    const user = JSON.parse(userStr)
    
    // 빈 슬롯 확인
    const emptySlots = imageSlots.filter(slot => slot.is_empty)
    
    if (emptySlots.length === 0) {
      alert('최대 5개의 사진을 보유할 수 있습니다. 기존 이미지를 삭제한 후 다시 시도해주세요.')
      return
    }
    
    // 확인 메시지
    if (!confirm('AI가 추억을 회상하는 이미지를 생성합니다. 시간이 약 1-2분 소요됩니다. 계속하시겠습니까?')) {
      return
    }
    
    setIsGeneratingImage(true)
    
    try {
      console.log('🎨 AI 이미지 생성 시작...')
      
      const response = await fetch(
        getApiEndpoint(`/api/generated-images/generate/${user.user_id}`),
        {
          method: 'POST'
        }
      )
      
      if (response.ok) {
        const result = await response.json()
        console.log('✅ AI 이미지 생성 완료:', result)
        
        // 전체 이미지 목록 다시 불러오기 (DB와 동기화)
        try {
          const imagesResponse = await fetch(
            getApiEndpoint(`/api/images/${user.user_id}`)
          )
          if (imagesResponse.ok) {
            const imagesData = await imagesResponse.json()
            if (imagesData.success && imagesData.images) {
              // 캐시 버스터 추가 (타임스탬프)
              const timestamp = new Date().getTime()
              
              // 이미지 슬롯 상태 업데이트
              const updatedSlots: ImageSlot[] = [1, 2, 3, 4, 5].map(slotNum => {
                const image = imagesData.images.find((img: any) => img.slot_number === slotNum)
                
                if (image) {
                  const imageUrl = getApiEndpoint(image.api_url) + `&t=${timestamp}`
                  return {
                    slot_number: slotNum,
                    img_id: image.img_id,
                    img_url: imageUrl,
                    is_empty: false
                  }
                } else {
                  return {
                    slot_number: slotNum,
                    is_empty: true
                  }
                }
              })
              
              setImageSlots(updatedSlots)
              
              // 생성된 이미지를 메인 이미지로 자동 설정
              if (result.image && result.image.api_url) {
                const mainImageUrl = getApiEndpoint(result.image.api_url) + `&t=${timestamp}`
                setMainImageUrl(mainImageUrl)
                console.log('✅ AI 이미지가 메인 화면에 표시되었습니다.')
              }
            }
          }
        } catch (refreshError) {
          console.error('이미지 목록 새로고침 실패:', refreshError)
          // 실패해도 로컬 상태 업데이트는 진행
          if (result.image && result.image.api_url) {
            const timestamp = new Date().getTime()
            const imageUrl = getApiEndpoint(result.image.api_url) + `&t=${timestamp}`
            
            setImageSlots(prevSlots => {
              const newSlots = [...prevSlots]
              const slotIndex = result.image.slot_number - 1
              
              newSlots[slotIndex] = {
                slot_number: result.image.slot_number,
                img_id: result.image.img_id,
                img_url: imageUrl,
                is_empty: false
              }
              
              return newSlots
            })
            
            setMainImageUrl(imageUrl)
          }
        }
        
      } else {
        const error = await response.json()
        console.error('AI 이미지 생성 실패:', error)
        alert(error.detail || 'AI 이미지 생성에 실패했습니다.')
      }
      
    } catch (error) {
      console.error('AI 이미지 생성 오류:', error)
      alert('AI 이미지 생성에 실패했습니다. 네트워크 연결을 확인해주세요.')
    } finally {
      setIsGeneratingImage(false)
    }
  }

  const handleGenerateSummary = async () => {
    // localStorage에서 사용자 정보 가져오기
    const userStr = localStorage.getItem('user')
    if (!userStr) {
      alert('로그인이 필요합니다.')
      navigate('/login')
      return
    }
    
    const user = JSON.parse(userStr)
    
    // 채팅 메시지가 있는지 확인
    if (messages.length === 0) {
      alert('채팅 내역이 없어 요약을 생성할 수 없습니다.')
      return
    }
    
    // 확인 메시지
    if (!confirm('대화 내용을 바탕으로 요약을 생성합니다. 계속하시겠습니까?')) {
      return
    }
    
    setIsGeneratingSummary(true)
    
    try {
      console.log('📝 Summary 생성 시작...')
      
      const response = await fetch(
        getApiEndpoint(`/api/summary/generate/${user.user_id}`),
        {
          method: 'POST'
        }
      )
      
      if (response.ok) {
        const result = await response.json()
        console.log('✅ Summary 생성 완료:', result)
        
        alert(`요약이 성공적으로 생성되었습니다!\n\n${result.summary}`)
        
      } else {
        const error = await response.json()
        console.error('Summary 생성 실패:', error)
        alert(error.detail || 'Summary 생성에 실패했습니다.')
      }
      
    } catch (error) {
      console.error('Summary 생성 오류:', error)
      alert('Summary 생성에 실패했습니다. 네트워크 연결을 확인해주세요.')
    } finally {
      setIsGeneratingSummary(false)
    }
  }

  return (
    <div className="app-container">
      <Header navLinks={NAVIGATION_LINKS.HOME} />

      {/* 이미지 생성 로딩 오버레이 */}
      {isGeneratingImage && (
        <div className="loading-overlay">
          <div className="loading-content">
            <div className="loading-spinner"></div>
            <p className="loading-text">이미지 생성중입니다</p>
          </div>
        </div>
      )}

      {/* 메인 콘텐츠 영역 */}
      <main className="main-content">
        {/* 왼쪽 패널 */}
        <div className="left-panel">
          <Link to="/activity-log" className="activity-log-button desktop-only">활동기록</Link>
          <div className="image-display-area">
            <div className="main-image-section">
              {mainImageUrl ? (
                <img src={mainImageUrl} alt="Main Display" className="main-image" />
              ) : (
                <div className="image-placeholder">
                  사진 입력시에 들어갈 곳
                </div>
              )}
            </div>
            
            {/* 썸네일 미리보기 영역 - 5개 슬롯 */}
            <div className="thumbnail-section">
              {imageSlots.map((slot) => (
                <div key={slot.slot_number} className="thumbnail-container">
                  {!slot.is_empty && slot.img_url ? (
                    <>
                      <img
                        src={slot.img_url}
                        alt={`슬롯 ${slot.slot_number}`}
                        className={`thumbnail ${slot.img_url === mainImageUrl ? 'active' : ''}`}
                        onClick={() => handleThumbnailClick(slot.img_url!)}
                      />
                      <button
                        className="delete-thumbnail-button"
                        onClick={(e) => handleDeleteImage(e, slot)}
                        aria-label="이미지 삭제"
                      >
                        ×
                      </button>
                    </>
                  ) : (
                    <button 
                      className="add-image-button" 
                      onClick={handleAddButtonClick}
                      title={`슬롯 ${slot.slot_number}`}
                    >
                      +
                    </button>
                  )}
                </div>
              ))}
              
              {/* AI 이미지 생성 버튼 */}
              <button 
                className="generate-ai-image-button"
                onClick={handleGenerateImage}
                disabled={isGeneratingImage}
                title="AI가 추억 이미지 생성"
              >
                {isGeneratingImage ? '⏳' : '📷'}
              </button>
            </div>
          </div>
          
          {/* 숨겨진 파일 input */}
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileChange}
            accept="image/*"
            multiple
            style={{ display: 'none' }}
          />
        </div>

        {/* 오른쪽 패널 - 채팅 */}
        <div className="right-panel">
          <div className="chat-content" ref={chatContentRef}>
            {messages.length === 0 ? (
              <div className="chat-placeholder">
                아직 대화가 없습니다.
                <br />
                메시지를 입력해주세요.
              </div>
            ) : (
              <div className="chat-messages">
                {messages.map((message) => (
                  <div key={message.id} className={`chat-message ${message.isAI ? 'ai-message' : 'user-message'}`}>
                    <div className="message-bubble">
                      <p className="message-text">{message.text}</p>
                      {message.isAI && (
                        <button 
                          className="speaker-button" 
                          aria-label="음성 재생"
                          onClick={() => handleSpeak(message.text)}
                        >
                          🔊
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          
          {/* Summary 생성 버튼 (채팅 영역 오른쪽 하단 고정) */}
          <button 
            className="generate-summary-button"
            onClick={handleGenerateSummary}
            disabled={isGeneratingSummary}
            title="대화 요약 생성"
          >
            {isGeneratingSummary ? '⏳' : '📝'}
          </button>
          
          <div className="chat-input-area">
            <input 
              ref={messageInputRef}
              type="text" 
              className="message-input" 
              placeholder="메시지를 입력하세요..."
              value={messageInput}
              onChange={(e) => setMessageInput(e.target.value)}
              onKeyPress={handleKeyPress}
            />
            <button 
              className={`voice-button ${isRecording ? 'recording' : ''}`}
              onClick={handleVoiceButtonClick}
              aria-label={isRecording ? '녹음 중지' : '음성 입력'}
            >
              {isRecording ? '⏹️' : '🎤'}
            </button>
            <button 
              className="send-button"
              onClick={handleSendMessage}
            >
              보내기
            </button>
          </div>
        </div>
      </main>
    </div>
  )
}

export default Home

