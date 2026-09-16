import axios from 'axios'
import type { Entry, EligibilityResult, Notification, Source, UserProfile } from './types'

const client = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// ─── Entries ──────────────────────────────────────────────────────────────────
export const api = {
  entries: {
    list: (params?: { force?: string; applicable_only?: boolean }) =>
      client.get<Entry[]>('/entries/', { params }).then(r => r.data),
    get: (id: string) =>
      client.get<Entry>(`/entries/${id}`).then(r => r.data),
  },

  // ─── Notifications ──────────────────────────────────────────────────────────
  notifications: {
    list: (params?: { status?: string; entry_id?: string }) =>
      client.get<Notification[]>('/notifications/', { params }).then(r => r.data),
    get: (id: string) =>
      client.get<Notification>(`/notifications/${id}`).then(r => r.data),
    checkEligibility: (id: string) =>
      client.get<EligibilityResult>(`/notifications/${id}/eligibility`).then(r => r.data),
  },

  // ─── Sources ────────────────────────────────────────────────────────────────
  sources: {
    list: () =>
      client.get<Source[]>('/sources/').then(r => r.data),
    crawl: (sourceId: string) =>
      client.post(`/sources/${sourceId}/crawl`).then(r => r.data),
  },

  // ─── User ───────────────────────────────────────────────────────────────────
  user: {
    getProfile: () =>
      client.get<UserProfile>('/user/profile').then(r => r.data),
    createProfile: (data: UserProfile) =>
      client.post<UserProfile>('/user/profile', data).then(r => r.data),
    updateProfile: (data: UserProfile) =>
      client.put<UserProfile>('/user/profile', data).then(r => r.data),
    getAllEligibility: () =>
      client.get<EligibilityResult[]>('/user/eligibility').then(r => r.data),
  },
}
