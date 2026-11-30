import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

@Component({
  selector: 'app-login',
  templateUrl: './login.page.html',
  styleUrls: ['./login.page.scss'],
  standalone: false
})
export class LoginPage implements OnInit {
  username = '';
  password = '';
  selectedRole = '';
  showPassword = false;
  loading = false;
  errorMessage = '';
  showDemoAccounts = false;

  // Control de cambio obligatorio de contraseña en primer acceso
  showChangePasswordModal = false;
  newPassword = '';
  confirmPassword = '';
  changePasswordError = '';
  savingPassword = false;
  pendingUser: any = null;

  constructor(private authService: AuthService, private router: Router) {}

  ngOnInit() {
    this.username = '';
    this.password = '';
    this.selectedRole = '';
  }

  selectProfile(role: string, u: string, p: string) {
    if (this.selectedRole === role) {
      this.selectedRole = '';
      this.username = '';
      this.password = '';
    } else {
      this.selectedRole = role;
      this.username = u;
      this.password = p;
    }
    this.errorMessage = '';
  }

  clearFields() {
    this.selectedRole = '';
    this.username = '';
    this.password = '';
    this.errorMessage = '';
  }

  doLogin() {
    this.loading = true;
    this.errorMessage = '';

    this.authService.login(this.username, this.password).subscribe({
      next: (res) => {
        this.loading = false;
        // Si es la primera vez que entra (must_change_password), obligar al cambio
        if (res.user && res.user.must_change_password) {
          this.pendingUser = res.user;
          this.newPassword = '';
          this.confirmPassword = '';
          this.changePasswordError = '';
          this.showChangePasswordModal = true;
          return;
        }

        this.redirectUser(res.user.role);
      },
      error: (err) => {
        this.loading = false;
        this.errorMessage = err.error?.detail || 'Error de credenciales. Por favor intente nuevamente.';
      }
    });
  }

  doChangePassword() {
    const trimmedNew = this.newPassword.trim();
    if (!trimmedNew || trimmedNew.length < 6) {
      this.changePasswordError = 'La nueva contraseña debe tener al menos 6 caracteres.';
      return;
    }
    if (trimmedNew !== this.confirmPassword.trim()) {
      this.changePasswordError = 'Las contraseñas no coinciden. Por favor verifique.';
      return;
    }
    if (trimmedNew === this.password) {
      this.changePasswordError = 'La nueva contraseña debe ser diferente a la contraseña temporal.';
      return;
    }

    this.savingPassword = true;
    this.changePasswordError = '';

    this.authService.changePassword(trimmedNew, this.password).subscribe({
      next: (res) => {
        this.savingPassword = false;
        this.showChangePasswordModal = false;
        const role = res.user?.role || this.pendingUser?.role || 'medico_general';
        this.redirectUser(role);
      },
      error: (err) => {
        this.savingPassword = false;
        this.changePasswordError = err.error?.detail || 'Error al actualizar la contraseña.';
      }
    });
  }

  redirectUser(role: string) {
    if (role === 'farmacia') {
      this.router.navigate(['/farmacia']);
    } else if (role === 'recepcion') {
      this.router.navigate(['/recepcion']);
    } else {
      this.router.navigate(['/dashboard']);
    }
  }
}
