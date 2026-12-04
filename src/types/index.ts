// src/types/index.ts
export type Role = 'requester' | 'collector' | 'recycler' | 'admin'
export type RequestStatus = 'pending' | 'accepted' | 'completed' | 'cancelled'

export interface UserPublic {
  id: number
  email: string
  role: Role
  full_name: string | null
}

export interface RequesterInfo {
  id: number
  user_id: number
  full_name: string | null
  email: string | null
  phone_number: string | null
  address: string | null
  city: string | null
}

export interface CollectorInfo {
  id: number
  user_id: number
  full_name: string | null
  role: Role
  phone_number: string | null
  vehicle_info: string | null
  employee_or_license_number: string | null
}

export interface RecyclerInfo {
  id: number
  user_id: number
  institute_name: string | null
  registration_number: string | null
  institute_address: string | null
  contact_phone: string | null
  accreditation_or_license_details: string | null
  description: string | null
}

export interface RegisterPayload {
  email: string
  password: string
  role: Role
  full_name?: string
  phone_number?: string
  address?: string
  city?: string
  vehicle_info?: string
  employee_or_license_number?: string
  institute_name?: string
  registration_number?: string
  institute_address?: string
  contact_phone?: string
  accreditation_or_license_details?: string
  description?: string
}

export interface User {
  id: number
  email: string
  role: Role
  is_active: boolean
  full_name: string | null
  phone_number: string | null
  address: string | null
  city: string | null
  vehicle_info: string | null
  employee_or_license_number: string | null
  institute_name: string | null
  registration_number: string | null
  institute_address: string | null
  contact_phone: string | null
  accreditation_or_license_details: string | null
  description: string | null
  created_at: string
}

export interface Area {
  id: number
  name: string
  description: string | null
  created_at: string
}

export interface PickupRequest {
  id: number
  requester_id: number
  collector_id: number | null
  recycler_id: number | null
  area_id: number
  status: RequestStatus
  description: string | null
  contact_phone: string | null
  requested_at: string
  scheduled_at: string | null
  completed_at: string | null
  requester: RequesterInfo | null
  collector: CollectorInfo | null
  recycler: RecyclerInfo | null
}

export interface AuthResponse {
  access_token: string
  token_type: string
}

export interface ApiErrorDetail {
  detail: string | { msg: string; loc?: (string | number)[] }[]
}

export interface AdminSummary {
  total_users: number
  active_users: number
  requesters_count: number
  collectors_count: number
  recyclers_count: number
  admins_count: number
  total_areas: number
  total_requests: number
  pending_requests: number
  accepted_requests: number
  completed_requests: number
  cancelled_requests: number
  completion_rate: number
}

export interface AreaStats {
  id: number
  name: string
  description: string | null
  total_requests: number
  pending_requests: number
  accepted_requests: number
  completed_requests: number
}

export interface AdminOverviewResponse {
  summary: AdminSummary
  users: User[]
  areas: AreaStats[]
  requests: PickupRequest[]
}
