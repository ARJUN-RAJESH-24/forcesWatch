import { useState, useEffect } from 'react'
import { BookOpen, Dumbbell, PlayCircle, Award, ExternalLink, Lightbulb, CheckCircle2, Flame } from 'lucide-react'

interface ResourceItem {
  title: string
  description: string
  category: string
  examTarget: string
  url?: string
  language?: string
}

interface WorkoutDay {
  day: string
  focus: string
  routine: string
}

export function Resources() {
  const [tab, setTab] = useState<'study' | 'fitness' | 'gk'>('study')
  const [selectedExam, setSelectedExam] = useState<string>('ALL')
  const [gkTip, setGkTip] = useState<{ index: number; total: number; tip: string; date: string } | null>(null)
  const [workoutData, setWorkoutData] = useState<{ today: WorkoutDay; all_days: WorkoutDay[]; pft_standards: Record<string, string> } | null>(null)
  const [books, setBooks] = useState<ResourceItem[]>([])
  const [playlists, setPlaylists] = useState<ResourceItem[]>([])
  const [combos, setCombos] = useState<ResourceItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function loadData() {
      try {
        const [resGk, resFit, resAll] = await Promise.all([
          fetch('/api/v1/resources/gk-daily').then(r => r.ok ? r.json() : null),
          fetch('/api/v1/resources/fitness').then(r => r.ok ? r.json() : null),
          fetch('/api/v1/resources/all').then(r => r.ok ? r.json() : null)
        ])

        if (resGk) setGkTip(resGk)
        if (resFit) setWorkoutData(resFit)
        if (resAll) {
          setBooks(resAll.books || [])
          setPlaylists(resAll.playlists || [])
          setCombos(resAll.combos || [])
        }
      } catch (e) {
        console.error('Failed to fetch resources:', e)
      } finally {
        setLoading(false)
      }
    }
    loadData()
  }, [])

  const filteredBooks = selectedExam === 'ALL'
    ? books
    : books.filter(b => b.examTarget === selectedExam || b.examTarget === 'ALL')

  const filteredPlaylists = selectedExam === 'ALL'
    ? playlists
    : playlists.filter(p => p.examTarget === selectedExam || p.examTarget === 'ALL')

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 text-brand-400 text-xs font-semibold uppercase tracking-wider mb-1">
          <Award size={14} />
          Mission-Defence Ecosystem
        </div>
        <h1 className="text-2xl font-bold text-white">Curated Preparation & Readiness</h1>
        <p className="text-slate-400 text-sm mt-1">
          Vetted textbooks, official syllabus video courses, daily PYQ flashcards, and cadet physical conditioning.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-surface-border pb-3">
        <button
          onClick={() => setTab('study')}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
            tab === 'study'
              ? 'bg-brand-900/60 text-brand-300 border border-brand-800'
              : 'text-slate-400 hover:text-white hover:bg-surface-hover'
          }`}
        >
          <BookOpen size={16} />
          Curated Books & Courses
        </button>
        <button
          onClick={() => setTab('fitness')}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
            tab === 'fitness'
              ? 'bg-brand-900/60 text-brand-300 border border-brand-800'
              : 'text-slate-400 hover:text-white hover:bg-surface-hover'
          }`}
        >
          <Dumbbell size={16} />
          Cadet Physical Conditioning
        </button>
        <button
          onClick={() => setTab('gk')}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
            tab === 'gk'
              ? 'bg-brand-900/60 text-brand-300 border border-brand-800'
              : 'text-slate-400 hover:text-white hover:bg-surface-hover'
          }`}
        >
          <Lightbulb size={16} />
          Daily High-Yield GK
        </button>
      </div>

      {/* Tab 1: Study Resources */}
      {tab === 'study' && (
        <div className="space-y-6">
          {/* Exam Filter Buttons */}
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400 font-medium mr-2">Target Exam:</span>
            {['ALL', 'CDS', 'AFCAT', 'NDA', 'CAPF'].map(exam => (
              <button
                key={exam}
                onClick={() => setSelectedExam(exam)}
                className={`px-3 py-1 rounded text-xs font-semibold transition-all ${
                  selectedExam === exam
                    ? 'bg-brand-600 text-white'
                    : 'bg-surface-card text-slate-400 hover:text-white border border-surface-border'
                }`}
              >
                {exam}
              </button>
            ))}
          </div>

          {/* Core Combo Recommendation */}
          {combos.length > 0 && selectedExam === 'ALL' && (
            <div className="card p-5 border-brand-800/60 bg-gradient-to-r from-brand-950/40 to-surface-card">
              <div className="flex items-center gap-2 text-brand-400 text-xs font-bold uppercase tracking-wider mb-2">
                <Flame size={15} /> Recommended 5-Book Foundation Combo
              </div>
              <p className="text-slate-300 text-xs mb-3">
                Proven core textbooks for clearing both UPSC CDS & AFCAT simultaneously:
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                {combos.map((c, i) => (
                  <div key={i} className="p-3 rounded-lg bg-surface-card/70 border border-surface-border flex items-start gap-2">
                    <CheckCircle2 size={16} className="text-brand-400 mt-0.5 flex-shrink-0" />
                    <div>
                      <div className="text-white text-xs font-semibold">{c.title}</div>
                      <div className="text-slate-400 text-[11px]">{c.description}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Vetted Video Playlists */}
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2 mb-3">
              <PlayCircle size={18} className="text-red-400" />
              Targeted Video Courses & Drills
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {filteredPlaylists.map((p, idx) => (
                <div key={idx} className="card p-4 hover:border-slate-600 transition-all flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="badge bg-red-950/70 text-red-300 border border-red-800/80 text-[11px]">
                        {p.examTarget} Course
                      </span>
                    </div>
                    <h3 className="text-white font-semibold text-sm mt-2">{p.title}</h3>
                    <p className="text-slate-400 text-xs mt-1">{p.description}</p>
                  </div>
                  {p.url && (
                    <a
                      href={p.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-4 flex items-center gap-1.5 text-xs text-brand-400 hover:text-brand-300 font-medium"
                    >
                      Watch Course <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Standard Textbooks */}
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2 mb-3">
              <BookOpen size={18} className="text-brand-400" />
              Standard Preparation Textbooks
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {filteredBooks.map((b, idx) => (
                <div key={idx} className="card p-4 hover:border-slate-600 transition-all">
                  <span className="badge bg-brand-950 text-brand-300 border border-brand-800 text-[10px]">
                    {b.examTarget}
                  </span>
                  <h3 className="text-white font-semibold text-sm mt-2">{b.title}</h3>
                  <p className="text-slate-400 text-xs mt-1">{b.description}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Cadet Physical Readiness */}
      {tab === 'fitness' && workoutData && (
        <div className="space-y-6">
          {/* Today's Drill Highlight */}
          <div className="card p-6 border-brand-800 bg-gradient-to-r from-brand-950/60 to-surface-card">
            <div className="flex items-center justify-between mb-2">
              <span className="text-brand-400 text-xs font-bold uppercase tracking-wider flex items-center gap-1.5">
                <Dumbbell size={15} /> Today's Scheduled Drill
              </span>
              <span className="badge bg-brand-900/80 text-brand-200 border border-brand-700 text-xs">
                {workoutData.today.day}
              </span>
            </div>
            <h2 className="text-2xl font-bold text-white">{workoutData.today.focus}</h2>
            <p className="text-slate-200 text-sm mt-2 font-mono bg-surface-card/80 p-3 rounded border border-surface-border">
              {workoutData.today.routine}
            </p>
          </div>

          {/* SSB & Academy Benchmarks */}
          <div className="card p-5 border-surface-border">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-3 flex items-center gap-2">
              <Award size={16} className="text-amber-400" /> Official Academy / SSB Physical Fitness Test (PFT) Benchmarks
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
              <div className="p-3 bg-surface-card/60 rounded border border-surface-border">
                <div className="text-slate-400 text-xs">1.6 km Endurance Run</div>
                <div className="text-white font-bold text-sm mt-1">{workoutData.pft_standards.run_1_6km || 'Under 7 mins'}</div>
              </div>
              <div className="p-3 bg-surface-card/60 rounded border border-surface-border">
                <div className="text-slate-400 text-xs">Push-ups</div>
                <div className="text-white font-bold text-sm mt-1">{workoutData.pft_standards.pushups || '30+ strict form'}</div>
              </div>
              <div className="p-3 bg-surface-card/60 rounded border border-surface-border">
                <div className="text-slate-400 text-xs">Chin-ups / Pull-ups</div>
                <div className="text-white font-bold text-sm mt-1">{workoutData.pft_standards.pullups || '8-10 dead-hang'}</div>
              </div>
              <div className="p-3 bg-surface-card/60 rounded border border-surface-border">
                <div className="text-slate-400 text-xs">Sit-ups</div>
                <div className="text-white font-bold text-sm mt-1">{workoutData.pft_standards.situps || '40 in 60 seconds'}</div>
              </div>
            </div>
          </div>

          {/* 7-Day Cycle */}
          <div>
            <h3 className="text-base font-bold text-white mb-3">7-Day Officer Physical Training Cycle</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              {workoutData.all_days.map((w, idx) => (
                <div
                  key={idx}
                  className={`card p-4 transition-all ${
                    w.day === workoutData.today.day
                      ? 'border-brand-600 bg-brand-950/20'
                      : 'border-surface-border'
                  }`}
                >
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-bold text-white">{w.day}</span>
                    <span className="text-brand-400 font-medium">{w.focus}</span>
                  </div>
                  <p className="text-slate-400 text-xs mt-2">{w.routine}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Daily High-Yield GK */}
      {tab === 'gk' && gkTip && (
        <div className="max-w-2xl mx-auto">
          <div className="card p-8 border-brand-700/60 bg-gradient-to-br from-surface-card to-brand-950/30 text-center space-y-4">
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-950 text-brand-300 border border-brand-800 text-xs font-semibold">
              <Lightbulb size={14} /> Flashcard #{gkTip.index} of {gkTip.total}
            </div>
            <div className="text-2xl font-semibold text-white leading-relaxed">
              « {gkTip.tip} »
            </div>
            <p className="text-slate-400 text-xs">
              Verified high-frequency concept from previous years' UPSC CDS, NDA, and AFCAT papers.
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
