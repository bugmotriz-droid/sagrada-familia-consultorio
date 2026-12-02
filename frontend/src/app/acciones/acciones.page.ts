import { Component } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService } from '../services/api.service';
import { AuthService } from '../services/auth.service';

@Component({
  selector: 'app-acciones',
  templateUrl: './acciones.page.html',
  styleUrls: ['./acciones.page.scss'],
  standalone: false,
})
export class AccionesPage {
  constructor(
    public api: ApiService,
    public auth: AuthService,
    private router: Router
  ) {}

  go(path: string, queryParams?: any) {
    this.router.navigate([path], { queryParams });
  }

  openBlankPdf() {
    window.open('/api/prescriptions/blank-template/pdf', '_blank');
  }

  openBlankHtml() {
    window.open('/api/prescriptions/blank-template/print', '_blank');
  }

  openPortal() {
    window.open('/portal', '_blank');
  }
}
