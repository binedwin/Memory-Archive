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

const dummyMessages: ChatMessage[] = [
  { id: 1, text: '안녕하세요! 오늘 기분이 어떠신가요?', isAI: true },
  { id: 2, text: '네, 오늘도 좋은 하루예요.', isAI: false },
  { id: 3, text: '이 사진을 보니 좋은 추억이 떠오르시나요?', isAI: true },
  { id: 4, text: '아, 이 사진... 아주 오래전에 찍은 사진이네요. 그때가 정말 좋았었어요.', isAI: false },
  { id: 5, text: '이 장소에 대해 더 자세히 말씀해 주실 수 있나요?', isAI: true },
  { id: 6, text: '우리 고향 근처 공원이에요. 어릴 때 친구들과 자주 놀던 곳이죠.', isAI: false },
  { id: 7, text: '그때 함께 있던 분들에 대해 기억나시나요?', isAI: true },
  { id: 8, text: '네, 초등학교 친구들이에요. 지금은 연락이 잘 안 되지만 그때 정말 즐거웠어요.', isAI: false },
  { id: 9, text: '어떤 날씨였는지 기억하시나요?', isAI: true },
  { id: 10, text: '봄날이었어요. 따뜻하고 햇살이 좋았던 날이었죠.', isAI: false },
  { id: 11, text: '이 사진을 찍을 때 어떤 기분이셨나요?', isAI: true },
  { id: 12, text: '정말 행복했어요. 친구들과 웃고 떠들며 놀던 기억이 생생해요.', isAI: false },
  { id: 13, text: '이 장소에서 했던 활동들을 떠올려 보시면 어떨까요?', isAI: true },
  { id: 14, text: '공기놀이, 고무줄놀이, 그리고 숨바꼭질을 했었어요. 시간 가는 줄 몰랐죠.', isAI: false },
]

function Home() {
  const navigate = useNavigate()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const chatContentRef = useRef<HTMLDivElement>(null)
  const messageInputRef = useRef<HTMLInputElement>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  
  const [uploadedImages, setUploadedImages] = useState<ImageData[]>([])
  const [mainImageUrl, setMainImageUrl] = useState<string | null>(null)
  const [messages] = useState<ChatMessage[]>(dummyMessages)
  const [isRecording, setIsRecording] = useState(false)
  const [messageInput, setMessageInput] = useState('')

  // 로그인 체크
  useEffect(() => {
    const user = localStorage.getItem('user')
    if (!user) {
      navigate('/login', { replace: true, state: { from: '/' } })
    }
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

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files
    if (files && files.length > 0) {
      const newImages: ImageData[] = []
      Array.from(files).forEach(file => {
        newImages.push({
          url: URL.createObjectURL(file),
          file: file,
        })
      })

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
                대화내용
                <br />
                (스크롤 시에 채팅창만 스크롤 되게)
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
            />
            <button 
              className={`voice-button ${isRecording ? 'recording' : ''}`}
              onClick={handleVoiceButtonClick}
              aria-label={isRecording ? '녹음 중지' : '음성 입력'}
            >
              {isRecording ? '⏹️' : '🎤'}
            </button>
            <button className="send-button">보내기</button>
          </div>
        </div>
      </main>
    </div>
  )
}

export default Home

