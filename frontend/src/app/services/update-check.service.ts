import { Injectable, ApplicationRef } from '@angular/core';
import { BehaviorSubject } from 'rxjs';
import { environment } from '../../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class UpdateCheckService {
  private initialVersion: string | null = null;
  private pollTimer: any = null;
  private notifiedNative = false;

  public updateAvailable$ = new BehaviorSubject<boolean>(false);
  public latestVersion$ = new BehaviorSubject<string>('');

  constructor(private appRef: ApplicationRef) {}

  startMonitoring() {
    if (typeof window === 'undefined' || this.pollTimer) return;

    this.initialVersion = this.detectLoadedBundleVersion();
    this.checkNow();

    // Comprobar cada 30 segundos si existe una nueva versión desplegada
    this.pollTimer = setInterval(() => this.checkNow(), 30000);

    // También comprobar al regresar a la pestaña del navegador
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') {
        this.checkNow();
      }
    });
    window.addEventListener('focus', () => this.checkNow());
  }

  private detectLoadedBundleVersion(): string | null {
    try {
      const scripts = Array.from(document.querySelectorAll('script[src]'));
      for (const s of scripts) {
        const src = s.getAttribute('src') || '';
        const match = src.match(/main-[A-Za-z0-9_-]+\.js/);
        if (match) return match[0];
      }
    } catch {}
    return null;
  }

  async checkNow() {
    try {
      const url = `${environment.apiUrl}/version?t=${Date.now()}`;
      const resp = await fetch(url, { cache: 'no-store' });
      if (!resp.ok) return;
      const data = await resp.json();
      const serverVersion: string = data?.version || '';
      if (!serverVersion || serverVersion === 'dev') return;

      if (!this.initialVersion) {
        this.initialVersion = serverVersion;
        return;
      }

      if (serverVersion !== this.initialVersion) {
        this.latestVersion$.next(serverVersion);
        if (!this.updateAvailable$.value) {
          this.updateAvailable$.next(true);
          this.triggerBrowserNotification(serverVersion);
          try {
            this.appRef.tick();
          } catch {}
        }
      }
    } catch {
      // Ignorar errores transitorios de red en polling silencioso
    }
  }

  private triggerBrowserNotification(version: string) {
    if (this.notifiedNative || typeof window === 'undefined' || !('Notification' in window)) return;
    if (Notification.permission === 'granted') {
      this.notifiedNative = true;
      try {
        new Notification('Nueva actualización disponible', {
          body: 'Centro Médico Sagrada Familia tiene mejoras listas. Haz clic en "Actualizar ahora".',
          icon: 'assets/isotipo_sagrada_familia.png',
          tag: `sf-update-${version}`
        });
      } catch {}
    }
  }

  dismissUpdate() {
    this.updateAvailable$.next(false);
    try {
      this.appRef.tick();
    } catch {}
  }

  async applyUpdate() {
    try {
      if ('caches' in window) {
        const keys = await caches.keys();
        await Promise.all(keys.map(k => caches.delete(k)));
      }
      if ('serviceWorker' in navigator) {
        const regs = await navigator.serviceWorker.getRegistrations();
        await Promise.all(regs.map(r => r.unregister()));
      }
    } catch {}
    // Recarga limpia evitando caché HTTP del navegador
    const url = new URL(window.location.href);
    url.searchParams.set('v', String(Date.now()));
    window.location.replace(url.toString());
  }
}
