import { Injectable, NgZone } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from './auth.service';
import { UiNotifyService } from './ui-notify.service';

@Injectable({
  providedIn: 'root'
})
export class InactivityService {
  // 15 minutos de inactividad conforme a la NOM-024-SSA3-2012
  private readonly TIMEOUT_MS = 15 * 60 * 1000;
  private timer: any;
  public isLocked = false;

  constructor(
    private auth: AuthService,
    private router: Router,
    private ngZone: NgZone,
    private notify: UiNotifyService
  ) {
    this.initListener();
  }

  private initListener() {
    const events = ['mousemove', 'keydown', 'click', 'touchstart', 'scroll'];
    events.forEach(event => {
      window.addEventListener(event, () => this.resetTimer(), { passive: true });
    });
    this.startTimer();
  }

  private startTimer() {
    this.timer = setTimeout(() => {
      this.ngZone.run(() => {
        this.lockSession();
      });
    }, this.TIMEOUT_MS);
  }

  public resetTimer() {
    if (this.isLocked) return;
    if (this.timer) {
      clearTimeout(this.timer);
    }
    this.startTimer();
  }

  public lockSession() {
    if (this.auth.currentUser && !this.router.url.includes('/portal') && !this.router.url.includes('/login')) {
      this.isLocked = true;
      const username = this.auth.currentUser.username;
      const pwd = prompt(`⚠️ BLOQUEO POR INACTIVIDAD (NOM-024-SSA3)\nLa sesión se ha suspendido por seguridad médica.\nReingrese la contraseña para ${username}:`);
      if (pwd) {
        this.auth.login(username, pwd).subscribe({
          next: () => {
            this.isLocked = false;
            this.resetTimer();
            this.notify.success('Sesión reanudada con éxito.', 'Sesión activa');
          },
          error: () => {
            this.notify.error('Contraseña incorrecta. Cerrando sesión por seguridad médica.', 'Sesión cerrada');
            this.auth.logout();
            this.isLocked = false;
            this.router.navigate(['/login']);
          }
        });
      } else {
        this.auth.logout();
        this.isLocked = false;
        this.router.navigate(['/login']);
      }
    }
  }
}
