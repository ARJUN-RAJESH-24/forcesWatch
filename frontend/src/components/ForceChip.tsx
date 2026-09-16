import type { ForceAbbr } from '../lib/types'

export function ForceChip({ abbr }: { abbr: ForceAbbr }) {
  const cls: Record<ForceAbbr, string> = {
    ARMY: 'force-army',
    NAVY: 'force-navy',
    IAF:  'force-iaf',
    CAPF: 'force-capf',
    ICG:  'force-icg',
    TA:   'force-ta',
  }
  return <span className={cls[abbr] || 'force-chip'}>{abbr}</span>
}
