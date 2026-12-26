import { useState, useEffect } from 'react'
import {
  WeatherIcon,
  WheatIcon,
  LeafAlertIcon,
  MandiIcon,
  SoilSproutIcon,
  CameraIcon,
  ChatIcon,
  LocationIcon,
  CheckIcon,
} from './Icons'

function PageHeader({ title, subtitle, icon: Icon, iconBg, onBack }) {
  return (
    <div className="bg-white rounded-3xl border border-gray-200 p-5 sm:p-6 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div className="flex items-center gap-4">
        <div className={`w-14 h-14 rounded-2xl flex items-center justify-center shrink-0 ${iconBg}`}>
          <Icon className="w-8 h-8" />
        </div>
        <div>
          <h2 className="text-xl sm:text-2xl font-extrabold text-ramu-dark">{title}</h2>
          <p className="text-sm text-gray-600 mt-0.5">{subtitle}</p>
        </div>
      </div>
      <button
        type="button"
        onClick={onBack}
        className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-ramu-bg hover:bg-emerald-100 border border-emerald-200 text-ramu-dark font-bold text-sm min-h-[44px] shrink-0"
      >
        ← मुख्य पेज पर वापस
      </button>
    </div>
  )
}

export function WeatherLandingPage({ districts, profile, onBack, onAskChat }) {
  const [district, setDistrict] = useState(profile.district || districts[0])
  const [crop, setCrop] = useState('गेहूँ')
  const [stage, setStage] = useState('पहली सिंचाई (CRI - 21 दिन)')

  const stages = [
    'बुवाई पूर्व पलेवा',
    'पहली सिंचाई (CRI - 21 दिन)',
    'कल्ले फूटते समय (40-45 दिन)',
    'बालियाँ निकलते समय (65-70 दिन)',
    'दाना भरते समय (85-95 दिन)',
  ]

  return (
    <div className="space-y-5">
      <PageHeader
        title="मौसम और सिंचाई केंद्र"
        subtitle="अपने जिले का मौसम देखें और फसल अवस्था के अनुसार सिंचाई की योजना बनाएँ"
        icon={WeatherIcon}
        iconBg="bg-sky-100 text-sky-700"
        onBack={onBack}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-3xl border border-sky-200 p-5 space-y-4 shadow-xs">
          <h3 className="font-extrabold text-ramu-dark text-lg flex items-center gap-2">
            <LocationIcon className="w-5 h-5 text-sky-700" />
            1. अपना ज़िला चुनें
          </h3>
          <div className="flex flex-wrap gap-2">
            {districts.map(d => (
              <button
                key={d}
                type="button"
                onClick={() => setDistrict(d)}
                className={`px-3.5 py-2 rounded-full text-sm font-bold border transition ${
                  district === d
                    ? 'bg-sky-700 text-white border-sky-700'
                    : 'bg-sky-50/50 text-sky-900 border-sky-200 hover:border-sky-400'
                }`}
              >
                {d}
              </button>
            ))}
          </div>

          <div className="pt-2">
            <label className="block text-sm font-bold text-ramu-dark mb-2">2. फसल चुनें</label>
            <div className="grid grid-cols-3 gap-2">
              {['गेहूँ', 'धान', 'सरसों'].map(c => (
                <button
                  key={c}
                  type="button"
                  onClick={() => setCrop(c)}
                  className={`py-2.5 rounded-xl text-sm font-bold border transition ${
                    crop === c ? 'bg-ramu-accent text-white border-ramu-accent' : 'bg-white border-gray-300 text-gray-700'
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">3. फसल की वर्तमान अवस्था</label>
            <div className="space-y-2">
              {stages.map(s => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setStage(s)}
                  className={`w-full text-left px-4 py-2.5 rounded-xl text-sm font-semibold border transition flex items-center justify-between ${
                    stage === s ? 'bg-sky-50 border-sky-600 text-sky-950' : 'bg-white border-gray-200 text-gray-700'
                  }`}
                >
                  <span>{s}</span>
                  {stage === s && <CheckIcon className="w-4 h-4 text-sky-700" />}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="bg-gradient-to-br from-sky-700 to-sky-900 text-white rounded-3xl p-6 flex flex-col justify-between gap-6 shadow-md">
          <div className="space-y-3">
            <span className="inline-block bg-white/15 px-3 py-1 rounded-full text-xs font-bold">
              चयनित विवरण
            </span>
            <h3 className="text-2xl font-extrabold">{district} — {crop}</h3>
            <p className="text-sky-100 text-sm leading-relaxed">
              अवस्था: <strong>{stage}</strong>
            </p>
            <div className="bg-white/10 rounded-2xl p-4 text-sm text-sky-50 space-y-1.5">
              <p>• सिंचाई से पहले आज और अगले 2 दिनों की बारिश का अनुमान जाँच लें।</p>
              <p>• तेज़ हवा चलने पर सिंचाई टालें ताकि फसल गिरने से बचे।</p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onAskChat(`${district} का आज का मौसम बताएं और ${crop} की "${stage}" अवस्था में सिंचाई सलाह दें`)}
            className="w-full bg-amber-400 hover:bg-amber-300 text-ramu-dark font-extrabold py-4 px-5 rounded-2xl text-base flex items-center justify-center gap-2 shadow-lg min-h-[56px]"
          >
            <ChatIcon className="w-5 h-5" />
            <span>{district} का लाइव मौसम और सिंचाई पूछें</span>
          </button>
        </div>
      </div>
    </div>
  )
}

export function CropPlanningLandingPage({ districts, profile, onBack, onAskChat }) {
  const [crop, setCrop] = useState('गेहूँ')
  const [sowingWindow, setSowingWindow] = useState('समय पर बुवाई (नवंबर)')
  const [region, setRegion] = useState(profile.district || districts[0])
  const [checkedSteps, setCheckedSteps] = useState({ prep: true, seed: false, fert: false })

  const toggle = (key) => setCheckedSteps(prev => ({ ...prev, [key]: !prev[key] }))

  return (
    <div className="space-y-5">
      <PageHeader
        title="फसल बुवाई और किस्म योजना"
        subtitle="फसल, बुवाई का समय और क्षेत्र चुनकर तैयारी की जाँच करें"
        icon={WheatIcon}
        iconBg="bg-emerald-100 text-emerald-800"
        onBack={onBack}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-3xl border border-emerald-200 p-5 space-y-4 shadow-xs">
          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">1. फसल चुनें</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {['गेहूँ', 'धान', 'सरसों', 'चना'].map(c => (
                <button
                  key={c}
                  type="button"
                  onClick={() => setCrop(c)}
                  className={`py-3 rounded-xl text-sm font-bold border transition ${
                    crop === c ? 'bg-ramu-accent text-white border-ramu-accent' : 'bg-white border-gray-300 text-gray-700'
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">2. बुवाई का समय</label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {['अगेती बुवाई', 'समय पर बुवाई (नवंबर)', 'पछेती बुवाई (दिसंबर)'].map(w => (
                <button
                  key={w}
                  type="button"
                  onClick={() => setSowingWindow(w)}
                  className={`px-3.5 py-2.5 rounded-xl text-sm font-semibold border transition ${
                    sowingWindow === w ? 'bg-emerald-50 border-emerald-600 text-emerald-950' : 'bg-white border-gray-200 text-gray-700'
                  }`}
                >
                  {w}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">3. आपका जिला</label>
            <div className="flex flex-wrap gap-1.5">
              {districts.map(d => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setRegion(d)}
                  className={`px-3 py-1.5 rounded-full text-xs sm:text-sm font-bold border ${
                    region === d ? 'bg-ramu-dark text-white border-ramu-dark' : 'bg-white text-gray-700 border-gray-300'
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="bg-white rounded-3xl border border-emerald-200 p-5 flex flex-col justify-between gap-5 shadow-xs">
          <div className="space-y-3">
            <h3 className="text-lg font-extrabold text-ramu-dark">बुवाई से पहले की जाँच सूची (Checklist)</h3>
            {[
              ['prep', 'खेत की गहरी जुताई और समतलीकरण पूरा है'],
              ['seed', 'प्रमाणित व रोग-रोधी बीज का चयन और बीजोपचार'],
              ['fert', 'खेत की नमी (पलेवा) और बुवाई विधि तय है'],
            ].map(([key, text]) => (
              <button
                key={key}
                type="button"
                onClick={() => toggle(key)}
                className={`w-full text-left p-3.5 rounded-xl border flex items-center gap-3 transition ${
                  checkedSteps[key] ? 'bg-emerald-50 border-emerald-400 text-emerald-950' : 'bg-gray-50 border-gray-200 text-gray-700'
                }`}
              >
                <span className={`w-6 h-6 rounded-lg flex items-center justify-center shrink-0 ${
                  checkedSteps[key] ? 'bg-ramu-accent text-white' : 'bg-white border border-gray-300'
                }`}>
                  {checkedSteps[key] && <CheckIcon className="w-4 h-4" />}
                </span>
                <span className="text-sm font-semibold">{text}</span>
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={() => onAskChat(`${region} जिले में ${crop} की ${sowingWindow} के लिए उपयुक्त किस्म और बुवाई का तरीका बताएं`)}
            className="w-full bg-ramu-accent hover:bg-ramu-dark text-white font-extrabold py-4 px-5 rounded-2xl text-base flex items-center justify-center gap-2 min-h-[56px] shadow-md"
          >
            <ChatIcon className="w-5 h-5" />
            <span>{crop} की उन्नत किस्म व बुवाई पूछें</span>
          </button>
        </div>
      </div>
    </div>
  )
}

export function CropHealthLandingPage({ onBack, onAskChat, onOpenPhotoUpload }) {
  const [crop, setCrop] = useState('गेहूँ')
  const [symptoms, setSymptoms] = useState(['पत्तियाँ पीली पड़ना'])

  const symptomOptions = [
    'पत्तियाँ पीली पड़ना',
    'भूरे या काले धब्बे',
    'पत्ती पर छेद / कीट या इल्ली',
    'पौधा मुरझाना / सूखना',
    'सफेद या पीला पाउडर (रतुआ)',
  ]

  const toggleSymptom = (item) => {
    setSymptoms(prev => (prev.includes(item) ? prev.filter(s => s !== item) : [...prev, item]))
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="रोग व कीट जाँच केंद्र"
        subtitle="फसल की साफ़ फोटो भेजें या लक्षण चुनकर तुरंत सलाह पाएँ"
        icon={LeafAlertIcon}
        iconBg="bg-amber-100 text-amber-800"
        onBack={onBack}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-amber-50 rounded-3xl border-2 border-dashed border-amber-400 p-6 flex flex-col items-center justify-center text-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-amber-200 text-amber-900 flex items-center justify-center">
            <CameraIcon className="w-9 h-9" />
          </div>
          <div>
            <h3 className="text-xl font-extrabold text-amber-950">पत्ती या फसल की फोटो से जाँच</h3>
            <p className="text-sm text-amber-900 mt-1">
              दिन की साफ़ रोशनी में प्रभावित पत्ती या पौधे की नज़दीकी फोटो खींचकर भेजें (JPG/PNG, 10 MB तक)।
            </p>
          </div>
          <button
            type="button"
            onClick={onOpenPhotoUpload}
            className="bg-amber-600 hover:bg-amber-700 text-white font-extrabold px-6 py-4 rounded-2xl text-base flex items-center gap-2 shadow-md min-h-[56px]"
          >
            <CameraIcon className="w-6 h-6" />
            <span>फोटो चुनें और जाँच कराएँ</span>
          </button>
        </div>

        <div className="bg-white rounded-3xl border border-gray-200 p-5 space-y-4 shadow-xs flex flex-col justify-between">
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-bold text-ramu-dark mb-2">1. प्रभावित फसल</label>
              <div className="grid grid-cols-2 gap-2">
                {['गेहूँ', 'धान'].map(c => (
                  <button
                    key={c}
                    type="button"
                    onClick={() => setCrop(c)}
                    className={`py-2.5 rounded-xl font-bold text-sm border ${
                      crop === c ? 'bg-ramu-accent text-white border-ramu-accent' : 'bg-white border-gray-300 text-gray-700'
                    }`}
                  >
                    {c}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-bold text-ramu-dark mb-2">2. दिख रहे लक्षण चुनें</label>
              <div className="flex flex-wrap gap-2">
                {symptomOptions.map(s => {
                  const active = symptoms.includes(s)
                  return (
                    <button
                      key={s}
                      type="button"
                      onClick={() => toggleSymptom(s)}
                      className={`px-3.5 py-2 rounded-xl text-sm font-semibold border transition ${
                        active ? 'bg-amber-600 text-white border-amber-600' : 'bg-gray-50 text-gray-700 border-gray-300'
                      }`}
                    >
                      {active ? '✓ ' : ''}{s}
                    </button>
                  )
                })}
              </div>
            </div>
          </div>

          <button
            type="button"
            disabled={symptoms.length === 0}
            onClick={() => onAskChat(`${crop} की फसल में ये लक्षण दिख रहे हैं: ${symptoms.join(', ')}। संभावित कारण और सलाह बताएं।`)}
            className="w-full bg-ramu-dark hover:bg-ramu-accent text-white font-extrabold py-4 px-5 rounded-2xl text-base flex items-center justify-center gap-2 min-h-[56px] disabled:opacity-50"
          >
            <ChatIcon className="w-5 h-5" />
            <span>लक्षणों की जाँच रामू से कराएँ</span>
          </button>
        </div>
      </div>
    </div>
  )
}

export function MandiLandingPage({ districts, profile, onBack, onAskChat }) {
  const [crop, setCrop] = useState('गेहूँ')
  const [district, setDistrict] = useState(profile.district || districts[0])
  const [quintals, setQuintals] = useState('20')
  const [ratePerQuintal, setRatePerQuintal] = useState('2425')

  const totalEstimate = (Number(quintals) || 0) * (Number(ratePerQuintal) || 0)

  return (
    <div className="space-y-5">
      <PageHeader
        title="मंडी भाव और आमदनी कैलकुलेटर"
        subtitle="नज़दीकी मंडी का ताज़ा भाव पूछें और अपनी उपज का अनुमानित मूल्य जोड़ें"
        icon={MandiIcon}
        iconBg="bg-orange-100 text-orange-800"
        onBack={onBack}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-3xl border border-orange-200 p-5 space-y-4 shadow-xs">
          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">1. फसल चुनें</label>
            <div className="grid grid-cols-3 gap-2">
              {['गेहूँ', 'धान', 'आलू', 'सरसों', 'प्याज', 'टमाटर'].map(c => (
                <button
                  key={c}
                  type="button"
                  onClick={() => setCrop(c)}
                  className={`py-2.5 rounded-xl text-sm font-bold border ${
                    crop === c ? 'bg-orange-600 text-white border-orange-600' : 'bg-white border-gray-300 text-gray-700'
                  }`}
                >
                  {c}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">2. ज़िला मंडी चुनें</label>
            <div className="flex flex-wrap gap-1.5">
              {districts.map(d => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDistrict(d)}
                  className={`px-3 py-1.5 rounded-full text-xs sm:text-sm font-bold border ${
                    district === d ? 'bg-orange-600 text-white border-orange-600' : 'bg-white text-gray-700 border-gray-300'
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>

          <button
            type="button"
            onClick={() => onAskChat(`${district} मंडी में ${crop} का ताज़ा भाव बताएं`)}
            className="w-full bg-orange-600 hover:bg-orange-700 text-white font-extrabold py-4 px-5 rounded-2xl text-base flex items-center justify-center gap-2 min-h-[56px] shadow-md"
          >
            <ChatIcon className="w-5 h-5" />
            <span>{district} मंडी का लाइव भाव पूछें</span>
          </button>
        </div>

        {/* Offline Manual Crop Value Calculator */}
        <div className="bg-orange-50 rounded-3xl border border-orange-200 p-5 space-y-4 shadow-xs">
          <h3 className="text-lg font-extrabold text-orange-950">उपज बिक्री कैलकुलेटर (ऑफ़लाइन)</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-bold text-orange-900 mb-1">उपज की मात्रा (क्विंटल में)</label>
              <input
                type="number"
                min="0"
                value={quintals}
                onChange={e => setQuintals(e.target.value)}
                className="w-full border-2 border-orange-200 focus:border-orange-500 rounded-xl p-3 text-lg font-bold bg-white outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-orange-900 mb-1">अनुमानित भाव (₹ / क्विंटल)</label>
              <input
                type="number"
                min="0"
                value={ratePerQuintal}
                onChange={e => setRatePerQuintal(e.target.value)}
                className="w-full border-2 border-orange-200 focus:border-orange-500 rounded-xl p-3 text-lg font-bold bg-white outline-none"
              />
            </div>
          </div>

          <div className="bg-white rounded-2xl p-4 border border-orange-200">
            <p className="text-xs font-bold text-gray-600">कुल अनुमानित मूल्य</p>
            <p className="text-3xl font-extrabold text-orange-700 mt-1">
              ₹ {totalEstimate.toLocaleString('en-IN')}
            </p>
            <p className="text-xs text-gray-500 mt-1">
              {quintals || 0} क्विंटल × ₹{ratePerQuintal || 0} (यह केवल आपका मैनुअल हिसाब है; वास्तविक मंडी दाम ऊपर बटन से पूछें।)
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export function SoilLandingPage({ profile, onBack, onAskChat }) {
  const [soilType, setSoilType] = useState(profile.soil_type || 'दोमट')
  const [phRange, setPhRange] = useState('सामान्य (6.5 - 7.5)')
  const [residueMethod, setResidueMethod] = useState('मल्चिंग / हैप्पी सीडर')

  return (
    <div className="space-y-5">
      <PageHeader
        title="मिट्टी और टिकाऊ खेती केंद्र"
        subtitle="मिट्टी की जांच, जैविक खाद और पराली प्रबंधन के सुरक्षित उपाय"
        icon={SoilSproutIcon}
        iconBg="bg-lime-100 text-lime-800"
        onBack={onBack}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-3xl border border-lime-300 p-5 space-y-4 shadow-xs">
          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">1. आपकी मिट्टी का प्रकार</label>
            <div className="flex flex-wrap gap-2">
              {['दोमट', 'बलुई दोमट', 'चिकनी', 'काली', 'ऊसर'].map(s => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setSoilType(s)}
                  className={`px-3.5 py-2 rounded-xl text-sm font-bold border ${
                    soilType === s ? 'bg-lime-700 text-white border-lime-700' : 'bg-white border-gray-300 text-gray-700'
                  }`}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">2. मिट्टी का pH स्तर (यदि पता हो)</label>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              {['अम्लीय (< 6.5)', 'सामान्य (6.5 - 7.5)', 'क्षारीय / ऊसर (> 7.5)'].map(p => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setPhRange(p)}
                  className={`py-2.5 px-3 rounded-xl text-xs sm:text-sm font-bold border ${
                    phRange === p ? 'bg-lime-700 text-white border-lime-700' : 'bg-white border-gray-300 text-gray-700'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">3. फसल अवशेष (पराली) प्रबंधन तरीका</label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {['मल्चिंग / हैप्पी सीडर', 'कम्पोस्ट / जैविक खाद', 'डी-कम्पोज़र उपयोग', 'पशु चारा / बेलर'].map(m => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setResidueMethod(m)}
                  className={`py-2.5 px-3 rounded-xl text-sm font-semibold border ${
                    residueMethod === m ? 'bg-lime-50 border-lime-600 text-lime-950' : 'bg-white border-gray-200 text-gray-700'
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="bg-lime-50 rounded-3xl border border-lime-300 p-6 flex flex-col justify-between gap-5">
          <div className="space-y-3">
            <h3 className="text-xl font-extrabold text-lime-950">टिकाऊ खेती का सुरक्षित नियम</h3>
            <div className="bg-white rounded-2xl p-4 border border-lime-200 text-sm text-gray-700 space-y-2">
              <p>• <strong>पराली कभी न जलाएँ:</strong> इससे मिट्टी के मित्र जीवाणु नष्ट होते हैं और भूमि की उपजाऊ शक्ति घटती है।</p>
              <p>• चुनी गई विधि: <strong>{residueMethod}</strong> ({soilType} मिट्टी, {phRange})।</p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onAskChat(`${soilType} मिट्टी (${phRange}) में "${residueMethod}" द्वारा फसल अवशेष प्रबंधन और मृदा स्वास्थ्य सुधार के उपाय बताएं`)}
            className="w-full bg-lime-700 hover:bg-lime-800 text-white font-extrabold py-4 px-5 rounded-2xl text-base flex items-center justify-center gap-2 min-h-[56px] shadow-md"
          >
            <ChatIcon className="w-5 h-5" />
            <span>मिट्टी व पराली सलाह रामू से पूछें</span>
          </button>
        </div>
      </div>
    </div>
  )
}

export function MarketplacePage({ apiBase, onBack }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)
  const [category, setCategory] = useState('')

  useEffect(() => {
    fetch(`${apiBase}/api/v1/marketplace`)
      .then(r => (r.ok ? r.json() : Promise.reject(new Error('bad status'))))
      .then(setData)
      .catch(() => setError(true))
  }, [apiBase])

  const items = (data?.items || []).filter(i => !category || i.category === category)

  return (
    <div className="space-y-5">
      <PageHeader
        title="कृषि सेवा निर्देशिका"
        subtitle="सरकारी और शोध संस्थानों की उपयोगी सेवाएँ (खरीद-बिक्री नहीं, केवल जानकारी)"
        icon={MandiIcon}
        iconBg="bg-teal-100 text-teal-800"
        onBack={onBack}
      />

      {error && (
        <p className="bg-amber-50 border border-amber-300 rounded-2xl p-4 text-sm font-semibold text-amber-900">
          निर्देशिका अभी लोड नहीं हो सकी। कृपया कुछ देर बाद फिर कोशिश करें।
        </p>
      )}

      {data && (
        <>
          <div className="flex flex-wrap gap-2">
            {[['', 'सभी'], ...Object.entries(data.categories)].map(([key, label]) => (
              <button
                key={key || 'all'}
                type="button"
                onClick={() => setCategory(key)}
                className={`px-3.5 py-2 rounded-xl text-sm font-bold border ${
                  category === key ? 'bg-teal-700 text-white border-teal-700' : 'bg-white border-gray-300 text-gray-700'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {items.map(item => (
              <div key={item.id} className="bg-white rounded-2xl border border-gray-200 p-5 space-y-2 shadow-xs">
                <span className="text-xs font-bold text-teal-800 bg-teal-50 px-2.5 py-1 rounded-full">
                  {data.categories[item.category]}
                </span>
                <h3 className="text-lg font-extrabold text-ramu-dark">{item.name}</h3>
                <p className="text-sm text-gray-700">{item.description}</p>
                {item.contact && (
                  <p className="text-sm font-bold text-ramu-dark">
                    📞 {item.contact}
                    {!item.contact_verified && (
                      <span className="ml-2 text-xs font-semibold text-amber-800 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded-full">
                        अपुष्ट — आधिकारिक स्रोत से जाँचें
                      </span>
                    )}
                  </p>
                )}
                {item.url && (
                  <div className="flex flex-wrap items-center gap-2">
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-block text-sm font-bold text-teal-700 underline"
                    >
                      वेबसाइट देखें →
                    </a>
                    {!item.url_verified && (
                      <span className="text-xs font-semibold text-amber-800 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded-full">
                        लिंक अपुष्ट
                      </span>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
          <p className="text-xs text-gray-600">{data.disclaimer}</p>
        </>
      )}
    </div>
  )
}
