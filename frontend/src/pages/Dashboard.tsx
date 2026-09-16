import { useQuery } from '@tanstack/react-query'
import { Bell, ListChecks, Radio, Shield, TrendingUp } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { NotificationCard } from '../components/NotificationCard'
import type { ForceAbbr } from '../lib/types'

const FORCE_LABELS: Record<ForceAbbr, string> = {
  ARMY: 'Indian Army', NAVY: 'Indian Navy', IAF: 'Air Force',
  CAPF: 'CAPF', ICG: 'Coast Guard', TA: 'Territorial Army',
}

export function Dashboard() {
  const { data: notifications = [], isLoading } = useQuery({
    queryKey: ['notifications'],
    queryFn: () => api.notifications.list(),
  })

  const { data: sources = [] } = useQuery({
    queryKey: ['sources'],
    queryFn: () => api.sources.list(),
  })

  const { data: entries = [] } = useQuery({
    queryKey: ['entries'],
    queryFn: () => api.entries.list(),
  })

  const openNotifs = notifications.filter(n =>
    ['REGISTRATION_OPEN', 'CLOSING_SOON'].includes(n.status)
  )
  const recentNotifs = notifications.filter(n =>
    n.status === 'NOTIFICATION_RELEASED'
  )
  const healthySources = sources.filter(s => s.status === 'OK').length

  const summaryCards = [
    {
      label: 'Open Registrations',
      value: openNotifs.length,
      icon: Bell,
      color: 'text-green-400',
      bg: 'bg-green-950/30',
      border: 'border-green-800/40',
    },
    {
      label: 'Notifications Released',
      value: recentNotifs.length,
      icon: TrendingUp,
      color: 'text-blue-400',
      bg: 'bg-blue-950/30',
      border: 'border-blue-800/40',
    },
    {
      label: 'Tracked Entries',
      value: entries.length,
      icon: ListChecks,
      color: 'text-purple-400',
      bg: 'bg-purple-950/30',
      border: 'border-purple-800/40',
    },
    {
      label: 'Sources Online',
      value: `${healthySources} / ${sources.length}`,
      icon: Radio,
      color: 'text-brand-400',
      bg: 'bg-brand-950/30',
      border: 'border-brand-800/40',
    },
  ]

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Hero */}
      <div className="relative overflow-hidden rounded-2xl bg-surface-card border border-surface-border p-8">
        <div
          className="absolute inset-0 opacity-30"
          style={{
            background:
              'radial-gradient(ellipse 80% 60% at 20% 50%, rgba(51,102,255,0.15), transparent)',
          }}
        />
        <div className="relative flex items-start justify-between">
          <div>
            <div className="flex items-center gap-3 mb-3">
              <div className="w-10 h-10 rounded-xl bg-brand-600 flex items-center justify-center">
                <Shield size={20} className="text-white" />
              </div>
              <h1 className="text-2xl font-bold text-white">ForcesWatch</h1>
            </div>
            <p className="text-slate-400 max-w-lg">
              Monitoring <span className="text-white font-medium">{entries.length} officer-entry routes</span> across{' '}
              <span className="text-white font-medium">6 forces</span> from{' '}
              <span className="text-white font-medium">{sources.length} official sources</span>.
              Eligibility checked against your profile automatically.
            </p>
          </div>
          <Link to="/profile" className="btn-ghost flex-shrink-0">
            Configure Profile
          </Link>
        </div>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {summaryCards.map(({ label, value, icon: Icon, color, bg, border }) => (
          <div key={label} className={`card border ${border} ${bg}`}>
            <div className={`w-9 h-9 rounded-lg flex items-center justify-center mb-3 ${bg}`}>
              <Icon size={18} className={color} />
            </div>
            <p className="text-2xl font-bold text-white">{value}</p>
            <p className="text-sm text-slate-500 mt-0.5">{label}</p>
          </div>
        ))}
      </div>

      {/* Active notifications */}
      {openNotifs.length > 0 && (
        <section>
          <div className="section-header">
            <h2 className="section-title">
              <Bell size={18} className="text-green-400" />
              Open Registrations
            </h2>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {openNotifs.map(n => (
              <NotificationCard key={n.id} notification={n} />
            ))}
          </div>
        </section>
      )}

      {/* Recent notifications */}
      {recentNotifs.length > 0 && (
        <section>
          <div className="section-header">
            <h2 className="section-title">
              <TrendingUp size={18} className="text-blue-400" />
              Recent Notifications
            </h2>
            <Link to="/notifications" className="btn-ghost text-sm">
              View all
            </Link>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {recentNotifs.slice(0, 4).map(n => (
              <NotificationCard key={n.id} notification={n} />
            ))}
          </div>
        </section>
      )}

      {/* Empty state */}
      {!isLoading && notifications.length === 0 && (
        <div className="card text-center py-16">
          <Shield size={40} className="text-slate-700 mx-auto mb-4" />
          <p className="text-slate-400 font-medium">No notifications detected yet</p>
          <p className="text-slate-600 text-sm mt-1">
            The crawler runs every hour. Check back soon or trigger a manual crawl from{' '}
            <Link to="/sources" className="text-brand-400 hover:underline">Sources</Link>.
          </p>
        </div>
      )}
    </div>
  )
}
