import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { User, Save, CheckCircle2 } from 'lucide-react'
import { api } from '../lib/api'
import type { UserProfile } from '../lib/types'

const defaultProfile: UserProfile = {
  name: '',
  dob: '',
  gender: 'MALE',
  degree: 'B.Tech',
  branch: 'CSE',
  graduation_year: null,
  is_final_year: false,
  percentage: null,
  cgpa: null,
  cgpa_scale: 10.0,
  class12_physics: true,
  class12_math: true,
  has_ncc: false,
  ncc_wing: null,
  ncc_certificate: null,
  has_gate: false,
  gate_score: null,
  gate_subject: null,
  gate_year: null,
  is_employed: false,
  notify_telegram: false,
  notify_desktop: true,
  telegram_chat_id: null,
}

function Field({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) {
  return (
    <div>
      <label className="block text-sm font-medium text-slate-300 mb-1.5">{label}</label>
      {children}
      {hint && <p className="text-xs text-slate-600 mt-1">{hint}</p>}
    </div>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="card space-y-4">
      <h3 className="font-semibold text-slate-200 text-sm uppercase tracking-wider border-b border-surface-border pb-3">
        {title}
      </h3>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {children}
      </div>
    </div>
  )
}

export function Profile() {
  const queryClient = useQueryClient()
  const [saved, setSaved] = useState(false)

  const { data: profile, isLoading } = useQuery({
    queryKey: ['user-profile'],
    queryFn: api.user.getProfile,
    retry: false,
  })

  const [form, setForm] = useState<UserProfile>(defaultProfile)

  // Sync loaded profile into form
  const isExisting = !!profile?.id

  function update<K extends keyof UserProfile>(key: K, value: UserProfile[K]) {
    setForm(prev => ({ ...prev, [key]: value }))
  }

  const mutation = useMutation({
    mutationFn: isExisting ? api.user.updateProfile : api.user.createProfile,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['user-profile'] })
      queryClient.invalidateQueries({ queryKey: ['eligibility'] })
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    },
  })

  const currentForm = profile && !form.name ? { ...defaultProfile, ...profile } : form

  if (isLoading) {
    return <div className="card h-64 animate-pulse bg-surface-hover" />
  }

  return (
    <div className="space-y-6 animate-fade-in max-w-2xl">
      <div className="section-header">
        <h1 className="section-title">
          <User size={20} className="text-brand-400" />
          Your Profile
        </h1>
        {saved && (
          <div className="flex items-center gap-2 text-green-400 text-sm animate-fade-in">
            <CheckCircle2 size={16} />
            Saved
          </div>
        )}
      </div>

      <p className="text-slate-500 text-sm -mt-2">
        Your profile is used to automatically check eligibility against every notification.
        The eligibility engine uses DOB, branch, percentage, and NCC/GATE details.
      </p>

      {/* Personal */}
      <Section title="Personal">
        <Field label="Name">
          <input
            className="input"
            value={currentForm.name}
            onChange={e => update('name', e.target.value)}
            placeholder="Your name"
            id="profile-name"
          />
        </Field>
        <Field label="Date of Birth" hint="Used for age eligibility calculations">
          <input
            type="date"
            className="input"
            value={currentForm.dob}
            onChange={e => update('dob', e.target.value)}
            id="profile-dob"
          />
        </Field>
        <Field label="Gender">
          <select
            className="input"
            value={currentForm.gender}
            onChange={e => update('gender', e.target.value as 'MALE' | 'FEMALE')}
            id="profile-gender"
          >
            <option value="MALE">Male</option>
            <option value="FEMALE">Female</option>
          </select>
        </Field>
      </Section>

      {/* Education */}
      <Section title="Education">
        <Field label="Degree">
          <input
            className="input"
            value={currentForm.degree}
            onChange={e => update('degree', e.target.value)}
            placeholder="B.Tech"
            id="profile-degree"
          />
        </Field>
        <Field label="Branch" hint="E.g. CSE, IT, ECE — used for branch eligibility">
          <input
            className="input"
            value={currentForm.branch}
            onChange={e => update('branch', e.target.value)}
            placeholder="CSE"
            id="profile-branch"
          />
        </Field>
        <Field label="Graduation Year">
          <input
            type="number"
            className="input"
            value={currentForm.graduation_year ?? ''}
            onChange={e => update('graduation_year', e.target.value ? Number(e.target.value) : null)}
            placeholder="2025"
            id="profile-grad-year"
          />
        </Field>
        <Field label="Percentage (%)">
          <input
            type="number"
            className="input"
            value={currentForm.percentage ?? ''}
            onChange={e => update('percentage', e.target.value ? Number(e.target.value) : null)}
            placeholder="72.5"
            step="0.1"
            id="profile-percentage"
          />
        </Field>
        <Field label="CGPA">
          <input
            type="number"
            className="input"
            value={currentForm.cgpa ?? ''}
            onChange={e => update('cgpa', e.target.value ? Number(e.target.value) : null)}
            placeholder="7.5"
            step="0.01"
            id="profile-cgpa"
          />
        </Field>
        <Field label="CGPA Scale">
          <select
            className="input"
            value={currentForm.cgpa_scale ?? 10}
            onChange={e => update('cgpa_scale', Number(e.target.value))}
            id="profile-cgpa-scale"
          >
            <option value={10}>10-point</option>
            <option value={4}>4-point</option>
          </select>
        </Field>
        <div className="col-span-full">
          <Field label="Class XII Subjects">
            <div className="flex gap-4">
              <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={currentForm.class12_physics}
                  onChange={e => update('class12_physics', e.target.checked)}
                  id="profile-physics"
                />
                Physics
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={currentForm.class12_math}
                  onChange={e => update('class12_math', e.target.checked)}
                  id="profile-math"
                />
                Mathematics
              </label>
            </div>
          </Field>
        </div>
        <div className="col-span-full">
          <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={currentForm.is_final_year}
              onChange={e => update('is_final_year', e.target.checked)}
              id="profile-final-year"
            />
            Currently in Final Year (not yet graduated)
          </label>
        </div>
      </Section>

      {/* NCC */}
      <Section title="NCC">
        <div className="col-span-full">
          <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer mb-3">
            <input
              type="checkbox"
              checked={currentForm.has_ncc}
              onChange={e => update('has_ncc', e.target.checked)}
              id="profile-has-ncc"
            />
            I have an NCC certificate
          </label>
        </div>
        {currentForm.has_ncc && (
          <>
            <Field label="NCC Wing">
              <select
                className="input"
                value={currentForm.ncc_wing ?? ''}
                onChange={e => update('ncc_wing', e.target.value || null)}
                id="profile-ncc-wing"
              >
                <option value="">Select wing</option>
                <option value="Army">Army Wing</option>
                <option value="Navy">Naval Wing</option>
                <option value="Air">Air Wing</option>
              </select>
            </Field>
            <Field label="Certificate Level">
              <select
                className="input"
                value={currentForm.ncc_certificate ?? ''}
                onChange={e => update('ncc_certificate', e.target.value || null)}
                id="profile-ncc-cert"
              >
                <option value="">Select level</option>
                <option value="A">A Certificate</option>
                <option value="B">B Certificate</option>
                <option value="C">C Certificate</option>
              </select>
            </Field>
          </>
        )}
      </Section>

      {/* GATE */}
      <Section title="GATE">
        <div className="col-span-full">
          <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer mb-3">
            <input
              type="checkbox"
              checked={currentForm.has_gate}
              onChange={e => update('has_gate', e.target.checked)}
              id="profile-has-gate"
            />
            I have a valid GATE score
          </label>
        </div>
        {currentForm.has_gate && (
          <>
            <Field label="GATE Subject">
              <select
                className="input"
                value={currentForm.gate_subject ?? ''}
                onChange={e => update('gate_subject', e.target.value || null)}
                id="profile-gate-subject"
              >
                <option value="">Select subject</option>
                <option value="CS">Computer Science (CS)</option>
                <option value="ECE">Electronics & Communication (ECE)</option>
                <option value="EE">Electrical Engineering (EE)</option>
                <option value="ME">Mechanical Engineering (ME)</option>
                <option value="DA">Data Science & AI (DA)</option>
              </select>
            </Field>
            <Field label="GATE Score">
              <input
                type="number"
                className="input"
                value={currentForm.gate_score ?? ''}
                onChange={e => update('gate_score', e.target.value ? Number(e.target.value) : null)}
                placeholder="650"
                id="profile-gate-score"
              />
            </Field>
            <Field label="GATE Year">
              <input
                type="number"
                className="input"
                value={currentForm.gate_year ?? ''}
                onChange={e => update('gate_year', e.target.value ? Number(e.target.value) : null)}
                placeholder="2026"
                id="profile-gate-year"
              />
            </Field>
          </>
        )}
      </Section>

      {/* Notifications */}
      <Section title="Alert Preferences">
        <div className="col-span-full space-y-3">
          <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={currentForm.notify_telegram}
              onChange={e => update('notify_telegram', e.target.checked)}
              id="profile-notify-telegram"
            />
            Telegram notifications
          </label>
          {currentForm.notify_telegram && (
            <div className="pl-6">
              <Field label="Telegram Chat ID" hint="Send /start to your bot and check the chat ID">
                <input
                  className="input"
                  value={currentForm.telegram_chat_id ?? ''}
                  onChange={e => update('telegram_chat_id', e.target.value || null)}
                  placeholder="123456789"
                  id="profile-telegram-id"
                />
              </Field>
            </div>
          )}
          <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={currentForm.notify_desktop}
              onChange={e => update('notify_desktop', e.target.checked)}
              id="profile-notify-desktop"
            />
            Desktop notifications
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={currentForm.is_employed}
              onChange={e => update('is_employed', e.target.checked)}
              id="profile-employed"
            />
            I am currently gainfully employed
            <span className="text-xs text-slate-600">(required for Territorial Army)</span>
          </label>
        </div>
      </Section>

      <button
        className="btn-primary w-full justify-center py-3"
        disabled={mutation.isPending}
        onClick={() => mutation.mutate(currentForm)}
        id="profile-save-btn"
      >
        <Save size={16} />
        {mutation.isPending ? 'Saving...' : isExisting ? 'Update Profile' : 'Create Profile'}
      </button>
    </div>
  )
}
