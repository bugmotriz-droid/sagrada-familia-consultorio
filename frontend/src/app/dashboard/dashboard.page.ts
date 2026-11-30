import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService } from '../services/api.service';

@Component({
  selector: 'app-dashboard',
  templateUrl: './dashboard.page.html',
  styleUrls: ['./dashboard.page.scss'],
  standalone: false
})
export class DashboardPage implements OnInit {
  kpis = {
    consultas_hoy: 14,
    pacientes_activos: 842,
    recetas_emitidas: 28,
    nuevos_registros: 1
  };

  waitingPatients: any[] = [];
  statusFilter = 'todos';

  constructor(private api: ApiService, private router: Router) {}

  ngOnInit() {
    this.loadDashboardData();
  }

  loadDashboardData() {
    this.api.getKPIs().subscribe({
      next: (res) => this.kpis = res,
      error: (e) => console.log('KPI fallback', e)
    });

    this.api.getWaitingRoom().subscribe({
      next: (res) => this.waitingPatients = res,
      error: (e) => console.log('Waiting room fallback', e)
    });
  }

  get filteredWaitingPatients() {
    if (this.statusFilter === 'todos') {
      return this.waitingPatients;
    }
    return this.waitingPatients.filter(p => p.estado_atencion === this.statusFilter);
  }

  formatStatus(status: string): string {
    switch (status) {
      case 'en_espera': return 'En Espera';
      case 'en_consulta': return 'En Consulta';
      case 'atendido': return 'Atendido';
      default: return status;
    }
  }

  changeStatus(patientId: number, newStatus: string) {
    this.api.updatePatientStatus(patientId, newStatus).subscribe({
      next: () => {
        const patient = this.waitingPatients.find(p => p.id === patientId);
        if (patient) {
          patient.estado_atencion = newStatus;
          if (newStatus === 'en_consulta') {
            this.announcePatientCall(patient);
          }
        }
      }
    });
  }

  announcePatientCall(patient: any) {
    if ('speechSynthesis' in window) {
      const doc = patient.doctor_asignado || 'Dr. Ricardo Ramírez';
      const text = `Atención por favor. Paciente ${patient.nombre_completo}, favor de pasar al consultorio con el ${doc}.`;
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = 'es-MX';
      utterance.rate = 0.95;
      window.speechSynthesis.speak(utterance);
    }
  }

  printBlankRecipe() {
    window.open(this.api.getBlankPrescriptionHtmlUrl(), '_blank');
  }

  downloadBlankRecipePdf() {
    window.open(this.api.getBlankPrescriptionPdfUrl(), '_blank');
  }

  goToConsultation(patientId: number) {
    this.router.navigate(['/consulta'], { queryParams: { patientId } });
  }

  openExpediente(patientId: number) {
    this.router.navigate(['/expediente'], { queryParams: { patientId } });
  }
}
