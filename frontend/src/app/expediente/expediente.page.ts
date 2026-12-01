import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { ApiService } from '../services/api.service';
import { AuthService } from '../services/auth.service';
import { UiNotifyService } from '../services/ui-notify.service';

@Component({
  selector: 'app-expediente',
  templateUrl: './expediente.page.html',
  styleUrls: ['./expediente.page.scss'],
  standalone: false
})
export class ExpedientePage implements OnInit {
  currentPatientId = 1;
  patientDetail: any = null;
  loading = true;
  loadError = '';
  searchQuery = '';
  searchResults: any[] = [];
  showSearchResults = false;

  activeTab: 'resumen' | 'signos' | 'consultas' | 'recetas' | 'antecedentes' = 'resumen';
  showNewVitalsModal = false;

  newVs = {
    ta_sistolica: 120,
    ta_diastolica: 80,
    glucosa: 95,
    peso: 78.5,
    talla: 1.75,
    spo2: 98,
    temperatura: 36.5,
    frecuencia_cardiaca: 75
  };

  constructor(
    public api: ApiService,
    public auth: AuthService,
    private route: ActivatedRoute,
    private router: Router,
    private cdr: ChangeDetectorRef,
    private notify: UiNotifyService
  ) {}

  ngOnInit() {
    this.route.queryParams.subscribe(params => {
      const pid = params['patientId'] ? parseInt(params['patientId'], 10) : 1;
      this.currentPatientId = pid;
      this.loadPatientDetail(pid);
    });
  }

  loadPatientDetail(id: number) {
    this.loading = true;
    this.loadError = '';
    this.cdr.detectChanges();
    const role = this.auth.currentUser?.role || 'medico_general';
    const user = this.auth.currentUser?.username || 'sistema';
    this.api.getPatientDetail(id, role, user).subscribe({
      next: (res) => {
        this.patientDetail = res;
        this.loading = false;
        this.cdr.detectChanges();
      },
      error: (e) => {
        console.error('Error loading patient detail', e);
        this.loading = false;
        this.loadError = 'No se pudo cargar el expediente del paciente.';
        this.cdr.detectChanges();
      }
    });
  }

  get latestVitals(): any {
    if (this.patientDetail && this.patientDetail.vital_signs && this.patientDetail.vital_signs.length) {
      return this.patientDetail.vital_signs[this.patientDetail.vital_signs.length - 1];
    }
    return null;
  }

  onSearchChange() {
    if (!this.searchQuery.trim()) {
      this.searchResults = [];
      this.showSearchResults = false;
      this.cdr.detectChanges();
      return;
    }
    this.api.getPatients(this.searchQuery).subscribe({
      next: (res) => {
        this.searchResults = res;
        this.showSearchResults = true;
        this.cdr.detectChanges();
      }
    });
  }

  selectPatient(id: number) {
    this.currentPatientId = id;
    this.showSearchResults = false;
    this.searchQuery = '';
    this.loadPatientDetail(id);
  }

  saveVitalSigns() {
    this.api.recordVitalSigns(this.currentPatientId, this.newVs).subscribe({
      next: () => {
        this.showNewVitalsModal = false;
        this.loadPatientDetail(this.currentPatientId);
      }
    });
  }

  startConsultation(patientId: number) {
    this.router.navigate(['/consulta'], { queryParams: { patientId } });
  }

  sendRxWhatsApp(rxId: number) {
    this.api.getPrescriptionWhatsApp(rxId).subscribe({
      next: (res) => {
        window.open(res.whatsapp_url, '_blank');
      }
    });
  }

  openRecipeModal(consultationId: number) {
    const rx = this.patientDetail?.prescriptions?.find((p: any) => p.consultation_id === consultationId);
    if (rx) {
      window.open(this.api.getPrescriptionPrintUrl(rx.id), '_blank');
    } else {
      this.notify.info('Esta consulta no cuenta con receta adjunta.', 'Sin receta');
    }
  }

  formatStatus(status: string): string {
    switch (status) {
      case 'en_espera': return 'En Espera';
      case 'en_consulta': return 'En Consulta';
      case 'atendido': return 'Atendido';
      default: return status;
    }
  }

  getMonthName(dateStr: string): string {
    if (!dateStr) return '';
    const months = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
    const parts = dateStr.split('-');
    if (parts.length >= 2) {
      const mIdx = parseInt(parts[1], 10) - 1;
      return months[mIdx] || '';
    }
    return '';
  }
}
