import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Radio, RefreshCw, CheckCircle2, AlertTriangle, XCircle, Clock } from 'lucide-react'
import { format, formatDistanceToNow } from 'date-fns'
import { api } from '../lib/api'
import type { Source, SourceStatus } from '../lib/types'

function StatusIcon({ status }: { status: SourceStatus }) {
  const map: Record<SourceStatus, { icon: typeof CheckCircle2; cls: string }> = {
    OK:          { icon: CheckCircle2,  cls: 'text-green-400'  },
    CHANGED:     { icon: AlertTriangle, cls: 'text-blue-400'   },
    ERROR:       { icon: XCircle,       cls: 'text-red-400'    },
    UNREACHABLE: { icon: XCircle,       cls: 'text-red-600'    },
  }
  const cfg = map[status] || map.ERROR
  return <cfg.icon size={16} className={cfg.cls} />
}

function PriorityBadge({ priority }: { priority: string }) {
  const cls: Record<string, string> = {
    HIGH:   'badge bg-red-950/50 text-red-400 border border-red-900',
    MEDIUM: 'badge bg-yellow-950/50 text-yellow-400 border border-yellow-900',
    LOW:    'badge bg-slate-900 text-slate-400 border border-slate-700',
  }
  const labels: Record<string, string> = { HIGH: '1h', MEDIUM: '2h', LOW: '6h' }
  return <span className={cls[priority] || cls.LOW}>{labels[priority] || priority}</span>
}

function SourceRow({ source }: { source: Source }) {
  const qc = useQueryClient()
  const crawlMutation = useMutation({
    mutationFn: () => api.sources.crawl(source.source_id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['sources'] }),
  })

  return (
    <div className={`card animate-fade-in ${source.status === 'ERROR' ? 'border-red-900/50' : ''}`}>
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <StatusIcon status={source.status} />
          <div className="min-w-0">
            <div className="flex items-center gap-2 mb-0.5">
              <span className="font-mono text-xs text-brand-400 font-bold">{source.source_id}</span>
              <PriorityBadge priority={source.crawl_priority} />
            </div>
            <p className="text-sm font-medium text-white truncate">{source.organisation}</p>
            <a
              href={source.url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs text-slate-500 hover:text-brand-400 truncate block"
            >
              {source.url}
            </a>
          </div>
        </div>

        <div className="flex items-center gap-3 flex-shrink-0">
          {/* Last checked */}
          <div className="text-right text-xs hidden sm:block">
            {source.last_crawled_at ? (
              <>
                <p className="text-slate-400 flex items-center gap-1 justify-end">
                  <Clock size={10} />
                  {formatDistanceToNow(new Date(source.last_crawled_at), { addSuffix: true })}
                </p>
                <p className="text-slate-600">
                  {format(new Date(source.last_crawled_at), 'dd MMM HH:mm')}
                </p>
              </>
            ) : (
              <p className="text-slate-600">Not yet crawled</p>
            )}
          </div>

          {/* Hash */}
          {source.content_hash && (
            <div
              className="font-mono text-[10px] text-slate-700 hidden md:block"
              title={source.content_hash}
            >
              {source.content_hash.slice(0, 8)}…
            </div>
          )}

          {/* Crawl button */}
          <button
            className="btn-ghost text-xs py-1"
            onClick={() => crawlMutation.mutate()}
            disabled={crawlMutation.isPending}
            id={`crawl-btn-${source.source_id}`}
          >
            <RefreshCw
              size={13}
              className={crawlMutation.isPending ? 'animate-spin' : ''}
            />
            {crawlMutation.isPending ? 'Crawling…' : 'Crawl'}
          </button>
        </div>
      </div>

      {/* Error message */}
      {source.last_error && (
        <div className="mt-3 px-3 py-2 bg-red-950/30 border border-red-900/40 rounded-lg text-xs text-red-400">
          {source.last_error}
          {source.consecutive_errors > 1 && (
            <span className="ml-2 text-red-600">({source.consecutive_errors} consecutive errors)</span>
          )}
        </div>
      )}
    </div>
  )
}

export function Sources() {
  const { data: sources = [], isLoading } = useQuery({
    queryKey: ['sources'],
    queryFn: api.sources.list,
  })

  const qc = useQueryClient()
  const crawlAllMutation = useMutation({
    mutationFn: async () => {
      for (const s of sources) {
        await api.sources.crawl(s.source_id)
      }
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['sources'] }),
  })

  const healthy = sources.filter(s => s.status === 'OK').length
  const errored = sources.filter(s => s.status === 'ERROR').length

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="section-header">
        <h1 className="section-title">
          <Radio size={20} className="text-brand-400" />
          Source Monitor
        </h1>
        <button
          className="btn-ghost text-sm"
          onClick={() => crawlAllMutation.mutate()}
          disabled={crawlAllMutation.isPending}
          id="crawl-all-btn"
        >
          <RefreshCw size={14} className={crawlAllMutation.isPending ? 'animate-spin' : ''} />
          Crawl All Now
        </button>
      </div>

      {/* Health summary */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: 'Online', value: healthy, icon: CheckCircle2, cls: 'text-green-400 bg-green-950/30' },
          { label: 'Error',  value: errored, icon: XCircle,      cls: 'text-red-400 bg-red-950/30'    },
          { label: 'Total',  value: sources.length, icon: Radio,  cls: 'text-brand-400 bg-brand-950/30' },
        ].map(({ label, value, icon: Icon, cls }) => (
          <div key={label} className="card text-center">
            <Icon size={20} className={`mx-auto mb-2 ${cls.split(' ')[0]}`} />
            <p className="text-2xl font-bold text-white">{value}</p>
            <p className="text-xs text-slate-500">{label}</p>
          </div>
        ))}
      </div>

      {/* Source rows */}
      {isLoading ? (
        <div className="space-y-3">
          {[...Array(7)].map((_, i) => (
            <div key={i} className="card h-20 animate-pulse bg-surface-hover" />
          ))}
        </div>
      ) : (
        <div className="space-y-3">
          {sources.map(source => (
            <SourceRow key={source.id} source={source} />
          ))}
        </div>
      )}
    </div>
  )
}
