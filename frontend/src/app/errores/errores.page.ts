import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService } from '../services/api.service';
import { AuthService } from '../services/auth.service';
import { UiNotifyService } from '../services/ui-notify.service';

@Component({
  selector: 'app-errores',
  templateUrl: './errores.page.html',
  styleUrls: ['./errores.page.scss'],
  standalone: false
})
export class ErroresPage implements OnInit {
  activeTab: 'errores' | 'config' | 'usuarios' | 'respaldos' = 'errores';
  clearingData = false;
  seedingDemo = false;

  loading = true;
  errorMsg = '';
  successMsg = '';

  summary = {
    total: 0,
    unresolved: 0,
    backend: 0,
    frontend: 0
  };
  health: any = null;
  errors: any[] = [];
  expandedId: number | null = null;

  sourceFilter: '' | 'backend' | 'frontend' = '';
  onlyUnresolved = false;

  // Gestión de Usuarios
  users: any[] = [];
  loadingUsers = false;
  showNewUserForm = false;
  savingUser = false;
  newUser = {
    username: '',
    email: '',
    full_name: '',
    role: 'recepcion',
    password: '',
    specialty: '',
    must_change_password: true
  };

  resetUserId: number | null = null;
  resetPasswordVal = '';

  // Respaldos
  downloadingType = '';

  constructor(
    private api: ApiService,
    private auth: AuthService,
    private router: Router,
    private cdr: ChangeDetectorRef,
    private notify: UiNotifyService
  ) {}

  get isSuperadmin(): boolean {
    return this.auth.currentUser?.role === 'superadmin';
  }

  get canManageUsers(): boolean {
    return this.isSuperadmin || (this.auth.currentUser?.username || '').toLowerCase() === 'dr.ricardo';
  }

  ngOnInit() {
    if (!this.canManageUsers) {
      this.router.navigate(['/dashboard']);
      return;
    }
    if (!this.isSuperadmin) {
      this.activeTab = 'usuarios';
      this.loading = false;
      this.loadUsers();
      return;
    }
    this.loadAll();
  }

  setTab(tab: 'errores' | 'config' | 'usuarios' | 'respaldos') {
    if (!this.isSuperadmin && tab !== 'usuarios') {
      return;
    }
    this.activeTab = tab;
    this.errorMsg = '';
    this.successMsg = '';
    if (tab === 'usuarios' && this.users.length === 0) {
      this.loadUsers();
    }
    this.cdr.detectChanges();
  }

  async runClearClinicalData() {
    const ok = await this.notify.confirm({
      title: 'Limpiar datos clínicos',
      message: 'Se eliminarán todos los pacientes, citas, consultas, signos vitales y recetas.\nTus usuarios, catálogos y configuración de horarios se conservarán.\n¿Deseas continuar?',
      confirmText: 'Sí, limpiar datos',
      cancelText: 'Cancelar',
      danger: true
    });
    if (!ok) return;
    this.clearingData = true;
    this.cdr.detectChanges();
    this.api.clearClinicalData().subscribe({
      next: (res) => {
        this.clearingData = false;
        this.notify.success(res.message || 'Datos clínicos limpiados.', 'Base de datos limpia');
        this.loadAll();
      },
      error: (err) => {
        this.clearingData = false;
        this.notify.error(err?.error?.detail || 'No se pudieron limpiar los datos.', 'Error');
        this.cdr.detectChanges();
      }
    });
  }

  async runSeedDemoData() {
    const ok = await this.notify.confirm({
      title: 'Cargar datos de demostración',
      message: 'Se cargarán pacientes, citas, consultas y recetas de ejemplo para pruebas del sistema.\n¿Deseas continuar?',
      confirmText: 'Cargar datos demo',
      cancelText: 'Cancelar',
      danger: false
    });
    if (!ok) return;
    this.seedingDemo = true;
    this.cdr.detectChanges();
    this.api.seedDemoData().subscribe({
      next: (res) => {
        this.seedingDemo = false;
        this.notify.success(res.message || 'Datos demo cargados.', 'Datos demo listos');
        this.loadAll();
      },
      error: (err) => {
        this.seedingDemo = false;
        this.notify.error(err?.error?.detail || 'No se pudieron cargar los datos demo.', 'Error');
        this.cdr.detectChanges();
      }
    });
  }

  loadAll() {
    this.loading = true;
    this.errorMsg = '';
    this.cdr.detectChanges();

    this.api.getAdminErrors(this.sourceFilter, this.onlyUnresolved).subscribe({
      next: (res) => {
        this.loading = false;
        this.summary = res?.summary || { total: 0, unresolved: 0, backend: 0, frontend: 0 };
        this.errors = Array.isArray(res?.errors) ? res.errors : [];
        this.cdr.detectChanges();
      },
      error: (err) => {
        this.loading = false;
        this.errorMsg = err?.error?.detail || 'No se pudo cargar el monitor de errores.';
        this.cdr.detectChanges();
      }
    });

    this.api.getSystemHealth().subscribe({
      next: (res) => {
        this.health = res;
        this.cdr.detectChanges();
      },
      error: () => {}
    });

    if (this.activeTab === 'usuarios') {
      this.loadUsers();
    }
  }

  loadUsers() {
    this.loadingUsers = true;
    this.cdr.detectChanges();
    this.api.getAdminUsers().subscribe({
      next: (list) => {
        this.loadingUsers = false;
        this.users = Array.isArray(list) ? list : [];
        this.cdr.detectChanges();
      },
      error: (err) => {
        this.loadingUsers = false;
        this.errorMsg = err?.error?.detail || 'No se pudieron cargar los usuarios.';
        this.cdr.detectChanges();
      }
    });
  }

  createUser() {
    this.errorMsg = '';
    this.successMsg = '';
    if (!this.newUser.username.trim() || !this.newUser.full_name.trim() || !this.newUser.email.trim() || this.newUser.password.trim().length < 6) {
      this.errorMsg = 'Complete usuario, nombre, correo y una contraseña de al menos 6 caracteres.';
      this.cdr.detectChanges();
      return;
    }
    this.savingUser = true;
    this.cdr.detectChanges();

    this.api.createAdminUser(this.newUser).subscribe({
      next: () => {
        this.savingUser = false;
        this.showNewUserForm = false;
        this.successMsg = `Usuario "${this.newUser.username}" creado correctamente.`;
        this.newUser = {
          username: '',
          email: '',
          full_name: '',
          role: 'recepcion',
          password: '',
          specialty: '',
          must_change_password: true
        };
        this.loadUsers();
      },
      error: (err) => {
        this.savingUser = false;
        this.errorMsg = err?.error?.detail || 'Error al crear usuario.';
        this.cdr.detectChanges();
      }
    });
  }

  startResetPassword(userId: number) {
    this.resetUserId = this.resetUserId === userId ? null : userId;
    this.resetPasswordVal = '';
    this.errorMsg = '';
    this.successMsg = '';
    this.cdr.detectChanges();
  }

  confirmResetPassword(userId: number) {
    if (this.resetPasswordVal.trim().length < 6) {
      this.errorMsg = 'La nueva contraseña debe tener al menos 6 caracteres.';
      this.cdr.detectChanges();
      return;
    }
    this.api.resetAdminUserPassword(userId, this.resetPasswordVal.trim(), true).subscribe({
      next: () => {
        this.resetUserId = null;
        this.resetPasswordVal = '';
        this.successMsg = 'Contraseña restablecida. El usuario deberá cambiarla al iniciar sesión.';
        this.loadUsers();
      },
      error: (err) => {
        this.errorMsg = err?.error?.detail || 'Error al restablecer contraseña.';
        this.cdr.detectChanges();
      }
    });
  }

  async deleteUser(u: any) {
    if (u.username === 'alberto.admin') return;
    const confirmed = await this.notify.confirm({
      title: 'Eliminar usuario',
      message: `¿Seguro que deseas eliminar al usuario "${u.username}" (${u.full_name})?\nEsta acción no se puede deshacer.`,
      confirmText: 'Sí, eliminar',
      cancelText: 'Cancelar',
      danger: true
    });
    if (!confirmed) return;
    this.api.deleteAdminUser(u.id).subscribe({
      next: () => {
        this.notify.success(`Usuario "${u.username}" eliminado correctamente.`, 'Usuario eliminado');
        this.loadUsers();
      },
      error: (err) => {
        this.notify.error(err?.error?.detail || 'No se pudo eliminar el usuario.', 'Error');
        this.cdr.detectChanges();
      }
    });
  }

  downloadFile(type: 'json' | 'patients' | 'appointments') {
    const map = {
      json: { endpoint: '/admin/backup/json', filename: 'respaldo_sagrada_familia.json' },
      patients: { endpoint: '/admin/export/patients-csv', filename: 'pacientes_sagrada_familia.csv' },
      appointments: { endpoint: '/admin/export/appointments-csv', filename: 'citas_sagrada_familia.csv' }
    };
    const cfg = map[type];
    this.downloadingType = type;
    this.errorMsg = '';
    this.cdr.detectChanges();

    this.api.downloadAdminFile(cfg.endpoint).subscribe({
      next: (blob) => {
        this.downloadingType = '';
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = cfg.filename;
        a.click();
        window.URL.revokeObjectURL(url);
        this.successMsg = `Archivo ${cfg.filename} descargado correctamente.`;
        this.cdr.detectChanges();
      },
      error: () => {
        this.downloadingType = '';
        this.errorMsg = 'No se pudo descargar el archivo solicitado.';
        this.cdr.detectChanges();
      }
    });
  }

  setSourceFilter(src: '' | 'backend' | 'frontend') {
    this.sourceFilter = src;
    this.loadAll();
  }

  toggleUnresolvedOnly() {
    this.onlyUnresolved = !this.onlyUnresolved;
    this.loadAll();
  }

  toggleExpand(id: number) {
    this.expandedId = this.expandedId === id ? null : id;
    this.cdr.detectChanges();
  }

  toggleResolved(errItem: any, ev: Event) {
    ev.stopPropagation();
    const nextState = !errItem.resolved;
    this.api.resolveAdminError(errItem.id, nextState).subscribe({
      next: () => this.loadAll()
    });
  }

  clearResolved() {
    this.api.clearResolvedAdminErrors().subscribe({
      next: () => this.loadAll()
    });
  }

  get healthEndpointUrl(): string {
    if (typeof window !== 'undefined') {
      return `${window.location.origin}/api/health`;
    }
    return 'https://sagrada-familia-consultorio.onrender.com/api/health';
  }
}
