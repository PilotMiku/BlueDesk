import { useEffect, useLayoutEffect, useRef } from 'react'
import { HugeiconsIcon as Icon } from '@hugeicons/react'
import {
  Activity01Icon, BluetoothIcon, ComputerIcon, Copy01Icon, CpuIcon, EllipsisIcon, GridViewIcon,
  LanguageCircleIcon, Moon02Icon, Motion01Icon, PaintBoardIcon, PlayCircleIcon,
  Radar01Icon, Refresh01Icon, Settings01Icon, Sun03Icon, VolumeHighIcon
} from '@hugeicons/core-free-icons'
import { GlassButtonGroup, GlassButtonGroupItem, GlassButtonGroupSeparator } from '@/components/liquid-glass/glass-button-group'
import {
  GlassMenu, GlassMenuCheckboxItem, GlassMenuContent, GlassMenuItem, GlassMenuRadioGroup,
  GlassMenuRadioItem, GlassMenuSeparator, GlassMenuSub, GlassMenuSubContent,
  GlassMenuSubTrigger, GlassMenuTrigger
} from '@/components/liquid-glass/glass-menu'
import {
  GlassDropdownMenu, GlassDropdownMenuContent, GlassDropdownMenuItem,
  GlassDropdownMenuSeparator, GlassDropdownMenuTrigger
} from '@/components/liquid-glass/glass-dropdown-menu'

export type Preferences = {
  language: 'system' | 'zh' | 'en'
  appearance: 'system' | 'light' | 'dark'
  reduceMotion: boolean
  autoScan: boolean
}

type MenuProps = {zh: boolean; send: (action: string, value?: string) => void}

export type Choice = {
  x: number; y: number; width: number; height: number; label: string; value: string
  deviceTypes: boolean
  options: {label: string; value: string; icon: string | null}[]
}

// The field lives in Qt. Mount the menu at its exact position for this press,
// so UI SDK can place it above or below, handle arrows and restore focus.
export function ChoiceMenu({choice, send, icons}: {
  choice: Choice; send: MenuProps['send']; icons: Record<string, typeof GridViewIcon>
}) {
  const anchor = useRef<HTMLDivElement>(null)
  useEffect(() => { anchor.current?.querySelector('button')?.click() }, [])
  const {x, y, width, height, value, options} = choice
  const below = window.innerHeight - y - height
  // Leave room for the trigger, the menu's inset and the viewport edge.
  const maxHeight = Math.max(y, below) - 42
  return <div ref={anchor} className="absolute" style={{left:x, top:y+(height-48)/2, width}}>
    <GlassMenu tempo="quick" onOpenChangeComplete={open=>{ if (!open) send('closed','choice') }}>
      <GlassMenuTrigger className="w-full" aria-label={choice.label}>
        {options[Number(value)].label}
      </GlassMenuTrigger>
      <GlassMenuContent side={y > below?'top':'bottom'} className="w-(--anchor-width)">
        <div className="overflow-y-auto overscroll-contain rounded-[18px]" style={{maxHeight}}>
          <GlassMenuRadioGroup value={value} onValueChange={v=>send('choose',v)}>
            {options.map(option=>
              <GlassMenuRadioItem key={option.value} value={option.value} closeOnSelect>
                {choice.deviceTypes && <Icon icon={icons[option.icon ?? ''] ?? GridViewIcon}/>}
                {option.label}
              </GlassMenuRadioItem>)}
          </GlassMenuRadioGroup>
        </div>
      </GlassMenuContent>
    </GlassMenu>
  </div>
}

// The native inspector normally owns the space below the toolbar. Keep the
// WebKit overlay there only while the popup is visible, including its exit.
function useMenuSpace(name: string, send: MenuProps['send']) {
  const visible = useRef(false)
  function release() {
    if (visible.current) send('closed', name)
    visible.current = false
  }
  useLayoutEffect(() => release, [name, send])
  return {
    onOpenChange(open: boolean) {
      if (open) {
        visible.current = true
        send('popup', name)
      }
    },
    onOpenChangeComplete(open: boolean) {
      if (!open) release()
    }
  }
}

export function SettingsMenu({zh, prefs, demo, send}: MenuProps & {prefs: Preferences; demo: boolean}) {
  const space = useMenuSpace('settings', send)
  const settings = zh ? '偏好设置' : 'Preferences'
  const bluetooth = zh ? '系统蓝牙设置' : 'Bluetooth settings'
  const system = zh ? '跟随系统' : 'System default'
  const languages = {system, zh:'简体中文', en:'English'}
  const appearances = {system, light:zh?'浅色':'Light', dark:zh?'深色':'Dark'}
  return <GlassMenu {...space} tempo="quick">
    <GlassButtonGroup aria-label={zh?'设置':'Settings'}>
      <GlassButtonGroupItem aria-label={bluetooth} title={bluetooth} onClick={()=>send('bluetooth')}>
        <Icon icon={BluetoothIcon}/>
      </GlassButtonGroupItem>
      <GlassButtonGroupSeparator/>
      <GlassMenuTrigger asChild>
        <GlassButtonGroupItem id="preferences" aria-label={settings} title={settings}>
          <Icon icon={Settings01Icon}/>
        </GlassButtonGroupItem>
      </GlassMenuTrigger>
    </GlassButtonGroup>
    <GlassMenuContent align="end" className="min-w-64">
      <GlassMenuSub>
        <GlassMenuSubTrigger>
          <Icon icon={LanguageCircleIcon}/>{zh?'语言':'Language'}
          <span className="current-choice">{languages[prefs.language]}</span>
        </GlassMenuSubTrigger>
        <GlassMenuSubContent>
          <GlassMenuRadioGroup value={prefs.language} onValueChange={v=>send('language',v)}>
            {Object.entries(languages).map(([value,label])=>
              <GlassMenuRadioItem key={value} value={value} closeOnSelect>{label}</GlassMenuRadioItem>)}
          </GlassMenuRadioGroup>
        </GlassMenuSubContent>
      </GlassMenuSub>
      <GlassMenuSub>
        <GlassMenuSubTrigger>
          <Icon icon={PaintBoardIcon}/>{zh?'外观':'Appearance'}
          <span className="current-choice">{appearances[prefs.appearance]}</span>
        </GlassMenuSubTrigger>
        <GlassMenuSubContent>
          <GlassMenuRadioGroup value={prefs.appearance} onValueChange={v=>send('appearance',v)}>
            <GlassMenuRadioItem value="system" closeOnSelect><Icon icon={ComputerIcon}/>{system}</GlassMenuRadioItem>
            <GlassMenuRadioItem value="light" closeOnSelect><Icon icon={Sun03Icon}/>{appearances.light}</GlassMenuRadioItem>
            <GlassMenuRadioItem value="dark" closeOnSelect><Icon icon={Moon02Icon}/>{appearances.dark}</GlassMenuRadioItem>
          </GlassMenuRadioGroup>
        </GlassMenuSubContent>
      </GlassMenuSub>
      <GlassMenuSeparator/>
      <GlassMenuCheckboxItem value="motion" checked={prefs.reduceMotion} closeOnSelect
        onCheckedChange={v=>send('motion',String(v))}>
        <Icon icon={Motion01Icon}/>{zh?'减少动态效果':'Reduce motion'}
      </GlassMenuCheckboxItem>
      <GlassMenuCheckboxItem value="automatic" checked={prefs.autoScan}
        onCheckedChange={v=>send('automatic',String(v))}>
        <Icon icon={Radar01Icon}/>{zh?'启动时自动扫描':'Scan on launch'}
      </GlassMenuCheckboxItem>
      {!demo && <><GlassMenuSeparator/>
        <GlassMenuItem onSelect={()=>send('demo')}>
          <Icon icon={PlayCircleIcon}/>{zh?'查看演示设备':'Preview demo devices'}
        </GlassMenuItem>
      </>}
    </GlassMenuContent>
  </GlassMenu>
}

export function DeviceMenu({zh, send}: MenuProps) {
  const space = useMenuSpace('device',send)
  const title = zh?'更多操作':'More actions'
  return <GlassDropdownMenu {...space} over="edge" tempo="quick">
    <GlassDropdownMenuTrigger className="w-10 !px-0" aria-label={title} title={title}>
      <Icon icon={EllipsisIcon}/>
    </GlassDropdownMenuTrigger>
    <GlassDropdownMenuContent align="end">
      <GlassDropdownMenuItem onSelect={()=>send('more','refresh')}>
        <Icon icon={Refresh01Icon}/>{zh?'刷新遥测':'Refresh readings'}
      </GlassDropdownMenuItem>
      <GlassDropdownMenuItem onSelect={()=>send('more','copy')}>
        <Icon icon={Copy01Icon}/>{zh?'复制设备地址':'Copy device address'}
      </GlassDropdownMenuItem>
      <GlassDropdownMenuSeparator/>
      <GlassDropdownMenuItem onSelect={()=>send('section','gatt')}>
        <Icon icon={CpuIcon}/>{zh?'打开 GATT 浏览器':'Browse GATT services'}
      </GlassDropdownMenuItem>
      <GlassDropdownMenuItem onSelect={()=>send('section','logs')}>
        <Icon icon={Activity01Icon}/>{zh?'打开通信日志':'Open activity log'}
      </GlassDropdownMenuItem>
      <GlassDropdownMenuSeparator/>
      <GlassDropdownMenuItem onSelect={()=>send('bluetooth')}>
        <Icon icon={BluetoothIcon}/>{zh?'打开系统蓝牙设置':'Bluetooth settings'}
      </GlassDropdownMenuItem>
      <GlassDropdownMenuItem onSelect={()=>send('more','sound')}>
        <Icon icon={VolumeHighIcon}/>{zh?'打开声音设置':'Sound settings'}
      </GlassDropdownMenuItem>
    </GlassDropdownMenuContent>
  </GlassDropdownMenu>
}
