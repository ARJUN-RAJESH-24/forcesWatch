import type { NotificationStatus } from '../lib/types'

interface Props {
  status: NotificationStatus
}

const STATUS_CONFIG: Record<NotificationStatus, { label: string; cls: string }> = {
  EXPECTED:              { label: 'Expected',           cls: 'status-expected'     },
  NOTIFICATION_RELEASED: { label: 'Notification Out',  cls: 'status-notification'  },
  REGISTRATION_OPEN:     { label: 'Registration Open', cls: 'status-open'          },
  CLOSING_SOON:          { label: 'Closing Soon',      cls: 'status-closing'       },
  REGISTRATION_CLOSED:   { label: 'Closed',            cls: 'status-closed'        },
  EXAM:                  { label: 'Exam',              cls: 'status-exam'          },
  SSB:                   { label: 'SSB / AFSB',        cls: 'status-exam'          },
  RESULT:                { label: 'Result',            cls: 'status-result'        },
  CANCELLED:             { label: 'Cancelled',         cls: 'status-closed'        },
}

export function StatusBadge({ status }: Props) {
  const cfg = STATUS_CONFIG[status] ?? { label: status, cls: 'status-expected' }
  return <span className={cfg.cls}>{cfg.label}</span>
}

// ── Pipeline visualization ──────────────────────────────────────────────────
const PIPELINE: NotificationStatus[] = [
  'EXPECTED',
  'NOTIFICATION_RELEASED',
  'REGISTRATION_OPEN',
  'CLOSING_SOON',
  'REGISTRATION_CLOSED',
  'EXAM',
  'RESULT',
]

function pipelineIndex(status: NotificationStatus): number {
  return PIPELINE.indexOf(status)
}

export function StatusPipeline({ status }: Props) {
  const current = pipelineIndex(status)

  return (
    <div className="flex items-center gap-0 w-full overflow-x-auto py-2">
      {PIPELINE.map((s, i) => {
        const cfg = STATUS_CONFIG[s]
        const isActive = i === current
        const isPast   = i < current

        return (
          <div key={s} className="flex items-center gap-0 flex-1 min-w-0">
            <div className="flex flex-col items-center flex-1 min-w-0">
              {/* Node */}
              <div
                className={`w-3 h-3 rounded-full border-2 transition-all flex-shrink-0 ${
                  isActive
                    ? 'bg-brand-400 border-brand-400 shadow-[0_0_8px_rgba(51,102,255,0.6)] scale-125'
                    : isPast
                    ? 'bg-green-400 border-green-400'
                    : 'bg-surface-border border-slate-700'
                }`}
              />
              {/* Label */}
              <span
                className={`text-[9px] mt-1.5 font-medium text-center leading-tight ${
                  isActive ? 'text-brand-300' : isPast ? 'text-green-400/70' : 'text-slate-600'
                }`}
              >
                {cfg.label}
              </span>
            </div>

            {/* Connector */}
            {i < PIPELINE.length - 1 && (
              <div
                className={`h-px flex-1 mt-[-14px] transition-all ${
                  isPast ? 'bg-green-400/40' : 'bg-surface-border'
                }`}
              />
            )}
          </div>
        )
      })}
    </div>
  )
}
