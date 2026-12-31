import './base.css'
import './screen.css'
import { useLayoutEffect, useMemo, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { HugeiconsIcon as Icon } from '@hugeicons/react'
import {
  Activity01Icon, AlertCircleIcon, ArrowRight01Icon, BluetoothConnectedIcon, BluetoothIcon,
  BluetoothSearchIcon, Car01Icon, CpuIcon, DashboardSquare01Icon, GameController01Icon, GridViewIcon,
  HeadphonesIcon, KeyboardIcon, Layers01Icon, Link01Icon, Mouse01Icon,
  Radar01Icon, Refresh01Icon, SmartPhone01Icon, Speaker01Icon,
  StopCircleIcon, Watch01Icon
} from '@hugeicons/core-free-icons'
import { GlassButton } from '@/components/liquid-glass/glass-button'
import { GlassCard } from '@/components/liquid-glass/glass-card'
import { GlassSelect } from '@/components/liquid-glass/glass-select'
import { GlassTabs } from '@/components/liquid-glass/glass-tabs'
import { Artwork } from './artwork'
import { ChoiceMenu, DeviceMenu, SettingsMenu, type Choice, type Preferences } from './menus'

const glyphs = {
  headphones: HeadphonesIcon, speaker: Speaker01Icon, car_audio: Car01Icon,
  gamepad: GameController01Icon, keyboard: KeyboardIcon, mouse: Mouse01Icon,
  wearable: Watch01Icon, phone: SmartPhone01Icon, unknown: BluetoothIcon
}
type Device = {
  id: string; name: string; kind: keyof typeof glyphs; caption: string; state: string;
  connected: boolean; signal: number | null; bars: number; battery: number | null
}
type Page = 'overview' | 'devices'
type Status = 'all' | 'connected' | 'paired' | 'nearby'
type Section = 'controls' | 'gatt' | 'logs'
type Snapshot = {
  page: Page; dark: boolean; demo: boolean; scanning: boolean; loading: boolean; inset: boolean
  reduceMotion: boolean; reduceTransparency: boolean; increaseContrast: boolean
  lang: 'zh' | 'en'; counts: Record<Status, number>
  status: Status; section: Section | null; types: Record<keyof typeof glyphs, string>
  preferences: Preferences; choice: Choice | null
  rows: Device[]; emptyTitle: string; emptyMessage: string; error: string; notice: string
}
declare global {
  interface Window {
    blueDeskUpdate: (data: Snapshot) => void
    webkit: { messageHandlers: { blueDesk: { postMessage: (msg:{ action: string; value: string }) => void } } }
  }
}

const send = (action:string, value = '') => window.webkit.messageHandlers.blueDesk.postMessage({ action, value })

const tabs = {
  surface: 'hybrid',
  highlightClassName: 'bg-white/95 dark:bg-sky-200',
  className: '[&_[role=radio][aria-checked=true]]:text-blue-800 dark:[&_[role=radio][aria-checked=true]]:text-sky-950'
} as const

function Navigation({s}: {s: Snapshot}) {
  const zh = s.lang === 'zh'
  const scan = s.demo ? (zh ? '使用真实设备' : 'Use real devices')
    : s.scanning ? (zh ? '停止扫描' : 'Stop scan') : (zh ? '扫描设备' : 'Scan')
  return <header className={s.inset ? 'inset' : ''} onMouseDown={e => {
    if (e.button === 0 && !(e.target as Element).closest('button, [data-glass-host], input')) {
      e.preventDefault()
      send(e.detail === 2 ? 'zoom' : 'drag')
    }
  }}>
    <div className="brand"><h1>BlueDesk</h1>
      {s.demo && <span className="demo">{zh ? '演示模式' : 'Demo'}</span>}
    </div>
    <GlassTabs<Page> {...tabs} aria-label={zh?'主导航':'Main navigation'}
      options={[
        {value:'overview', label:zh?'概览':'Overview', icon:<Icon icon={GridViewIcon}/>},
        {value:'devices', label:zh?'设备':'Devices', icon:<Icon icon={BluetoothIcon}/>}
      ]} value={s.page} onValueChange={v => send('page',v)} />
    <div className="tools">
      <GlassButton material="tinted" className={s.scanning?'bg-rose-800 text-white':'bg-blue-700 text-white'}
        iconPosition="start" icon={<Icon icon={s.scanning?StopCircleIcon:BluetoothSearchIcon}/>}
        pull={!s.reduceMotion} onClick={() => send(s.demo?'live':'scan')}>{scan}</GlassButton>
      <SettingsMenu zh={zh} prefs={s.preferences} demo={s.demo} send={send}/>
    </div>
  </header>
}

function statuses(zh: boolean) {
  return [
    ['all', zh?'全部设备':'All devices', Layers01Icon],
    ['connected', zh?'已连接':'Connected', BluetoothConnectedIcon],
    ['paired', zh?'已配对':'Paired', Link01Icon],
    ['nearby', zh?'附近设备':'Nearby', Radar01Icon]
  ] as const
}

function DeviceTools({s}: {s: Snapshot}) {
  const zh = s.lang === 'zh'
  return <div className="device-tools">
    <GlassTabs<Status> {...tabs} aria-label={zh?'设备状态':'Device status'}
      value={s.status} onValueChange={v => send('status',v)}
      options={statuses(zh).map(([value,label]) => ({
        value, label: <span className="status-option">{label}<span>{s.counts[value]}</span></span>
      }))}/>
    {s.section && <div className="section-tools">
      <GlassTabs<Section> {...tabs} aria-label={zh?'设备详情':'Device details'}
      value={s.section} onValueChange={v => send('section',v)}
      options={[
        {value:'controls', label:zh?'控制面板':'Controls', icon:<Icon icon={DashboardSquare01Icon}/>},
        {value:'gatt', label:zh?'GATT 服务':'GATT services', icon:<Icon icon={CpuIcon}/>},
        {value:'logs', label:zh?'通信日志':'Activity log', icon:<Icon icon={Activity01Icon}/>}
      ]}/>
      <DeviceMenu zh={zh} send={send}/>
    </div>}
  </div>
}

function Filters({s}: {s: Snapshot}) {
  const zh = s.lang === 'zh'
  const opaque = s.reduceTransparency || s.increaseContrast
  return <nav aria-label={zh?'按状态筛选设备':'Filter devices by status'} className="filters">
    {statuses(zh).map(([key,label,icon])=>
      <GlassCard key={key} surface="hybrid" tintAmount={opaque ? 1 : .44} tint={opaque ? 1 : s.dark ? .43 : undefined}
        className="relative rounded-[24px]" tintColor={s.dark?'#101c3280':'#ffffff4a'}>
        <button type="button" data-filter={key} className="metric"
          onClick={()=>send('filter',key)} aria-label={label+' · '+s.counts[key]}>
          <span className="symbol"><Icon icon={icon} size={25} strokeWidth={1.9}/></span>
          <span className="summary"><span>{label}</span><strong>{s.counts[key]}</strong></span>
          <Icon icon={ArrowRight01Icon} size={16} strokeWidth={2}/>
        </button>
      </GlassCard>
    )}
  </nav>
}

function DeviceMark({d}: {d: Device}) {
  return <span className="device-icon" data-kind={d.kind} aria-hidden="true">
    <Icon icon={glyphs[d.kind] ?? BluetoothIcon} size={22} strokeWidth={1.8}/>
  </span>
}

// Divide the visible area into whole rows, including at the minimum window size.
function useRows(minHeight: number, mounted = true) {
  const ref = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    const list = ref.current
    if (!list || !mounted) return
    const observer = new ResizeObserver(([entry]) => {
      const height = entry.contentRect.height
      const count = Math.max(1, Math.floor(height / minHeight))
      list.style.setProperty('--line-height', Math.max(minHeight, height / count) + 'px')
    })
    observer.observe(list)
    return () => observer.disconnect()
  }, [minHeight, mounted])
  return ref
}

function DeviceList({s}: {s: Snapshot}) {
  const zh = s.lang === 'zh'
  const list = useRows(62)
  const [kind, setKind] = useState('all')
  const types = useMemo(() => [
    {value:'all', label:zh?'全部类型':'All types'},
    ...Object.entries(s.types).map(([value,label]) => ({value,label}))
  ], [s.types, zh])
  const rows = kind === 'all' ? s.rows : s.rows.filter(row => row.kind === kind)
  useLayoutEffect(() => { if (list.current) list.current.scrollTop = 0 }, [kind, list])
  return <section aria-labelledby="device-title">
    <div className="section-title device-title">
      <h2 id="device-title">{zh?'我的设备':'My devices'}</h2>
      <GlassSelect className="type-picker w-[12.5rem]" tempo="quick"
        label={zh?'设备类型':'Device type'} options={types} value={kind}
        search={zh?'搜索设备类型':'Search types'} empty={zh?'没有匹配的类型':'No matching types'}
        onValueChange={v => setKind(v ?? 'all')}/>
      <button className="all" onClick={()=>send('filter','all')}>
        {zh?'查看全部':'View all'}<Icon icon={ArrowRight01Icon} size={14}/>
      </button>
    </div>
    <div className="rows" ref={list}>
      {!rows.length && <div className="no-match" role="status">
        <p>{zh?'暂无此类型的设备':'No devices of this type'}</p>
        <button className="all" onClick={()=>setKind('all')}>{zh?'显示全部类型':'Show all types'}</button>
      </div>}
      {rows.map(d=><button key={d.id} className="row" onClick={()=>send('device',d.id)}>
        <DeviceMark d={d}/>
        <span className="identity">
          <b title={d.name} dir="auto">{d.name}</b>
          <span className="caption">{d.caption}</span>
        </span>
        <span className="signal">{d.signal !== null && <>
          <span className="bars" aria-hidden="true">{[0,1,2,3].map(n=>
            <i key={n} className={n < d.bars?'on':''} style={{height:5+n*3}}/>)}</span>
          {d.signal} dBm
        </>}</span>
        <span className={d.connected?'state online':'state'}>{d.state}</span>
        <Icon icon={ArrowRight01Icon} size={15} className="chevron"/>
      </button>)}
    </div>
  </section>
}

function Batteries({rows,zh}: {rows: Device[]; zh:boolean}) {
  const charged = rows.filter(d => d.battery !== null).sort((a,b)=>a.battery!-b.battery!)
  const list = useRows(67, charged.length > 0)
  const low = charged.filter(d => d.battery! <= 20).length
  return <section aria-labelledby="battery-title">
    <div className="section-title">
      <h2 id="battery-title">{zh?'设备电量':'Battery levels'}</h2>
      {low > 0 ? <span className="warning"><Icon icon={AlertCircleIcon} size={15}/>
        {zh?low+' 台低电量':low+' low'}</span> :
        charged.length > 1 && <span className="caption">{zh?'电量从低到高':'Lowest first'}</span>}
    </div>
    {charged.length === 0
      ? <p className="quiet">{zh?'连接支持电量上报的设备后，这里会显示剩余电量。':'Connect a device that reports battery levels to see its charge here.'}</p>
      : <div className="rows" ref={list}>{charged.map(d=>
        <button className="row charge" key={d.id} onClick={()=>send('device',d.id)}
          data-level={d.battery!<=20?'low':d.battery!<=35?'medium':'normal'}>
          <DeviceMark d={d}/>
          <span className="battery-info">
            <span className="reading"><b dir="auto" title={d.name}>{d.name}</b><strong>{d.battery}%</strong></span>
            <span className="track"><span style={{width:d.battery+'%'}}/></span>
          </span>
        </button>)}</div>}
  </section>
}

function Discovery({s}: {s:Snapshot}) {
  return <section className="empty">
    <div className="constellation" aria-hidden="true" data-busy={s.scanning || s.loading}>
      <span><Icon icon={HeadphonesIcon} size={23}/></span>
      <span><Icon icon={Mouse01Icon} size={21}/></span>
      <span><Icon icon={KeyboardIcon} size={23}/></span>
      <span><Icon icon={Watch01Icon} size={22}/></span>
      <div><Icon icon={BluetoothIcon} size={49}/></div>
    </div>
    <h2 role="status">{s.emptyTitle}</h2>
    <p title={s.error || undefined}>{s.emptyMessage}</p>
    <GlassButton material="tinted" className="bg-slate-200 text-slate-950 dark:bg-slate-700 dark:text-white"
      disabled={s.loading} pull={!s.reduceMotion} icon={<Icon icon={Refresh01Icon}/>} iconPosition="start"
      onClick={()=>send('refresh')}>{s.lang==='zh'?'刷新配对列表':'Refresh paired devices'}</GlassButton>
  </section>
}

function Screen({s}: {s:Snapshot}) {
  const zh = s.lang === 'zh'
  const message = (s.rows.length && s.error) || s.notice
  useLayoutEffect(()=>{ send('painted') },[])
  return <>
    <div className="sky"><Artwork dark={s.dark}/></div>
    <Navigation s={s}/>
    {s.page === 'devices' && <DeviceTools s={s}/>}
    {s.choice && <ChoiceMenu choice={s.choice} icons={glyphs} send={send}/>}
    {s.page === 'overview' && <main>
      <Filters s={s}/>
      {message && <div role="status" className="notice" title={message}>{message}</div>}
      {s.rows.length
        ? <div className="panels"><DeviceList s={s}/><Batteries rows={s.rows} zh={zh}/></div>
        : <Discovery s={s}/>}
    </main>}
  </>
}

const root = createRoot(document.getElementById('root')!, {onUncaughtError:()=>send('failed')})
window.blueDeskUpdate = (s:Snapshot) => {
  const el = document.documentElement
  el.lang = s.lang === 'zh' ? 'zh-Hans' : 'en'
  el.style.colorScheme = el.dataset.theme = s.dark ? 'dark' : 'light'
  el.classList.toggle('dark',s.dark)
  el.classList.toggle('opaque',s.reduceTransparency || s.increaseContrast)
  el.classList.toggle('contrast',s.increaseContrast)
  el.classList.toggle('still',s.reduceMotion)
  el.classList.toggle('devices',s.page === 'devices')
  root.render(<Screen s={s}/>)
}
window.addEventListener('keydown', e => {
  if (e.defaultPrevented || document.querySelector('[data-glass-popup][data-open]')) return
  const k = e.key.toLowerCase()
  if (e.key === 'Escape') send('stop')
  if (e.metaKey && !e.altKey && !e.shiftKey && ['1','2','f',',','r'].includes(k)) {
    e.preventDefault()
    if (!e.repeat) send('shortcut', k)
  }
})
window.addEventListener('contextmenu',e=>e.preventDefault())
send('ready')
