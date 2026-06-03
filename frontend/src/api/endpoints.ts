import api from './client';
import type {
  LoginRequest,
  RegisterRequest,
  ForgotPasswordRequest,
  ResetPasswordRequest,
  RefreshRequest,
  TokenResponse,
  APIResponse,
  User,
  UserListItem,
  UserUpdate,
  AttendanceRecord,
  AttendanceHistoryResponse,
  FaceRegisterResponse,
  RecognitionResponse,
  RecognitionEvent,
  Camera,
  CameraCreate,
  CameraUpdate,
  DashboardStats,
  DailyStats,
  MonthlyStats,
  ReportFilter,
  PaginatedResponse,
} from '@/types';

// ── Auth ────────────────────────────────────────────────────────────────
export const authAPI = {
  login: (data: LoginRequest) =>
    api.post<TokenResponse>('/auth/login', data).then((r) => r.data),

  register: (data: RegisterRequest) =>
    api.post<APIResponse>('/auth/register', data).then((r) => r.data),

  refresh: (data: RefreshRequest) =>
    api.post<TokenResponse>('/auth/refresh', data).then((r) => r.data),

  logout: () =>
    api.post<APIResponse>('/auth/logout').then((r) => r.data),

  forgotPassword: (data: ForgotPasswordRequest) =>
    api.post<APIResponse>('/auth/forgot-password', data).then((r) => r.data),

  resetPassword: (data: ResetPasswordRequest) =>
    api.post<APIResponse>('/auth/reset-password', data).then((r) => r.data),
};

// ── Users ───────────────────────────────────────────────────────────────
export const usersAPI = {
  getMe: (userId: string) =>
    api.get<User>(`/users/${userId}`).then((r) => r.data),

  getUser: (userId: string) =>
    api.get<User>(`/users/${userId}`).then((r) => r.data),

  listUsers: (params?: {
    page?: number;
    size?: number;
    role?: string;
    department_code?: string;
    search?: string;
  }) =>
    api.get<PaginatedResponse<UserListItem>>('/users', { params }).then((r) => r.data),

  updateUser: (userId: string, data: UserUpdate) =>
    api.put<User>(`/users/${userId}`, data).then((r) => r.data),

  deleteUser: (userId: string) =>
    api.delete<APIResponse>(`/users/${userId}`).then((r) => r.data),
};

// ── Attendance ──────────────────────────────────────────────────────────
export const attendanceAPI = {
  markAttendance: (image: File, cameraId?: string) => {
    const formData = new FormData();
    formData.append('image', image);
    if (cameraId) formData.append('camera_id', cameraId);
    return api
      .post<AttendanceRecord>('/attendance/mark', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },

  listAttendance: (params?: {
    page?: number;
    size?: number;
    status?: string;
    user_id?: string;
  }) =>
    api.get<AttendanceHistoryResponse>('/attendance', { params }).then((r) => r.data),

  getMyHistory: (params?: { page?: number; size?: number }) =>
    api.get<AttendanceHistoryResponse>('/attendance/history', { params }).then((r) => r.data),

  getUserHistory: (userId: string, params?: { page?: number; size?: number }) =>
    api
      .get<AttendanceHistoryResponse>(`/attendance/user/${userId}`, { params })
      .then((r) => r.data),

  getAttendance: (id: string) =>
    api.get<AttendanceRecord>(`/attendance/${id}`).then((r) => r.data),
};

// ── Recognition ─────────────────────────────────────────────────────────
export const recognitionAPI = {
  registerFace: (image: File, userId: string) => {
    const formData = new FormData();
    formData.append('image', image);
    formData.append('user_id', userId);
    return api
      .post<FaceRegisterResponse>('/recognition/register-face', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },

  verifyFace: (image: File, userId: string) => {
    const formData = new FormData();
    formData.append('image', image);
    formData.append('user_id', userId);
    return api
      .post<RecognitionResponse>('/recognition/verify', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },

  recognizeFace: (image: File, cameraId?: string) => {
    const formData = new FormData();
    formData.append('image', image);
    if (cameraId) formData.append('camera_id', cameraId);
    return api
      .post<RecognitionResponse>('/recognition/recognize', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },
};

// ── Cameras ─────────────────────────────────────────────────────────────
export const camerasAPI = {
  listCameras: () =>
    api.get<Camera[]>('/cameras').then((r) => r.data),

  createCamera: (data: CameraCreate) =>
    api.post<Camera>('/cameras', data).then((r) => r.data),

  updateCamera: (id: string, data: CameraUpdate) =>
    api.put<Camera>(`/cameras/${id}`, data).then((r) => r.data),

  deleteCamera: (id: string) =>
    api.delete<APIResponse>(`/cameras/${id}`).then((r) => r.data),
};

// ── Analytics ───────────────────────────────────────────────────────────
export const analyticsAPI = {
  getDashboard: () =>
    api.get<DashboardStats>('/analytics/dashboard').then((r) => r.data),

  getDailyStats: (days = 30) =>
    api.get<DailyStats[]>('/analytics/daily', { params: { days } }).then((r) => r.data),

  getMonthlyStats: (year: number, month: number) =>
    api.get<MonthlyStats>('/analytics/monthly', { params: { year, month } }).then((r) => r.data),
};

// ── Reports ─────────────────────────────────────────────────────────────
export const reportsAPI = {
  getReportData: (filters?: ReportFilter) =>
    api.get('/reports/attendance', { params: filters }).then((r) => r.data),

  exportCSV: (filters?: ReportFilter) =>
    api
      .get('/reports/export/csv', { params: filters, responseType: 'blob' })
      .then((r) => r.data as Blob),

  exportExcel: (filters?: ReportFilter) =>
    api
      .get('/reports/export/excel', { params: filters, responseType: 'blob' })
      .then((r) => r.data as Blob),

  exportPDF: (filters?: ReportFilter) =>
    api
      .get('/reports/export/pdf', { params: filters, responseType: 'blob' })
      .then((r) => r.data as Blob),
};
