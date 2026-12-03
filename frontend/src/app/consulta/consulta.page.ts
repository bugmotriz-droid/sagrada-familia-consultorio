import { Component, OnInit, ChangeDetectorRef, HostListener } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { ApiService } from '../services/api.service';
import { AuthService } from '../services/auth.service';
import { UiNotifyService } from '../services/ui-notify.service';

@Component({
  selector: 'app-consulta',
  templateUrl: './consulta.page.html',
  styleUrls: ['./consulta.page.scss'],
  standalone: false
})
export class ConsultaPage implements OnInit {
  patientId = 1;
  patient: any = null;
  saving = false;
  lastCreatedRxId: number | null = null;

  // Alimentador desde Word
  showWordModal = false;
  wordTab: 'file' | 'text' = 'file';
  selectedWordFile: File | null = null;
  pastedWordText = '';
  loadingWord = false;
  wordFeedback = '';

  todayDate = '';
  currentTime = '';

  motivo = 'Control de hipertensión y revisión de dolor de garganta';
  diagnostico_codigo = 'J06.9';
  diagnostico_desc = 'Infección respiratoria aguda, no especificada';
  cie10Suggestions: any[] = [];
  notas_clinicas = 'Faringe congestiva leve, campos pulmonares limpios. T/A en rango de control.';
  plan_tratamiento = 'Esquema antimicrobiano y analgésico por 7 días. Cita de revisión en 2 semanas.';
  recomendaciones_dieteticas = 'NOTA: NO IRRITANTES, LÁCTEOS, C. ROJAS, MARISCOS, EMBUTIDO, ENLATADO. Dieta líquida y blanda, abundante hidratación, reposo relativo.';

  vitals = {
    ta_sistolica: 120,
    ta_diastolica: 80,
    glucosa: 95,
    peso: 78.5,
    talla: 1.75,
    temperatura: 36.5,
    spo2: 98
  };

  medicamentos: any[] = [
    {
      farmaco: 'Amoxicilina / Ácido Clavulánico 500/125mg',
      presentacion: 'Tabletas (Caja 21 Tabletas)',
      dosis: '1 tableta',
      frecuencia: 'cada 8 horas',
      duracion: '7 días',
      indicaciones: 'Tomar una (1) tableta vía oral cada ocho (8) horas por un periodo de siete (7) días.'
    },
    {
      farmaco: 'Ibuprofeno 400mg',
      presentacion: 'Cápsulas (Caja 10 Cápsulas)',
      dosis: '1 cápsula',
      frecuencia: 'cada 8 horas si hay dolor o fiebre',
      duracion: '3 días',
      indicaciones: 'Tomar una (1) cápsula vía oral cada ocho (8) horas en caso de dolor o fiebre.'
    }
  ];

  constructor(
    private api: ApiService,
    private auth: AuthService,
    private route: ActivatedRoute,
    private router: Router,
    private notify: UiNotifyService,
    private cdr: ChangeDetectorRef
  ) {}

  // Refresca la vista previa de la receta en vivo con cada tecla o cambio del formulario
  @HostListener('input')
  @HostListener('change')
  @HostListener('click')
  refreshLivePreview() {
    this.cdr.detectChanges();
  }

  ngOnInit() {
    const now = new Date();
    this.todayDate = now.toLocaleDateString('es-MX', { day: '2-digit', month: 'long', year: 'numeric' });
    this.currentTime = now.toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit' });

    this.route.queryParams.subscribe(params => {
      const pid = params['patientId'] ? parseInt(params['patientId'], 10) : 0;
      if (!pid) {
        this.notify.info('Selecciona primero un paciente para iniciar la consulta.', 'Selecciona paciente');
        this.router.navigate(['/expediente']);
        return;
      }
      this.patientId = pid;
      this.loadPatient(this.patientId);
    });
  }

  loadPatient(id: number) {
    this.api.getPatientDetail(id).subscribe({
      error: () => {
        this.patient = null;
        this.notify.error('El paciente seleccionado ya no existe. Elige otro desde Expediente.', 'Paciente no encontrado');
        this.router.navigate(['/expediente']);
      },
      next: (res) => {
        this.patient = res.patient;
        if (res.vital_signs && res.vital_signs.length) {
          const lv = res.vital_signs[res.vital_signs.length - 1];
          this.vitals.ta_sistolica = lv.ta_sistolica || 120;
          this.vitals.ta_diastolica = lv.ta_diastolica || 80;
          this.vitals.glucosa = lv.glucosa || 95;
          this.vitals.peso = lv.peso || 78.5;
          this.vitals.talla = lv.talla || 1.75;
          this.vitals.spo2 = lv.spo2 || 98;
        }
        this.cdr.detectChanges();
      }
    });
  }

  searchCie10() {
    if (!this.diagnostico_desc.trim()) {
      this.cie10Suggestions = [];
      return;
    }
    this.api.searchCIE10(this.diagnostico_desc).subscribe({
      next: (res) => {
        this.cie10Suggestions = res;
        this.cdr.detectChanges();
      }
    });
  }

  selectCie10(item: any) {
    this.diagnostico_codigo = item.codigo;
    this.diagnostico_desc = item.descripcion;
    this.cie10Suggestions = [];
    this.cdr.detectChanges();
  }

  addMedication() {
    this.medicamentos.push({
      farmaco: '',
      presentacion: 'Tabletas',
      dosis: '1 tableta',
      frecuencia: 'cada 8 horas',
      duracion: '5 días',
      indicaciones: ''
    });
  }

  removeMedication(index: number) {
    this.medicamentos.splice(index, 1);
  }

  saveConsultation() {
    if (!this.patient || !this.patientId) {
      this.notify.warning('Selecciona un paciente válido antes de guardar.', 'Sin paciente');
      return;
    }
    if (!this.motivo || !this.motivo.trim()) {
      this.notify.warning('Escribe el motivo de la consulta.', 'Campo requerido');
      return;
    }
    this.saving = true;
    this.cdr.detectChanges();
    const currentUser: any = this.auth.currentUser || {
      id: 1,
      full_name: 'Dr. Ricardo Ramírez García',
      specialty: 'Médico General y Naturista',
      role: 'medico_general'
    };

    const payload = {
      patient_id: this.patientId,
      doctor_id: currentUser.id,
      doctor_name: currentUser.full_name,
      specialty: currentUser.specialty || 'Médico General y Naturista',
      fecha: new Date().toISOString().split('T')[0],
      motivo: this.motivo,
      diagnostico_cie10_codigo: this.diagnostico_codigo,
      diagnostico_cie10_desc: this.diagnostico_desc,
      notas_clinicas: this.notas_clinicas,
      plan_tratamiento: this.plan_tratamiento,
      recomendaciones_dieteticas: this.recomendaciones_dieteticas,
      es_psicologia: currentUser.role === 'psicologia',
      vital_signs: {
        patient_id: this.patientId,
        ta_sistolica: this.vitals.ta_sistolica,
        ta_diastolica: this.vitals.ta_diastolica,
        glucosa: this.vitals.glucosa,
        peso: this.vitals.peso,
        talla: this.vitals.talla,
        spo2: this.vitals.spo2,
        temperatura: this.vitals.temperatura,
        frecuencia_cardiaca: 72
      },
      medicamentos: this.medicamentos.filter(m => m.farmaco && m.farmaco.trim())
    };

    this.api.createConsultation(payload).subscribe({
      next: (res) => {
        this.saving = false;
        this.lastCreatedRxId = res.prescription_id;
        this.notify.success(res.folio_receta ? `Folio de receta: ${res.folio_receta}` : 'Consulta registrada en el expediente.', 'Consulta guardada');
        this.cdr.detectChanges();
      },
      error: (err) => {
        this.saving = false;
        this.notify.error(err.error?.detail || err.message, 'Error al guardar consulta');
        this.cdr.detectChanges();
      }
    });
  }

  printDirect() {
    if (!this.lastCreatedRxId) {
      this.notify.info('Guarda primero la consulta para generar la receta oficial.', 'Receta pendiente');
      return;
    }
    window.open(this.api.getPrescriptionPrintUrl(this.lastCreatedRxId), '_blank');
  }

  downloadPdf() {
    if (!this.lastCreatedRxId) {
      this.notify.info('Guarda primero la consulta para generar el PDF.', 'Receta pendiente');
      return;
    }
    window.open(this.api.getPrescriptionPdfUrl(this.lastCreatedRxId), '_blank');
  }

  shareWhatsApp() {
    if (!this.lastCreatedRxId) {
      this.notify.info('Guarda primero la consulta para compartir la receta.', 'Receta pendiente');
      return;
    }
    const rxId = this.lastCreatedRxId;
    this.api.getPrescriptionWhatsApp(rxId).subscribe({
      next: (res) => {
        window.open(res.whatsapp_url, '_blank');
      }
    });
  }

  // Métodos del Alimentador de Word
  toggleWordModal() {
    this.showWordModal = !this.showWordModal;
    this.wordFeedback = '';
  }

  onFileSelected(event: any) {
    const files = event.target.files;
    if (files && files.length > 0) {
      this.selectedWordFile = files[0];
      this.wordFeedback = '';
    }
  }

  processWordFile(directSave: boolean) {
    if (!this.selectedWordFile) return;
    this.loadingWord = true;
    this.wordFeedback = '';

    if (directSave) {
      this.api.importWordFile(this.selectedWordFile).subscribe({
        next: (res) => {
          this.loadingWord = false;
          this.lastCreatedRxId = res.prescription_id;
          this.wordFeedback = `¡Receta oficial ${res.folio_receta} guardada exitosamente para ${res.paciente_nombre}!`;
          this.notify.success(`Folio: ${res.folio_receta}\nPaciente: ${res.paciente_nombre}\nMedicamentos: ${res.total_medicamentos}`, 'Receta importada');
        },
        error: (err) => {
          this.loadingWord = false;
          this.notify.error(err.error?.detail || err.message, 'Error al importar Word');
        }
      });
    } else {
      this.api.parseWordFile(this.selectedWordFile).subscribe({
        next: (res) => {
          this.loadingWord = false;
          this.applyParsedWordData(res.parsed);
          this.wordFeedback = '¡Formulario de consulta rellenado exitosamente desde el archivo Word!';
        },
        error: (err) => {
          this.loadingWord = false;
          this.notify.error(err.error?.detail || err.message, 'Error al analizar Word');
        }
      });
    }
  }

  processWordText(directSave: boolean) {
    if (!this.pastedWordText.trim()) return;
    this.loadingWord = true;
    this.wordFeedback = '';

    if (directSave) {
      const docId = this.auth.currentUser?.id || 1;
      this.api.importWordText(this.pastedWordText, docId).subscribe({
        next: (res) => {
          this.loadingWord = false;
          this.lastCreatedRxId = res.prescription_id;
          this.wordFeedback = `¡Receta oficial ${res.folio_receta} guardada exitosamente para ${res.paciente_nombre}!`;
          this.notify.success(`Folio: ${res.folio_receta}\nPaciente: ${res.paciente_nombre}\nMedicamentos: ${res.total_medicamentos}`, 'Receta importada');
        },
        error: (err) => {
          this.loadingWord = false;
          this.notify.error(err.error?.detail || err.message, 'Error al procesar Word');
        }
      });
    } else {
      const docId = this.auth.currentUser?.id || 1;
      this.api.parseWordText(this.pastedWordText, docId).subscribe({
        next: (res) => {
          this.loadingWord = false;
          this.applyParsedWordData(res.parsed);
          this.wordFeedback = '¡Formulario de consulta rellenado exitosamente con los datos de Word!';
        },
        error: (err) => {
          this.loadingWord = false;
          this.notify.error(err.error?.detail || err.message, 'Error al analizar texto');
        }
      });
    }
  }

  applyParsedWordData(parsed: any) {
    if (parsed.paciente_nombre && (!this.patient || this.patient.nombre_completo === 'Paciente Seleccionado')) {
      this.patient = {
        ...this.patient,
        nombre_completo: parsed.paciente_nombre,
        edad: parsed.edad || 40,
        folio: 'SF-WORD'
      };
    }
    if (parsed.diagnostico) {
      this.diagnostico_desc = parsed.diagnostico;
      this.motivo = parsed.motivo || parsed.diagnostico;
    }
    if (parsed.dieta_alimentos_prohibidos) {
      this.recomendaciones_dieteticas = parsed.dieta_alimentos_prohibidos;
    }
    if (parsed.medicamentos && parsed.medicamentos.length > 0) {
      this.medicamentos = parsed.medicamentos.map((m: any) => ({
        farmaco: m.medicamento || m.farmaco,
        presentacion: m.dosis || '1 unidad',
        dosis: m.dosis || '1 dosis',
        frecuencia: m.frecuencia || 'Cada 8 horas',
        duracion: m.duracion || '5 días',
        indicaciones: m.indicaciones || `${m.medicamento || m.farmaco} - ${m.frecuencia || 'Cada 8 horas'}`
      }));
    }
  }
}
