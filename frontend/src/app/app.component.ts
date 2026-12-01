import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { Router, NavigationEnd } from '@angular/router';
import { AuthService, User } from './services/auth.service';
import { InactivityService } from './services/inactivity.service';
import { UpdateCheckService } from './services/update-check.service';
import { AppointmentAlertsService, AppointmentAlert } from './services/appointment-alerts.service';
import { UiNotifyService, UiToast, UiConfirmState } from './services/ui-notify.service';

@Component({
  selector: 'app-root',
  templateUrl: 'app.component.html',
  styleUrls: ['app.component.scss'],
  standalone: false,
})
export class AppComponent implements OnInit {
  currentUser: User | null = null;
  currentRoute = '';
  showNav = true;
  updateAvailable = false;
  newAppointmentAlert: AppointmentAlert | null = null;
  unreadAppointments = 0;
  uiToasts: UiToast[] = [];
  confirmModal: UiConfirmState | null = null;

  constructor(
    private authService: AuthService,
    private router: Router,
    private inactivityService: InactivityService,
    private updateCheck: UpdateCheckService,
    private appointmentAlerts: AppointmentAlertsService,
    private uiNotify: UiNotifyService,
    private cdr: ChangeDetectorRef
  ) {}

  private safeDetectChanges() {
    queueMicrotask(() => {
      try {
        this.cdr.detectChanges();
      } catch {
        // Ignorar si la vista aún no está inicializada
      }
    });
  }

  ngOnInit() {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
      if (user) {
        this.appointmentAlerts.startMonitoring();
      } else {
        this.appointmentAlerts.stopMonitoring();
      }
      this.safeDetectChanges();
    });

    this.router.events.subscribe(event => {
      if (event instanceof NavigationEnd) {
        this.currentRoute = event.urlAfterRedirects;
        // En el portal de pacientes y login no mostramos el menú administrativo interno
        this.showNav = !event.urlAfterRedirects.includes('/portal') && !event.urlAfterRedirects.includes('/login');
        this.safeDetectChanges();
      }
    });

    this.updateCheck.updateAvailable$.subscribe(hasUpdate => {
      this.updateAvailable = hasUpdate;
      this.safeDetectChanges();
    });
    this.updateCheck.startMonitoring();

    this.appointmentAlerts.latestAlert$.subscribe(alert => {
      this.newAppointmentAlert = alert;
      this.safeDetectChanges();
    });
    this.appointmentAlerts.unreadCount$.subscribe(cnt => {
      this.unreadAppointments = cnt;
      this.safeDetectChanges();
    });

    this.uiNotify.toasts$.subscribe(list => {
      this.uiToasts = list;
      this.safeDetectChanges();
    });
    this.uiNotify.confirm$.subscribe(state => {
      this.confirmModal = state;
      this.safeDetectChanges();
    });
  }

  dismissUiToast(id: number) {
    this.uiNotify.dismissToast(id);
  }

  resolveConfirmModal(accepted: boolean) {
    this.uiNotify.resolveConfirm(accepted);
  }

  getToastIcon(type: string): string {
    switch (type) {
      case 'success': return 'checkmark-circle';
      case 'error': return 'alert-circle';
      case 'warning': return 'warning';
      default: return 'information-circle';
    }
  }

  openNewAppointments() {
    this.appointmentAlerts.markAllRead();
    this.router.navigate(['/dashboard']);
  }

  dismissAppointmentAlert() {
    this.appointmentAlerts.dismissAlert();
  }

  applyUpdate() {
    this.updateCheck.applyUpdate();
  }

  dismissUpdate() {
    this.updateCheck.dismissUpdate();
  }

  getRoleLabel(role: string): string {
    switch (role) {
      case 'superadmin': return 'Administrador';
      case 'medico_general': return 'Médico General';
      case 'psicologia': return 'Psicología Clínica';
      case 'recepcion': return 'Recepción';
      case 'farmacia': return 'Farmacia';
      default: return role;
    }
  }

  logout() {
    this.appointmentAlerts.stopMonitoring();
    this.authService.logout();
    this.router.navigate(['/login']);
  }
}
