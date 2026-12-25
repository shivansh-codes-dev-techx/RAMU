import { useState, useEffect, useRef } from 'react'

function App() {
  const [health, setHealth] = useState({ status: 'loading...' })
  const [chatOpen, setChatOpen] = useState(false)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sessionId, setSessionId] = useState(() => {
    return localStorage.getItem('ramu_session_id') || ''
  })
  const [sessionToken, setSessionToken] = useState(
    () => localStorage.getItem('ramu_session_token') || ''
  )
  const [profileOpen, setProfileOpen] = useState(false)
  const [profileExists, setProfileExists] = useState(false)
  const [profile, setProfile] = useState({
    name: '', state: 'उत्तर प्रदेश', district: '', village: '', land_area: '',
    land_unit: 'acre', soil_type: '', irrigation_available: '', water_source: '',
    primary_crops: [], current_season: '', current_crops: [],
    previous_cropping_history: [], preferred_language: 'hi', preferences: {}, notes: ''
  })
  const [listening, setListening] = useState(false)
  const [voiceStatus, setVoiceStatus] = useState('')
  const [speaking, setSpeaking] = useState(false)
  const [speechPaused, setSpeechPaused] = useState(false)
  const [selectedImage, setSelectedImage] = useState(null)
  const [imagePreview, setImagePreview] = useState('')
  const [imageStatus, setImageStatus] = useState('')
  const [imageLoading, setImageLoading] = useState(false)
  const [voiceAutoPlay, setVoiceAutoPlay] = useState(
    () => localStorage.getItem('ramu_voice_autoplay') === 'true'
  )
  const recognitionRef = useRef(null)

  useEffect(() => {
    if (!sessionId || !sessionToken) {
      fetch('http://localhost:8000/api/v1/sessions', { method: 'POST' })
        .then(res => res.ok ? res.json() : null)
        .then(data => {
          if (data?.session_id && data?.session_token) {
            setSessionId(data.session_id)
            setSessionToken(data.session_token)
            localStorage.setItem('ramu_session_id', data.session_id)
            localStorage.setItem('ramu_session_token', data.session_token)
          }
        })
        .catch(() => {})
    }
  }, [])

  useEffect(() => {
    fetch('http://localhost:8000/health')
      .then(res => res.json())
      .then(data => setHealth(data))
      .catch(err => setHealth({ status: 'offline', error: err.message }))
  }, [])

  useEffect(() => {
    if (!sessionId || !sessionToken) return
    fetch(`http://localhost:8000/api/v1/profiles/${sessionId}`, {
      headers: { 'X-Session-Token': sessionToken },
    })
      .then(res => res.ok ? res.json() : null)
      .then(data => {
        if (data) {
          setProfile({
            ...data,
            land_area: data.land_area ?? '',
            primary_crops: data.primary_crops || [],
            current_crops: data.current_crops || [],
          })
          setProfileExists(true)
        }
      })
      .catch(() => {})
  }, [sessionId, sessionToken])

  useEffect(() => {
    localStorage.setItem('ramu_voice_autoplay', String(voiceAutoPlay))
  }, [voiceAutoPlay])

  useEffect(() => () => {
    recognitionRef.current?.abort()
    window.speechSynthesis?.cancel()
  }, [])

  const sanitizeForSpeech = (text) => String(text || '')
    .replace(/https?:\/\/\S+/gi, '')
    .replace(/(?:स्रोत|Source|References?|Citation)\s*:?.*/gi, '')
    .replace(/\s+/g, ' ')
    .trim()

  const formatSources = (sources, sourceMetadata) => {
    const metadata = Array.isArray(sourceMetadata) ? sourceMetadata : []
    if (metadata.length > 0) {
      return metadata.map((item) => {
        if (item.kind === 'rag') {
          return `RAG ज्ञान: ${item.name}${item.page ? `, पृष्ठ ${item.page}` : ''}`
        }
        if (item.kind === 'mandi_status_unknown') {
          return `मंडी बाहरी स्रोत: ${item.name}${item.date ? `, तिथि ${item.date}` : ''} (लाइव/कैश स्थिति उपलब्ध नहीं)`
        }
        if (item.kind === 'weather_status_unknown') {
          return `मौसम बाहरी स्रोत: ${item.name}${item.date ? `, समय ${item.date}` : ''} (लाइव/कैश स्थिति उपलब्ध नहीं)`
        }
        return item.name || 'उपलब्ध स्रोत'
      })
    }
    return (sources || []).map((source) => {
      if (typeof source === 'string') return source
      if (!source || typeof source !== 'object') return 'उपलब्ध स्रोत'
      const name = source.title || source.filename || source.document || source.name || source.source || 'उपलब्ध स्रोत'
      return source.page ? `${name}, पृष्ठ ${source.page}` : name
    })
  }

  const speakText = (text) => {
    if (!window.speechSynthesis) {
      setVoiceStatus('इस ब्राउज़र में आवाज़ आउटपुट उपलब्ध नहीं है।')
      return
    }
    const clean = sanitizeForSpeech(text)
    if (!clean) return
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(clean)
    const voices = window.speechSynthesis.getVoices()
    utterance.voice = voices.find(v => /^hi\b/i.test(v.lang)) ||
      voices.find(v => /hindi/i.test(v.name)) ||
      null
    utterance.lang = 'hi-IN'
    utterance.rate = 0.95
    utterance.onstart = () => { setSpeaking(true); setSpeechPaused(false); setVoiceStatus('बोल रहा है') }
    utterance.onend = () => { setSpeaking(false); setSpeechPaused(false); setVoiceStatus('') }
    utterance.onerror = () => { setSpeaking(false); setSpeechPaused(false); setVoiceStatus('आवाज़ चलाने में समस्या हुई।') }
    window.speechSynthesis.speak(utterance)
  }

  const pauseOrResumeSpeech = () => {
    if (!window.speechSynthesis) return
    if (window.speechSynthesis.paused) {
      window.speechSynthesis.resume()
      setSpeechPaused(false)
    } else {
      window.speechSynthesis.pause()
      setSpeechPaused(true)
    }
  }

  const stopSpeech = () => {
    window.speechSynthesis?.cancel()
    setSpeaking(false)
    setSpeechPaused(false)
  }

  const startListening = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      setVoiceStatus('इस ब्राउज़र में आवाज़ पहचान उपलब्ध नहीं है।')
      return
    }
    if (listening) {
      recognitionRef.current?.stop()
      return
    }
    const recognition = new SpeechRecognition()
    recognition.lang = 'hi-IN'
    recognition.continuous = false
    recognition.interimResults = true
    recognition.onstart = () => { setListening(true); setVoiceStatus('सुन रहा है…') }
    recognition.onresult = (event) => {
      let interim = ''
      let finalText = ''
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const transcript = event.results[i][0].transcript
        if (event.results[i].isFinal) finalText += transcript
        else interim += transcript
      }
      if (interim) setVoiceStatus(`सुन रहा है: ${interim}`)
      setInput(prev => {
        if (!finalText) return prev
        return `${prev}${prev ? ' ' : ''}${finalText}`.trim()
      })
    }
    recognition.onerror = (event) => {
      setListening(false)
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        setVoiceStatus('माइक्रोफ़ोन अनुमति नहीं मिली।')
      } else if (event.error === 'no-speech') {
        setVoiceStatus('आवाज़ नहीं सुनाई दी। फिर प्रयास करें।')
      } else {
        setVoiceStatus('आवाज़ पहचान में समस्या हुई।')
      }
    }
    recognition.onend = () => { setListening(false); setVoiceStatus(status => status === 'सुन रहा है…' ? 'सुनना बंद हुआ; पाठ जाँचें।' : status) }
    recognitionRef.current = recognition
    try {
      recognition.start()
    } catch {
      setListening(false)
      setVoiceStatus('माइक्रोफ़ोन शुरू नहीं हो सका।')
    }
  }

  const saveProfile = async () => {
    const payload = {
      ...profile,
      land_area: profile.land_area === '' ? null : Number(profile.land_area),
      primary_crops: Array.isArray(profile.primary_crops) ? profile.primary_crops : String(profile.primary_crops).split(',').map(v => v.trim()).filter(Boolean),
      current_crops: Array.isArray(profile.current_crops) ? profile.current_crops : String(profile.current_crops).split(',').map(v => v.trim()).filter(Boolean),
    }
    const method = profileExists ? 'PUT' : 'POST'
    const url = `http://localhost:8000/api/v1/profiles/${sessionId}`
    await fetch(url, {
      method,
      headers: {
        'Content-Type': 'application/json',
        'X-Session-Token': sessionToken,
      },
      body: JSON.stringify(payload),
    })
    setProfileExists(true)
  }

  const missingProfileFields = [
    ['district', 'जिला'], ['village', 'गाँव'], ['soil_type', 'मिट्टी का प्रकार'],
    ['irrigation_available', 'सिंचाई उपलब्धता'], ['primary_crops', 'मुख्य फसलें'],
  ].filter(([key]) => {
    const value = profile[key]
    return Array.isArray(value) ? value.length === 0 : !value
  })

  const sendMessage = async () => {
    if (!input.trim()) return
    const userMessage = { sender: 'user', text: input }
    setMessages(prev => [...prev, userMessage])
    setInput('')

    try {
      const response = await fetch('http://localhost:8000/api/v1/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Session-Token': sessionToken,
        },
        body: JSON.stringify({ message: input, session_id: sessionId })
      })
      const data = await response.json()

      if (data.session_id && !sessionId) {
        setSessionId(data.session_id)
        localStorage.setItem('ramu_session_id', data.session_id)
      }

      setMessages(prev => [...prev, {
        sender: 'ramu',
        text: data.response,
        sources: data.sources,
        source_metadata: data.source_metadata,
      }])
      if (voiceAutoPlay) speakText(data.response)
    } catch (err) {
      setMessages(prev => [...prev, { sender: 'ramu', text: 'क्षमा करें, तकनीकी समस्या के कारण उत्तर नहीं मिल सका।' }])
    }
  }

  const selectImage = (event) => {
    const file = event.target.files?.[0]
    if (!file) return
    const allowed = ['image/jpeg', 'image/png', 'image/webp']
    if (!allowed.includes(file.type)) {
      setImageStatus('केवल JPG, PNG या WEBP चित्र चुनें।')
      event.target.value = ''
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setImageStatus('चित्र 10 MB से छोटा होना चाहिए।')
      event.target.value = ''
      return
    }
    const preview = URL.createObjectURL(file)
    const probe = new Image()
    probe.onload = () => {
      if (probe.width < 32 || probe.height < 32 || probe.width > 8192 || probe.height > 8192) {
        URL.revokeObjectURL(preview)
        setImageStatus('चित्र का आकार अनुमत सीमा से बाहर है।')
        event.target.value = ''
        return
      }
      setSelectedImage(file)
      setImagePreview(preview)
      setImageStatus('')
    }
    probe.onerror = () => {
      URL.revokeObjectURL(preview)
      setImageStatus('वैध चित्र फ़ाइल नहीं खुली।')
    }
    probe.src = preview
  }

  const removeImage = () => {
    if (imagePreview) URL.revokeObjectURL(imagePreview)
    setSelectedImage(null)
    setImagePreview('')
    setImageStatus('')
  }

  const sendImage = async () => {
    if (!selectedImage) return
    setImageLoading(true)
    setImageStatus('चित्र का विश्लेषण हो रहा है…')
    const form = new FormData()
    form.append('file', selectedImage)
    form.append('session_id', sessionId)
    form.append('question', input)
    setMessages(prev => [...prev, { sender: 'user', text: input || 'छवि भेजी गई', image: imagePreview }])
    try {
      const response = await fetch('http://localhost:8000/api/v1/chat/image', {
        method: 'POST',
        headers: { 'X-Session-Token': sessionToken },
        body: form,
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'छवि विश्लेषण उपलब्ध नहीं है।')
      setMessages(prev => [...prev, {
        sender: 'ramu',
        text: data.response,
        sources: data.sources,
        source_metadata: data.source_metadata,
      }])
      setInput('')
      setSelectedImage(null)
      setImagePreview('')
      setImageStatus('')
    } catch (err) {
      setMessages(prev => [...prev, { sender: 'ramu', text: err.message || 'छवि विश्लेषण उपलब्ध नहीं है।' }])
    } finally {
      setImageLoading(false)
      setVoiceStatus('')
    }
  }

  return (
    <div className="min-h-screen w-full bg-gray-50">
      {/* Navigation */}
      <nav className="bg-ramu-dark text-white p-4 shadow-md">
        <div className="container mx-auto flex justify-between items-center">
          <h1 className="text-2xl font-bold">रामू (RAMU)</h1>
          <div className="flex gap-4">
            <button onClick={() => setProfileOpen(true)} className="text-sm underline">किसान प्रोफ़ाइल</button>
            <span className={`px-2 py-1 rounded text-xs ${health.status === 'ok' ? 'bg-green-600' : 'bg-red-600'}`}>
              Backend: {health.status}
            </span>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="container mx-auto mt-8 p-4">
        <div className="bg-white rounded-lg shadow-sm p-6 mb-8 border border-gray-200 border-l-8 border-l-ramu-accent">
          <h2 className="text-3xl font-bold text-ramu-dark mb-2">नमस्ते किसान भाई! 👋</h2>
          <p className="text-ramu-text text-lg">रामू (Rural Agricultural Mitra for Uttar Pradesh) में आपका स्वागत है।</p>
        </div>

        {/* Dashboard Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Card 1 */}
          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
            <div className="text-4xl mb-4">🌦️</div>
            <h3 className="text-xl font-semibold text-ramu-dark mb-2">मौसम और फसल</h3>
            <p className="text-ramu-text">आज के मौसम के अनुसार अपनी फसल की देखभाल करें।</p>
            <button className="mt-4 text-ramu-accent font-medium hover:underline">और जानें →</button>
          </div>

          {/* Card 2 */}
          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
            <div className="text-4xl mb-4">🧪</div>
            <h3 className="text-xl font-semibold text-ramu-dark mb-2">मिट्टी परीक्षण</h3>
            <p className="text-ramu-text">अपनी मिट्टी के स्वास्थ्य की जांच करें और सही खाद चुनें।</p>
            <button className="mt-4 text-ramu-accent font-medium hover:underline">और जानें →</button>
          </div>

          {/* Card 3 */}
          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
            <div className="text-4xl mb-4">🤖</div>
            <h3 className="text-xl font-semibold text-ramu-dark mb-2">एआई मित्र</h3>
            <p className="text-ramu-text">खेती से जुड़ा कोई भी सवाल पूछें।</p>
            <button
              onClick={() => setChatOpen(true)}
              className="mt-4 bg-ramu-accent text-white px-4 py-2 rounded-lg hover:bg-opacity-90">
              बात करें
            </button>
          </div>
        </div>
      </main>

      {/* Chat Modal */}
      {profileOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl w-full max-w-xl max-h-[90vh] overflow-y-auto p-6">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-xl font-bold">किसान प्रोफ़ाइल</h3>
              <button onClick={() => setProfileOpen(false)}>बंद करें</button>
            </div>
            {missingProfileFields.length > 0 && (
              <p className="text-sm text-amber-700 mb-3">अपूर्ण फ़ील्ड: {missingProfileFields.map(([, label]) => label).join(', ')}</p>
            )}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <input className="border p-2 rounded" placeholder="नाम" value={profile.name || ''} onChange={e => setProfile({...profile, name: e.target.value})} />
              <input className="border p-2 rounded" placeholder="राज्य" value={profile.state || ''} onChange={e => setProfile({...profile, state: e.target.value})} />
              <input className="border p-2 rounded" placeholder="जिला" value={profile.district || ''} onChange={e => setProfile({...profile, district: e.target.value})} />
              <input className="border p-2 rounded" placeholder="गाँव" value={profile.village || ''} onChange={e => setProfile({...profile, village: e.target.value})} />
              <input className="border p-2 rounded" type="number" placeholder="भूमि क्षेत्र" value={profile.land_area ?? ''} onChange={e => setProfile({...profile, land_area: e.target.value})} />
              <select className="border p-2 rounded" value={profile.land_unit || 'acre'} onChange={e => setProfile({...profile, land_unit: e.target.value})}>
                <option value="acre">acre</option><option value="hectare">hectare</option><option value="bigha">bigha</option>
              </select>
              <input className="border p-2 rounded" placeholder="मिट्टी का प्रकार" value={profile.soil_type || ''} onChange={e => setProfile({...profile, soil_type: e.target.value})} />
              <input className="border p-2 rounded" placeholder="सिंचाई उपलब्धता" value={profile.irrigation_available || ''} onChange={e => setProfile({...profile, irrigation_available: e.target.value})} />
              <input className="border p-2 rounded" placeholder="मुख्य फसलें (कॉमा से)" value={Array.isArray(profile.primary_crops) ? profile.primary_crops.join(', ') : ''} onChange={e => setProfile({...profile, primary_crops: e.target.value.split(',').map(v => v.trim()).filter(Boolean)})} />
              <input className="border p-2 rounded" placeholder="वर्तमान फसलें (कॉमा से)" value={Array.isArray(profile.current_crops) ? profile.current_crops.join(', ') : ''} onChange={e => setProfile({...profile, current_crops: e.target.value.split(',').map(v => v.trim()).filter(Boolean)})} />
            </div>
            <button onClick={saveProfile} className="mt-5 bg-ramu-accent text-white px-4 py-2 rounded-lg">सहेजें</button>
          </div>
        </div>
      )}
      {chatOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl w-full max-w-lg h-[600px] flex flex-col shadow-2xl">
            <div className="p-4 border-b flex justify-between items-center">
              <h3 className="text-xl font-bold">रामू एआई मित्र</h3>
              <button onClick={() => setChatOpen(false)} className="text-gray-500 hover:text-black">बंद करें</button>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {messages.map((msg, i) => (
                <div key={i} className={`p-3 rounded-lg ${msg.sender === 'user' ? 'bg-blue-100 ml-auto max-w-[80%]' : 'bg-gray-100 mr-auto max-w-[80%]'}`}>
                  {msg.image && <img src={msg.image} alt="किसान द्वारा भेजा गया फसल चित्र" className="max-h-48 rounded mb-2" />}
                  {msg.text}
                  {msg.sender === 'ramu' && (
                    <button
                      type="button"
                      onClick={() => speakText(msg.text)}
                      className="block mt-2 text-xs text-ramu-accent underline"
                      aria-label="RAMU जवाब सुनें"
                    >
                      🔊 सुनें
                    </button>
                  )}
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="text-xs text-gray-500 mt-2 italic">
                      स्रोत: {formatSources(msg.sources, msg.source_metadata).join(' | ')}
                    </div>
                  )}
                </div>
              ))}
            </div>
            {imagePreview && (
              <div className="px-4 pb-2 flex items-center gap-3">
                <img src={imagePreview} alt="चयनित फसल चित्र preview" className="h-16 w-16 object-cover rounded" />
                <button type="button" onClick={removeImage} className="text-xs underline">हटाएँ/बदलें</button>
                <button
                  type="button"
                  disabled={imageLoading}
                  onClick={sendImage}
                  className="text-xs bg-ramu-accent text-white px-3 py-1 rounded disabled:opacity-60"
                >
                  {imageLoading ? 'विश्लेषण…' : 'चित्र भेजें'}
                </button>
              </div>
            )}
            <div className="px-4 pb-1 text-xs text-red-600">{imageStatus}</div>
            <div className="px-4 pb-2 text-xs text-gray-600 min-h-5" aria-live="polite">{voiceStatus}</div>
            {speaking && (
              <div className="px-4 pb-2 flex gap-2">
                <button type="button" onClick={pauseOrResumeSpeech} className="text-xs border rounded px-2 py-1">
                  {speechPaused ? 'जारी रखें' : 'रोकें'}
                </button>
                <button type="button" onClick={stopSpeech} className="text-xs border rounded px-2 py-1">बंद करें</button>
              </div>
            )}
            <div className="p-4 border-t flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
                className="flex-1 border rounded-lg p-2"
                placeholder="अपना सवाल पूछें..."
              />
              <button
                type="button"
                onClick={startListening}
                className={`px-3 rounded-lg text-white ${listening ? 'bg-red-600' : 'bg-ramu-dark'}`}
                aria-pressed={listening}
                title={listening ? 'रिकॉर्डिंग बंद करें' : 'बोलकर लिखें'}
              >
                {listening ? '■' : '🎤'}
              </button>
              <label className="px-3 py-2 rounded-lg bg-gray-200 cursor-pointer" title="फसल चित्र जोड़ें">
                <span>🖼️</span>
                <input type="file" accept="image/jpeg,image/png,image/webp" onChange={selectImage} className="hidden" />
              </label>
              <button onClick={sendMessage} className="bg-ramu-accent text-white px-4 py-2 rounded-lg">भेजें</button>
            </div>
            <label className="px-4 pb-3 text-xs flex items-center gap-2">
              <input
                type="checkbox"
                checked={voiceAutoPlay}
                onChange={(e) => setVoiceAutoPlay(e.target.checked)}
              />
              जवाब अपने आप सुनाएँ (वैकल्पिक)
            </label>
          </div>
        </div>
      )}
    </div>
  )
}

export default App
