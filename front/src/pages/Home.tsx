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

// 더미 데이터는 데이터베이스에서 불러오므로 더 이상 사용하지 않음
// const dummyMessages: ChatMessage[] = []

function Home() {
  const navigate = useNavigate()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const chatContentRef = useRef<HTMLDivElement>(null)
  const messageInputRef = useRef<HTMLInputElement>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  
  const [uploadedImages, setUploadedImages] = useState<ImageData[]>([])
  const [mainImageUrl, setMainImageUrl] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isRecording, setIsRecording] = useState(false)
  const [messageInput, setMessageInput] = useState('')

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
    
    // 생성된 이미지 불러오기
    const loadGeneratedImages = async () => {
      try {
        const response = await fetch(getApiEndpoint(`/api/generated-images/list/${userData.user_id}?limit=10`))
        
        if (response.ok) {
          const result = await response.json()
          
          if (result.success && result.images && result.images.length > 0) {
            console.log(`생성된 이미지 ${result.count}개 로드됨`)
            
            // 생성된 이미지를 ImageData 형식으로 변환
            const generatedImages: ImageData[] = result.images.map((img: any) => ({
              url: getApiEndpoint(`/api/generated-images/${img.filename}`),
              file: null, // 생성된 이미지는 파일 객체가 없음
              isGenerated: true // 생성된 이미지 표시
            }))
            
            // 기존 업로드 이미지에 추가
            setUploadedImages(prevImages => [...generatedImages, ...prevImages])
            
            // 첫 이미지를 메인 이미지로 설정
            if (generatedImages.length > 0 && !mainImageUrl) {
              setMainImageUrl(generatedImages[0].url)
            }
          }
        }
      } catch (error) {
        console.error('생성된 이미지 불러오기 오류:', error)
      }
    }
    
    loadChatHistory()
    loadGeneratedImages()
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
    fileInputRef.current?.click()
  }

  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files
    if (files && files.length > 0) {
      const newImages: ImageData[] = []
      
      // 각 파일 처리
      for (const file of Array.from(files)) {
        const imageUrl = URL.createObjectURL(file)
        newImages.push({
          url: imageUrl,
          file: file,
        })
        
        // 백엔드로 이미지 업로드 및 Vision AI 분석
        try {
          console.log(`이미지 업로드 중: ${file.name}`)
          
          const formData = new FormData()
          formData.append('image', file)
          
          const response = await fetch(getApiEndpoint('/api/vision/analyze'), {
            method: 'POST',
            body: formData
          })
          
          if (response.ok) {
            const result = await response.json()
            console.log('Vision AI 분석 결과:', result)
            
            // 분석 결과를 사용자에게 표시 (선택적)
            if (result.success && result.result) {
              const analysis = result.result.vision_analysis
              console.log('✅ 분석 완료:')
              console.log('- 객체:', analysis.raw_objects)
              console.log('- 시대/스타일:', analysis.era_style)
              console.log('- 감성:', analysis.emotion_vibe)
              console.log('- 캡션:', analysis.descriptive_caption)
              
              // TODO: 분석 결과를 UI에 표시하거나 채팅에 활용
              alert(`이미지 분석 완료!\n\n캡션: ${analysis.descriptive_caption}`)
            }
          } else {
            const error = await response.json()
            console.error('이미지 분석 실패:', error)
            alert(`이미지 분석 실패: ${error.detail || '알 수 없는 오류'}`)
          }
        } catch (error) {
          console.error('이미지 업로드 오류:', error)
          alert('이미지 업로드에 실패했습니다. 네트워크 연결을 확인해주세요.')
        }
      }

      setUploadedImages(prevImages => [...prevImages, ...newImages])
      
      // 첫 이미지 업로드 시, mainImageUrl을 설정
      if (!mainImageUrl && newImages.length > 0) {
        setMainImageUrl(newImages[0].url)
      }
    }
    // 같은 파일을 다시 선택할 수 있도록 초기화
    if (event.target) {
      event.target.value = ''
    }
  }

  const handleThumbnailClick = (imageUrl: string) => {
    setMainImageUrl(imageUrl)
  }

  const handleDeleteImage = (event: React.MouseEvent, imageUrlToDelete: string) => {
    // 썸네일 클릭 이벤트가 발생하지 않도록 전파 중지
    event.stopPropagation()
    
    // 이미지 삭제
    const remainingImages = uploadedImages.filter(image => image.url !== imageUrlToDelete)
    setUploadedImages(remainingImages)
    
    // 삭제된 이미지의 메모리 해제
    URL.revokeObjectURL(imageUrlToDelete)
    
    // 삭제된 이미지가 현재 메인 이미지였다면
    if (mainImageUrl === imageUrlToDelete) {
      if (remainingImages.length > 0) {
        // 남은 이미지 중 첫 번째를 메인 이미지로 설정
        setMainImageUrl(remainingImages[0].url)
      } else {
        // 남은 이미지가 없으면 null
        setMainImageUrl(null)
      }
    }
  }

  return (
    <div className="app-container">
      <Header navLinks={NAVIGATION_LINKS.HOME} />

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
            
            {/* 썸네일 미리보기 영역 */}
            <div className="thumbnail-section">
              {uploadedImages.map((image, index) => (
                <div key={index} className="thumbnail-container">
                  <img
                    src={image.url}
                    alt={`Thumbnail ${index + 1}`}
                    className={`thumbnail ${image.url === mainImageUrl ? 'active' : ''}`}
                    onClick={() => handleThumbnailClick(image.url)}
                  />
                  <button
                    className="delete-thumbnail-button"
                    onClick={(e) => handleDeleteImage(e, image.url)}
                    aria-label="이미지 삭제"
                  >
                    ×
                  </button>
                </div>
              ))}
              <button className="add-image-button" onClick={handleAddButtonClick}>
                +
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

