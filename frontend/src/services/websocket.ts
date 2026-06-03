import { useNotificationStore } from '@/store/notificationStore';
import type { WSMessage, Notification } from '@/types';

class WebSocketService {
  private ws: WebSocket | null = null;
  private url: string;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;
  private listeners: Map<string, Set<(data: unknown) => void>> = new Map();

  constructor() {
    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws';
    this.url = wsUrl;
  }

  connect(token: string) {
    if (this.ws?.readyState === WebSocket.OPEN) return;

    try {
      this.ws = new WebSocket(`${this.url}?token=${token}`);

      this.ws.onopen = () => {
        console.log('[WS] Connected');
        this.reconnectAttempts = 0;
      };

      this.ws.onmessage = (event) => {
        try {
          const message: WSMessage = JSON.parse(event.data);
          this.handleMessage(message);
        } catch (err) {
          console.error('[WS] Parse error:', err);
        }
      };

      this.ws.onclose = () => {
        console.log('[WS] Disconnected');
        this.attemptReconnect(token);
      };

      this.ws.onerror = (err) => {
        console.error('[WS] Error:', err);
      };
    } catch {
      console.error('[WS] Connection failed');
    }
  }

  private handleMessage(message: WSMessage) {
    // Dispatch to type-specific listeners
    const typeListeners = this.listeners.get(message.type);
    if (typeListeners) {
      typeListeners.forEach((cb) => cb(message.payload));
    }

    // Also dispatch to wildcard listeners
    const allListeners = this.listeners.get('*');
    if (allListeners) {
      allListeners.forEach((cb) => cb(message));
    }

    // Auto-create notification for certain events
    if (['recognition', 'attendance'].includes(message.type)) {
      const notification: Notification = {
        id: crypto.randomUUID(),
        type: message.type as Notification['type'],
        title: this.getNotificationTitle(message),
        message: this.getNotificationMessage(message),
        is_read: false,
        created_at: message.timestamp,
      };
      useNotificationStore.getState().addNotification(notification);
    }
  }

  private getNotificationTitle(msg: WSMessage): string {
    switch (msg.type) {
      case 'attendance': return 'Attendance Recorded';
      case 'recognition': return 'Face Recognition Event';
      case 'camera_status': return 'Camera Status Update';
      default: return 'System Notification';
    }
  }

  private getNotificationMessage(msg: WSMessage): string {
    const p = msg.payload;
    switch (msg.type) {
      case 'attendance':
        return `${p.user_name || 'User'} marked ${p.status || 'present'}`;
      case 'recognition':
        return `${p.result === 'identified' ? 'Identified' : 'Unknown face'} — ${((p.confidence as number) * 100).toFixed(0)}% confidence`;
      case 'camera_status':
        return `Camera ${p.name || ''} is now ${p.status || 'unknown'}`;
      default:
        return 'New event received';
    }
  }

  private attemptReconnect(token: string) {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.log('[WS] Max reconnect attempts reached');
      return;
    }
    this.reconnectAttempts++;
    const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
    console.log(`[WS] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);
    setTimeout(() => this.connect(token), delay);
  }

  on(type: string, callback: (data: unknown) => void) {
    if (!this.listeners.has(type)) {
      this.listeners.set(type, new Set());
    }
    this.listeners.get(type)!.add(callback);
    return () => {
      this.listeners.get(type)?.delete(callback);
    };
  }

  disconnect() {
    this.ws?.close();
    this.ws = null;
    this.listeners.clear();
  }
}

export const wsService = new WebSocketService();
