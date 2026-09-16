import { format } from 'date-fns'
import { ExternalLink, FileText, Calendar } from 'lucide-react'
import type { Notification } from '../lib/types'
import { StatusBadge, StatusPipeline } from './StatusPipeline'
import { EligibilityBreakdownPanel } from './EligibilityBadge'
import { ForceChip } from './ForceChip'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import type { ForceAbbr } from '../lib/types'

interface Props {
  notification: Notification
  expanded?: boolean
}

export function NotificationCard({ notification, expanded = false }: Props) {
  const { data: eligibility } = useQuery({
    queryKey: ['eligibility', notification.id],
    queryFn: () => api.notifications.checkEligibility(notification.id),
    enabled: !!notification.eligibility_rule,
  })

  const entry = notification.entry
  const force = entry.force

  const isOpen = notification.status === 'REGISTRATION_OPEN'
  const isClosing = notification.status === 'CLOSING_SOON'

  return (
    <div
      className={`card animate-slide-up transition-all duration-200 ${
        isOpen ? 'border-green-800/60 bg-green-950/10' :
        isClosing ? 'border-orange-800/60 bg-orange-950/10' : ''
      }`}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-4">
        <div className="min-w-0">
          <div className="flex items-center gap-2 mb-1.5 flex-wrap">
            <ForceChip abbr={force.abbreviation as ForceAbbr} />
            <StatusBadge status={notification.status} />
            {notification.source_type === 'OFFICIAL' && (
              <span className="badge bg-blue-950 text-blue-400 border border-blue-800 text-[10px]">
                OFFICIAL
              </span>
            )}
          </div>
          <h3 className="font-semibold text-white text-base leading-tight">
            {notification.notification_number
              ? `${notification.notification_number}`
              : entry.name}
          </h3>
          {notification.notification_number && (
            <p className="text-sm text-slate-500 mt-0.5">{entry.name}</p>
          )}
        </div>

        {/* Links */}
        <div className="flex gap-2 flex-shrink-0">
          {notification.notification_url && (
            <a
              href={notification.notification_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-ghost text-xs py-1"
              id={`notif-pdf-${notification.id}`}
            >
              <FileText size={13} />
              PDF
            </a>
          )}
          {notification.application_url && (
            <a
              href={notification.application_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn-primary text-xs py-1"
              id={`notif-apply-${notification.id}`}
            >
              <ExternalLink size={13} />
              Apply
            </a>
          )}
        </div>
      </div>

      {/* Key dates */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
        {[
          { label: 'Apply From', value: notification.application_start },
          { label: 'Apply By',   value: notification.application_end, urgent: isOpen || isClosing },
          { label: 'Exam Date',  value: notification.exam_date },
          { label: 'Course',     value: notification.course_commencement },
        ].map(({ label, value, urgent }) => (
          <div key={label} className="bg-surface/60 rounded-lg p-2.5">
            <p className="text-[10px] text-slate-500 uppercase tracking-wider mb-1">{label}</p>
            <p className={`text-sm font-medium ${urgent && value ? 'text-orange-300' : 'text-slate-200'}`}>
              {value ? (
                <span className="flex items-center gap-1">
                  {urgent && <Calendar size={11} className="text-orange-400" />}
                  {format(new Date(value), 'dd MMM yyyy')}
                </span>
              ) : (
                <span className="text-slate-600">—</span>
              )}
            </p>
          </div>
        ))}
      </div>

      {/* Status pipeline */}
      {expanded && (
        <div className="mb-4 bg-surface/40 rounded-lg p-3">
          <StatusPipeline status={notification.status} />
        </div>
      )}

      {/* Eligibility */}
      {eligibility && (
        <div className="border-t border-surface-border pt-4 mt-4">
          <EligibilityBreakdownPanel
            breakdown={eligibility.breakdown}
            eligible={eligibility.eligible}
            uncertain={eligibility.uncertain}
            compact={!expanded}
          />
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between mt-4 pt-3 border-t border-surface-border">
        <p className="text-xs text-slate-600">
          {notification.last_checked_at
            ? `Checked ${format(new Date(notification.last_checked_at), 'dd MMM, HH:mm')}`
            : 'Not yet checked'}
        </p>
        {notification.source_url && (
          <a
            href={notification.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs text-brand-400 hover:text-brand-300 flex items-center gap-1"
          >
            Source <ExternalLink size={10} />
          </a>
        )}
      </div>
    </div>
  )
}
