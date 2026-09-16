import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Bell, Filter } from 'lucide-react'
import { api } from '../lib/api'
import { NotificationCard } from '../components/NotificationCard'
import type { NotificationStatus } from '../lib/types'

const STATUS_FILTERS: { value: string; label: string }[] = [
  { value: '',                      label: 'All'               },
  { value: 'REGISTRATION_OPEN',     label: '🟢 Open'           },
  { value: 'CLOSING_SOON',          label: '🟠 Closing Soon'   },
  { value: 'NOTIFICATION_RELEASED', label: '🔵 Notification Out'},
  { value: 'EXPECTED',              label: 'Expected'          },
  { value: 'REGISTRATION_CLOSED',   label: 'Closed'            },
  { value: 'EXAM',                  label: 'Exam'              },
  { value: 'RESULT',                label: 'Result'            },
]

export function Notifications() {
  const [statusFilter, setStatusFilter] = useState('')
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const { data: notifications = [], isLoading } = useQuery({
    queryKey: ['notifications', statusFilter],
    queryFn: () => api.notifications.list(statusFilter ? { status: statusFilter } : undefined),
  })

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="section-header">
        <h1 className="section-title">
          <Bell size={20} className="text-brand-400" />
          Notification Feed
        </h1>
        <span className="text-sm text-slate-500">{notifications.length} total</span>
      </div>

      {/* Status filter */}
      <div className="card py-3 px-4 flex items-center gap-3 flex-wrap">
        <Filter size={14} className="text-slate-500" />
        <div className="flex gap-2 flex-wrap">
          {STATUS_FILTERS.map(({ value, label }) => (
            <button
              key={value}
              onClick={() => setStatusFilter(value)}
              className={`btn text-xs py-1 px-3 ${statusFilter === value ? 'btn-primary' : 'btn-ghost'}`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Feed */}
      {isLoading ? (
        <div className="space-y-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="card h-48 animate-pulse bg-surface-hover" />
          ))}
        </div>
      ) : notifications.length === 0 ? (
        <div className="card text-center py-16">
          <Bell size={36} className="text-slate-700 mx-auto mb-3" />
          <p className="text-slate-400">No notifications matching this filter</p>
        </div>
      ) : (
        <div className="space-y-4">
          {notifications.map(n => (
            <div
              key={n.id}
              onClick={() => setExpandedId(expandedId === n.id ? null : n.id)}
              className="cursor-pointer"
            >
              <NotificationCard notification={n} expanded={expandedId === n.id} />
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
