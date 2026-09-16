import type { EligibilityBreakdown, EligibilityValue } from '../lib/types'
import { CheckCircle2, XCircle, AlertTriangle, MinusCircle } from 'lucide-react'

const FIELD_LABELS: Record<keyof EligibilityBreakdown, string> = {
  age:        'Age',
  degree:     'Degree',
  branch:     'Branch',
  percentage: 'Marks / %',
  gender:     'Gender',
  final_year: 'Final Year',
  ncc:        'NCC',
  gate:       'GATE Score',
  employment: 'Employment',
}

function EligIcon({ value }: { value: EligibilityValue }) {
  if (value === true)      return <CheckCircle2 size={14} className="text-green-400 flex-shrink-0" />
  if (value === false)     return <XCircle      size={14} className="text-red-400 flex-shrink-0" />
  if (value === 'VERIFY')  return <AlertTriangle size={14} className="text-yellow-400 flex-shrink-0" />
  return                          <MinusCircle  size={14} className="text-slate-600 flex-shrink-0" />
}

function eligClass(value: EligibilityValue): string {
  if (value === true)      return 'elig-yes'
  if (value === false)     return 'elig-no'
  if (value === 'VERIFY')  return 'elig-verify'
  return                          'elig-na'
}

interface Props {
  breakdown: EligibilityBreakdown
  eligible: boolean
  uncertain: boolean
  compact?: boolean
}

export function EligibilityBadge({ breakdown, eligible, uncertain }: { breakdown: EligibilityBreakdown; eligible: boolean; uncertain: boolean }) {
  if (!eligible) return <span className="elig-no">Not Eligible</span>
  if (uncertain) return <span className="elig-verify">Verify</span>
  return <span className="elig-yes">Eligible</span>
}

export function EligibilityBreakdownPanel({ breakdown, eligible, uncertain, compact = false }: Props) {
  const entries = Object.entries(breakdown) as [keyof EligibilityBreakdown, EligibilityValue][]
  // Filter out N/A fields in compact mode
  const visible = compact ? entries.filter(([, v]) => v !== 'N/A') : entries

  return (
    <div className="space-y-1.5">
      {/* Summary header */}
      <div className="flex items-center justify-between mb-3">
        <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Eligibility</span>
        <EligibilityBadge breakdown={breakdown} eligible={eligible} uncertain={uncertain} />
      </div>

      {/* Fields */}
      <div className={compact ? 'grid grid-cols-2 gap-1' : 'space-y-1'}>
        {visible.map(([field, value]) => (
          <div
            key={field}
            className={`flex items-center gap-2 px-2.5 py-1.5 rounded-md text-xs ${
              value === false ? 'bg-red-950/40' : 'bg-surface/50'
            }`}
          >
            <EligIcon value={value} />
            <span className="text-slate-400">{FIELD_LABELS[field]}</span>
            <span className={`ml-auto ${eligClass(value)}`}>
              {value === true ? '✓' : value === false ? '✗' : value === 'VERIFY' ? 'Verify' : 'N/A'}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
