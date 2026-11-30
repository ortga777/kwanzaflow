
import { apiRequest } from './api'

export type User = {
  id: number
  email: string
  full_name: string
  is_active: boolean
  created_at: string
}

export type Organization = {
  id: number
  name: string
  slug: string
  nif: string | null
  is_active: boolean
  created_at: string
}

export type LoginResponse = {
  access_token: string
  token_type: string
  user: User
}

export type RegisterData = {
  email: string
  password: string
  full_name: string
}

export type OrganizationData = {
  name: string
  slug: string
  nif?: string
}

export type Session = {
  access_token: string
  user: User
}

const SESSION_KEY = 'kwanzaflow_session'

export function registerUser(data: RegisterData) {
  return apiRequest<User>('/auth/register', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function loginUser(email: string, password: string) {
  return apiRequest<LoginResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function getOrganizations(token: string) {
  return apiRequest<Organization[]>('/organizations', { token })
}

export function createOrganization(
  token: string,
  data: OrganizationData,
) {
  return apiRequest<Organization>('/organizations', {
    method: 'POST',
    token,
    body: JSON.stringify(data),
  })
}

export function saveSession(session: Session) {
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(session))
}

export function loadSession(): Session | null {
  const value = sessionStorage.getItem(SESSION_KEY)

  if (!value) return null

  try {
    return JSON.parse(value) as Session
  } catch {
    sessionStorage.removeItem(SESSION_KEY)
    return null
  }
}

export function clearSession() {
  sessionStorage.removeItem(SESSION_KEY)
}
