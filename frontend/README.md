# CV Attendance System — Frontend

A production-grade React frontend for a Computer Vision-based Attendance System featuring AI-powered facial recognition, real-time monitoring, and comprehensive analytics.

## 🚀 Quick Start

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Run tests
npm test

# Type check
npm run type-check

# Build for production
npm run build
```

The app runs at **http://localhost:5173** and proxies API calls to `http://localhost:8000/api/v1`.

---

## 🏗 Architecture

### Technology Stack

| Layer | Technology |
|-------|-----------|
| Framework | React 19 + TypeScript |
| Build Tool | Vite 8 |
| Styling | Tailwind CSS v4 |
| State | Zustand |
| API | Axios + TanStack Query |
| Tables | TanStack Table |
| Charts | Recharts |
| Forms | React Hook Form + Zod |
| Routing | React Router DOM v7 |
| Icons | Lucide React |
| Notifications | Sonner |
| Testing | Vitest + React Testing Library |

### Folder Structure

```
frontend/src/
├── api/                  # API client & endpoint services
│   ├── client.ts         # Axios instance with JWT interceptors
│   └── endpoints.ts      # All backend API endpoints
├── components/
│   └── ui/               # Reusable UI components
│       ├── PageLoader.tsx # Loaders, skeletons, empty/error states
│       ├── StatCard.tsx   # Dashboard stat cards
│       └── StatusBadge.tsx# Status indicator badges
├── layouts/
│   ├── DashboardLayout.tsx# Main app layout shell
│   ├── Navbar.tsx         # Top navigation bar
│   └── Sidebar.tsx        # Collapsible side navigation
├── pages/
│   ├── auth/             # Login, Register, Forgot/Reset Password
│   ├── dashboard/        # Executive dashboard
│   ├── attendance/       # Attendance list & details
│   ├── recognition/      # Face registration, logs, monitoring
│   ├── cameras/          # Camera management (CRUD)
│   ├── analytics/        # Charts & analytics dashboard
│   ├── reports/          # Report generation & export
│   ├── profile/          # User profile management
│   └── settings/         # App settings & preferences
├── routes/
│   ├── index.tsx         # Router configuration
│   └── ProtectedRoute.tsx# Auth & role-based guards
├── services/
│   └── websocket.ts      # WebSocket service for real-time updates
├── store/
│   ├── authStore.ts      # Authentication state
│   ├── themeStore.ts     # Theme persistence
│   ├── notificationStore.ts # Notification state
│   ├── sidebarStore.ts   # Sidebar state
│   └── helpers.ts        # JWT decode helper
├── test/                 # Test files
├── types/
│   └── index.ts          # All TypeScript type definitions
└── utils/
    └── index.ts          # Utility functions
```

---

## 🔐 Authentication

- JWT-based auth with access + refresh tokens
- Auto token refresh on 401 responses
- Persistent session via Zustand persist middleware
- Role-based access: **Admin**, **Teacher**, **Student**
- Protected routes with role validation

### Auth Flow

1. User submits credentials → `/api/v1/auth/login`
2. Tokens stored in Zustand (localStorage)
3. Axios interceptor attaches `Bearer` token to requests
4. On 401 → auto-refresh via `/api/v1/auth/refresh`
5. On refresh failure → redirect to `/login`

---

## 🎨 Theming

- **Light / Dark / System** modes
- Persisted via localStorage
- System theme detection with media query listener
- Custom design tokens via CSS custom properties

---

## 📊 Features by Module

### Dashboard
- Executive KPI cards (present, absent, late, users, cameras)
- Attendance trend chart (area chart)
- Today's attendance pie chart
- Recent attendance list
- Camera status panel
- Quick action links

### Attendance
- Full attendance table with TanStack Table
- Sorting, filtering, pagination
- Status badges (present, absent, late)
- Confidence indicators
- Detailed attendance view

### Face Registration
- Drag-and-drop image upload
- File preview with face quality tips
- Step-by-step progress indicator
- Success/error feedback with confidence score

### Recognition Logs & Monitoring
- Searchable recognition event log
- Live monitoring feed (simulated real-time)
- Connection status indicator
- Event statistics (identified, unknown, low confidence)

### Camera Management
- Camera grid with status cards
- Add/Edit/Delete cameras (modal form)
- Enable/Disable toggle
- IP address and location display
- Last heartbeat indicator

### Analytics
- Area chart (attendance trend)
- Bar chart (attendance rate)
- Line chart (late arrivals)
- Pie chart (today's distribution)
- Monthly summary with department breakdown
- Configurable date range (7/14/30/90 days)

### Reports
- Date/department/status filters
- Report data preview
- Export to CSV, Excel, PDF
- Download via blob API

### Profile
- Gradient banner with avatar
- Editable name and phone
- Academic info (roll number, department)
- Account status indicators

### Settings
- Theme selector (Light/Dark/System)
- Notification preferences
- Attendance rules (admin only)
- Recognition threshold config (admin only)
- Security settings

---

## 🔄 Real-Time (WebSocket)

The `wsService` connects to the backend WebSocket at `/ws` and provides:
- Auto-reconnect with exponential backoff
- Event-based listener system
- Auto-generated notifications for attendance and recognition events

---

## 🧪 Testing

```bash
npm test          # Run all tests
npm run test:watch # Watch mode
npm run test:coverage # Coverage report
```

Tests cover:
- Utility functions
- Component rendering
- Store state management
- Authentication flow

---

## 📁 API Integration

All API calls flow through `src/api/client.ts` → `src/api/endpoints.ts`:

| Module | Endpoints |
|--------|-----------|
| Auth | `POST /auth/login`, `/register`, `/refresh`, `/logout`, `/forgot-password`, `/reset-password` |
| Users | `GET/POST/PUT/DELETE /users` |
| Attendance | `POST /attendance/mark`, `GET /attendance`, `/history`, `/user/:id`, `/:id` |
| Recognition | `POST /recognition/register-face`, `/verify`, `/recognize` |
| Cameras | `GET/POST/PUT/DELETE /cameras` |
| Analytics | `GET /analytics/dashboard`, `/daily`, `/monthly` |
| Reports | `GET /reports/attendance`, `/export/csv`, `/export/excel`, `/export/pdf` |

---

## 🌐 Environment Variables

```env
VITE_API_URL=/api/v1
VITE_WS_URL=ws://localhost:8000/ws
```

---

## 📦 Production Build

```bash
npm run build
npm run preview  # Preview production build locally
```

The build output goes to `dist/` and can be served by any static file server or reverse proxy (Nginx, etc).

---

## 📝 License

MIT
