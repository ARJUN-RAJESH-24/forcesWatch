import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ListChecks, Filter } from 'lucide-react'
import { api } from '../lib/api'
import { ForceChip } from '../components/ForceChip'
import type { CommissionType, Entry, EntryType, ForceAbbr } from '../lib/types'

const FORCE_FILTERS: ForceAbbr[] = ['ARMY', 'NAVY', 'IAF', 'CAPF', 'ICG', 'TA']

function EntryTypeTag({ type }: { type: EntryType }) {
  const map: Record<EntryType, { label: string; cls: string }> = {
    DIRECT_SSB:   { label: 'Direct SSB',   cls: 'bg-green-950 text-green-400 border-green-800'   },
    WRITTEN_EXAM: { label: 'Written Exam',  cls: 'bg-blue-950 text-blue-400 border-blue-800'      },
    GATE_SCORE:   { label: 'GATE Score',    cls: 'bg-purple-950 text-purple-400 border-purple-800' },
    CBT:          { label: 'CBT',           cls: 'bg-yellow-950 text-yellow-400 border-yellow-800' },
  }
  const cfg = map[type]
  return <span className={`badge border ${cfg.cls}`}>{cfg.label}</span>
}

function CommissionTag({ type }: { type: CommissionType }) {
  return (
    <span className={`badge border ${type === 'PC' ? 'bg-amber-950 text-amber-400 border-amber-800' : 'bg-slate-900 text-slate-400 border-slate-700'}`}>
      {type}
    </span>
  )
}

function EntryRow({ entry }: { entry: Entry }) {
  const branches = entry.accepted_branches
  const branchText = branches
    ? branches.includes('ANY') ? 'Any Branch' : branches.slice(0, 3).join(', ') + (branches.length > 3 ? ` +${branches.length - 3}` : '')
    : '—'

  return (
    <div className="card-hover group animate-fade-in">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          {/* Force + type chips */}
          <div className="flex items-center gap-2 mb-2 flex-wrap">
            <ForceChip abbr={entry.force.abbreviation as ForceAbbr} />
            <EntryTypeTag type={entry.entry_type} />
            <CommissionTag type={entry.commission_type} />
            {!entry.user_applicable && (
              <span className="badge bg-slate-900 text-slate-500 border border-slate-800">
                Not applicable
              </span>
            )}
          </div>

          {/* Name */}
          <h3 className="font-semibold text-white group-hover:text-brand-300 transition-colors">
            {entry.name}
          </h3>
          {entry.branch_in_service && (
            <p className="text-sm text-slate-500 mt-0.5">{entry.branch_in_service}</p>
          )}
        </div>

        {/* Meta grid */}
        <div className="text-right text-xs text-slate-500 flex-shrink-0 space-y-1">
          <div>Age {entry.typical_age_min}–{entry.typical_age_max}</div>
          {entry.minimum_percentage && <div>Min {entry.minimum_percentage}%</div>}
          <div className="text-slate-600">{entry.expected_frequency}</div>
        </div>
      </div>

      {/* Branch info */}
      <div className="mt-3 pt-3 border-t border-surface-border flex items-center justify-between">
        <div className="flex items-center gap-4 text-xs text-slate-500">
          <span>
            <span className="text-slate-400">Degree:</span> {entry.degree_required || 'Any'}
          </span>
          <span>
            <span className="text-slate-400">Branch:</span>{' '}
            <span className={branches?.includes('ANY') ? 'text-green-400' : 'text-slate-300'}>
              {branchText}
            </span>
          </span>
        </div>
        <div className="flex gap-2 text-xs text-slate-600">
          {entry.ssb_required && <span>SSB</span>}
          {entry.afsb_required && <span>AFSB</span>}
          {entry.ncc_required && <span className="text-yellow-600">NCC</span>}
          {entry.gate_required && <span className="text-purple-500">GATE</span>}
        </div>
      </div>
    </div>
  )
}

export function Entries() {
  const [forceFilter, setForceFilter] = useState<string>('')
  const [showAll, setShowAll] = useState(false)

  const { data: entries = [], isLoading } = useQuery({
    queryKey: ['entries', showAll],
    queryFn: () => api.entries.list({ applicable_only: !showAll }),
  })

  const filtered = forceFilter
    ? entries.filter(e => e.force.abbreviation === forceFilter)
    : entries

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="section-header">
        <h1 className="section-title">
          <ListChecks size={20} className="text-brand-400" />
          Officer Entry Routes
        </h1>
        <span className="text-sm text-slate-500">{filtered.length} entries</span>
      </div>

      {/* Filters */}
      <div className="card py-3 px-4 flex items-center gap-3 flex-wrap">
        <Filter size={14} className="text-slate-500" />
        <div className="flex gap-2 flex-wrap">
          <button
            onClick={() => setForceFilter('')}
            className={`btn text-xs py-1 px-3 ${!forceFilter ? 'btn-primary' : 'btn-ghost'}`}
          >
            All Forces
          </button>
          {FORCE_FILTERS.map(f => (
            <button
              key={f}
              onClick={() => setForceFilter(f === forceFilter ? '' : f)}
              className={`btn text-xs py-1 px-3 ${forceFilter === f ? 'btn-primary' : 'btn-ghost'}`}
            >
              {f}
            </button>
          ))}
        </div>
        <div className="ml-auto flex items-center gap-2">
          <label className="flex items-center gap-2 text-xs text-slate-400 cursor-pointer">
            <input
              type="checkbox"
              checked={showAll}
              onChange={e => setShowAll(e.target.checked)}
              className="rounded"
            />
            Show non-applicable
          </label>
        </div>
      </div>

      {/* Entry list */}
      {isLoading ? (
        <div className="space-y-3">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="card h-24 animate-pulse bg-surface-hover" />
          ))}
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map(entry => (
            <EntryRow key={entry.id} entry={entry} />
          ))}
        </div>
      )}
    </div>
  )
}
