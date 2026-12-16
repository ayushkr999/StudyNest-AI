/**
 * Native WebSocket client for StudyNest AI FastAPI `/ws/rooms` endpoint.
 * Preserves the event-driven `.on()`, `.off()`, and `.emit()` interface.
 */

const resolveWsBaseUrl = () => {
  const explicitWs = import.meta.env.VITE_WS_URL;
  if (explicitWs) {
    return explicitWs.replace(/\/+$/, '');
  }

  const legacySocketUrl = import.meta.env.VITE_SOCKET_URL;
  if (legacySocketUrl) {
    return legacySocketUrl
      .replace(/^https:\/\//i, 'wss://')
      .replace(/^http:\/\//i, 'ws://')
      .replace(/\/+$/, '');
  }

  const apiUrl = import.meta.env.VITE_API_URL;
  if (apiUrl) {
    return apiUrl
      .replace(/\/api\/?$/i, '')
      .replace(/^https:\/\//i, 'wss://')
      .replace(/^http:\/\//i, 'ws://')
      .replace(/\/+$/, '');
  }

  return 'ws://localhost:8000';
};

class NativeRoomSocket {
  constructor() {
    this.ws = null;
    this.listeners = new Map();
    this.pendingQueue = [];
    this.shouldReconnect = false;
    this.reconnectTimer = null;
    this.pingInterval = null;
  }

  get connected() {
    return Boolean(this.ws && this.ws.readyState === WebSocket.OPEN);
  }

  connect() {
    if (
      this.ws &&
      (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)
    ) {
      return this;
    }

    this.shouldReconnect = true;
    const url = `${resolveWsBaseUrl()}/ws/rooms`;
    this.ws = new WebSocket(url);

    this.ws.onopen = () => {
      while (this.pendingQueue.length > 0 && this.ws?.readyState === WebSocket.OPEN) {
        const frame = this.pendingQueue.shift();
        this.ws.send(frame);
      }

      if (this.pingInterval) clearInterval(this.pingInterval);
      this.pingInterval = setInterval(() => {
        if (this.ws?.readyState === WebSocket.OPEN) {
          this.ws.send(JSON.stringify({ event: 'ping', data: {} }));
        }
      }, 25000);

      this._dispatch('connect', {});
    };

    this.ws.onmessage = (evt) => {
      try {
        const parsed = JSON.parse(evt.data);
        if (parsed && parsed.event) {
          this._dispatch(parsed.event, parsed.data);
        }
      } catch {
        // Ignore malformed non-JSON frames
      }
    };

    this.ws.onclose = (evt) => {
      if (this.pingInterval) {
        clearInterval(this.pingInterval);
        this.pingInterval = null;
      }
      this._dispatch('disconnect', { code: evt.code, reason: evt.reason });

      if (this.shouldReconnect && evt.code !== 4001) {
        if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
        this.reconnectTimer = setTimeout(() => {
          if (this.shouldReconnect) {
            this.connect();
          }
        }, 2000);
      }
    };

    this.ws.onerror = () => {
      this._dispatch('error', { message: 'WebSocket connection error.' });
    };

    return this;
  }

  disconnect() {
    this.shouldReconnect = false;
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.pingInterval) {
      clearInterval(this.pingInterval);
      this.pingInterval = null;
    }
    this.pendingQueue = [];
    if (this.ws) {
      this.ws.close(1000, 'Client disconnected');
      this.ws = null;
    }
  }

  emit(event, data = {}) {
    const frame = JSON.stringify({ event, data });
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(frame);
    } else {
      this.pendingQueue.push(frame);
      if (!this.ws || this.ws.readyState === WebSocket.CLOSED) {
        this.connect();
      }
    }
  }

  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set());
    }
    this.listeners.get(event).add(callback);
  }

  off(event, callback) {
    if (!this.listeners.has(event)) return;
    if (callback) {
      this.listeners.get(event).delete(callback);
    } else {
      this.listeners.delete(event);
    }
  }

  _dispatch(event, data) {
    const callbacks = this.listeners.get(event);
    if (!callbacks) return;
    callbacks.forEach((cb) => {
      try {
        cb(data);
      } catch (err) {
        console.error(`[WebSocket Listener Error] ${event}:`, err);
      }
    });
  }
}

let socket = null;

export const getSocket = () => {
  if (!socket) {
    socket = new NativeRoomSocket();
  }
  return socket;
};

export const connectSocket = () => {
  const s = getSocket();
  return s.connect();
};

export const disconnectSocket = () => {
  if (socket) {
    socket.disconnect();
  }
};
