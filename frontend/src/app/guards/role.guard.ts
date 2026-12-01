import { Injectable } from '@angular/core';
import { CanActivate, Router, ActivatedRouteSnapshot } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { UiNotifyService } from '../services/ui-notify.service';

@Injectable({
  providedIn: 'root'
})
export class RoleGuard implements CanActivate {
  constructor(
    private authService: AuthService,
    private router: Router,
    private notify: UiNotifyService
  ) {}

  canActivate(route: ActivatedRouteSnapshot): boolean {
    const expectedRoles: string[] = route.data['roles'] || [];
    const currentUser = this.authService.currentUser;

    if (!currentUser) {
      this.router.navigate(['/login']);
      return false;
    }

    if (expectedRoles.length === 0 || expectedRoles.includes(currentUser.role)) {
      return true;
    }

    this.notify.warning(
      `El perfil "${currentUser.role}" no tiene permisos para acceder a este módulo médico sensible (NOM-004-SSA3).`,
      'Acceso denegado'
    );
    this.router.navigate(['/dashboard']);
    return false;
  }
}
