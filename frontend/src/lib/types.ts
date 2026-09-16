// API type definitions matching backend Pydantic schemas

export type ForceAbbr = 'ARMY' | 'NAVY' | 'IAF' | 'CAPF' | 'ICG' | 'TA'

export interface Force {
  id: string
  name: string
  abbreviation: ForceAbbr
  color: string
  description: string | null
}

export type SourceStatus = 'OK' | 'ERROR' | 'CHANGED' | 'UNREACHABLE'
export type CrawlPriority = 'HIGH' | 'MEDIUM' | 'LOW'

export interface Source {
  id: string
  source_id: string
  organisation: string
  url: string
  crawl_priority: CrawlPriority
  last_crawled_at: string | null
  content_hash: string | null
  status: SourceStatus
  last_error: string | null
  consecutive_errors: number
}

export type EntryType = 'DIRECT_SSB' | 'WRITTEN_EXAM' | 'GATE_SCORE' | 'CBT'
export type CommissionType = 'PC' | 'SSC'
export type GenderRestriction = 'MALE' | 'FEMALE' | 'ALL'

export interface Entry {
  id: string
  force_id: string
  force: Force
  name: string
  abbreviation: string
  branch_in_service: string | null
  entry_type: EntryType
  commission_type: CommissionType
  written_exam: boolean
  exam_name: string | null
  ssb_required: boolean
  afsb_required: boolean
  ncc_required: boolean
  gate_required: boolean
  employment_required: boolean
  gender_restriction: GenderRestriction
  typical_age_min: number | null
  typical_age_max: number | null
  degree_required: string | null
  accepted_branches: string[] | null
  minimum_percentage: number | null
  class12_physics_math_required: boolean
  final_year_allowed: boolean
  official_url: string | null
  expected_frequency: string | null
  is_active: boolean
  user_applicable: boolean
  notes: string | null
}

export type NotificationStatus =
  | 'EXPECTED'
  | 'NOTIFICATION_RELEASED'
  | 'REGISTRATION_OPEN'
  | 'CLOSING_SOON'
  | 'REGISTRATION_CLOSED'
  | 'EXAM'
  | 'SSB'
  | 'RESULT'
  | 'CANCELLED'

export interface EligibilityRule {
  id: string
  min_age: number | null
  max_age: number | null
  dob_start: string | null
  dob_end: string | null
  degree_required: string | null
  accepted_branches: string[] | null
  minimum_percentage: number | null
  gender: string
  final_year_allowed: boolean
  ncc_certificate: string | null
  ncc_wing: string | null
  gate_subjects: string[] | null
  gate_min_score: number | null
  employment_required: boolean
  extra_conditions: Record<string, unknown> | null
}

export interface Notification {
  id: string
  entry_id: string
  entry: Entry
  notification_number: string | null
  published_at: string | null
  application_start: string | null
  application_end: string | null
  exam_date: string | null
  ssb_start: string | null
  course_commencement: string | null
  result_date: string | null
  source_type: 'OFFICIAL' | 'SECONDARY'
  source_url: string | null
  notification_url: string | null
  application_url: string | null
  content_hash: string | null
  last_checked_at: string | null
  status: NotificationStatus
  eligibility_rule: EligibilityRule | null
  created_at: string
}

export type EligibilityValue = boolean | 'VERIFY' | 'N/A'

export interface EligibilityBreakdown {
  age: EligibilityValue
  degree: EligibilityValue
  branch: EligibilityValue
  percentage: EligibilityValue
  gender: EligibilityValue
  final_year: EligibilityValue
  ncc: EligibilityValue
  gate: EligibilityValue
  employment: EligibilityValue
}

export interface EligibilityResult {
  notification_id: string
  eligible: boolean
  uncertain: boolean
  breakdown: EligibilityBreakdown
}

export interface UserProfile {
  id?: string
  name: string
  dob: string
  gender: 'MALE' | 'FEMALE'
  degree: string
  branch: string
  graduation_year: number | null
  is_final_year: boolean
  percentage: number | null
  cgpa: number | null
  cgpa_scale: number | null
  class12_physics: boolean
  class12_math: boolean
  has_ncc: boolean
  ncc_wing: string | null
  ncc_certificate: string | null
  has_gate: boolean
  gate_score: number | null
  gate_subject: string | null
  gate_year: number | null
  is_employed: boolean
  notify_telegram: boolean
  notify_desktop: boolean
  telegram_chat_id: string | null
  created_at?: string
  updated_at?: string
}
