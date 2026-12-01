import { ErrorHandler, Injectable } from '@angular/core';
import { environment } from '../../environments/environment';

@Injectable()
export class GlobalErrorHandler implements ErrorHandler {
  private lastMessage = '';
  private lastTime = 0;

  handleError(error: any): void {
    console.error('[Sagrada Familia Error]', error);

    try {
      const message = error?.message || String(error || 'Error desconocido en interfaz');
      const now = Date.now();
      // Evitar tormenta de errores repetidos en menos de 3 segundos
      if (message === this.lastMessage && now - this.lastTime < 3000) {
        return;
      }
      this.lastMessage = message;
      this.lastTime = now;

      let userUsername: string | null = null;
      let userRole: string | null = null;
      try {
        const saved = localStorage.getItem('sf_user');
        if (saved) {
          const parsed = JSON.parse(saved);
          userUsername = parsed?.username || null;
          userRole = parsed?.role || null;
        }
      } catch {}

      const payload = {
        level: 'ERROR',
        message: message.slice(0, 900),
        stack_trace: (error?.stack || '').slice(0, 5000),
        path: typeof window !== 'undefined' ? window.location.pathname + window.location.search : '',
        status_code: 0,
        method: 'UI',
        user_username: userUsername,
        user_role: userRole,
        user_agent: typeof navigator !== 'undefined' ? navigator.userAgent : ''
      };

      fetch(`${environment.apiUrl}/system/client-error`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        keepalive: true
      }).catch(() => {});
    } catch {}
  }
}
