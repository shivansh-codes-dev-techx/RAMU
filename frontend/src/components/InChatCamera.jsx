import { useEffect, useRef, useState } from 'react'
import { CameraIcon, CloseIcon, CheckIcon } from './Icons'

export function InChatCamera({ onConfirmCapture, onCancel, onFallbackGallery }) {
  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const activeRef = useRef(true)
  const [error, setError] = useState('')
  const [capturedBlob, setCapturedBlob] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [starting, setStarting] = useState(true)

  const stopStream = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop())
      streamRef.current = null
    }
  }

  const startCamera = async () => {
    setError('')
    setStarting(true)
    if (!navigator.mediaDevices?.getUserMedia) {
      setStarting(false)
      setError('इस ब्राउज़र या असुरक्षित लिंक में लाइव कैमरा उपलब्ध नहीं है। कृपया गैलरी से फोटो चुनें।')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' },
        audio: false,
      })
      if (!activeRef.current) {
        stream.getTracks().forEach(track => track.stop())
        return
      }
      stopStream()
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
      }
    } catch (err) {
      if (err?.name === 'NotAllowedError' || err?.name === 'PermissionDeniedError') {
        setError('कैमरे की अनुमति नहीं मिली। ब्राउज़र सेटिंग से कैमरा अनुमति दें या गैलरी से फोटो चुनें।')
      } else if (err?.name === 'NotFoundError') {
        setError('इस डिवाइस में कैमरा नहीं मिला। कृपया गैलरी से फोटो चुनें।')
      } else {
        setError('कैमरा शुरू नहीं हो सका। कृपया गैलरी से फोटो चुनें।')
      }
    } finally {
      setStarting(false)
    }
  }

  useEffect(() => {
    activeRef.current = true
    startCamera()
    return () => {
      activeRef.current = false
      stopStream()
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [])

  const takePhoto = () => {
    const video = videoRef.current
    if (!video || !video.videoWidth || !video.videoHeight) return
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const ctx = canvas.getContext('2d')
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setError('फोटो कैप्चर नहीं हो सकी। कृपया फिर प्रयास करें।')
          return
        }
        stopStream()
        if (previewUrl) URL.revokeObjectURL(previewUrl)
        setCapturedBlob(blob)
        setPreviewUrl(URL.createObjectURL(blob))
      },
      'image/jpeg',
      0.92
    )
  }

  const retake = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setCapturedBlob(null)
    setPreviewUrl('')
    startCamera()
  }

  const confirm = () => {
    if (!capturedBlob) return
    const file = new File([capturedBlob], `crop_${Date.now()}.jpg`, { type: 'image/jpeg' })
    onConfirmCapture(file, previewUrl)
  }

  return (
    <div className="mx-3 mb-2 rounded-2xl border-2 border-amber-400 bg-amber-50 p-3 shadow-md space-y-3 shrink-0">
      <div className="flex items-center justify-between">
        <span className="text-sm font-extrabold text-amber-950 flex items-center gap-2">
          <CameraIcon className="w-5 h-5 text-amber-700" />
          <span>{previewUrl ? 'फोटो की जाँच करें' : 'फसल की फोटो खींचें'}</span>
        </span>
        <button
          type="button"
          onClick={() => { stopStream(); onCancel() }}
          className="p-1.5 rounded-lg bg-white border border-amber-300 text-amber-900"
          aria-label="कैमरा बंद करें"
        >
          <CloseIcon className="w-4 h-4" />
        </button>
      </div>

      {error ? (
        <div className="bg-white border border-red-200 rounded-xl p-3 text-xs sm:text-sm text-red-800 space-y-2.5">
          <p className="font-semibold">{error}</p>
          <button
            type="button"
            onClick={() => { stopStream(); onCancel(); onFallbackGallery() }}
            className="w-full py-2.5 px-4 rounded-xl bg-amber-600 text-white font-bold text-sm"
          >
            🖼️ गैलरी से फोटो चुनें
          </button>
        </div>
      ) : previewUrl ? (
        <div className="space-y-3">
          <img src={previewUrl} alt="खींची गई फसल की फोटो" className="w-full max-h-52 object-contain rounded-xl bg-black" />
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={retake}
              className="py-3 px-3 rounded-xl bg-white border border-gray-300 text-gray-800 font-bold text-sm"
            >
              🔄 दोबारा फोटो लें
            </button>
            <button
              type="button"
              onClick={confirm}
              className="py-3 px-3 rounded-xl bg-ramu-accent text-white font-extrabold text-sm flex items-center justify-center gap-1.5"
            >
              <CheckIcon className="w-4 h-4" />
              <span>फोटो इस्तेमाल करें</span>
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-2.5">
          <div className="relative rounded-xl overflow-hidden bg-black min-h-[180px] flex items-center justify-center">
            <video ref={videoRef} autoPlay playsInline muted className="w-full max-h-52 object-cover" />
            {starting && (
              <span className="absolute text-xs font-bold text-white bg-black/60 px-3 py-1.5 rounded-full">
                कैमरा खुल रहा है…
              </span>
            )}
          </div>
          <button
            type="button"
            disabled={starting}
            onClick={takePhoto}
            className="w-full py-3.5 px-4 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-extrabold text-base flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <CameraIcon className="w-5 h-5" />
            <span>📸 फोटो खींचें</span>
          </button>
        </div>
      )}
    </div>
  )
}
