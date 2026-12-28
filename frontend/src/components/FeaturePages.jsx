import { useState, useEffect, useRef } from 'react'
import {
  WeatherIcon,
  WheatIcon,
  LeafAlertIcon,
  MandiIcon,
  SoilSproutIcon,
  CameraIcon,
  ChatIcon,
  LocationIcon,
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

const normalizeSearch = value => String(value || '').normalize('NFKC').toLocaleLowerCase('en-IN').trim()
const DISTRICT_ALIASES = {
  'बरेली': 'bareilly', 'लखनऊ': 'lucknow', 'कानपुर नगर': 'kanpur kanpur nagar', 'कानपुर देहात': 'kanpur dehat',
  'कानपुर': 'kanpur', 'आगरा': 'agra', 'वाराणसी': 'varanasi', 'प्रयागराज': 'prayagraj allahabad', 'मेरठ': 'meerut',
  'गोरखपुर': 'gorakhpur', 'अलीगढ़': 'aligarh', 'झाँसी': 'jhansi', 'झांसी': 'jhansi',
}
const CROP_ALIASES = {
  wheat: ['wheat'], rice: ['rice', 'paddy'], mustard: ['mustard'], maize: ['maize', 'corn'],
  sugarcane: ['sugarcane', 'sugar cane'], potato: ['potato'], gram: ['gram', 'chickpea'],
  pulses: ['pulse', 'pulses', 'legume'], vegetables: ['vegetable', 'vegetables'],
}
const STAGE_ALIASES = {
  'बुवाई': ['sowing', 'planting'], 'अंकुरण': ['germination', 'emergence'], 'कल्ले निकलना': ['tillering'],
  'गांठ बनना': ['stem elongation', 'jointing', 'booting'], 'बालियां निकलना': ['ear emergence', 'heading', 'panicle emergence'],
  'दाना भरना': ['grain filling', 'grain fill'], 'पकने की अवस्था': ['maturity', 'ripening'], 'नर्सरी/रोपाई': ['nursery', 'transplanting'],
  'शाखा बनना': ['branching'], 'फूल आना': ['flowering', 'flower'], 'फली बनना': ['pod formation', 'pod filling'],
  'शाकीय वृद्धि': ['vegetative growth'], 'फूल/रेशा आना': ['tasseling', 'silking'], 'तेज़ बढ़वार': ['grand growth'],
  'गांठ/पकना': ['cane maturity'], 'कंद बनना': ['tuber formation'], 'कंद बढ़ना': ['tuber bulking'], 'रोपाई': ['planting', 'transplanting'],
  'फल बनना': ['fruiting', 'fruit formation'], 'तोड़ाई': ['harvesting', 'picking'], 'रोपाई/अंकुरण': ['transplanting', 'germination'],
  'बुवाई पूर्व पलेवा': ['pre-sowing irrigation', 'pre-sowing'],
}

const profileCrops = profile => [...new Set([
  ...(Array.isArray(profile?.current_crops) ? profile.current_crops : []),
  ...(Array.isArray(profile?.primary_crops) ? profile.primary_crops : []),
].filter(Boolean))]

const profileCrop = profile => profileCrops(profile)[0] || ''

const profileAreaUnit = value => {
  const unit = String(value || '').toLocaleLowerCase('hi')
  if (unit.includes('hectare') || unit.includes('हेक्टेयर')) return 'hectare'
  if (unit.includes('bigha') || unit.includes('बीघा') || unit.includes('बिघा')) return 'bigha'
  return 'acre'
}

const residueLabelForCrop = crop => crop === 'धान' ? 'धान का पुआल' : `${crop || 'गेहूँ'} का अवशेष`

function SearchableOptionField({ value, placeholder, options, onSelect, ariaLabel }) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const wrapperRef = useRef(null)
  const inputRef = useRef(null)
  const selected = options.find(option => option.value === value)
  const normalizedQuery = normalizeSearch(query)
  const filtered = options.filter(option => !normalizedQuery || normalizeSearch(`${option.label} ${option.search || ''}`).includes(normalizedQuery))

  useEffect(() => {
    if (!open) return undefined
    const outside = event => { if (!wrapperRef.current?.contains(event.target)) setOpen(false) }
    const escape = event => { if (event.key === 'Escape') setOpen(false) }
    document.addEventListener('mousedown', outside)
    document.addEventListener('keydown', escape)
    requestAnimationFrame(() => inputRef.current?.focus())
    return () => {
      document.removeEventListener('mousedown', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [open])

  return <div ref={wrapperRef} className="relative">
    {open ? <div className="rounded-xl border-2 border-gray-200 bg-white">
      <input ref={inputRef} value={query} onChange={event => setQuery(event.target.value)} className="w-full rounded-xl px-3 py-3 outline-none" placeholder={placeholder} role="combobox" aria-label={ariaLabel} aria-autocomplete="list" aria-expanded="true" />
      <div className="max-h-52 overflow-y-auto border-t border-gray-100 py-1" role="listbox">
        {filtered.length > 0 ? filtered.map(option => <button type="button" key={option.value} onMouseDown={event => event.preventDefault()} onClick={() => { onSelect(option.value); setQuery(''); setOpen(false) }} className="block w-full px-3 py-2 text-left text-sm hover:bg-sky-50" role="option">{option.label}</button>) : <p className="px-3 py-2 text-sm text-gray-500">कोई विकल्प नहीं मिला</p>}
      </div>
    </div> : <button type="button" onClick={() => { setQuery(''); setOpen(true) }} className="w-full rounded-xl border-2 border-gray-200 px-3 py-3 text-left font-normal text-gray-700">{selected?.label || placeholder}</button>}
  </div>
}

function AgentAdvicePanel({ apiBase, sessionId, sessionToken, agent, message, disabled = false }) {
  const [state, setState] = useState('idle')
  const [response, setResponse] = useState('')

  const askAgent = async () => {
    if (!sessionId) {
      setResponse('एजेंट सलाह के लिए पहले लॉगिन करें।')
      return
    }
    setState('loading')
    setResponse('')
    try {
      const result = await fetch(`${apiBase}/api/v1/agent-demo`, {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json',
          ...(sessionToken ? { 'X-Session-Token': sessionToken } : {}),
        },
        body: JSON.stringify({ agent, message, session_id: sessionId }),
      })
      const data = await result.json().catch(() => ({}))
      if (!result.ok) throw new Error(data.detail || 'एजेंट सलाह अभी उपलब्ध नहीं है।')
      setResponse(data.response || 'एजेंट ने अभी कोई सलाह नहीं दी।')
      setState('ready')
    } catch (error) {
      setResponse(error.message || 'एजेंट सलाह अभी उपलब्ध नहीं है।')
      setState('error')
    }
  }

  return <div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4">
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <p className="text-xs font-extrabold uppercase tracking-wide text-emerald-700">AI Agent सहायता</p>
        <p className="mt-1 text-sm text-emerald-950">इस module के agent से आपके चुने हुए विवरण पर विस्तृत सलाह लें।</p>
      </div>
      <button type="button" onClick={askAgent} disabled={disabled || state === 'loading'} className="rounded-xl bg-ramu-accent px-4 py-2.5 text-sm font-extrabold text-white hover:bg-ramu-dark disabled:cursor-not-allowed disabled:opacity-60">
        {state === 'loading' ? 'सलाह तैयार हो रही है…' : 'AI agent से सलाह लें'}
      </button>
    </div>
    {response && <p className="mt-3 rounded-xl border border-emerald-200 bg-white p-3 text-sm leading-6 text-ramu-text" aria-live="polite">{response}</p>}
  </div>
}

export function WeatherLandingPage({ districts, profile, apiBase, sessionId, sessionToken, onBack, onAskChat }) {
  const [district, setDistrict] = useState(profile.district || '')
  const [districtOptions, setDistrictOptions] = useState(districts.map(name => ({ name, english_name: DISTRICT_ALIASES[name] || '' })))
  const savedCrops = profileCrops(profile)
  const [crop, setCrop] = useState(profileCrop(profile))
  const [stage, setStage] = useState('')
  const [weather, setWeather] = useState(null)
  const [weatherState, setWeatherState] = useState('idle')
  const [weatherRetry, setWeatherRetry] = useState(0)

  const stageMap = {
    wheat: ['बुवाई', 'अंकुरण', 'कल्ले निकलना', 'गांठ बनना', 'बालियां निकलना', 'दाना भरना', 'पकने की अवस्था'],
    rice: ['नर्सरी/रोपाई', 'कल्ले निकलना', 'गांठ बनना', 'बालियां निकलना', 'दाना भरना', 'पकने की अवस्था'],
    mustard: ['बुवाई', 'अंकुरण', 'शाखा बनना', 'फूल आना', 'फली बनना', 'पकने की अवस्था'],
    maize: ['बुवाई', 'अंकुरण', 'शाकीय वृद्धि', 'फूल/रेशा आना', 'दाना भरना', 'पकने की अवस्था'],
    sugarcane: ['रोपाई/अंकुरण', 'कल्ले निकलना', 'तेज़ बढ़वार', 'गांठ/पकना'],
    potato: ['रोपाई', 'अंकुरण', 'कंद बनना', 'कंद बढ़ना', 'पकने की अवस्था'],
    gram: ['बुवाई', 'अंकुरण', 'शाखा बनना', 'फूल आना', 'फली बनना', 'पकने की अवस्था'],
    pulses: ['बुवाई', 'अंकुरण', 'शाकीय वृद्धि', 'फूल आना', 'फली बनना', 'पकने की अवस्था'],
    vegetables: ['रोपाई/अंकुरण', 'शाकीय वृद्धि', 'फूल आना', 'फल बनना', 'तोड़ाई'],
  }

  const cropKey = value => {
    const text = String(value || '').toLocaleLowerCase('hi')
    if (text.includes('गेहूँ') || text.includes('wheat')) return 'wheat'
    if (text.includes('धान') || text.includes('rice') || text.includes('paddy')) return 'rice'
    if (text.includes('सरसों') || text.includes('mustard')) return 'mustard'
    if (text.includes('मक्का') || text.includes('maize')) return 'maize'
    if (text.includes('गन्ना') || text.includes('sugarcane')) return 'sugarcane'
    if (text.includes('आलू') || text.includes('potato')) return 'potato'
    if (text.includes('चना') || text.includes('gram')) return 'gram'
    if (text.includes('दलहन') || text.includes('pulse')) return 'pulses'
    if (text.includes('सब्जी') || text.includes('vegetable')) return 'vegetables'
    return null
  }

  const stages = stageMap[cropKey(crop)] || []
  const districtChoices = districtOptions.map(option => ({ value: option.name, label: option.name, search: `${option.english_name || ''} ${DISTRICT_ALIASES[option.name] || ''}` }))
  const cropChoices = savedCrops.map(value => ({ value, label: value, search: (CROP_ALIASES[cropKey(value)] || []).join(' ') }))
  const stageChoices = stages.map(value => ({ value, label: value, search: (STAGE_ALIASES[value] || []).join(' ') }))

  useEffect(() => {
    setDistrict(profile.district || '')
  }, [profile.district])

  useEffect(() => {
    fetch(`${apiBase}/api/v1/locations/districts`)
      .then(response => response.ok ? response.json() : Promise.reject(new Error('districts unavailable')))
      .then(data => { if (Array.isArray(data.districts)) setDistrictOptions(data.districts) })
      .catch(() => {})
  }, [apiBase])

  useEffect(() => {
    setCrop(current => savedCrops.includes(current) ? current : (savedCrops[0] || ''))
    setStage('')
  }, [profile.current_crops, profile.primary_crops])

  useEffect(() => {
    if (stage && !stages.includes(stage)) setStage('')
  }, [crop])

  useEffect(() => {
    if (!district || !crop || !stage) {
      setWeather(null)
      setWeatherState('idle')
      return undefined
    }
    let active = true
    setWeather(null)
    setWeatherState('loading')
    fetch(`${apiBase}/api/v1/weather?district=${encodeURIComponent(district)}&crop=${encodeURIComponent(crop)}&stage=${encodeURIComponent(stage)}`)
      .then(response => response.ok ? response.json() : Promise.reject(new Error('unavailable')))
      .then(data => { if (active) { setWeather(data); setWeatherState('ready') } })
      .catch(() => { if (active) { setWeather(null); setWeatherState('unavailable') } })
    return () => { active = false }
  }, [apiBase, district, crop, stage, weatherRetry])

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
          <SearchableOptionField value={district} placeholder="जिला खोजें" options={districtChoices} onSelect={setDistrict} ariaLabel="जिला खोजें" />

          <div className="pt-2">
            <label className="block text-sm font-bold text-ramu-dark mb-2">2. फसल चुनें</label>
            {savedCrops.length > 0 ? <SearchableOptionField value={crop} placeholder="फसल खोजें" options={cropChoices} onSelect={value => { setCrop(value); setStage('') }} ariaLabel="फसल खोजें" /> : <p className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-sm text-amber-900">आपकी वर्तमान फसल उपलब्ध नहीं है। विश्लेषण के लिए पहले मेरा खेत में वर्तमान फसल जोड़ें।</p>}
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">3. फसल की वर्तमान अवस्था</label>
            {crop && stages.length > 0 ? <SearchableOptionField value={stage} placeholder="अवस्था खोजें" options={stageChoices} onSelect={setStage} ariaLabel="फसल अवस्था खोजें" /> : <p className="text-sm text-gray-500">पहले फसल चुनें; उसी फसल की उपलब्ध अवस्थाएँ यहाँ दिखेंगी।</p>}
          </div>
        </div>

        <div className="bg-gradient-to-br from-sky-700 to-sky-900 text-white rounded-3xl p-6 flex flex-col justify-between gap-6 shadow-md">
          <div className="space-y-3">
            <span className="inline-block bg-white/15 px-3 py-1 rounded-full text-xs font-bold">
              चयनित विवरण
            </span>
            <h3 className="text-2xl font-extrabold">{district || 'जिला चुनें'}{crop ? ` — ${crop}` : ''}</h3>
            {stage && <p className="text-sky-100 text-sm leading-relaxed">अवस्था: <strong>{stage}</strong></p>}
            <div className="bg-white/10 rounded-2xl p-4 text-sm text-sky-50 space-y-1.5">
              {weatherState === 'loading' && <p>मौसम की जानकारी लोड हो रही है…</p>}
              {weatherState === 'idle' && <p>विश्लेषण के लिए जिला, फसल और फसल अवस्था चुनें।</p>}
              {weatherState === 'unavailable' && <><p>इस जिले के लिए लाइव मौसम अभी उपलब्ध नहीं है। स्थानीय वर्षा और खेत की नमी भी जाँचें।</p><button type="button" onClick={() => setWeatherRetry(value => value + 1)} className="mt-2 rounded-lg bg-white/20 px-3 py-2 text-xs font-bold text-white hover:bg-white/30">फिर कोशिश करें</button></>}
              {weather?.current && <><p>स्थिति: {weather.current.condition || 'उपलब्ध नहीं'} · तापमान: {weather.current.temperature_2m ?? 'उपलब्ध नहीं'}°C · नमी: {weather.current.relative_humidity_2m ?? 'उपलब्ध नहीं'}%</p><p>अभी वर्षा: {weather.current.precipitation ?? 'उपलब्ध नहीं'} mm · हवा: {weather.current.wind_speed_10m ?? 'उपलब्ध नहीं'} km/h</p><p>अगले 48 घंटे: वर्षा {weather.daily?.precipitation_sum?.slice?.(0, 2).filter(v => v !== null && v !== undefined).reduce((sum, value) => sum + value, 0) ?? 'उपलब्ध नहीं'} mm · अधिकतम वर्षा संभावना {Math.max(...(weather.daily?.precipitation_probability_max?.slice?.(0, 2).filter(v => v !== null && v !== undefined) || [0]))}%</p><p className="text-xs text-sky-200">स्रोत: {weather.source} · अंतिम अपडेट: {weather.updated_at || 'समय उपलब्ध नहीं'}</p></>}
              {weather?.analysis?.recommendations?.length > 0 && <div className="border-t border-white/20 pt-3 mt-3"><p className="font-extrabold mb-2">मौसम और सिंचाई विश्लेषण</p>{weather.analysis.recommendations.map((recommendation, index) => <p key={index} className="mb-2">{index + 1}. {recommendation}</p>)}</div>}
            </div>
          </div>

          <button
            type="button"
            onClick={() => onAskChat(`${district || 'मेरे जिले'} का मौसम और ${crop || 'मेरी फसल'} की ${stage || 'वर्तमान'} अवस्था में सिंचाई सलाह समझाएं`)}
            className="w-full bg-amber-400 hover:bg-amber-300 text-ramu-dark font-extrabold py-4 px-5 rounded-2xl text-base flex items-center justify-center gap-2 shadow-lg min-h-[56px]"
          >
            <ChatIcon className="w-5 h-5" />
            <span>और जानकारी चाहिए? RAMU से चैट में पूछें।</span>
          </button>
          <AgentAdvicePanel
            apiBase={apiBase}
            sessionId={sessionId}
            sessionToken={sessionToken}
            agent="weather_water"
            message={`${district || 'मेरे जिले'} में ${crop || 'मेरी फसल'} की ${stage || 'वर्तमान'} अवस्था में मौसम और सिंचाई सलाह समझाएं`}
            disabled={!district || !crop || !stage}
          />
        </div>
      </div>
    </div>
  )
}

export function CropPlanningLandingPage({ districts, profile, apiBase, sessionId, sessionToken, onBack, onAskChat }) {
  const savedCrops = profileCrops(profile)
  const [crop, setCrop] = useState(profileCrop(profile))
  const [sowingWindow, setSowingWindow] = useState('')
  const [region, setRegion] = useState(profile.district || '')
  const [districtOptions, setDistrictOptions] = useState(districts.map(name => ({ name, english_name: DISTRICT_ALIASES[name] || '' })))
  const [area, setArea] = useState(profile.land_area ?? '')
  const [areaUnit, setAreaUnit] = useState(profileAreaUnit(profile.land_unit))
  const [soil, setSoil] = useState(profile.soil_type || '')
  const [irrigation, setIrrigation] = useState(profile.irrigation_available || '')
  const [plan, setPlan] = useState(null)
  const [planState, setPlanState] = useState('idle')
  const [planError, setPlanError] = useState('')

  const cropOptions = [
    ['गेहूँ', 'wheat'], ['धान', 'rice paddy'], ['सरसों', 'mustard'], ['आलू', 'potato'],
    ['मक्का', 'maize corn'], ['चना', 'gram chickpea'],
  ].map(([value, search]) => ({ value, label: value, search }))
  const districtChoices = districtOptions.map(option => ({ value: option.name, label: option.name, search: `${option.english_name || ''} ${DISTRICT_ALIASES[option.name] || ''}` }))
  const sowingOptions = [
    { value: 'जल्दी बुवाई', label: 'जल्दी बुवाई', search: 'early' },
    { value: 'समय पर बुवाई', label: 'समय पर बुवाई', search: 'on time timely' },
    { value: 'देर से बुवाई', label: 'देर से बुवाई', search: 'late delayed' },
  ]

  useEffect(() => {
    fetch(`${apiBase}/api/v1/locations/districts`)
      .then(response => response.ok ? response.json() : Promise.reject(new Error('districts unavailable')))
      .then(data => { if (Array.isArray(data.districts)) setDistrictOptions(data.districts) })
      .catch(() => {})
  }, [apiBase])

  useEffect(() => {
    setCrop(current => savedCrops.includes(current) ? current : (savedCrops[0] || ''))
    setRegion(profile.district || '')
    setArea(profile.land_area ?? '')
    setAreaUnit(profileAreaUnit(profile.land_unit))
    setSoil(profile.soil_type || '')
    setIrrigation(profile.irrigation_available || '')
    setPlan(null)
  }, [profile.district, profile.land_area, profile.land_unit, profile.soil_type, profile.irrigation_available, profile.current_crops, profile.primary_crops])

  const generatePlan = async () => {
    setPlanError('')
    if (!crop || !region || !sowingWindow || !area || Number(area) <= 0) {
      setPlanError('कृपया फसल, जिला, बुवाई का समय और सकारात्मक क्षेत्रफल चुनें।')
      return
    }
    setPlan(null)
    setPlanState('loading')
    try {
      const response = await fetch(`${apiBase}/api/v1/crop-plan`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ crop, district: region, sowing_timing: sowingWindow, area: Number(area), area_unit: areaUnit, soil_type: soil || null, irrigation: irrigation || null }) })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'योजना तैयार नहीं हो सकी।')
      setPlan(data)
      setPlanState('ready')
    } catch (error) {
      setPlanError(error.message || 'योजना तैयार नहीं हो सकी।')
      setPlanState('error')
    }
  }

  const sectionLabels = { seed_varieties: '1. उपयुक्त बीज/किस्म', land_preparation: '2. भूमि तैयारी और बुवाई', fertilizer: '3. उर्वरक और पोषण', irrigation: '4. सिंचाई योजना', protection: '5. फसल सुरक्षा', harvest: '6. कटाई और उत्पादन अनुमान', economics: '7. लागत और आर्थिक विश्लेषण' }

  return (
    <div className="space-y-5">
      <PageHeader
        title="फसल बुवाई और किस्म योजना"
        subtitle="एक फसल, क्षेत्र और बुवाई समय चुनकर अपना क्षेत्र-आधारित प्लान बनाएँ"
        icon={WheatIcon}
        iconBg="bg-emerald-100 text-emerald-800"
        onBack={onBack}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-3xl border border-emerald-200 p-5 space-y-4 shadow-xs">
          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">1. फसल चुनें</label>
            <SearchableOptionField value={crop} placeholder="फसल खोजें" options={cropOptions} onSelect={value => { setCrop(value); setPlan(null) }} ariaLabel="फसल खोजें" />
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">2. बुवाई का समय</label>
            <SearchableOptionField value={sowingWindow} placeholder="बुवाई का समय चुनें" options={sowingOptions} onSelect={value => { setSowingWindow(value); setPlan(null) }} ariaLabel="बुवाई का समय" />
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">3. आपका जिला</label>
            <SearchableOptionField value={region} placeholder="जिला खोजें" options={districtChoices} onSelect={value => { setRegion(value); setPlan(null) }} ariaLabel="जिला खोजें" />
          </div>

          <div>
            <label className="block text-sm font-bold text-ramu-dark mb-2">आप इस फसल की कितनी जमीन पर बुवाई करना चाहते हैं?</label>
            <div className="flex gap-2">
              <input type="number" min="0.01" step="0.01" value={area} onChange={event => { setArea(event.target.value); setPlan(null) }} className="w-1/2 rounded-xl border-2 border-gray-200 px-3 py-3" placeholder="क्षेत्रफल" />
              <select value={areaUnit} onChange={event => { setAreaUnit(event.target.value); setPlan(null) }} className="flex-1 rounded-xl border-2 border-gray-200 px-3 py-3"><option value="acre">एकड़</option><option value="hectare">हेक्टेयर</option><option value="bigha" disabled>बीघा (रूपांतरण उपलब्ध नहीं)</option></select>
            </div>
            <p className="text-xs text-gray-500 mt-1">यह चुनी हुई फसल का क्षेत्र है, आपकी पूरी जमीन नहीं।</p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-sm font-bold text-ramu-dark">मिट्टी (इस प्लान के लिए)<select value={soil} onChange={event => { setSoil(event.target.value); setPlan(null) }} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3"><option value="">प्रोफ़ाइल से उपलब्ध नहीं</option>{soil && !['दोमट मिट्टी', 'बलुई मिट्टी', 'चिकनी मिट्टी', 'जलोढ़ मिट्टी'].includes(soil) && <option value={soil}>{soil}</option>}<option>दोमट मिट्टी</option><option>बलुई मिट्टी</option><option>चिकनी मिट्टी</option><option>जलोढ़ मिट्टी</option></select></label>
            <label className="block text-sm font-bold text-ramu-dark">सिंचाई (इस प्लान के लिए)<select value={irrigation} onChange={event => { setIrrigation(event.target.value); setPlan(null) }} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3"><option value="">प्रोफ़ाइल से उपलब्ध नहीं</option>{irrigation && !['वर्षा आधारित', 'नहर', 'ट्यूबवेल', 'बोरवेल', 'कुआँ'].includes(irrigation) && <option value={irrigation}>{irrigation}</option>}<option>वर्षा आधारित</option><option>नहर</option><option>ट्यूबवेल</option><option>बोरवेल</option><option>कुआँ</option></select></label>
          </div>
        </div>

        <div className="bg-white rounded-3xl border border-emerald-200 p-5 flex flex-col justify-between gap-5 shadow-xs">
          <div className="space-y-3"><h3 className="text-lg font-extrabold text-ramu-dark">चुने हुए प्लान का सार</h3><p className="text-sm text-gray-700">फसल: <strong>{crop || 'चुनें'}</strong></p><p className="text-sm text-gray-700">जिला: <strong>{region || 'चुनें'}</strong></p><p className="text-sm text-gray-700">बुवाई: <strong>{sowingWindow || 'चुनें'}</strong></p><p className="text-sm text-gray-700">क्षेत्र: <strong>{area ? `${area} ${areaUnit === 'acre' ? 'एकड़' : 'हेक्टेयर'}` : 'भरें'}</strong></p>{planError && <p className="rounded-xl bg-red-50 border border-red-200 p-3 text-sm text-red-800">{planError}</p>}</div>

          <button
            type="button"
            onClick={generatePlan}
            disabled={planState === 'loading'}
            className="w-full bg-ramu-accent hover:bg-ramu-dark text-white font-extrabold py-4 px-5 rounded-2xl text-base flex items-center justify-center gap-2 min-h-[56px] shadow-md disabled:opacity-60"
          >
            <span>{planState === 'loading' ? 'योजना तैयार हो रही है…' : 'फसल योजना बनाएँ'}</span>
          </button>
        </div>
      </div>
      {planState === 'ready' && plan && <div className="space-y-4"><div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 text-sm text-emerald-950">यह योजना <strong>{plan.inputs.area} {plan.inputs.area_unit === 'acre' ? 'एकड़' : 'हेक्टेयर'}</strong> क्षेत्र के लिए है। आंतरिक गणना: {plan.inputs.area_hectares || 'उपलब्ध नहीं'} हेक्टेयर। {plan.data_type === 'DEMO DATA' && <span className="ml-2 inline-flex rounded-full bg-amber-200 px-2 py-0.5 text-xs font-extrabold text-amber-950">DEMO DATA</span>}</div>{Object.entries(plan.sections).map(([key, section]) => <section key={key} className="bg-white rounded-2xl border border-gray-200 p-5 shadow-xs"><div className="flex items-center justify-between gap-3"><h3 className="text-lg font-extrabold text-ramu-dark">{sectionLabels[key]}</h3><span className={`text-xs font-bold px-2 py-1 rounded-full ${section.data_type === 'DEMO DATA' ? 'bg-amber-200 text-amber-950' : section.status === 'available' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-900'}`}>{section.data_type === 'DEMO DATA' ? 'DEMO DATA' : section.status === 'available' ? 'सत्यापित डेटा' : 'डेटा उपलब्ध नहीं'}</span></div><p className="text-sm text-gray-700 mt-2">{section.message}</p>{section.details && <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-3">{section.details.map(detail => <div key={detail.label} className="rounded-xl bg-ramu-bg p-3 text-sm"><p className="text-gray-500">{detail.label}</p><p className="font-bold text-ramu-dark mt-1">{detail.value}</p></div>)}</div>}{section.items && <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-3">{section.items.map(item => <div key={item.name} className="rounded-xl bg-ramu-bg p-3 text-sm"><strong>{item.name}</strong><p className="text-gray-700 mt-1">{item.why}</p><p className="text-gray-600 mt-1">अवधि: {item.duration}</p><p className="text-gray-600 mt-1">सीमा: {item.limitations}</p></div>)}</div>}{section.source && <p className="text-xs text-gray-500 mt-3">स्रोत: {section.source.title}, {section.source.authority}{section.source.page ? `, पृष्ठ ${section.source.page}` : ''}</p>}<button type="button" onClick={() => onAskChat(`${region} में ${crop} की ${sowingWindow} के लिए ${sectionLabels[key]} समझाएं`)} className="mt-3 text-sm font-bold text-ramu-accent hover:text-ramu-dark">इस बारे में और जानना है? RAMU से पूछें।</button></section>)}{plan.limitations?.length > 0 && <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 text-sm text-amber-950"><strong>सीमाएँ:</strong> {plan.limitations.join(' ')}</div>}<AgentAdvicePanel apiBase={apiBase} sessionId={sessionId} sessionToken={sessionToken} agent="crop_planning" message={`${region} में ${crop} की ${sowingWindow} के लिए फसल योजना और किस्म/बुवाई सलाह समझाएं`} /></div>}
    </div>
  )
}

export function CropHealthLandingPage({ profile, onBack, onAskChat, onOpenPhotoUpload }) {
  const [crop, setCrop] = useState(profileCrop(profile) || 'गेहूँ')
  const [symptoms, setSymptoms] = useState(['पत्तियाँ पीली पड़ना'])

  useEffect(() => {
    const savedCrop = profileCrop(profile)
    if (savedCrop) setCrop(savedCrop)
  }, [profile.current_crops, profile.primary_crops])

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

export function MandiLandingPage({ districts, profile, apiBase, onBack, onAskChat }) {
  const [crop, setCrop] = useState(profileCrop(profile) || 'गेहूँ')
  const [district, setDistrict] = useState(profile.district || districts[0])
  const [quintals, setQuintals] = useState('20')
  const [ratePerQuintal, setRatePerQuintal] = useState('')
  const [prices, setPrices] = useState(null)
  const [priceState, setPriceState] = useState('idle')
  const [priceRetry, setPriceRetry] = useState(0)

  const totalEstimate = (Number(quintals) || 0) * (Number(ratePerQuintal) || 0)

  useEffect(() => {
    setCrop(profileCrop(profile) || 'गेहूँ')
    if (profile.district) setDistrict(profile.district)
  }, [profile.district, profile.current_crops, profile.primary_crops])

  useEffect(() => {
    let active = true
    setPriceState('loading')
    fetch(`${apiBase}/api/v1/mandi?crop=${encodeURIComponent(crop)}&district=${encodeURIComponent(district)}`)
      .then(response => response.ok ? response.json() : Promise.reject(new Error('unavailable')))
      .then(data => { if (active) { setPrices(data); setPriceState('ready') } })
      .catch(() => { if (active) { setPrices(null); setPriceState('unavailable') } })
    return () => { active = false }
  }, [apiBase, crop, district, priceRetry])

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

        <div className="bg-orange-50 rounded-3xl border border-orange-200 p-5 space-y-3 shadow-xs">
          <h3 className="text-lg font-extrabold text-orange-950">उपलब्ध मंडी डेटा</h3>
          {priceState === 'loading' && <p className="text-sm text-orange-900">मंडी भाव लोड हो रहा है…</p>}
          {priceState === 'unavailable' && <><p className="text-sm text-orange-900">मंडी API उपलब्ध नहीं है। नीचे का हिसाब केवल मैनुअल अनुमान है।</p><button type="button" onClick={() => setPriceRetry(value => value + 1)} className="rounded-lg bg-white px-3 py-2 text-xs font-bold text-orange-800 border border-orange-200">फिर कोशिश करें</button></>}
          {priceState === 'ready' && <p className="text-xs text-orange-800">स्थिति: {prices?.status || 'उपलब्ध'} · स्रोत: {prices?.source || 'उपलब्ध स्रोत'} · भाव की तिथि रिकॉर्ड के अनुसार है।</p>}
          {priceState === 'ready' && !prices?.items?.length && <p className="text-sm text-orange-900">इस फसल और जिले के लिए कोई रिकॉर्ड नहीं मिला।</p>}
          {(prices?.items || []).slice(0, 5).map((item, index) => <div key={`${item.mandi}-${index}`} className="bg-white rounded-xl p-3 text-sm"><strong>{item.mandi}</strong> · {item.commodity}<br />न्यूनतम ₹{item.min_price || '—'} · अधिकतम ₹{item.max_price || '—'} · मॉडल ₹{item.modal_price || '—'}<br /><span className="text-xs text-gray-600">तिथि: {item.updated_at || '—'} · स्रोत: {item.source}</span></div>)}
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

  useEffect(() => {
    if (profile.soil_type) setSoilType(profile.soil_type)
  }, [profile.soil_type])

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

export function ResidueManagementPage({ apiBase, profile, districts, sessionId, sessionToken, onBack, onAskChat }) {
  const [crop, setCrop] = useState(profileCrop(profile) || 'गेहूँ')
  const [district, setDistrict] = useState(profile.district || '')
  const [districtOptions, setDistrictOptions] = useState(districts.map(name => ({ name, english_name: DISTRICT_ALIASES[name] || '' })))
  const [area, setArea] = useState(profile.land_area ?? '')
  const [areaUnit, setAreaUnit] = useState(profileAreaUnit(profile.land_unit))
  const [residueType, setResidueType] = useState(residueLabelForCrop(profileCrop(profile) || 'गेहूँ'))
  const [quantity, setQuantity] = useState('')
  const [machinery, setMachinery] = useState('')
  const [intendedUse, setIntendedUse] = useState('खेत में प्रबंधन')
  const [result, setResult] = useState(null)
  const [state, setState] = useState('idle')
  const [error, setError] = useState('')

  useEffect(() => {
    const savedCrop = profileCrop(profile) || 'गेहूँ'
    setCrop(savedCrop)
    setDistrict(profile.district || '')
    setArea(profile.land_area ?? '')
    setAreaUnit(profileAreaUnit(profile.land_unit))
    setResidueType(residueLabelForCrop(savedCrop))
    setResult(null)
  }, [profile.district, profile.land_area, profile.land_unit, profile.current_crops, profile.primary_crops])

  useEffect(() => {
    fetch(`${apiBase}/api/v1/locations/districts`).then(response => response.ok ? response.json() : Promise.reject(new Error('districts unavailable'))).then(data => { if (Array.isArray(data.districts)) setDistrictOptions(data.districts) }).catch(() => {})
  }, [apiBase])

  const districtChoices = districtOptions.map(option => ({ value: option.name, label: option.name, search: `${option.english_name || ''} ${DISTRICT_ALIASES[option.name] || ''}` }))
  const analyze = async () => {
    setError('')
    if (!district || !area || Number(area) <= 0) return setError('कृपया जिला और सकारात्मक क्षेत्रफल भरें।')
    setState('loading'); setResult(null)
    try {
      const response = await fetch(`${apiBase}/api/v1/residue-analysis`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ crop, district, area: Number(area), area_unit: areaUnit, residue_type: residueType, quantity: quantity ? Number(quantity) : null, machinery, intended_use: intendedUse }) })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'विश्लेषण उपलब्ध नहीं है।')
      setResult(data); setState('ready')
    } catch (err) { setError(err.message || 'विश्लेषण उपलब्ध नहीं है।'); setState('error') }
  }

  return <div className="space-y-5">
    <PageHeader title="फसल अवशेष और पराली प्रबंधन" subtitle="अवशेष जलाने के बजाय उपयोग, मशीनरी और संभावित सेवाएँ खोजें" icon={SoilSproutIcon} iconBg="bg-lime-100 text-lime-800" onBack={onBack} />
    <div className="bg-white rounded-3xl border border-lime-200 p-5 space-y-4 shadow-xs">
      <div className="flex items-center justify-between"><h3 className="text-lg font-extrabold text-ramu-dark">किसान की जानकारी</h3><span className="text-xs font-extrabold rounded-full bg-amber-200 text-amber-950 px-2 py-1">DEMO DATA</span></div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        <label className="text-sm font-bold text-ramu-dark">फसल<select value={crop} onChange={event => setCrop(event.target.value)} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3"><option>गेहूँ</option><option>धान</option></select></label>
        <label className="text-sm font-bold text-ramu-dark">जिला<div className="mt-1"><SearchableOptionField value={district} placeholder="जिला खोजें" options={districtChoices} onSelect={setDistrict} ariaLabel="जिला खोजें" /></div></label>
        <label className="text-sm font-bold text-ramu-dark">खेत का क्षेत्रफल<div className="mt-1 flex gap-2"><input type="number" min="0.01" step="0.01" value={area} onChange={event => setArea(event.target.value)} className="w-1/2 rounded-xl border-2 border-gray-200 px-3 py-3" placeholder="क्षेत्र" /><select value={areaUnit} onChange={event => setAreaUnit(event.target.value)} className="flex-1 rounded-xl border-2 border-gray-200 px-3 py-3"><option value="acre">एकड़</option><option value="hectare">हेक्टेयर</option><option value="bigha" disabled>बीघा (रूपांतरण उपलब्ध नहीं)</option></select></div></label>
        <label className="text-sm font-bold text-ramu-dark">अवशेष प्रकार<select value={residueType} onChange={event => setResidueType(event.target.value)} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3"><option>गेहूँ का अवशेष</option><option>धान का पुआल</option></select></label>
        <label className="text-sm font-bold text-ramu-dark">अनुमानित मात्रा (वैकल्पिक)<input type="number" min="0" step="0.1" value={quantity} onChange={event => setQuantity(event.target.value)} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3" placeholder="टन" /></label>
        <label className="text-sm font-bold text-ramu-dark">उपलब्ध मशीनरी<select value={machinery} onChange={event => setMachinery(event.target.value)} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3"><option value="">कोई नहीं/पता नहीं</option><option>Happy Seeder</option><option>Super Seeder</option><option>Straw Baler</option><option>Rotavator</option><option>Residue collection service</option></select></label>
      </div>
      <label className="block text-sm font-bold text-ramu-dark">आप क्या करना चाहते हैं?<select value={intendedUse} onChange={event => setIntendedUse(event.target.value)} className="mt-1 w-full rounded-xl border-2 border-gray-200 px-3 py-3"><option>खेत में प्रबंधन</option><option>बेचना</option><option>मशीनरी/सेवा ढूँढना</option><option>कम्पोस्ट/प्रसंस्करण देखना</option></select></label>
      {error && <p className="rounded-xl bg-red-50 border border-red-200 p-3 text-sm text-red-800">{error}</p>}
      <button type="button" onClick={analyze} disabled={state === 'loading'} className="w-full sm:w-auto bg-lime-700 hover:bg-lime-800 text-white font-extrabold rounded-xl px-5 py-3 disabled:opacity-60">{state === 'loading' ? 'विश्लेषण हो रहा है…' : 'अवशेष विकल्प खोजें'}</button>
      <AgentAdvicePanel apiBase={apiBase} sessionId={sessionId} sessionToken={sessionToken} agent="sustainable_farming" message={`${district || 'मेरे जिले'} में ${residueType} के लिए ${intendedUse} के व्यावहारिक विकल्प समझाएं`} disabled={!district || !area || Number(area) <= 0} />
    </div>
    {result && <div className="space-y-4"><div className="bg-lime-50 border border-lime-200 rounded-2xl p-4 text-sm text-lime-950"><span className="font-extrabold bg-amber-200 px-2 py-1 rounded-full text-amber-950">DEMO DATA</span><p className="mt-3">{result.soil_impact}</p><p className="mt-2">क्षेत्र: {result.inputs.area} {result.inputs.area_unit === 'acre' ? 'एकड़' : 'हेक्टेयर'} · आंतरिक गणना: {result.inputs.area_hectares} हेक्टेयर</p><p className="mt-2 text-gray-700">{result.message}</p></div><div className="bg-white rounded-2xl border border-gray-200 p-5"><h3 className="text-lg font-extrabold text-ramu-dark">उपयुक्त प्रबंधन विकल्प</h3><ul className="mt-3 list-disc pl-5 text-sm text-gray-700 space-y-1">{result.options.map(option => <li key={option}>{option}</li>)}</ul></div><div className="grid grid-cols-1 sm:grid-cols-2 gap-4">{result.matches.map(item => <div key={item.id} className="bg-white rounded-2xl border border-gray-200 p-5 space-y-2"><span className="inline-block text-xs font-extrabold bg-amber-200 text-amber-950 px-2 py-1 rounded-full">DEMO DATA</span><h3 className="font-extrabold text-ramu-dark">{item.name}</h3><p className="text-sm text-gray-600">{item.location} · {item.category === 'biomass_buyer' ? 'बायोमास खरीदार' : item.category === 'machinery_provider' ? 'मशीनरी/सेवा' : item.category === 'processing_unit' ? 'प्रसंस्करण इकाई' : 'कस्टम हायरिंग'}</p><p className="text-sm text-gray-700">{item.match_reason}</p><p className="text-sm text-gray-700">अवशेष: {item.supported_residue_types.join(', ')}</p><p className="text-sm font-bold text-ramu-dark">{item.price}</p><p className="text-sm">📞 {item.contact}</p></div>)}</div>{result.matches.length === 0 && <p className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-sm text-amber-900">इस चयन के लिए कोई demo match नहीं मिला।</p>}<button type="button" onClick={() => onAskChat(`${district} में ${residueType} के लिए ${intendedUse} विकल्प समझाएं`)} className="text-sm font-bold text-lime-800">और जानकारी चाहिए? RAMU से चैट में पूछें।</button></div>}
  </div>
}

export function MarketplacePage({ apiBase, onBack }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)
  const [category, setCategory] = useState('')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    fetch(`${apiBase}/api/v1/marketplace`)
      .then(r => (r.ok ? r.json() : Promise.reject(new Error('bad status'))))
      .then(value => { setData(value); setError(false) })
      .catch(() => setError(true))
  }, [apiBase, retry])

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
        <div className="bg-amber-50 border border-amber-300 rounded-2xl p-4 text-sm font-semibold text-amber-900">
          निर्देशिका अभी लोड नहीं हो सकी। कृपया कुछ देर बाद फिर कोशिश करें।
          <button type="button" onClick={() => { setError(false); setRetry(value => value + 1) }} className="mt-3 rounded-lg bg-white px-3 py-2 text-xs font-bold text-amber-900 border border-amber-200">फिर कोशिश करें</button>
        </div>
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
