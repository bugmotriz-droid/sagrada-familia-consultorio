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
  currentPatientId: number | null = null;
  patientDetail: any = null;
  allPatients: any[] = [];
  loadingList = false;
  loading = false;
  loadError = '';
  searchQuery = '';
  searchResults: any[] = [];
  showSearchResults = false;

  activeTab: 'resumen' | 'signos' | 'nueva_consulta' | 'consultas' | 'recetas' | 'antecedentes' = 'resumen';
  showNewVitalsModal = false;
  showEditPatientModal = false;
  savingPatient = false;
  showDeleteConfirm = false;
  deletingPatient = false;
  editPatientForm: any = {};

  // Formulario integrado de Nueva Consulta y Receta
  savingConsult = false;
  lastCreatedRxId: number | null = null;
  cie10Suggestions: any[] = [];
  consultForm = {
    motivo: '',
    diagnostico_cie10_codigo: '',
    diagnostico_cie10_desc: '',
    notas_clinicas: '',
    plan_tratamiento: '',
    recomendaciones_dieteticas: 'NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO.'
  };
  medicamentos: any[] = [
    { farmaco: '', presentacion: '', dosis: '1 tableta', frecuencia: 'cada 8 horas', duracion: '7 días', indicaciones: '' }
  ];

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
    this.loadAllPatients();
    this.route.queryParams.subscribe(params => {
      if (params['patientId']) {
        const pid = parseInt(params['patientId'], 10);
        if (params['tab'] === 'nueva_consulta') {
          this.activeTab = 'nueva_consulta';
        }
        this.currentPatientId = pid;
        this.loadPatientDetail(pid);
      } else {
        this.currentPatientId = null;
        this.patientDetail = null;
        this.cdr.detectChanges();
      }
    });
  }

  loadAllPatients(query = '') {
    this.loadingList = true;
    this.cdr.detectChanges();
    this.api.getPatients(query).subscribe({
      next: (res) => {
        this.allPatients = res || [];
        this.loadingList = false;
        this.cdr.detectChanges();
      },
      error: () => {
        this.loadingList = false;
        this.cdr.detectChanges();
      }
    });
  }

  backToPatientList() {
    this.currentPatientId = null;
    this.patientDetail = null;
    this.lastCreatedRxId = null;
    this.showNewVitalsModal = false;
    this.activeTab = 'resumen';
    this.loadAllPatients(this.searchQuery);
    this.cdr.detectChanges();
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
    const q = this.searchQuery.trim();
    if (!this.patientDetail) {
      this.loadAllPatients(q);
      this.showSearchResults = false;
      return;
    }
    if (!q) {
      this.searchResults = [];
      this.showSearchResults = false;
      this.cdr.detectChanges();
      return;
    }
    this.api.getPatients(q).subscribe({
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
    this.lastCreatedRxId = null;
    this.showNewVitalsModal = false;
    this.cie10Suggestions = [];
    this.loadPatientDetail(id);
  }

  saveVitalSigns() {
    if (!this.currentPatientId) return;
    const payload = {
      ...this.newVs,
      patient_id: this.currentPatientId
    };
    this.api.recordVitalSigns(this.currentPatientId, payload).subscribe({
      next: () => {
        this.showNewVitalsModal = false;
        this.notify.success('Signos vitales registrados correctamente.', 'Signos guardados');
        if (this.currentPatientId) {
          this.loadPatientDetail(this.currentPatientId);
        }
      },
      error: (err) => {
        this.notify.error(err?.error?.detail || 'No se pudieron guardar los signos vitales.', 'Error al guardar');
      }
    });
  }

  openEditPatientModal() {
    const p = this.patientDetail?.patient;
    if (!p) return;
    this.editPatientForm = {
      nombre_completo: p.nombre_completo || '',
      telefono: p.telefono || '',
      fecha_nacimiento: p.fecha_nacimiento || '',
      edad: p.edad ?? null,
      sexo: p.sexo || 'Masculino',
      tipo_sangre: p.tipo_sangre || 'O+',
      alergias: p.alergias || 'Ninguna',
      antecedentes: p.antecedentes || '',
      doctor_asignado: p.doctor_asignado || 'Dr. Ricardo Ramírez García'
    };
    this.showEditPatientModal = true;
  }

  saveEditedPatient() {
    if (!this.currentPatientId || !this.editPatientForm.nombre_completo?.trim()) return;
    this.savingPatient = true;
    const payload = {
      ...this.editPatientForm,
      edad: this.editPatientForm.edad !== null && this.editPatientForm.edad !== '' ? Number(this.editPatientForm.edad) : null
    };
    this.api.updatePatient(this.currentPatientId, payload).subscribe({
      next: () => {
        this.savingPatient = false;
        this.showEditPatientModal = false;
        this.notify.success('Expediente actualizado correctamente.', 'Expediente guardado');
        if (this.currentPatientId) {
          this.loadPatientDetail(this.currentPatientId);
        }
      },
      error: (err) => {
        this.savingPatient = false;
        this.notify.error(err?.error?.detail || 'No se pudo actualizar el expediente.', 'Error al guardar');
      }
    });
  }

  get canDeletePatient(): boolean {
    const u = this.auth.currentUser;
    if (!u) return false;
    const role = (u.role || '').toLowerCase();
    const uname = (u.username || '').toLowerCase();
    return role === 'superadmin' || uname === 'dr.ricardo';
  }

  exportPatientsCsv() {
    this.api.exportReportCsv('pacientes').subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'reporte_pacientes.csv';
        a.click();
        URL.revokeObjectURL(url);
      },
      error: () => this.notify.error('No se pudo exportar la lista de pacientes.', 'Error')
    });
  }

  deleteCurrentPatient() {
    if (!this.currentPatientId || !this.canDeletePatient) return;
    this.deletingPatient = true;
    const deletedName = this.patientDetail?.patient?.nombre_completo || 'Paciente';
    this.api.deletePatient(this.currentPatientId).subscribe({
      next: () => {
        this.deletingPatient = false;
        this.showDeleteConfirm = false;
        this.patientDetail = null;
        this.currentPatientId = null;
        this.notify.success(`Se eliminó el expediente y todo el historial de ${deletedName}.`, 'Paciente eliminado');
        this.loadAllPatients();
        this.router.navigate(['/expediente'], { replaceUrl: true });
      },
      error: (err) => {
        this.deletingPatient = false;
        this.notify.error(err?.error?.detail || 'No se pudo eliminar el paciente.', 'Error al eliminar');
      }
    });
  }

  startConsultation(patientId: number) {
    this.activeTab = 'nueva_consulta';
    if (patientId) {
      this.api.updatePatientStatus(patientId, 'en_consulta').subscribe({
        next: () => {
          if (this.patientDetail?.patient) {
            this.patientDetail.patient.estado_atencion = 'en_consulta';
          }
          this.cdr.detectChanges();
        }
      });
    }
    this.cdr.detectChanges();
  }

  openAdvancedConsulta(patientId: number) {
    this.router.navigate(['/consulta'], { queryParams: { patientId } });
  }

  searchCie10() {
    const q = this.consultForm.diagnostico_cie10_desc.trim();
    if (q.length < 2) {
      this.cie10Suggestions = [];
      return;
    }
    this.api.searchCIE10(q).subscribe({
      next: (res: any[]) => {
        this.cie10Suggestions = res.slice(0, 6);
        this.cdr.detectChanges();
      }
    });
  }

  selectCie10(item: any) {
    this.consultForm.diagnostico_cie10_codigo = item.codigo;
    this.consultForm.diagnostico_cie10_desc = item.descripcion;
    this.cie10Suggestions = [];
    this.cdr.detectChanges();
  }

  addMedicamento() {
    this.medicamentos.push({
      farmaco: '',
      presentacion: '',
      dosis: '1 tableta',
      frecuencia: 'cada 8 horas',
      duracion: '7 días',
      indicaciones: ''
    });
  }

  removeMedicamento(index: number) {
    if (this.medicamentos.length > 1) {
      this.medicamentos.splice(index, 1);
    }
  }

  saveIntegratedConsultation() {
    if (!this.consultForm.motivo.trim()) {
      this.notify.warning('Ingresa el motivo de la consulta.', 'Campo requerido');
      return;
    }
    this.savingConsult = true;
    const user = this.auth.currentUser;
    const payload = {
      patient_id: this.currentPatientId,
      doctor_id: user?.id || 1,
      doctor_name: user?.full_name || 'Dr. Ricardo Ramírez García',
      specialty: user?.specialty || 'Médico General y Naturista',
      fecha: new Date().toISOString().split('T')[0],
      motivo: this.consultForm.motivo,
      diagnostico_cie10_codigo: this.consultForm.diagnostico_cie10_codigo || 'Z00.0',
      diagnostico_cie10_desc: this.consultForm.diagnostico_cie10_desc || 'Consulta médica general',
      notas_clinicas: this.consultForm.notas_clinicas,
      plan_tratamiento: this.consultForm.plan_tratamiento,
      recomendaciones_dieteticas: this.consultForm.recomendaciones_dieteticas,
      es_psicologia: user?.role === 'psicologia',
      medicamentos: this.medicamentos.filter(m => m.farmaco && m.farmaco.trim())
    };
    this.api.createConsultation(payload).subscribe({
      next: (res) => {
        this.savingConsult = false;
        this.lastCreatedRxId = res.prescription_id;
        this.notify.success(`Folio de receta: ${res.folio_receta || 'Generada'}`, 'Consulta guardada');
        this.consultForm = {
          motivo: '',
          diagnostico_cie10_codigo: '',
          diagnostico_cie10_desc: '',
          notas_clinicas: '',
          plan_tratamiento: '',
          recomendaciones_dieteticas: 'NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO.'
        };
        this.medicamentos = [
          { farmaco: '', presentacion: '', dosis: '1 tableta', frecuencia: 'cada 8 horas', duracion: '7 días', indicaciones: '' }
        ];
        if (this.currentPatientId) {
          this.loadPatientDetail(this.currentPatientId);
        }
      },
      error: (err) => {
        this.savingConsult = false;
        this.notify.error(err.error?.detail || err.message, 'Error al guardar consulta');
        this.cdr.detectChanges();
      }
    });
  }

  printLastRx() {
    if (this.lastCreatedRxId) {
      window.open(this.api.getPrescriptionPrintUrl(this.lastCreatedRxId), '_blank');
    }
  }

  downloadLastRxPdf() {
    if (this.lastCreatedRxId) {
      window.open(this.api.getPrescriptionPdfUrl(this.lastCreatedRxId), '_blank');
    }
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
