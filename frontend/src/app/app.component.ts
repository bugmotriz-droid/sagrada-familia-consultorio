import { Component } from '@angular/core';
import { Router, NavigationEnd } from '@angular/router';
import { AuthService, User } from './services/auth.service';
import { InactivityService } from './services/inactivity.service';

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

  constructor(
    private authService: AuthService, 
    private router: Router,
    private inactivityService: InactivityService
  ) {
    this.authService.currentUser$.subscribe(user => {
      this.currentUser = user;
    });

    this.router.events.subscribe(event => {
      if (event instanceof NavigationEnd) {
        this.currentRoute = event.urlAfterRedirects;
        // En el portal de pacientes no mostramos el menú administrativo interno
        this.showNav = !event.urlAfterRedirects.includes('/portal') && !event.urlAfterRedirects.includes('/login');
      }
    });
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
