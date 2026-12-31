import { memo } from 'react'

// Broad folds and fine crests give the optical controls a continuous backdrop.
// The artwork stays still as new scan results arrive or the window changes page.
export const Artwork = memo(function Artwork({dark}: { dark: boolean }) {
  return <svg aria-hidden="true" className="artwork" viewBox="0 0 1440 530" preserveAspectRatio="none"
    width="1440" height="530" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="sky" x1="0" y1="0" x2=".15" y2="1">
        <stop stopColor={dark?'#091a37':'#c6e3ff'}/>
        <stop offset=".58" stopColor={dark?'#142c60':'#e1efff'}/>
        <stop offset="1" stopColor={dark?'#101b31':'#edf3fb'}/>
      </linearGradient>
      <radialGradient id="dawn" cx=".38" cy=".2" r=".68">
        <stop stopColor={dark?'#2760bd':'#f4fdff'}/>
        <stop offset="1" stopColor={dark?'#2360c8':'#f2f7ff'} stopOpacity="0"/>
      </radialGradient>
      <radialGradient id="frost" cx=".26" cy=".4" r=".53">
        <stop stopColor="#81f5ff" stopOpacity=".75"/>
        <stop offset=".47" stopColor="#4fc1ff" stopOpacity=".6"/>
        <stop offset="1" stopColor="#3b93fa" stopOpacity="0"/>
      </radialGradient>
      <linearGradient id="ridge" x1=".16" y1=".7" x2=".86" y2=".03">
        <stop stopColor="#9ffafe" stopOpacity="0"/>
        <stop offset=".36" stopColor="#47efff" stopOpacity=".7"/>
        <stop offset=".73" stopColor="#249cff"/>
        <stop offset="1" stopColor="#626dff"/>
      </linearGradient>
      <linearGradient id="sea" x1=".18" y1=".08" x2=".88" y2=".38">
        <stop stopColor="#3377ff"/>
        <stop offset=".37" stopColor="#18c3ff"/>
        <stop offset=".65" stopColor="#2453e8"/>
        <stop offset=".86" stopColor="#777afa"/>
        <stop offset="1" stopColor="#b69bff"/>
      </linearGradient>
      <linearGradient id="ice" x1=".65" y1=".11" x2=".52" y2=".66">
        <stop stopColor="#c6f8ff" stopOpacity=".75"/>
        <stop offset=".12" stopColor="#8dbdff" stopOpacity=".82"/>
        <stop offset=".5" stopColor="#5266ee" stopOpacity=".45"/>
        <stop offset="1" stopColor="#8386ff" stopOpacity="0"/>
      </linearGradient>
      <linearGradient id="mist" x1=".2" y1=".26" x2=".2" y2="1">
        <stop stopColor={dark?'#101b31':'#edf3fb'} stopOpacity="0"/>
        <stop offset="1" stopColor={dark?'#101b31':'#edf3fb'}/>
      </linearGradient>
      <linearGradient id="curl" x1=".38" y1=".06" x2=".6" y2=".6">
        <stop stopColor="#70fbff"/>
        <stop offset=".29" stopColor="#07a9f9"/>
        <stop offset=".68" stopColor="#384cd7"/>
        <stop offset="1" stopColor="#5a2bcd" stopOpacity="0"/>
      </linearGradient>
    </defs>
    <path fill="url(#sky)" d="M0 0H1440V530H0Z"/>
    <path fill="url(#dawn)" d="M0 0H1440V530H0Z"/>
    <g opacity={dark ? .84 : .86}>
      <path d="M-10 32C231 169 369 182 565 125S866 -34 1048 -9C729 81 671 161 493 215S150 274 -10 183Z" fill="url(#frost)"/>
      <path d="M0 245C350 365 553 132 809 41S1219 -3 1440 -147V500H0Z" fill="url(#ridge)"/>
      <path d="M0 231C322 442 789 114 964 59S1250 9 1440 118V535H0Z" fill="url(#sea)"/>
      <path d="M0 393C337 200 528 302 824 144S1217 -71 1440 117C1236 4 1097 98 924 227S313 428 0 441Z" fill="url(#ice)"/>
      <path d="M-40 98C251 304 444 261 642 189S1160 -80 1510 239V536H-40Z" fill="url(#curl)"/>
      <path d="M-40 98C251 304 444 261 642 189S1160 -80 1510 239" fill="none" stroke="#dcffff" strokeWidth="1.8" opacity=".73"/>
      <path d="M0 148C319 354 542 249 778 166S1226 80 1440 217C1161 120 1031 180 800 268S234 430 0 240Z" fill="url(#ice)" opacity=".66"/>
    </g>
    <path fill={dark?'#07162e':'#f6fcff'} opacity={dark ? .34 : .32} d="M0 0H1440V530H0Z"/>
    <path fill="url(#mist)" d="M0 0H1440V530H0Z"/>
  </svg>
})
