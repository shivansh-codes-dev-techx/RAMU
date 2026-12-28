import { useState, useEffect, useRef } from 'react'
import {
  RamuEmblemIcon,
  MicIcon,
  StopIcon,
  CameraIcon,
  SendIcon,
  SpeakerIcon,
  PauseIcon,
  PlayIcon,
  WeatherIcon,
  WheatIcon,
  LeafAlertIcon,
  MandiIcon,
  SoilSproutIcon,
  FarmerIcon,
  HomeIcon,
  ChatIcon,
  CloseIcon,
  CheckIcon,
  LocationIcon,
  BookIcon,
} from './components/Icons'
import {
  WeatherLandingPage,
  CropPlanningLandingPage,
  CropHealthLandingPage,
  MandiLandingPage,
  SoilLandingPage,
  ResidueManagementPage,
  MarketplacePage,
} from './components/FeaturePages'
import { InChatCamera } from './components/InChatCamera'
import {
  buildChatRequest,
  buildSessionRequest,
  getRecoverableAuthFailure,
  waitForChatSession,
} from './sessionAuth'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const UP_STATE = 'उत्तर प्रदेश'
const SOIL_OPTIONS = ['दोमट मिट्टी', 'बलुई मिट्टी', 'चिकनी मिट्टी', 'काली मिट्टी', 'लाल मिट्टी', 'जलोढ़ मिट्टी', 'अन्य / पता नहीं']
const IRRIGATION_OPTIONS = ['वर्षा आधारित', 'नहर', 'ट्यूबवेल', 'बोरवेल', 'कुआँ', 'ड्रिप सिंचाई', 'स्प्रिंकलर', 'अन्य']
const CROP_OPTIONS = ['गेहूँ', 'धान', 'गन्ना', 'आलू', 'सरसों', 'मक्का', 'दलहन', 'सब्जियाँ', 'चना']

const SOIL_TYPES = ['दोमट', 'बलुई दोमट', 'चिकनी', 'काली', 'ऊसर']

const COMMON_CROPS = ['गेहूँ', 'धान', 'आलू', 'सरसों', 'गन्ना', 'चना', 'मक्का']

const QUICK_QUESTIONS = [
  { id: 'wheat_irr', label: '🌾 गेहूँ की पहली सिंचाई कब करें?', query: 'गेहूँ की पहली सिंचाई कब करनी चाहिए?' },
  { id: 'weather', label: '🌦️ आज का मौसम कैसा रहेगा?', query: 'आज का मौसम कैसा रहेगा?' },
  { id: 'mandi', label: '⚖️ गेहूँ का मंडी भाव क्या है?', query: 'गेहूँ का मंडी भाव बताएं' },
  { id: 'disease', label: '🐛 पत्तियाँ पीली पड़ रही हैं', query: 'गेहूँ की पत्तियाँ पीली पड़ रही हैं, क्या कारण हो सकते हैं?' },
  { id: 'soil', label: '🌱 पराली और मिट्टी की देखभाल', query: 'गेहूँ और धान के अवशेष प्रबंधन व मिट्टी स्वास्थ्य के उपाय बताएं' },
]

const readableApiError = (data, fallback = 'कृपया फिर कोशिश करें।') => {
  const detail = data?.detail
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail)) {
    const messages = detail
      .map(item => typeof item === 'string' ? item : item?.msg)
      .filter(Boolean)
    if (messages.length) return messages.join(' ')
  }
  if (detail && typeof detail === 'object' && typeof detail.msg === 'string') return detail.msg
  return fallback
}

function RamuAboutPresentation({ onClose }) {
  const steps = [
    ['01', 'आप सवाल पूछते हैं', 'टाइप करके, बोलकर या फसल की फोटो भेजकर।', '✦'],
    ['02', 'RAMU सवाल समझता है', 'आपके सवाल और उपलब्ध किसान संदर्भ को सुरक्षित तरीके से तैयार करता है।', '⌁'],
    ['03', 'Gemini जवाब बनाता है', 'कृषि सवाल के लिए सरल और उपयोगी उत्तर तैयार होता है।', '✺'],
    ['04', 'जवाब आपके सामने आता है', 'हिंदी में पढ़ें, सुनें और जरूरत हो तो फिर से पूछें।', '↗'],
  ]

  return (
    <div className="ramu-about-backdrop fixed inset-0 z-[80] flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-labelledby="ramu-about-title">
      <div className="ramu-about-modal w-full max-w-4xl max-h-[92vh] overflow-y-auto rounded-3xl bg-white shadow-2xl">
        <div className="ramu-about-hero relative overflow-hidden rounded-t-3xl bg-ramu-dark px-6 py-7 text-white sm:px-10 sm:py-9">
          <button type="button" onClick={onClose} className="absolute right-4 top-4 flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl bg-white/15 text-xl hover:bg-white/25" aria-label="प्रस्तुति बंद करें">×</button>
          <div className="relative z-10 max-w-2xl">
            <div className="mb-4 flex items-center gap-3">
              <div className="ramu-about-r-mark">R</div>
              <span className="rounded-full border border-amber-300/40 bg-amber-300/15 px-3 py-1 text-xs font-bold text-amber-200">RAMU · किसान मित्र</span>
            </div>
            <p className="text-sm font-bold tracking-wide text-emerald-200">Regional Agricultural Mitra for You</p>
            <h2 id="ramu-about-title" className="mt-2 text-3xl font-extrabold sm:text-4xl">RAMU कैसे काम करता है?</h2>
            <p className="mt-3 max-w-xl text-sm leading-7 text-emerald-50 sm:text-base">आपका सवाल खेत से निकलकर सरल, समझने योग्य कृषि सहायता में बदलता है।</p>
          </div>
        </div>
        <div className="p-5 sm:p-8">
          <div className="ramu-workflow-grid">
            {steps.map(([number, title, description, symbol], index) => (
              <div className="ramu-workflow-step" style={{ '--step-delay': `${index * 120}ms` }} key={number}>
                <div className="ramu-workflow-symbol" aria-hidden="true">{symbol}</div>
                <span className="text-xs font-extrabold tracking-widest text-ramu-accent">{number}</span>
                <h3 className="mt-1 text-lg font-extrabold text-ramu-dark">{title}</h3>
                <p className="mt-1 text-sm leading-6 text-gray-600">{description}</p>
              </div>
            ))}
          </div>
          <div className="mt-6 rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4 sm:p-5">
            <h3 className="text-lg font-extrabold text-ramu-dark">RAMU के AI एजेंट</h3>
            <p className="mt-1 text-sm text-gray-600">ये एजेंट अपने-अपने कृषि modules के अंदर काम करते हैं। यहाँ केवल उनका उपयोग बताया गया है।</p>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
              {[
                ['🌾', 'Crop Planning Agent', 'फसल योजना, बुवाई का समय और उपयुक्त किस्म की जानकारी।'],
                ['🌦️', 'Weather & Water Agent', 'मौसम, वर्षा और फसल की अवस्था के आधार पर सिंचाई सलाह।'],
                ['♻️', 'Sustainable Farming Agent', 'पराली प्रबंधन, compost और residue को उपयोगी संसाधन बनाने के विकल्प।'],
              ].map(([icon, title, description]) => (
                <div key={title} className="rounded-xl border border-emerald-200 bg-white px-3 py-3">
                  <div className="text-xl" aria-hidden="true">{icon}</div>
                  <h4 className="mt-1 text-sm font-extrabold text-ramu-dark">{title}</h4>
                  <p className="mt-1 text-xs leading-5 text-gray-600">{description}</p>
                </div>
              ))}
            </div>
          </div>
          <div className="mt-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 sm:p-5">
            <div className="flex items-start gap-3">
              <span className="text-2xl" aria-hidden="true">🌾</span>
              <div>
                <h3 className="font-extrabold text-amber-950">हमारा खास फोकस: पराली प्रबंधन</h3>
                <p className="mt-1 text-sm leading-6 text-amber-900">RAMU किसानों को अवशेष जलाने के बजाय खेत में उपयोग, कम्पोस्ट और सुरक्षित संसाधन विकल्प समझने में मदद करता है।</p>
              </div>
            </div>
          </div>
          <button type="button" onClick={onClose} className="mt-6 w-full rounded-2xl bg-ramu-accent px-5 py-3.5 font-extrabold text-white transition hover:bg-ramu-dark">RAMU आज़माएँ →</button>
        </div>
      </div>
    </div>
  )
}

function App() {
  const [authState, setAuthState] = useState('loading')
  const [authMode, setAuthMode] = useState('login')
  const [authError, setAuthError] = useState('')
  const [authBusy, setAuthBusy] = useState(false)
  const [authForm, setAuthForm] = useState({ name: '', mobile_number: '', pin: '', confirm_pin: '', state: UP_STATE, district: '', village: '', land_area: '', land_unit: 'एकड़', soil_type: '', irrigation_available: [], primary_crops: [], current_crops: '', sowing_date: '' })
  const [showAbout, setShowAbout] = useState(false)
  const [districtOptions, setDistrictOptions] = useState([])
  const [districtSearch, setDistrictSearch] = useState('')
  const [account, setAccount] = useState(null)
  const [recoveryCode, setRecoveryCode] = useState('')
  const [activePage, setActivePage] = useState('home')
  const [chatOpen, setChatOpen] = useState(false)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [historyState, setHistoryState] = useState(
    () => (localStorage.getItem('ramu_session_id') ? 'loading' : 'idle')
  ) // idle | loading | error
  const [historyRetry, setHistoryRetry] = useState(0)
  const [sessionId, setSessionId] = useState(() => localStorage.getItem('ramu_session_id') || '')
  const [sessionToken, setSessionToken] = useState(() => localStorage.getItem('ramu_session_token') || '')
  const [profileOpen, setProfileOpen] = useState(false)
  const [profileSaving, setProfileSaving] = useState(false)
  const [profileFeedback, setProfileFeedback] = useState('')
  const [profile, setProfile] = useState({
    name: '', state: UP_STATE, district: '', village: '', land_area: '',
    land_unit: 'bigha', soil_type: '', irrigation_available: '', water_source: '',
    primary_crops: [], current_season: '', current_crops: [],
    previous_cropping_history: [], preferred_language: 'hi', preferences: {}, notes: '',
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
  const [voiceModeActive, setVoiceModeActive] = useState(false)
  const [cameraOpen, setCameraOpen] = useState(false)
  const [cameraSuggested, setCameraSuggested] = useState(false)
  const [showDistrictBar, setShowDistrictBar] = useState(false)
  const [districtOpen, setDistrictOpen] = useState(false)
  const [profileDistrictOpen, setProfileDistrictOpen] = useState(false)
  const [profileDistrictSearch, setProfileDistrictSearch] = useState('')

  const districtNames = districtOptions.map(option => option.name)
  const filteredDistrictOptions = districtOptions.filter(option => {
    const query = districtSearch.trim().toLocaleLowerCase('hi')
    return !query || `${option.name} ${option.english_name}`.toLocaleLowerCase('hi').includes(query)
  })
  const filteredProfileDistrictOptions = districtOptions.filter(option => {
    const query = profileDistrictSearch.trim().toLocaleLowerCase('hi')
    return !query || `${option.name} ${option.english_name}`.toLocaleLowerCase('hi').includes(query)
  })

  const recognitionRef = useRef(null)
  const fileInputRef = useRef(null)
  const messagesEndRef = useRef(null)
  const voiceModeRef = useRef(false)
  const cameraOpenRef = useRef(false)
  const isSubmittingRef = useRef(false)
  const historyRestoredRef = useRef('')
  const resumeTimerRef = useRef(null)
  const districtSelectorRef = useRef(null)
  const districtSearchRef = useRef(null)
  const profileDistrictSelectorRef = useRef(null)
  const profileDistrictSearchRef = useRef(null)
  const sessionIdRef = useRef(sessionId)
  const sessionTokenRef = useRef(sessionToken)
  const csrfTokenRef = useRef('')
  const sessionInitRef = useRef(null)

  const createSession = (accountSession = false) => {
    if (sessionInitRef.current) return sessionInitRef.current
    const request = buildSessionRequest(API_BASE)
    const pending = fetch(request.url, request.options)
      .then(res => (res.ok ? res.json() : null))
      .then(data => {
        if (data?.session_id && data?.session_token) {
          historyRestoredRef.current = data.session_id // brand-new session: nothing to restore
          sessionIdRef.current = data.session_id
          setSessionId(data.session_id)
          localStorage.setItem('ramu_session_id', data.session_id)
          if (accountSession) {
            // Account ownership remains in the HTTP-only ramu_auth cookie.
            // Keep the chat token in memory only as a recovery fallback.
            sessionTokenRef.current = data.session_token
            setSessionToken(data.session_token)
            localStorage.removeItem('ramu_session_token')
          } else {
            sessionTokenRef.current = data.session_token
            setSessionToken(data.session_token)
            localStorage.setItem('ramu_session_token', data.session_token)
          }
          return { sessionId: data.session_id, sessionToken: data.session_token }
        }
        return null
      })
      .catch(() => null)
    sessionInitRef.current = pending
    pending.then(() => {
      if (sessionInitRef.current === pending) sessionInitRef.current = null
    })
    return pending
  }

  const ensureChatSession = () => waitForChatSession({
    currentSession: {
      sessionId: sessionIdRef.current,
      sessionToken: sessionTokenRef.current,
    },
    pendingSession: sessionInitRef.current,
    createSession: () => createSession(authState === 'authenticated'),
  })

  const csrfToken = () => csrfTokenRef.current || document.cookie.split('; ').find(v => v.startsWith('ramu_csrf='))?.split('=')[1] || ''

  const applySavedProfile = saved => {
    if (!saved) return
    setProfile(prev => ({
      ...prev,
      ...saved,
      state: saved.state || prev.state || UP_STATE,
      land_area: saved.land_area ?? prev.land_area ?? '',
      land_unit: saved.land_unit || prev.land_unit || 'bigha',
      primary_crops: Array.isArray(saved.primary_crops) ? saved.primary_crops : (prev.primary_crops || []),
      current_crops: Array.isArray(saved.current_crops) ? saved.current_crops : (prev.current_crops || []),
    }))
  }

  const refreshAuthenticatedProfile = async () => {
    const response = await fetch(`${API_BASE}/api/v1/profile`, { credentials: 'include' })
    if (!response.ok) throw new Error('profile unavailable')
    const saved = await response.json()
    applySavedProfile(saved)
    return saved
  }

  const restoreAuthenticatedUser = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/v1/auth/me`, { credentials: 'include' })
      if (!response.ok) {
        const csrfCookiePresent = document.cookie.split('; ').some(value => value.startsWith('ramu_csrf='))
        if ((response.status === 401 || response.status === 403) && csrfCookiePresent) {
          setAuthError('लॉगिन सत्र समाप्त हो गया है। कृपया फिर से लॉगिन करें।')
        }
        throw new Error('unauthenticated')
      }
      const data = await response.json()
      const csrfResponse = await fetch(`${API_BASE}/api/v1/auth/csrf`, { credentials: 'include' })
      if (csrfResponse.ok) {
        const csrfData = await csrfResponse.json()
        csrfTokenRef.current = csrfData.csrf_token || ''
      }
      setAccount(data.account)
      await refreshAuthenticatedProfile()
      setAuthState('authenticated')
      return data.account
    } catch {
      setAuthState('unauthenticated')
      return null
    }
  }

  useEffect(() => { restoreAuthenticatedUser() }, [])

  useEffect(() => {
    fetch(`${API_BASE}/api/v1/locations/districts`)
      .then(response => (response.ok ? response.json() : Promise.reject(new Error('districts unavailable'))))
      .then(data => setDistrictOptions(Array.isArray(data.districts) ? data.districts : []))
      .catch(() => setDistrictOptions([]))
  }, [])

  useEffect(() => {
    if (!districtOpen) return undefined
    const closeOnOutsideClick = event => {
      if (!districtSelectorRef.current?.contains(event.target)) setDistrictOpen(false)
    }
    const closeOnEscape = event => {
      if (event.key === 'Escape') setDistrictOpen(false)
    }
    document.addEventListener('mousedown', closeOnOutsideClick)
    document.addEventListener('keydown', closeOnEscape)
    requestAnimationFrame(() => districtSearchRef.current?.focus())
    return () => {
      document.removeEventListener('mousedown', closeOnOutsideClick)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [districtOpen])

  useEffect(() => {
    if (!profileDistrictOpen) return undefined
    const closeOnOutsideClick = event => {
      if (!profileDistrictSelectorRef.current?.contains(event.target)) setProfileDistrictOpen(false)
    }
    const closeOnEscape = event => {
      if (event.key === 'Escape') setProfileDistrictOpen(false)
    }
    document.addEventListener('mousedown', closeOnOutsideClick)
    document.addEventListener('keydown', closeOnEscape)
    requestAnimationFrame(() => profileDistrictSearchRef.current?.focus())
    return () => {
      document.removeEventListener('mousedown', closeOnOutsideClick)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [profileDistrictOpen])

  const submitAuth = async (event) => {
    event.preventDefault()
    setAuthError('')
    let authEstablished = false
    if (authForm.mobile_number.replace(/\D/g, '').length < 10) return setAuthError('कृपया सही 10 अंकों का मोबाइल नंबर भरें।')
    if (!/^\d{6}$/.test(authForm.pin)) return setAuthError('PIN 6 अंकों का होना चाहिए।')
    if (authMode === 'register' && authForm.pin !== authForm.confirm_pin) return setAuthError('दोनों PIN एक जैसे होने चाहिए।')
    setAuthBusy(true)
    try {
      const endpoint = authMode === 'register' ? '/api/v1/auth/register' : '/api/v1/auth/login'
      const payload = authMode === 'register'
        ? { name: authForm.name, mobile_number: authForm.mobile_number, pin: authForm.pin, confirm_pin: authForm.confirm_pin }
        : { mobile_number: authForm.mobile_number, pin: authForm.pin }
      if (authMode === 'register' && !authForm.name.trim()) throw new Error('कृपया अपना नाम भरें।')
      const response = await fetch(`${API_BASE}${endpoint}`, { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(readableApiError(data, 'लॉगिन नहीं हो पाया।'))
      csrfTokenRef.current = data.csrf_token || ''
      setAccount(data.account)
      authEstablished = true
      if (data.recovery_code) setRecoveryCode(data.recovery_code)
      setAuthState('authenticated')
      await createSession(true)
      if (authMode === 'register') {
        const profilePayload = { name: authForm.name, state: UP_STATE, district: authForm.district || null, village: authForm.village || null, land_area: authForm.land_area ? Number(authForm.land_area) : null, land_unit: authForm.land_unit, soil_type: authForm.soil_type || null, irrigation_available: authForm.irrigation_available.join(', '), primary_crops: authForm.primary_crops, current_crops: authForm.current_crops.split(',').map(v => v.trim()).filter(Boolean), preferred_language: 'hi' }
        const profileResponse = await fetch(`${API_BASE}/api/v1/profile`, { method: 'PUT', credentials: 'include', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrfToken() }, body: JSON.stringify(profilePayload) })
        if (!profileResponse.ok) {
          const profileError = await profileResponse.json().catch(() => ({}))
          throw new Error(readableApiError(profileError, 'खेत की जानकारी सुरक्षित नहीं हो सकी। कृपया फिर लॉगिन करके प्रोफ़ाइल पूरा करें।'))
        }
        const savedProfile = await profileResponse.json()
        setProfile(prev => ({ ...prev, ...savedProfile, land_area: savedProfile.land_area ?? '', primary_crops: savedProfile.primary_crops || [], current_crops: savedProfile.current_crops || [] }))
      }
    } catch (error) {
      const message = error.message || 'कृपया फिर कोशिश करें।'
      setAuthError(message)
      // The account cookie may already be valid even if the optional profile
      // save or chat-session setup failed. Keep the farmer logged in so they
      // can continue to the dashboard and complete the profile from मेरा खेत.
      if (!authEstablished) setAuthState('unauthenticated')
      else setProfileFeedback(message)
    } finally { setAuthBusy(false) }
  }

  const logout = async () => {
    await fetch(`${API_BASE}/api/v1/auth/logout`, { method: 'POST', credentials: 'include', headers: { 'X-CSRF-Token': csrfToken() } }).catch(() => {})
    localStorage.removeItem('ramu_session_id'); localStorage.removeItem('ramu_session_token')
    sessionIdRef.current = ''; sessionTokenRef.current = ''
    csrfTokenRef.current = ''
    setSessionId(''); setSessionToken(''); setAccount(null); setMessages([]); setAuthState('unauthenticated')
  }

  useEffect(() => {
    if (authState === 'authenticated' && !sessionId) createSession(true)
  }, [authState])

  // Restore the stored conversation once per session (reload / revisit).
  useEffect(() => {
    if (!sessionId || (authState !== 'authenticated' && !sessionToken) || historyRestoredRef.current === sessionId) return
    historyRestoredRef.current = sessionId
    setHistoryState('loading')
    fetch(`${API_BASE}/api/v1/chat/history/${sessionId}`, {
      credentials: 'include',
      ...(sessionToken ? { headers: { 'X-Session-Token': sessionToken } } : {}),
    })
      .then(res => {
        if (res.status === 401 || res.status === 403) {
          // A chat-history session can expire or lose ownership independently
          // of the account cookie. Keep the farmer logged in and replace only
          // the chat session instead of sending them back to the login screen.
          localStorage.removeItem('ramu_session_id')
          localStorage.removeItem('ramu_session_token')
          historyRestoredRef.current = ''
          sessionIdRef.current = ''
          sessionTokenRef.current = ''
          setSessionId('')
          setSessionToken('')
          setMessages([])
          setHistoryState('idle')
          if (authState === 'authenticated') {
            createSession(true)
          } else {
            createSession(false)
          }
          return null
        }
        if (!res.ok) throw new Error('history_failed')
        return res.json()
      })
      .then(data => {
        if (!data) return
        const restored = (Array.isArray(data.messages) ? data.messages : [])
          .filter(m => m && typeof m.text === 'string' && m.text.trim())
          .map(m => ({ sender: m.role === 'user' ? 'user' : 'ramu', text: m.text }))
        // If the farmer already typed something while this loaded, keep the live conversation untouched.
        setMessages(prev => (prev.length === 0 ? restored : prev))
        setHistoryState('idle')
      })
      .catch(() => setHistoryState('error'))
  }, [sessionId, sessionToken, authState, historyRetry])

  useEffect(() => {
    // Account sessions already load the authoritative profile from /profile.
    // Do not let the legacy session-profile endpoint overwrite it with stale data.
    if (authState === 'authenticated' || !sessionId || !sessionToken) return
    fetch(`${API_BASE}/api/v1/profiles/${sessionId}`, {
      headers: { 'X-Session-Token': sessionToken },
    })
      .then(res => (res.ok ? res.json() : null))
      .then(data => {
        if (data) {
          setProfile({
            ...data,
            land_area: data.land_area ?? '',
            land_unit: data.land_unit || 'bigha',
            primary_crops: data.primary_crops || [],
            current_crops: data.current_crops || [],
          })
        }
      })
      .catch(() => {})
  }, [sessionId, sessionToken, authState])

  useEffect(() => {
    localStorage.setItem('ramu_voice_autoplay', String(voiceAutoPlay))
  }, [voiceAutoPlay])

  useEffect(() => {
    if (chatOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages, chatLoading, chatOpen])

  useEffect(() => () => {
    clearTimeout(resumeTimerRef.current)
    recognitionRef.current?.abort()
    window.speechSynthesis?.cancel()
  }, [])

  const setVoiceMode = (active) => {
    voiceModeRef.current = active
    setVoiceModeActive(active)
  }

  const setCameraState = (open) => {
    cameraOpenRef.current = open
    setCameraOpen(open)
    if (open) {
      recognitionRef.current?.abort()
      setListening(false)
    }
  }

  const shouldSuggestCamera = (text) =>
    /(?:फोटो|चित्र|तस्वीर|रोग|बीमारी|कीट|इल्ली|पील|धब्ब|पत्ती|लक्षण|camera|photo|image)/i.test(String(text || ''))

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
        if (item.kind === 'weather') {
          const freshness = item.freshness === 'cached'
            ? 'कैश'
            : item.source_type === 'live'
              ? 'लाइव'
              : 'उपलब्धता अज्ञात'
          return `मौसम स्रोत: ${item.name}${item.date ? `, अपडेट ${item.date}` : ''} (${freshness})`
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
    clearTimeout(resumeTimerRef.current)
    recognitionRef.current?.abort()
    setListening(false)
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(clean)
    const voices = window.speechSynthesis.getVoices()
    utterance.voice = voices.find(v => /^hi\b/i.test(v.lang)) ||
      voices.find(v => /hindi/i.test(v.name)) ||
      null
    utterance.lang = 'hi-IN'
    utterance.rate = 0.95
    utterance.onstart = () => { setSpeaking(true); setSpeechPaused(false); setVoiceStatus('रामू बोल रहे हैं…') }
    utterance.onend = () => {
      setSpeaking(false)
      setSpeechPaused(false)
      setVoiceStatus('')
      if (voiceModeRef.current && !cameraOpenRef.current && !isSubmittingRef.current) {
        resumeTimerRef.current = setTimeout(() => {
          if (voiceModeRef.current && !cameraOpenRef.current) {
            startListening()
          }
        }, 350)
      }
    }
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
    clearTimeout(resumeTimerRef.current)
    window.speechSynthesis?.cancel()
    setSpeaking(false)
    setSpeechPaused(false)
    setVoiceStatus('')
  }

  const stopVoiceMode = () => {
    setVoiceMode(false)
    clearTimeout(resumeTimerRef.current)
    recognitionRef.current?.abort()
    setListening(false)
    stopSpeech()
    setVoiceStatus('आवाज़ मोड बंद किया गया। आप लिखकर बात कर सकते हैं।')
  }

  const startListening = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      setVoiceMode(false)
      setVoiceStatus('इस ब्राउज़र में आवाज़ पहचान उपलब्ध नहीं है। कृपया लिखकर पूछें।')
      return
    }
    if (listening) {
      recognitionRef.current?.stop()
      return
    }
    window.speechSynthesis?.cancel()
    setSpeaking(false)
    const recognition = new SpeechRecognition()
    recognition.lang = 'hi-IN'
    recognition.continuous = false
    recognition.interimResults = true
    recognition.onstart = () => { setListening(true); setVoiceStatus('सुन रहा हूँ… अब बोलिए') }
    recognition.onresult = (event) => {
      let interim = ''
      let finalText = ''
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const transcript = event.results[i][0].transcript
        if (event.results[i].isFinal) finalText += transcript
        else interim += transcript
      }
      if (interim) setVoiceStatus(`सुन रहा हूँ: ${interim}`)
      if (finalText.trim()) {
        const spoken = finalText.trim()
        if (voiceModeRef.current) {
          recognition.stop()
          if (!isSubmittingRef.current) {
            sendMessage(spoken)
          }
        } else {
          setInput(prev => `${prev}${prev ? ' ' : ''}${spoken}`.trim())
        }
      }
    }
    recognition.onerror = (event) => {
      setListening(false)
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        setVoiceMode(false)
        setVoiceStatus('माइक्रोफ़ोन की अनुमति नहीं मिली। ब्राउज़र सेटिंग से अनुमति दें या लिखकर पूछें।')
      } else if (event.error === 'no-speech') {
        setVoiceStatus('आवाज़ नहीं सुनाई दी। माइक दबाकर फिर बोलें।')
      } else if (event.error !== 'aborted') {
        setVoiceStatus('आवाज़ पहचान में समस्या हुई।')
      }
    }
    recognition.onend = () => {
      setListening(false)
      setVoiceStatus(status => (status === 'सुन रहा हूँ… अब बोलिए' ? 'सुनना पूरा हुआ।' : status))
    }
    recognitionRef.current = recognition
    try {
      recognition.start()
    } catch {
      setListening(false)
      setVoiceStatus('माइक्रोफ़ोन शुरू नहीं हो सका।')
    }
  }

  const saveProfile = async () => {
    setProfileSaving(true)
    setProfileFeedback('')
    const payload = {
      ...profile,
      land_area: profile.land_area === '' ? null : Number(profile.land_area),
      primary_crops: Array.isArray(profile.primary_crops)
        ? profile.primary_crops
        : String(profile.primary_crops).split(',').map(v => v.trim()).filter(Boolean),
      current_crops: Array.isArray(profile.current_crops)
        ? profile.current_crops
        : String(profile.current_crops).split(',').map(v => v.trim()).filter(Boolean),
    }
    const safePayload = Object.fromEntries(
      Object.entries(payload).filter(([, value]) => value !== null && value !== '' && !(Array.isArray(value) && value.length === 0))
    )
    try {
      const response = await fetch(`${API_BASE}/api/v1/profile`, {
        method: 'PUT',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRF-Token': csrfToken(),
        },
        body: JSON.stringify(safePayload),
      })
      if (!response.ok) {
        throw new Error('प्रोफ़ाइल सहेजी नहीं जा सकी।')
      }
      const savedProfile = await response.json()
      applySavedProfile(savedProfile)
      setProfileFeedback('आपकी खेती की जानकारी सुरक्षित सहेजी गई!')
    } catch {
      setProfileFeedback('सहेजने में समस्या आई। कृपया फिर प्रयास करें।')
    } finally {
      setProfileSaving(false)
    }
  }

  const toggleCropSelection = (field, crop) => {
    setProfile(prev => {
      const existing = Array.isArray(prev[field]) ? prev[field] : []
      const exists = existing.includes(crop)
      return {
        ...prev,
        [field]: exists ? existing.filter(c => c !== crop) : [...existing, crop],
      }
    })
  }

  const sendMessage = async (overrideMessage = null) => {
    const textToSend = (overrideMessage !== null ? overrideMessage : input).trim()
    if (!textToSend || chatLoading || historyState === 'loading' || isSubmittingRef.current) return

    isSubmittingRef.current = true
    const userMessage = { sender: 'user', text: textToSend }
    setMessages(prev => [...prev, userMessage])
    if (overrideMessage === null) setInput('')
    setChatLoading(true)
    setShowDistrictBar(false)

    try {
      const resolvedSession = await ensureChatSession()
      if (!resolvedSession?.sessionId) throw new Error('चैट सत्र तैयार नहीं हो सका। कृपया फिर प्रयास करें।')
      const controller = new AbortController()
      const timeout = setTimeout(() => controller.abort(), 55000)
      const request = buildChatRequest({
        apiBase: API_BASE,
        message: textToSend,
        sessionId: resolvedSession.sessionId,
        sessionToken: resolvedSession.sessionToken || '',
        signal: controller.signal,
      })
      const response = await fetch(request.url, request.options)
      clearTimeout(timeout)
      const raw = await response.text()
      let data = {}
      try { data = raw ? JSON.parse(raw) : {} } catch { data = { detail: 'सर्वर से मान्य उत्तर नहीं मिला।' } }
      if (!response.ok) {
        const authFailure = getRecoverableAuthFailure(response.status, authState === 'authenticated')
        if (authFailure) {
          if (authFailure.authState) setAuthState(authFailure.authState)
          setAuthError(authFailure.message)
        }
        throw new Error(authFailure?.message || data.detail || data.response || 'सर्वर ने अनुरोध स्वीकार नहीं किया।')
      }

      if (data.session_id && !sessionId) {
        setSessionId(data.session_id)
        localStorage.setItem('ramu_session_id', data.session_id)
      }
      if (data.session_token) {
        setSessionToken(data.session_token)
        localStorage.setItem('ramu_session_token', data.session_token)
      }

      const replyText = data.response || data.detail || 'क्षमा करें, उत्तर प्राप्त नहीं हो सका।'
      setMessages(prev => [...prev, {
        sender: 'ramu',
        text: replyText,
        sources: data.sources,
        source_metadata: data.source_metadata,
      }])
      if (shouldSuggestCamera(textToSend) || shouldSuggestCamera(replyText)) {
        setCameraSuggested(true)
      }
      if (voiceModeRef.current || voiceAutoPlay) speakText(replyText)
    } catch (error) {
      const errText = error?.name === 'AbortError'
        ? 'उत्तर आने में अधिक समय लग रहा है। कृपया फिर कोशिश करें।'
        : (error?.message || 'क्षमा करें, तकनीकी समस्या के कारण उत्तर नहीं मिल सका।')
      setMessages(prev => [...prev, { sender: 'ramu', text: errText }])
      if (voiceModeRef.current) speakText(errText)
    } finally {
      isSubmittingRef.current = false
      setChatLoading(false)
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

  const sendImageFile = async (fileToSend, previewToShow) => {
    if (!fileToSend || imageLoading) return
    setImageLoading(true)
    setImageStatus('चित्र की जाँच हो रही है…')
    const form = new FormData()
    form.append('file', fileToSend)
    form.append('session_id', sessionId)
    form.append('question', input)
    setMessages(prev => [...prev, { sender: 'user', text: input || 'फसल की फोटो भेजी गई', image: previewToShow }])
    try {
      const response = await fetch(`${API_BASE}/api/v1/chat/image`, {
        method: 'POST',
        headers: sessionToken ? { 'X-Session-Token': sessionToken } : {},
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
      setCameraSuggested(false)
      if (voiceModeRef.current || voiceAutoPlay) speakText(data.response)
      setInput('')
      setSelectedImage(null)
      setImagePreview('')
      setImageStatus('')
    } catch (err) {
      const msg = err.message || 'छवि विश्लेषण उपलब्ध नहीं है।'
      setMessages(prev => [...prev, { sender: 'ramu', text: msg }])
      if (voiceModeRef.current) speakText(msg)
    } finally {
      setImageLoading(false)
      setVoiceStatus('')
    }
  }

  const sendImage = () => sendImageFile(selectedImage, imagePreview)

  const openChatWithAction = ({ autoListen = false, openPhoto = false, quickPrompt = '', askDistrict = false } = {}) => {
    setChatOpen(true)
    setShowDistrictBar(askDistrict)
    if (autoListen) {
      setVoiceMode(true)
      startListening()
    }
    if (quickPrompt) {
      setTimeout(() => sendMessage(quickPrompt), 80)
    }
    if (openPhoto) {
      setCameraSuggested(true)
      setCameraState(true)
    }
  }

  const serviceCards = [
    {
      id: 'weather',
      title: 'मौसम और सिंचाई',
      subtitle: profile.district ? `${profile.district} का आज का मौसम` : 'बारिश, तापमान और सिंचाई सलाह',
      icon: WeatherIcon,
      accentBg: 'bg-sky-50 border-sky-200 hover:border-sky-400',
      iconBg: 'bg-sky-100 text-sky-700',
      btnText: 'पेज खोलें',
      btnStyle: 'bg-sky-700 text-white hover:bg-sky-800',
      onClick: () => setActivePage('weather'),
    },
    {
      id: 'planning',
      title: 'फसल बुवाई और किस्म',
      subtitle: 'गेहूँ, धान व अन्य फसलों की सही विधि',
      icon: WheatIcon,
      accentBg: 'bg-emerald-50 border-emerald-200 hover:border-emerald-400',
      iconBg: 'bg-emerald-100 text-emerald-800',
      btnText: 'पेज खोलें',
      btnStyle: 'bg-emerald-700 text-white hover:bg-emerald-800',
      onClick: () => setActivePage('planning'),
    },
    {
      id: 'health',
      title: 'रोग व कीट जाँच',
      subtitle: 'पत्ती की फोटो दिखाकर तुरंत सलाह पाएँ',
      icon: LeafAlertIcon,
      accentBg: 'bg-amber-50 border-amber-200 hover:border-amber-400',
      iconBg: 'bg-amber-100 text-amber-800',
      btnText: 'पेज खोलें',
      btnStyle: 'bg-amber-600 text-white hover:bg-amber-700',
      onClick: () => setActivePage('health'),
    },
    {
      id: 'mandi',
      title: 'मंडी भाव',
      subtitle: 'नज़दीकी मंडी के ताज़ा दाम जानें',
      icon: MandiIcon,
      accentBg: 'bg-orange-50 border-orange-200 hover:border-orange-400',
      iconBg: 'bg-orange-100 text-orange-800',
      btnText: 'पेज खोलें',
      btnStyle: 'bg-orange-600 text-white hover:bg-orange-700',
      onClick: () => setActivePage('mandi'),
    },
    {
      id: 'soil',
      title: 'मिट्टी और टिकाऊ खेती',
      subtitle: 'मिट्टी की सेहत, जैविक व पराली प्रबंधन',
      icon: SoilSproutIcon,
      accentBg: 'bg-lime-50 border-lime-300 hover:border-lime-500',
      iconBg: 'bg-lime-100 text-lime-800',
      btnText: 'पेज खोलें',
      btnStyle: 'bg-lime-700 text-white hover:bg-lime-800',
      onClick: () => setActivePage('soil'),
    },
    {
      id: 'residue',
      title: 'पराली और अवशेष प्रबंधन',
      subtitle: 'अवशेष जलाने के बजाय मशीनरी, खरीदार और कम्पोस्ट विकल्प खोजें',
      icon: SoilSproutIcon,
      accentBg: 'bg-lime-50 border-lime-300 hover:border-lime-500',
      iconBg: 'bg-lime-100 text-lime-800',
      btnText: 'पेज खोलें',
      btnStyle: 'bg-lime-700 text-white hover:bg-lime-800',
      onClick: () => setActivePage('residue'),
    },
    {
      id: 'marketplace',
      title: 'कृषि सेवा निर्देशिका',
      subtitle: 'KVK, किसान कॉल सेंटर, मृदा जाँच व सरकारी योजनाएँ',
      icon: BookIcon,
      accentBg: 'bg-teal-50 border-teal-200 hover:border-teal-400',
      iconBg: 'bg-teal-100 text-teal-800',
      btnText: 'पेज खोलें',
      btnStyle: 'bg-teal-700 text-white hover:bg-teal-800',
      onClick: () => setActivePage('marketplace'),
    },
  ]

  if (authState === 'loading') {
    return <div className="min-h-screen bg-ramu-bg flex items-center justify-center text-ramu-dark font-bold">रामू तैयार हो रहा है…</div>
  }

  if (authState !== 'authenticated') {
    return (
      <div className="ramu-auth-shell min-h-screen bg-ramu-bg flex items-center justify-center px-4 py-8">
        <div className="w-full max-w-md bg-white rounded-3xl shadow-xl border border-emerald-100 overflow-hidden">
          <div className="bg-ramu-dark text-white px-6 py-7 text-center">
            <div className="text-4xl mb-2">🌾</div>
            <h1 className="text-2xl font-extrabold">रामू से जुड़ें</h1>
            <p className="text-emerald-100 text-sm mt-1">आपकी खेती, आपकी जानकारी, आपकी सलाह</p>
          </div>
          <form onSubmit={submitAuth} className="p-5 sm:p-7 space-y-4">
            <div className="flex rounded-xl bg-emerald-50 p-1">
              <button type="button" onClick={() => { setAuthMode('login'); setAuthError('') }} className={`flex-1 py-2.5 rounded-lg font-bold ${authMode === 'login' ? 'bg-white text-ramu-dark shadow' : 'text-gray-600'}`}>लॉगिन</button>
              <button type="button" onClick={() => { setAuthMode('register'); setAuthError('') }} className={`flex-1 py-2.5 rounded-lg font-bold ${authMode === 'register' ? 'bg-white text-ramu-dark shadow' : 'text-gray-600'}`}>नया खाता</button>
            </div>
            {authMode === 'register' && <>
              <label className="block text-sm font-bold text-ramu-text">किसान का नाम<input value={authForm.name} onChange={e => setAuthForm({ ...authForm, name: e.target.value })} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3" placeholder="अपना नाम लिखें" /></label>
              <label className="block text-sm font-bold text-ramu-text">राज्य<div className="mt-1 w-full rounded-xl border-2 border-gray-200 bg-gray-50 px-3 py-3 text-gray-700" aria-label="राज्य">{UP_STATE}</div></label>
              <label className="block text-sm font-bold text-ramu-text">जिला<div ref={districtSelectorRef} className="relative mt-1">{districtOpen ? <div className="rounded-xl border-2 border-gray-200 bg-white"><input ref={districtSearchRef} value={districtSearch} onChange={event => { setDistrictSearch(event.target.value); setAuthForm({ ...authForm, district: '' }) }} className="w-full rounded-xl px-3 py-3 outline-none" placeholder="जिला खोजें" role="combobox" aria-autocomplete="list" aria-expanded="true" aria-controls="registration-district-options" /> <div id="registration-district-options" className="max-h-52 overflow-y-auto border-t border-gray-100 py-1" role="listbox">{filteredDistrictOptions.length > 0 ? filteredDistrictOptions.map(option => <button type="button" key={option.english_name} onMouseDown={event => event.preventDefault()} onClick={() => { setAuthForm({ ...authForm, state: UP_STATE, district: option.name }); setDistrictSearch(option.name); setDistrictOpen(false) }} className="block w-full px-3 py-2 text-left text-sm hover:bg-emerald-50" role="option">{option.name}</button>) : <p className="px-3 py-2 text-sm text-gray-500">कोई जिला नहीं मिला</p>}</div></div> : <button type="button" onClick={() => { setDistrictSearch(authForm.district || ''); setDistrictOpen(true) }} className="w-full rounded-xl border-2 border-gray-200 px-3 py-3 text-left font-normal text-gray-700">{authForm.district || 'जिला खोजें'}</button>}</div></label>
              <label className="block text-sm font-bold text-ramu-text">गाँव (वैकल्पिक)<input value={authForm.village} onChange={e => setAuthForm({ ...authForm, village: e.target.value })} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3" /></label>
              <div className="grid grid-cols-2 gap-3">
                <label className="block text-sm font-bold text-ramu-text">कुल जमीन<input inputMode="decimal" value={authForm.land_area} onChange={e => setAuthForm({ ...authForm, land_area: e.target.value })} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3" placeholder="वैकल्पिक" /></label>
                <label className="block text-sm font-bold text-ramu-text">इकाई<select value={authForm.land_unit} onChange={e => setAuthForm({ ...authForm, land_unit: e.target.value })} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3"><option>एकड़</option><option>हेक्टेयर</option><option>बीघा</option></select></label>
              </div>
              <label className="block text-sm font-bold text-ramu-text">मिट्टी का प्रकार<select value={authForm.soil_type} onChange={e => setAuthForm({ ...authForm, soil_type: e.target.value })} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3"><option value="">चुनें (वैकल्पिक)</option>{SOIL_OPTIONS.map(soil => <option key={soil}>{soil}</option>)}</select></label>
              <div><p className="text-sm font-bold text-ramu-text mb-1">सिंचाई के साधन (एक से अधिक चुन सकते हैं)</p><div className="grid grid-cols-2 gap-2">{IRRIGATION_OPTIONS.map(option => <label key={option} className="flex items-center gap-2 rounded-lg bg-emerald-50 px-2 py-2 text-sm"><input type="checkbox" checked={authForm.irrigation_available.includes(option)} onChange={e => setAuthForm({ ...authForm, irrigation_available: e.target.checked ? [...authForm.irrigation_available, option] : authForm.irrigation_available.filter(v => v !== option) })} />{option}</label>)}</div></div>
              <div><p className="text-sm font-bold text-ramu-text mb-1">मुख्य फसलें</p><div className="grid grid-cols-2 gap-2">{CROP_OPTIONS.map(crop => <label key={crop} className="flex items-center gap-2 rounded-lg bg-emerald-50 px-2 py-2 text-sm"><input type="checkbox" checked={authForm.primary_crops.includes(crop)} onChange={e => setAuthForm({ ...authForm, primary_crops: e.target.checked ? [...authForm.primary_crops, crop] : authForm.primary_crops.filter(v => v !== crop) })} />{crop}</label>)}</div></div>
            </>}
            <label className="block text-sm font-bold text-ramu-text">मोबाइल नंबर<input inputMode="numeric" value={authForm.mobile_number} onChange={e => setAuthForm({ ...authForm, mobile_number: e.target.value })} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3" placeholder="10 अंकों का नंबर" /></label>
            <label className="block text-sm font-bold text-ramu-text">6 अंकों का PIN<input inputMode="numeric" type="password" maxLength={6} value={authForm.pin} onChange={e => setAuthForm({ ...authForm, pin: e.target.value.replace(/\D/g, '').slice(0, 6) })} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3 tracking-[0.3em]" /></label>
            {authMode === 'register' && <label className="block text-sm font-bold text-ramu-text">PIN फिर लिखें<input inputMode="numeric" type="password" maxLength={6} value={authForm.confirm_pin} onChange={e => setAuthForm({ ...authForm, confirm_pin: e.target.value.replace(/\D/g, '').slice(0, 6) })} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3 tracking-[0.3em]" /></label>}
            {authError && <div className="rounded-xl bg-red-50 border border-red-200 text-red-800 px-3 py-2 text-sm font-semibold">{authError}</div>}
            <button disabled={authBusy} className="w-full rounded-xl bg-ramu-accent hover:bg-ramu-dark text-white py-3.5 font-extrabold disabled:opacity-60">{authBusy ? 'कृपया प्रतीक्षा करें…' : authMode === 'login' ? 'लॉगिन करें' : 'खाता बनाएँ'}</button>
            <p className="text-center text-xs text-gray-500">मोबाइल नंबर केवल आपके डेमो खाते की पहचान के लिए है।</p>
          </form>
          <div className="border-t border-emerald-100 bg-emerald-50/60 px-5 py-5 text-center sm:px-7">
            <p className="text-sm font-bold text-ramu-dark">RAMU के बारे में जानना चाहते हैं?</p>
            <button type="button" onClick={() => setShowAbout(true)} className="mt-2 inline-flex min-h-[44px] items-center justify-center rounded-xl border border-ramu-accent/30 bg-white px-4 py-2.5 text-sm font-extrabold text-ramu-accent shadow-sm transition hover:-translate-y-0.5 hover:bg-emerald-50">
              RAMU कैसे काम करता है? →
            </button>
          </div>
          {recoveryCode && <div className="mx-5 mb-5 rounded-xl bg-amber-50 border border-amber-300 p-3 text-sm text-amber-950"><strong>Recovery code:</strong> {recoveryCode}<br />इसे सुरक्षित जगह लिख लें।</div>}
        </div>
        {showAbout && <RamuAboutPresentation onClose={() => setShowAbout(false)} />}
      </div>
    )
  }

  return (
    <div className="ramu-app-shell min-h-screen w-full bg-ramu-bg pb-24 sm:pb-10">
      {/* Top Header */}
      <header className="ramu-topbar sticky top-0 z-30 bg-ramu-dark text-white shadow-lg border-b border-white/10">
        <div className="max-w-[1440px] w-full mx-auto px-4 py-3 flex items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => setActivePage('home')}
            className="flex items-center gap-3 text-left"
          >
            <div className="ramu-brand-mark shrink-0" aria-hidden="true">R</div>
            <div>
              <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight leading-none">
                रामू <span className="text-amber-300 font-bold text-base sm:text-lg">(RAMU)</span>
              </h1>
              <p className="text-[0.65rem] sm:text-xs text-emerald-100 mt-1 tracking-wide">
                Regional Agricultural Mitra for You
              </p>
            </div>
          </button>

          <div className="ml-auto flex items-center gap-2 sm:gap-3">
            <button type="button" onClick={() => setShowAbout(true)} className="hidden rounded-xl bg-white/10 px-3 py-2 text-xs font-bold transition hover:bg-white/20 sm:inline-flex">RAMU workflow</button>
            <button
              type="button"
              onClick={() => { setChatOpen(false); setProfileOpen(false); setActivePage('profile') }}
              className="relative inline-flex items-center gap-2 bg-white/15 hover:bg-white/25 active:scale-95 transition px-3.5 py-2 rounded-xl text-sm font-semibold min-h-[44px]"
            >
              <FarmerIcon className="w-5 h-5 text-amber-300" />
              <span>मेरा खेत</span>
            </button>
            <button type="button" onClick={logout} className="px-3 py-2 rounded-xl bg-white/15 hover:bg-white/25 text-xs sm:text-sm font-bold">लॉगआउट</button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-[1440px] w-full mx-auto px-4 pt-5 sm:pt-8 space-y-6">
        {activePage === 'weather' && (
          <WeatherLandingPage
            districts={districtNames}
            profile={profile}
            apiBase={API_BASE}
            sessionId={sessionId}
            sessionToken={sessionToken}
            onBack={() => setActivePage('home')}
            onAskChat={(prompt) => openChatWithAction({ quickPrompt: prompt })}
          />
        )}
        {activePage === 'planning' && (
          <CropPlanningLandingPage
            districts={districtNames}
            profile={profile}
            apiBase={API_BASE}
            sessionId={sessionId}
            sessionToken={sessionToken}
            onBack={() => setActivePage('home')}
            onAskChat={(prompt) => openChatWithAction({ quickPrompt: prompt })}
          />
        )}
        {activePage === 'health' && (
          <CropHealthLandingPage
            profile={profile}
            onBack={() => setActivePage('home')}
            onAskChat={(prompt) => openChatWithAction({ quickPrompt: prompt })}
            onOpenPhotoUpload={() => openChatWithAction({ openPhoto: true })}
          />
        )}
        {activePage === 'mandi' && (
          <MandiLandingPage
            districts={districtNames}
            profile={profile}
            apiBase={API_BASE}
            onBack={() => setActivePage('home')}
            onAskChat={(prompt) => openChatWithAction({ quickPrompt: prompt })}
          />
        )}
        {activePage === 'marketplace' && (
          <MarketplacePage apiBase={API_BASE} onBack={() => setActivePage('home')} />
        )}
        {activePage === 'soil' && (
          <SoilLandingPage
            profile={profile}
            onBack={() => setActivePage('home')}
            onAskChat={(prompt) => openChatWithAction({ quickPrompt: prompt })}
          />
        )}
        {activePage === 'residue' && (
          <ResidueManagementPage apiBase={API_BASE} profile={profile} districts={districtNames} sessionId={sessionId} sessionToken={sessionToken} onBack={() => setActivePage('home')} onAskChat={(prompt) => openChatWithAction({ quickPrompt: prompt })} />
        )}

        {activePage === 'profile' && (
          <section className="space-y-5" aria-labelledby="mera-khet-heading">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setActivePage('home')}
                className="px-3 py-2 rounded-xl border border-gray-300 text-sm font-bold text-gray-700 hover:bg-white"
              >
                ← मुख्य पेज
              </button>
              <div>
                <h2 id="mera-khet-heading" className="text-2xl sm:text-3xl font-extrabold text-ramu-dark">मेरा खेत</h2>
                <p className="text-sm text-gray-600">आपकी किसान और खेती की जानकारी</p>
              </div>
            </div>
            <div className="bg-white border border-emerald-100 rounded-2xl p-5 shadow-sm">
              <div className="flex items-center justify-between gap-3 mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-11 h-11 rounded-xl bg-emerald-100 text-ramu-accent flex items-center justify-center shrink-0">
                    <FarmerIcon className="w-6 h-6" />
                  </div>
                  <h3 className="text-lg font-extrabold text-ramu-dark">किसान प्रोफ़ाइल</h3>
                </div>
                <button
                  type="button"
                  onClick={async () => { setProfileFeedback(''); try { await refreshAuthenticatedProfile() } catch { setProfileFeedback('प्रोफ़ाइल अभी लोड नहीं हो सकी।') } finally { setProfileOpen(true) } }}
                  className="px-4 py-2.5 rounded-xl bg-ramu-accent hover:bg-ramu-dark text-white font-bold text-sm min-h-[44px]"
                >
                  प्रोफाइल संपादित करें
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-sm">
                <div className="rounded-xl bg-ramu-bg p-3"><p className="text-gray-500">किसान का नाम</p><p className="font-bold text-ramu-dark mt-0.5">{profile.name || account?.name || 'उपलब्ध नहीं'}</p></div>
                <div className="rounded-xl bg-ramu-bg p-3"><p className="text-gray-500">मोबाइल नंबर</p><p className="font-bold text-ramu-dark mt-0.5">{account?.mobile_number || 'उपलब्ध नहीं'}</p></div>
                <div className="rounded-xl bg-ramu-bg p-3"><p className="text-gray-500">राज्य</p><p className="font-bold text-ramu-dark mt-0.5">{profile.state || account?.state || 'उपलब्ध नहीं'}</p></div>
                <div className="rounded-xl bg-ramu-bg p-3"><p className="text-gray-500">जिला</p><p className="font-bold text-ramu-dark mt-0.5">{profile.district || account?.district || 'उपलब्ध नहीं'}</p></div>
                <div className="rounded-xl bg-ramu-bg p-3"><p className="text-gray-500">गाँव</p><p className="font-bold text-ramu-dark mt-0.5">{profile.village || account?.village || 'उपलब्ध नहीं'}</p></div>
                <div className="rounded-xl bg-ramu-bg p-3"><p className="text-gray-500">कुल जमीन</p><p className="font-bold text-ramu-dark mt-0.5">{profile.land_area !== null && profile.land_area !== '' && profile.land_area !== undefined ? `${profile.land_area} ${profile.land_unit || ''}`.trim() : 'उपलब्ध नहीं'}</p></div>
                <div className="rounded-xl bg-ramu-bg p-3"><p className="text-gray-500">मिट्टी का प्रकार</p><p className="font-bold text-ramu-dark mt-0.5">{profile.soil_type || 'उपलब्ध नहीं'}</p></div>
                <div className="rounded-xl bg-ramu-bg p-3"><p className="text-gray-500">सिंचाई के साधन</p><p className="font-bold text-ramu-dark mt-0.5">{profile.irrigation_available || 'उपलब्ध नहीं'}</p></div>
                <div className="rounded-xl bg-ramu-bg p-3 sm:col-span-2 lg:col-span-1"><p className="text-gray-500">मुख्य फसलें</p><p className="font-bold text-ramu-dark mt-0.5">{Array.isArray(profile.primary_crops) && profile.primary_crops.length > 0 ? profile.primary_crops.join(', ') : 'उपलब्ध नहीं'}</p></div>
              </div>
            </div>
          </section>
        )}

        {activePage === 'home' && (
          <>
        {/* Voice-First Hero Action Card */}
        <section className="ramu-hero relative overflow-hidden rounded-3xl bg-gradient-to-br from-ramu-dark via-[#19593B] to-ramu-accent text-white p-5 sm:p-8 shadow-xl">
          <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
            <div className="space-y-2.5 max-w-xl">
              <div className="inline-flex items-center gap-2 bg-white/15 px-3 py-1 rounded-full text-xs sm:text-sm font-medium text-amber-200">
                <LocationIcon className="w-4 h-4" />
                <span>
                  {profile.district
                    ? `${profile.district}${profile.village ? `, ${profile.village}` : ''} — उत्तर प्रदेश`
                    : 'उत्तर प्रदेश के किसानों के लिए सरल सहायता'}
                </span>
              </div>
              <h2 className="text-2xl sm:text-4xl font-extrabold leading-snug">
                नमस्ते {profile.name || account?.name ? `${profile.name || account?.name} जी` : 'किसान भाई'}!
              </h2>
              <p className="text-sm sm:text-lg text-emerald-50 leading-relaxed">
                टाइप करने की ज़रूरत नहीं — नीचे हरा या सुनहरा बटन दबाएँ और सीधे अपनी भाषा में खेती, मौसम, बीमारी या मंडी का हाल पूछें।
              </p>
            </div>

            {/* Big Tactile Primary Actions */}
            <div className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-1 gap-3 shrink-0 lg:w-72">
              <button
                type="button"
                onClick={() => openChatWithAction({ autoListen: true })}
                className="flex items-center justify-center gap-3 bg-amber-400 hover:bg-amber-300 active:scale-[0.98] text-ramu-dark font-extrabold text-base sm:text-lg px-5 py-4 rounded-2xl shadow-lg transition min-h-[60px]"
              >
                <MicIcon className="w-7 h-7 shrink-0" />
                <span>बोलकर पूछें</span>
              </button>

              <div className="grid grid-cols-2 sm:col-span-2 lg:col-span-1 gap-3">
                <button
                  type="button"
                  onClick={() => openChatWithAction()}
                  className="flex items-center justify-center gap-2 bg-white/15 hover:bg-white/25 active:scale-[0.98] text-white font-bold text-sm sm:text-base px-4 py-3.5 rounded-2xl border border-white/20 transition min-h-[54px]"
                >
                  <ChatIcon className="w-5 h-5 shrink-0" />
                  <span>लिखकर पूछें</span>
                </button>
                <button
                  type="button"
                  onClick={() => openChatWithAction({ openPhoto: true })}
                  className="flex items-center justify-center gap-2 bg-white/15 hover:bg-white/25 active:scale-[0.98] text-white font-bold text-sm sm:text-base px-4 py-3.5 rounded-2xl border border-white/20 transition min-h-[54px]"
                >
                  <CameraIcon className="w-5 h-5 shrink-0" />
                  <span>फोटो दिखाएँ</span>
                </button>
              </div>
            </div>
          </div>
        </section>

        {/* 5 Big Interactive Service Cards */}
        <section aria-label="खेती सेवाएँ">
          <div className="flex items-center justify-between mb-3 px-1">
            <h3 className="text-lg sm:text-xl font-extrabold text-ramu-dark">
              आपको किस विषय में मदद चाहिए?
            </h3>
            <span className="text-xs sm:text-sm text-gray-600 font-medium">किसी एक कार्ड को दबाएँ</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {serviceCards.map((card) => {
              const IconComponent = card.icon
              return (
                <button
                  key={card.id}
                  type="button"
                  onClick={card.onClick}
                  className={`ramu-service-card text-left p-5 rounded-2xl border-2 transition-all shadow-sm hover:shadow-md active:scale-[0.99] flex flex-col justify-between gap-4 min-h-[168px] ${card.id === 'residue' ? 'ramu-core-card' : ''} ${card.accentBg}`}
                >
                  {card.id === 'residue' && <span className="ramu-core-badge">PS14 · मुख्य फोकस</span>}
                  <div className="flex items-start gap-4">
                    <div className={`w-14 h-14 rounded-2xl flex items-center justify-center shrink-0 shadow-xs ${card.iconBg}`}>
                      <IconComponent className="w-8 h-8" />
                    </div>
                    <div>
                      <h4 className="text-lg sm:text-xl font-extrabold text-ramu-dark leading-snug">
                        {card.title}
                      </h4>
                      <p className="text-sm text-gray-700 mt-1 leading-relaxed">
                        {card.subtitle}
                      </p>
                    </div>
                  </div>
                  <div className="flex justify-end">
                    <span className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-bold ${card.btnStyle}`}>
                      {card.btnText} →
                    </span>
                  </div>
                </button>
              )
            })}
          </div>
        </section>

        {/* Simple 3-Step Visual Guide for First-Time Phone Users */}
        <section className="bg-white rounded-2xl border border-gray-200 p-5 shadow-xs">
          <h3 className="text-base sm:text-lg font-extrabold text-ramu-dark mb-3">
            रामू का उपयोग कैसे करें? (3 आसान कदम)
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
            <div className="flex items-center gap-3 bg-ramu-bg p-3.5 rounded-xl">
              <span className="w-9 h-9 rounded-full bg-ramu-dark text-white font-extrabold flex items-center justify-center shrink-0">1</span>
              <p className="font-medium text-ramu-text">ऊपर से अपनी समस्या का कार्ड या <strong>बोलकर पूछें</strong> बटन दबाएँ।</p>
            </div>
            <div className="flex items-center gap-3 bg-ramu-bg p-3.5 rounded-xl">
              <span className="w-9 h-9 rounded-full bg-ramu-dark text-white font-extrabold flex items-center justify-center shrink-0">2</span>
              <p className="font-medium text-ramu-text">बोलकर सवाल पूछें या फसल की <strong>साफ़ फोटो</strong> भेजें।</p>
            </div>
            <div className="flex items-center gap-3 bg-ramu-bg p-3.5 rounded-xl">
              <span className="w-9 h-9 rounded-full bg-ramu-dark text-white font-extrabold flex items-center justify-center shrink-0">3</span>
              <p className="font-medium text-ramu-text">पढ़ने में कठिनाई हो तो जवाब के नीचे <strong>🔊 सुनें</strong> दबाएँ।</p>
            </div>
          </div>
        </section>
          </>
        )}
      </main>

      {/* Mobile Sticky Bottom Navigation */}
      <nav
        aria-label="मुख्य नेविगेशन"
        className="sm:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-gray-200 shadow-[0_-4px_20px_rgba(0,0,0,0.08)] grid grid-cols-3"
      >
        <button
          type="button"
          onClick={() => { setChatOpen(false); setProfileOpen(false); setActivePage('home') }}
          className={`flex flex-col items-center justify-center py-2.5 gap-1 text-xs font-bold ${
            activePage === 'home' && !chatOpen && !profileOpen ? 'text-ramu-accent' : 'text-gray-600'
          }`}
        >
          <HomeIcon className="w-6 h-6" />
          <span>मुख्य पेज</span>
        </button>

        <button
          type="button"
          onClick={() => { setProfileOpen(false); openChatWithAction() }}
          className="flex flex-col items-center justify-center py-2 gap-1 text-xs font-extrabold text-white bg-ramu-accent"
        >
          <MicIcon className="w-6 h-6" />
          <span>रामू से बात</span>
        </button>

        <button
          type="button"
          onClick={() => { setChatOpen(false); setProfileOpen(false); setActivePage('profile') }}
          className={`relative flex flex-col items-center justify-center py-2.5 gap-1 text-xs font-bold ${
            activePage === 'profile' ? 'text-ramu-accent' : 'text-gray-600'
          }`}
        >
          <FarmerIcon className="w-6 h-6" />
          <span>मेरा खेत</span>
        </button>
      </nav>

      {/* Farmer Profile Modal */}
      {profileOpen && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-end sm:items-center justify-center sm:p-4">
          <div className="bg-white w-full sm:max-w-2xl h-[92vh] sm:h-auto sm:max-h-[90vh] rounded-t-3xl sm:rounded-3xl shadow-2xl flex flex-col overflow-hidden">
            {/* Modal Header */}
            <div className="bg-ramu-dark text-white px-5 py-4 flex items-center justify-between shrink-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-white/15 flex items-center justify-center">
                  <FarmerIcon className="w-6 h-6 text-amber-300" />
                </div>
                <div>
                  <h3 className="text-lg sm:text-xl font-extrabold">मेरा खेत व किसान प्रोफ़ाइल</h3>
                  <p className="text-xs text-emerald-100">अपनी खेती की जानकारी अपडेट करें</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => { setProfileDistrictOpen(false); setProfileOpen(false) }}
                className="p-2 rounded-xl bg-white/15 hover:bg-white/25 min-w-[44px] min-h-[44px] flex items-center justify-center"
                aria-label="प्रोफ़ाइल बंद करें"
              >
                <CloseIcon className="w-6 h-6" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-5 overflow-y-auto space-y-5 flex-1">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-bold text-ramu-dark mb-1.5">आपका नाम</label>
                  <input
                    className="w-full border-2 border-gray-200 focus:border-ramu-accent rounded-xl p-3 text-base outline-none"
                    placeholder="जैसे: रामेश्वर यादव"
                    value={profile.name || ''}
                    onChange={e => setProfile({ ...profile, name: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-sm font-bold text-ramu-dark mb-1.5">राज्य</label>
                  <div className="w-full border-2 border-gray-200 rounded-xl p-3 text-base bg-gray-50 text-gray-700">{profile.state || UP_STATE}</div>
                </div>
              </div>

              <div>
                <label className="block text-sm font-bold text-ramu-dark mb-1.5">मोबाइल नंबर</label>
                <div className="w-full border-2 border-gray-200 rounded-xl p-3 text-base bg-gray-50 text-gray-700">{account?.mobile_number || 'उपलब्ध नहीं'}</div>
              </div>

              {/* Searchable district selector */}
              <div>
                <label className="block text-sm font-bold text-ramu-dark mb-1.5">जिला</label>
                <div ref={profileDistrictSelectorRef} className="relative">
                  {profileDistrictOpen ? (
                    <div className="rounded-xl border-2 border-gray-200 bg-white">
                      <input
                        ref={profileDistrictSearchRef}
                        value={profileDistrictSearch}
                        onChange={event => setProfileDistrictSearch(event.target.value)}
                        className="w-full rounded-xl p-3 text-base outline-none"
                        placeholder="जिला खोजें"
                        role="combobox"
                        aria-autocomplete="list"
                        aria-expanded="true"
                        aria-controls="profile-district-options"
                      />
                      <div id="profile-district-options" className="max-h-52 overflow-y-auto border-t border-gray-100 py-1" role="listbox">
                        {filteredProfileDistrictOptions.length > 0 ? filteredProfileDistrictOptions.map(option => (
                          <button
                            type="button"
                            key={option.english_name}
                            onMouseDown={event => event.preventDefault()}
                            onClick={() => { setProfile(prev => ({ ...prev, district: option.name })); setProfileDistrictSearch(option.name); setProfileDistrictOpen(false) }}
                            className="block w-full px-3 py-2 text-left text-sm hover:bg-emerald-50"
                            role="option"
                          >
                            {option.name}
                          </button>
                        )) : <p className="px-3 py-2 text-sm text-gray-500">कोई जिला नहीं मिला</p>}
                      </div>
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => { setProfileDistrictSearch(profile.district || ''); setProfileDistrictOpen(true) }}
                      className="w-full rounded-xl border-2 border-gray-200 px-3 py-3 text-left text-base font-normal text-gray-700"
                    >
                      {profile.district || 'जिला खोजें'}
                    </button>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-bold text-ramu-dark mb-1.5">गाँव / ब्लॉक</label>
                  <input
                    className="w-full border-2 border-gray-200 focus:border-ramu-accent rounded-xl p-3 text-base outline-none"
                    placeholder="गाँव का नाम"
                    value={profile.village || ''}
                    onChange={e => setProfile({ ...profile, village: e.target.value })}
                  />
                </div>

                <div>
                  <label className="block text-sm font-bold text-ramu-dark mb-1.5">ज़मीन का क्षेत्रफल</label>
                  <div className="flex gap-2">
                    <input
                      className="w-28 border-2 border-gray-200 focus:border-ramu-accent rounded-xl p-3 text-base outline-none"
                      type="number"
                      min="0"
                      step="0.1"
                      placeholder="जैसे: 4"
                      value={profile.land_area ?? ''}
                      onChange={e => setProfile({ ...profile, land_area: e.target.value })}
                    />
                    <div className="flex-1 grid grid-cols-3 gap-1 bg-gray-100 p-1 rounded-xl">
                      {[
                        ['bigha', 'बीघा'],
                        ['acre', 'एकड़'],
                        ['hectare', 'हेक्टेयर'],
                      ].map(([val, label]) => (
                        <button
                          key={val}
                          type="button"
                          onClick={() => setProfile({ ...profile, land_unit: val })}
                          className={`rounded-lg text-xs sm:text-sm font-bold py-2 transition ${
                            (profile.land_unit || 'bigha') === val
                              ? 'bg-ramu-dark text-white shadow-xs'
                              : 'text-gray-700 hover:bg-white'
                          }`}
                        >
                          {label}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Soil Type Quick Chips */}
              <div>
                <label className="block text-sm font-bold text-ramu-dark mb-1.5">मिट्टी का प्रकार</label>
                <div className="flex flex-wrap gap-2 mb-2">
                  {SOIL_TYPES.map(soil => (
                    <button
                      key={soil}
                      type="button"
                      onClick={() => setProfile({ ...profile, soil_type: soil })}
                      className={`px-3.5 py-2 rounded-xl text-sm font-semibold border transition ${
                        profile.soil_type === soil
                          ? 'bg-ramu-accent text-white border-ramu-accent'
                          : 'bg-white text-gray-700 border-gray-300 hover:border-ramu-accent'
                      }`}
                    >
                      {soil}
                    </button>
                  ))}
                </div>
                <input
                  className="w-full border-2 border-gray-200 focus:border-ramu-accent rounded-xl p-3 text-base outline-none"
                  placeholder="या मिट्टी का नाम लिखें"
                  value={profile.soil_type || ''}
                  onChange={e => setProfile({ ...profile, soil_type: e.target.value })}
                />
              </div>

              {/* Irrigation Availability */}
              <div>
                <label className="block text-sm font-bold text-ramu-dark mb-1.5">सिंचाई की सुविधा</label>
                <div className="grid grid-cols-3 gap-2">
                  {['हाँ (ट्यूबवेल/नहर)', 'सीमित / कभी-कभी', 'नहीं (वर्षा आधारित)'].map(option => (
                    <button
                      key={option}
                      type="button"
                      onClick={() => setProfile({ ...profile, irrigation_available: option })}
                      className={`px-3 py-2.5 rounded-xl text-xs sm:text-sm font-bold border transition ${
                        profile.irrigation_available === option
                          ? 'bg-sky-700 text-white border-sky-700'
                          : 'bg-white text-gray-700 border-gray-300 hover:border-sky-500'
                      }`}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              </div>

              {/* Primary & Current Crops */}
              <div>
                <label className="block text-sm font-bold text-ramu-dark mb-1.5">मुख्य फसलें (दबाकर चुनें)</label>
                <div className="flex flex-wrap gap-2 mb-2">
                  {COMMON_CROPS.map(crop => {
                    const active = Array.isArray(profile.primary_crops) && profile.primary_crops.includes(crop)
                    return (
                      <button
                        key={crop}
                        type="button"
                        onClick={() => toggleCropSelection('primary_crops', crop)}
                        className={`px-3.5 py-2 rounded-full text-sm font-bold border transition ${
                          active
                            ? 'bg-ramu-accent text-white border-ramu-accent'
                            : 'bg-white text-gray-700 border-gray-300 hover:border-ramu-accent'
                        }`}
                      >
                        {active ? '✓ ' : ''}{crop}
                      </button>
                    )
                  })}
                </div>
                <input
                  className="w-full border-2 border-gray-200 focus:border-ramu-accent rounded-xl p-3 text-base outline-none"
                  placeholder="मुख्य फसलें (कॉमा से लिखें)"
                  value={Array.isArray(profile.primary_crops) ? profile.primary_crops.join(', ') : ''}
                  onChange={e => setProfile({
                    ...profile,
                    primary_crops: e.target.value.split(',').map(v => v.trim()).filter(Boolean),
                  })}
                />
              </div>

              <div>
                <label className="block text-sm font-bold text-ramu-dark mb-1.5">खेत में अभी लगी फसल (वर्तमान फसलें)</label>
                <div className="flex flex-wrap gap-2 mb-2">
                  {COMMON_CROPS.map(crop => {
                    const active = Array.isArray(profile.current_crops) && profile.current_crops.includes(crop)
                    return (
                      <button
                        key={crop}
                        type="button"
                        onClick={() => toggleCropSelection('current_crops', crop)}
                        className={`px-3.5 py-2 rounded-full text-sm font-bold border transition ${
                          active
                            ? 'bg-amber-600 text-white border-amber-600'
                            : 'bg-white text-gray-700 border-gray-300 hover:border-amber-500'
                        }`}
                      >
                        {active ? '✓ ' : ''}{crop}
                      </button>
                    )
                  })}
                </div>
              </div>

              {profileFeedback && (
                <div className="flex items-center gap-2 bg-emerald-50 border border-emerald-300 text-emerald-900 rounded-xl p-3 text-sm font-bold">
                  <CheckIcon className="w-5 h-5 text-emerald-700 shrink-0" />
                  <span>{profileFeedback}</span>
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div className="p-4 border-t bg-gray-50 flex items-center justify-end gap-3 shrink-0">
              <button
                type="button"
                onClick={() => { setProfileDistrictOpen(false); setProfileOpen(false) }}
                className="px-5 py-3 rounded-xl border border-gray-300 font-bold text-gray-700 hover:bg-gray-100 min-h-[48px]"
              >
                बंद करें
              </button>
              <button
                type="button"
                disabled={profileSaving}
                onClick={saveProfile}
                className="px-6 py-3 rounded-xl bg-ramu-accent hover:bg-ramu-dark text-white font-extrabold min-h-[48px] disabled:opacity-60 transition"
              >
                {profileSaving ? 'सहेज रहा है…' : 'जानकारी सहेजें'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Interactive Chat Modal */}
      {chatOpen && (
        <div className="ramu-chat-backdrop fixed inset-0 z-50 bg-black/60 backdrop-blur-xs flex items-end sm:items-center justify-center sm:p-4">
          <div className="ramu-chat-window bg-ramu-cream w-full sm:max-w-2xl h-full sm:h-[88vh] sm:rounded-3xl shadow-2xl flex flex-col overflow-hidden">
            {/* Chat Header */}
            <div className="ramu-chat-header bg-ramu-dark text-white px-4 sm:px-5 py-3.5 flex items-center justify-between shrink-0">
              <div className="flex items-center gap-3">
                <RamuEmblemIcon className="w-10 h-10 text-white shrink-0" />
                <div>
                  <h3 className="text-lg font-extrabold leading-tight">रामू कृषि मित्र</h3>
                  <p className="text-xs text-emerald-100">
                    {listening ? 'सुन रहा हूँ…' : chatLoading ? 'जवाब तैयार कर रहा हूँ…' : 'बोलकर, लिखकर या फोटो भेजकर पूछें'}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => { stopVoiceMode(); setCameraState(false); setChatOpen(false) }}
                className="p-2 rounded-xl bg-white/15 hover:bg-white/25 min-w-[44px] min-h-[44px] flex items-center justify-center"
                aria-label="चैट बंद करें"
              >
                <CloseIcon className="w-6 h-6" />
              </button>
            </div>

            {/* Active Voice Mode Banner with Clear Stop Control */}
            {voiceModeActive && (
              <div className="ramu-voice-banner bg-amber-100 border-b border-amber-300 px-4 py-2 flex items-center justify-between gap-2 shrink-0">
                <span className="text-xs sm:text-sm font-extrabold text-amber-950 flex items-center gap-2">
                  <span className={`w-2.5 h-2.5 rounded-full ${listening ? 'bg-red-600 animate-ping' : 'bg-ramu-accent'}`} />
                  {listening ? 'आवाज़ मोड चालू — बोलिए…' : speaking ? 'रामू बोल रहे हैं…' : 'आवाज़ मोड चालू है'}
                </span>
                <button
                  type="button"
                  onClick={stopVoiceMode}
                  className="px-3 py-1.5 rounded-xl bg-red-600 hover:bg-red-700 text-white text-xs font-extrabold shrink-0"
                >
                  🛑 आवाज़ मोड बंद करें
                </button>
              </div>
            )}

            {/* In-Chat All-Features Quick Switcher */}
            <div className="ramu-chat-quickbar bg-emerald-50 border-b border-emerald-200 px-3 py-2 flex items-center gap-1.5 overflow-x-auto shrink-0">
              {[
                ['🌦️ मौसम', profile.district ? `${profile.district} का आज का मौसम बताएं` : '', !profile.district],
                ['🌾 बुवाई', 'उत्तर प्रदेश में गेहूँ की बुवाई और किस्म बताएं', false],
                ['📷 फोटो/रोग', '', false, true],
                ['⚖️ मंडी भाव', profile.district ? `${profile.district} मंडी में गेहूँ का भाव बताएं` : 'गेहूँ का मंडी भाव बताएं', !profile.district],
                ['🌱 मिट्टी/पराली', 'मिट्टी के स्वास्थ्य और पराली प्रबंधन के उपाय बताएं', false],
              ].map(([label, prompt, askDist, isPhoto]) => (
                <button
                  key={label}
                  type="button"
                  onClick={() => {
                    if (isPhoto) { setCameraSuggested(true); setCameraState(true) }
                    else if (askDist) setShowDistrictBar(true)
                    if (prompt) sendMessage(prompt)
                  }}
                  className="px-3 py-1.5 rounded-full bg-white hover:bg-emerald-100 border border-emerald-300 text-xs font-bold text-ramu-dark whitespace-nowrap shrink-0"
                >
                  {label}
                </button>
              ))}
            </div>

            {/* Optional District Quick-Picker Bar */}
            {showDistrictBar && (
              <div className="ramu-district-bar bg-sky-50 border-b border-sky-200 px-4 py-2.5 shrink-0">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-xs font-bold text-sky-900">अपना ज़िला दबाकर चुनें:</span>
                  <button
                    type="button"
                    onClick={() => setShowDistrictBar(false)}
                    className="text-xs text-sky-700 underline"
                  >
                    छुपाएँ
                  </button>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {districtNames.map(dist => (
                    <button
                      key={dist}
                      type="button"
                      onClick={() => sendMessage(`मेरा जिला ${dist} है`)}
                      className="px-3 py-1.5 rounded-full bg-white border border-sky-300 hover:bg-sky-100 text-xs font-bold text-sky-900"
                    >
                      {dist}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Messages Area */}
            <div className="ramu-chat-messages flex-1 overflow-y-auto p-4 space-y-4">
              {historyState === 'loading' && messages.length === 0 && (
                <div className="text-center text-sm font-semibold text-gray-500 py-6">
                  पिछली बातचीत लोड हो रही है…
                </div>
              )}

              {historyState === 'error' && (
                <div className="bg-amber-50 border border-amber-300 rounded-xl p-3 text-sm text-amber-900 flex flex-wrap items-center gap-2">
                  <span>पिछली बातचीत अभी नहीं मिल सकी। आप नया सवाल पूछ सकते हैं।</span>
                  <button
                    type="button"
                    onClick={() => {
                      historyRestoredRef.current = ''
                      setHistoryRetry(n => n + 1)
                    }}
                    className="px-3 py-1 rounded-lg bg-white border border-amber-300 font-bold"
                  >
                    फिर कोशिश करें
                  </button>
                </div>
              )}

              {messages.length === 0 && historyState !== 'loading' && (
                <div className="ramu-chat-welcome bg-white border border-emerald-200 rounded-2xl p-5 shadow-xs space-y-4">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 rounded-2xl bg-emerald-100 text-ramu-dark flex items-center justify-center shrink-0">
                      <WheatIcon className="w-7 h-7" />
                    </div>
                    <div>
                      <h4 className="font-extrabold text-ramu-dark text-base sm:text-lg">
                        नमस्ते! आज मैं आपकी क्या मदद करूँ?
                      </h4>
                      <p className="text-xs sm:text-sm text-gray-600">
                        नीचे दिए गए किसी भी सवाल को दबाएँ या माइक बटन से बोलें:
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {QUICK_QUESTIONS.map(q => (
                      <button
                        key={q.id}
                        type="button"
                        onClick={() => sendMessage(q.query)}
                        className="text-left px-3.5 py-2.5 rounded-xl bg-ramu-bg hover:bg-emerald-100 border border-emerald-200 text-sm font-bold text-ramu-dark transition active:scale-[0.98]"
                      >
                        {q.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map((msg, i) => (
                <div
                  key={i}
                  className={`flex flex-col ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}
                >
                  <div
                    className={`ramu-message-bubble p-4 rounded-2xl max-w-[88%] sm:max-w-[80%] text-base leading-relaxed shadow-xs whitespace-pre-line ${
                      msg.sender === 'user'
                        ? 'ramu-message-user bg-ramu-dark text-white rounded-br-sm'
                        : 'ramu-message-assistant bg-white border border-gray-200 text-ramu-text rounded-bl-sm'
                    }`}
                  >
                    {msg.image && (
                      <img
                        src={msg.image}
                        alt="किसान द्वारा भेजा गया फसल चित्र"
                        className="max-h-56 rounded-xl mb-2.5 border border-white/20"
                      />
                    )}
                    <div>{msg.text}</div>

                    {msg.sender === 'ramu' && (
                      <div className="mt-3 pt-2.5 border-t border-gray-100 flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          onClick={() => speakText(msg.text)}
                          className="ramu-speak-button inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-50 hover:bg-emerald-100 text-ramu-accent font-bold text-sm border border-emerald-200 transition"
                          aria-label="RAMU जवाब सुनें"
                        >
                          <SpeakerIcon className="w-4 h-4" />
                          <span>सुनें</span>
                        </button>
                      </div>
                    )}

                    {msg.sources && msg.sources.length > 0 && (
                      <div className="mt-2.5 bg-gray-50 border border-gray-200 rounded-xl p-2.5 text-xs text-gray-600 flex items-start gap-2">
                        <BookIcon className="w-4 h-4 text-ramu-accent shrink-0 mt-0.5" />
                        <span>
                          <strong>स्रोत:</strong> {formatSources(msg.sources, msg.source_metadata).join(' | ')}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {chatLoading && (
                <div className="flex items-start">
                  <div className="ramu-thinking bg-white border border-gray-200 rounded-2xl rounded-bl-sm px-4 py-3 shadow-xs flex items-center gap-2 text-sm font-semibold text-gray-600">
                    <span className="w-2.5 h-2.5 rounded-full bg-ramu-accent typing-dot-1" />
                    <span className="w-2.5 h-2.5 rounded-full bg-ramu-accent typing-dot-2" />
                    <span className="w-2.5 h-2.5 rounded-full bg-ramu-accent typing-dot-3" />
                    <span className="ml-1">रामू सोच रहे हैं…</span>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Smart Camera Suggestion Card */}
            {cameraSuggested && !cameraOpen && !imagePreview && (
              <div className="mx-3 mb-2 rounded-2xl border border-amber-300 bg-amber-50 p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 shrink-0">
                <p className="text-xs sm:text-sm font-bold text-amber-950">
                  📷 फसल की सही जाँच के लिए पत्ती/पौधे की साफ़ फोटो दिखाएँ
                </p>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => setCameraState(true)}
                    className="px-3.5 py-2 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-xs sm:text-sm font-extrabold"
                  >
                    कैमरा खोलें
                  </button>
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className="px-3 py-2 rounded-xl bg-white border border-amber-300 text-amber-900 text-xs font-bold"
                  >
                    गैलरी चुनें
                  </button>
                </div>
              </div>
            )}

            {/* In-Chat Live Camera Preview & Confirmation */}
            {cameraOpen && (
              <InChatCamera
                onConfirmCapture={(file, url) => {
                  setCameraState(false)
                  sendImageFile(file, url)
                }}
                onCancel={() => setCameraState(false)}
                onFallbackGallery={() => fileInputRef.current?.click()}
              />
            )}

            {/* Image Preview Bar */}
            {imagePreview && (
              <div className="px-4 py-2.5 bg-amber-50 border-t border-amber-200 flex items-center justify-between gap-3 shrink-0">
                <div className="flex items-center gap-3">
                  <img src={imagePreview} alt="चयनित फसल चित्र preview" className="h-14 w-14 object-cover rounded-xl border border-amber-300" />
                  <div>
                    <p className="text-xs font-bold text-amber-950">फसल की फोटो तैयार है</p>
                    <button type="button" onClick={removeImage} className="text-xs text-red-700 font-bold underline">
                      हटाएँ / बदलें
                    </button>
                  </div>
                </div>
                <button
                  type="button"
                  disabled={imageLoading}
                  onClick={sendImage}
                  className="bg-amber-600 hover:bg-amber-700 text-white font-extrabold text-sm px-4 py-2.5 rounded-xl disabled:opacity-60 min-h-[44px]"
                >
                  {imageLoading ? 'जाँच जारी…' : 'फोटो भेजें'}
                </button>
              </div>
            )}

            {/* Status & Audio Controls */}
            {(imageStatus || voiceStatus || speaking) && (
              <div className="px-4 py-2 bg-white border-t border-gray-100 flex flex-wrap items-center justify-between gap-2 text-xs shrink-0">
                <div aria-live="polite">
                  {imageStatus && <span className="text-red-700 font-bold mr-3">{imageStatus}</span>}
                  {voiceStatus && <span className="text-ramu-dark font-semibold">{voiceStatus}</span>}
                </div>
                {speaking && (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={pauseOrResumeSpeech}
                      className="inline-flex items-center gap-1 border border-gray-300 rounded-lg px-2.5 py-1 font-bold text-gray-800 hover:bg-gray-100"
                    >
                      {speechPaused ? <PlayIcon className="w-3.5 h-3.5" /> : <PauseIcon className="w-3.5 h-3.5" />}
                      <span>{speechPaused ? 'जारी रखें' : 'रोकें'}</span>
                    </button>
                    <button
                      type="button"
                      onClick={stopSpeech}
                      className="border border-red-200 bg-red-50 text-red-700 rounded-lg px-2.5 py-1 font-bold hover:bg-red-100"
                    >
                      बंद करें
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* Input & Big Action Buttons */}
            <div className="ramu-composer p-3 sm:p-4 bg-white border-t border-gray-200 shrink-0 space-y-2">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    if (listening) {
                      recognitionRef.current?.stop()
                    } else {
                      setVoiceMode(true)
                      startListening()
                    }
                  }}
                  className={`ramu-mic-button w-12 h-12 sm:w-13 sm:h-13 rounded-2xl text-white flex items-center justify-center shrink-0 transition ${
                    listening ? 'bg-red-600 animate-mic-pulse' : 'bg-ramu-dark hover:bg-ramu-accent'
                  }`}
                  aria-pressed={listening}
                  title={listening ? 'रिकॉर्डिंग बंद करें' : 'बोलकर लिखें'}
                  aria-label={listening ? 'रिकॉर्डिंग बंद करें' : 'बोलकर लिखें'}
                >
                  {listening ? <StopIcon className="w-6 h-6" /> : <MicIcon className="w-6 h-6" />}
                </button>

                <label
                  className="w-12 h-12 sm:w-13 sm:h-13 rounded-2xl bg-amber-100 hover:bg-amber-200 text-amber-900 flex items-center justify-center cursor-pointer shrink-0 transition"
                  title="फसल की फोटो जोड़ें"
                  aria-label="फसल की फोटो जोड़ें"
                >
                  <CameraIcon className="w-6 h-6" />
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={selectImage}
                    className="hidden"
                  />
                </label>

                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault()
                      sendMessage()
                    }
                  }}
                  className="ramu-chat-input flex-1 min-w-0 border-2 border-gray-200 focus:border-ramu-accent rounded-2xl px-3.5 py-3 text-base outline-none"
                  placeholder="अपना सवाल लिखें या बोलें..."
                />

                <button
                  type="button"
                  disabled={!input.trim() || chatLoading}
                  onClick={() => sendMessage()}
                  className="ramu-send-button h-12 sm:h-13 px-4 sm:px-5 rounded-2xl bg-ramu-accent hover:bg-ramu-dark text-white font-extrabold flex items-center gap-1.5 shrink-0 disabled:opacity-50 transition"
                  aria-label="सवाल भेजें"
                >
                  <SendIcon className="w-5 h-5" />
                  <span className="hidden sm:inline">भेजें</span>
                </button>
              </div>

              <div className="flex items-center justify-between px-1">
                <label className="text-xs sm:text-sm font-medium text-gray-700 flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={voiceAutoPlay}
                    onChange={(e) => setVoiceAutoPlay(e.target.checked)}
                    className="w-4 h-4 accent-ramu-accent"
                  />
                  जवाब अपने आप बोलकर सुनाएँ
                </label>
                <button
                  type="button"
                  onClick={() => setShowDistrictBar(v => !v)}
                  className="text-xs font-bold text-ramu-accent hover:underline"
                >
                  {showDistrictBar ? 'ज़िले छुपाएँ' : 'ज़िला चुनें'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
      {showAbout && <RamuAboutPresentation onClose={() => setShowAbout(false)} />}
    </div>
  )
}

export default App
