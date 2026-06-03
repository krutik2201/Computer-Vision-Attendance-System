/* ── Auth Types ─────────────────────────────────────────────────── */
export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
  roll_number?: string;
  phone?: string;
  role: 'student' | 'teacher' | 'admin';
  department_code?: string;
}

export interface ForgotPasswordRequest {
  email: string;
}

export interface ResetPasswordRequest {
  token: string;
  new_password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface RefreshRequest {
  refresh_token: string;
}

/* ── User Types ────────────────────────────────────────────────── */
export interface Role {
  id: string;
  name: string;
  display_name: string;
}

export interface Department {
  id: string;
  name: string;
  code: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  roll_number?: string;
  phone?: string;
  profile_image?: string;
  is_active: boolean;
  is_verified: boolean;
  is_face_registered: boolean;
  last_login_at?: string;
  created_at: string;
  role: Role;
  department?: Department;
}

export interface UserListItem {
  id: string;
  email: string;
  full_name: string;
  roll_number?: string;
  is_active: boolean;
  is_face_registered: boolean;
  role: Role;
  department?: Department;
}

export interface UserUpdate {
  full_name?: string;
  phone?: string;
  department_code?: string;
  is_active?: boolean;
}

/* ── Attendance Types ──────────────────────────────────────────── */
export interface AttendanceRecord {
  id: string;
  user_id: string;
  date: string;
  check_in_time?: string;
  check_out_time?: string;
  status: 'present' | 'absent' | 'late' | 'half_day';
  is_late: boolean;
  duration_minutes?: number;
  recognition_confidence?: number;
  camera_id?: string;
  remarks?: string;
  created_at: string;
  user?: User;
}

export interface AttendanceHistoryResponse {
  items: AttendanceRecord[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

/* ── Recognition Types ─────────────────────────────────────────── */
export interface FaceRegisterResponse {
  user_id: string;
  embedding_id: string;
  confidence: number;
  message: string;
}

export interface RecognitionResponse {
  recognized: boolean;
  user_id?: string;
  name?: string;
  confidence: number;
  result: 'identified' | 'unknown' | 'low_confidence';
}

export interface RecognitionEvent {
  id: string;
  user_id?: string;
  camera_id?: string;
  result: string;
  confidence: number;
  image_path?: string;
  processing_time_ms?: number;
  meta_info?: Record<string, unknown>;
  created_at: string;
  user?: User;
  camera?: Camera;
}

/* ── Camera Types ──────────────────────────────────────────────── */
export interface Camera {
  id: string;
  name: string;
  location?: string;
  ip_address?: string;
  stream_url?: string;
  status: 'online' | 'offline' | 'maintenance';
  is_active: boolean;
  last_heartbeat?: string;
  created_at: string;
}

export interface CameraCreate {
  name: string;
  location?: string;
  ip_address?: string;
  stream_url?: string;
}

export interface CameraUpdate {
  name?: string;
  location?: string;
  ip_address?: string;
  stream_url?: string;
  status?: string;
  is_active?: boolean;
}

/* ── Analytics Types ───────────────────────────────────────────── */
export interface DashboardStats {
  total_users: number;
  total_students: number;
  total_teachers: number;
  present_today: number;
  absent_today: number;
  late_today: number;
  attendance_rate: number;
  cameras_online: number;
}

export interface DailyStats {
  date: string;
  present: number;
  absent: number;
  late: number;
  rate: number;
}

export interface MonthlyStats {
  month: string;
  total_days: number;
  avg_present: number;
  avg_absent: number;
  avg_rate: number;
  department_breakdown?: Array<Record<string, unknown>>;
}

/* ── Report Types ──────────────────────────────────────────────── */
export interface ReportFilter {
  start_date?: string;
  end_date?: string;
  department_code?: string;
  user_id?: string;
  status?: string;
}

/* ── Notification Types ────────────────────────────────────────── */
export interface Notification {
  id: string;
  type: 'attendance' | 'recognition' | 'unknown_face' | 'system';
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
  data?: Record<string, unknown>;
}

/* ── API Response Types ────────────────────────────────────────── */
export interface APIResponse {
  message: string;
  success?: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

/* ── WebSocket Types ───────────────────────────────────────────── */
export interface WSMessage {
  type: 'attendance' | 'recognition' | 'camera_status' | 'notification';
  payload: Record<string, unknown>;
  timestamp: string;
}

/* ── Settings Types ────────────────────────────────────────────── */
export interface AppSettings {
  attendance_start_hour: number;
  attendance_end_hour: number;
  late_after_minutes: number;
  recognition_threshold: number;
  notification_enabled: boolean;
  theme: 'light' | 'dark' | 'system';
}

export type UserRole = 'admin' | 'teacher' | 'student';
