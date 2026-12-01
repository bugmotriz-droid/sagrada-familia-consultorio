import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService } from '../services/api.service';
import { AuthService } from '../services/auth.service';

@Component({
  selector: 'app-errores',
  templateUrl: './errores.page.html',
  styleUrls: ['./errores.page.scss'],
  standalone: false
})
export class ErroresPage implements OnInit {
  loading = true;
  errorMsg = '';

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

  constructor(
    private api: ApiService,
    private auth: AuthService,
    private router: Router,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit() {
    if (this.auth.currentUser?.role !== 'superadmin') {
      this.router.navigate(['/dashboard']);
      return;
    }
    this.loadAll();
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
      next: () => {
        this.loadAll();
      }
    });
  }

  clearResolved() {
    this.api.clearResolvedAdminErrors().subscribe({
      next: () => {
        this.loadAll();
      }
    });
  }
}
