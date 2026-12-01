import { Component, ChangeDetectorRef } from '@angular/core';
import { Router, NavigationEnd } from '@angular/router';
import { AuthService, User } from './services/auth.service';
import { InactivityService } from './services/inactivity.service';
import { UpdateCheckService } from './services/update-check.service';

@Component({
  selector: 'app-root',
  templateUrl: 'app.component.html',
  styleUrls: ['app.component.scss'],
  standalone: false,
})
export class AppComponent {
  currentUser: User | null = null;
  currentRoute = '';
  showNav = true;
  updateAvailable = false;

  constructor(
    private authService: AuthService,
    private router: Router,
    private inactivityService: InactivityService,
    private updateCheck: UpdateCheckService,
    private cdr: ChangeDetectorRef
  ) {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
      this.cdr.detectChanges();
    });

    this.router.events.subscribe(event => {
      if (event instanceof NavigationEnd) {
        this.currentRoute = event.urlAfterRedirects;
        // En el portal de pacientes y login no mostramos el menú administrativo interno
        this.showNav = !event.urlAfterRedirects.includes('/portal') && !event.urlAfterRedirects.includes('/login');
        this.cdr.detectChanges();
      }
    });

    this.updateCheck.updateAvailable$.subscribe(hasUpdate => {
      this.updateAvailable = hasUpdate;
      this.cdr.detectChanges();
    });
    this.updateCheck.startMonitoring();
  }

  applyUpdate() {
    this.updateCheck.applyUpdate();
  }

  dismissUpdate() {
    this.updateCheck.dismissUpdate();
  }

  getRoleLabel(role: string): string {
    switch (role) {
      case 'medico_general': return 'Médico General';
      case 'psicologia': return 'Psicología Clínica';
      case 'recepcion': return 'Recepción';
      case 'farmacia': return 'Farmacia';
      default: return role;
    }
  }

  logout() {
    this.authService.logout();
    this.router.navigate(['/login']);
  }
}
