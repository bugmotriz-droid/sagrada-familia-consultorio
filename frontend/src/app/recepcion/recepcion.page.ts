import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { Router, ActivatedRoute } from '@angular/router';
import { ApiService } from '../services/api.service';
import { UiNotifyService } from '../services/ui-notify.service';

@Component({
  selector: 'app-recepcion',
  templateUrl: './recepcion.page.html',
  styleUrls: ['./recepcion.page.scss'],
  standalone: false
})
export class RecepcionPage implements OnInit {
  saving = false;
  activeTab: 'alta' | 'agenda' = 'alta';

  // Alta desde receta anterior en Word
  wordMode: 'file' | 'text' = 'file';
  wordFile: File | null = null;
  wordText = '';
  importingWord = false;

  newPatient = {
    nombre_completo: '',
    telefono: '',
    fecha_nacimiento: '',
    edad: 30,
    sexo: 'Femenino',
    antecedentes: '',
    doctor_asignado: 'Dr. Ricardo Ramírez García'
  };

  selectedAllergies: string[] = [];
  newAllergyInput = '';

  selectedDoctorId = 1;
  selectedDate = '';

  weekDays: { code: string; num: number; iso: string; active: boolean }[] = [];

  appointmentsList: any[] = [];

  constructor(
    private api: ApiService,
    private router: Router,
    private route: ActivatedRoute,
    private notify: UiNotifyService,
    private cdr: ChangeDetectorRef
  ) {
    this.initCurrentWeekDays();
  }

  setTab(tab: 'alta' | 'agenda') {
    this.activeTab = tab;
    this.router.navigate([], { relativeTo: this.route, queryParams: { tab }, replaceUrl: true });
    if (tab === 'agenda') {
      this.loadAppointments();
    }
    this.cdr.detectChanges();
  }

  onWordFile(event: any) {
    const f = event.target.files?.[0];
    this.wordFile = f || null;
    this.cdr.detectChanges();
  }

  importWordToHistory() {
    this.importingWord = true;
    this.cdr.detectChanges();
    const req$ = this.wordMode === 'file' && this.wordFile
      ? this.api.importWordFile(this.wordFile)
      : this.api.importWordText(this.wordText, 1);
    req$.subscribe({
      next: (res) => {
        this.importingWord = false;
        this.wordFile = null;
        this.wordText = '';
        const accion = res.paciente_creado ? 'Paciente dado de alta' : 'Paciente existente';
        this.notify.success(
          `${accion}: ${res.paciente_nombre} (${res.patient_folio})\nReceta ${res.folio_receta} del ${res.fecha} guardada en su historial.`,
          'Importación completada'
        );
        this.router.navigate(['/expediente'], { queryParams: { patientId: res.patient_id } });
      },
      error: (err) => {
        this.importingWord = false;
        this.notify.error(err.error?.detail || err.message, 'Error al importar Word');
        this.cdr.detectChanges();
      }
    });
  }

  initCurrentWeekDays() {
    const codes = ['Lu', 'Ma', 'Mi', 'Ju', 'Vi', 'Sá'];
    const now = new Date();
    const todayIso = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    const dayOfWeek = now.getDay(); // 0=Dom, 1=Lun ... 6=Sáb
    const mondayOffset = dayOfWeek === 0 ? 1 : 1 - dayOfWeek;
    const monday = new Date(now.getFullYear(), now.getMonth(), now.getDate() + mondayOffset);

    this.weekDays = codes.map((code, idx) => {
      const d = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + idx);
      const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      return {
        code,
        num: d.getDate(),
        iso,
        active: iso === todayIso
      };
    });

    const activeDay = this.weekDays.find(d => d.active) || this.weekDays[0];
    activeDay.active = true;
    this.selectedDate = activeDay.iso;
  }

  ngOnInit() {
    this.route.queryParams.subscribe(p => {
      if (p['tab'] === 'agenda' || p['tab'] === 'alta') {
        this.activeTab = p['tab'];
      }
      this.cdr.detectChanges();
    });
    this.loadAppointments();
  }

  ionViewWillEnter() {
    this.loadAppointments();
  }

  loadAppointments() {
    this.api.getAppointments(this.selectedDoctorId, this.selectedDate).subscribe({
      next: (res) => {
        this.appointmentsList = res;
        this.cdr.detectChanges();
      }
    });
  }

  get currentSlots() {
    const fixedHours = [
      { hora: '09:30 AM' },
      { hora: '10:15 AM' },
      { hora: '11:00 AM' },
      { hora: '11:30 AM' },
      { hora: '12:00 PM' },
      { hora: '01:00 PM' },
      { hora: '04:30 PM' }
    ];

    return fixedHours.map(fh => {
      const appt = this.appointmentsList.find(a => a.hora === fh.hora);
      if (appt) {
        return {
          id: appt.id,
          hora: fh.hora,
          patient_name: appt.patient_name,
          patient_phone: appt.patient_phone || '',
          motivo: appt.motivo,
          estado: appt.estado
        };
      }
      return {
        id: null,
        hora: fh.hora,
        patient_name: null,
        motivo: null,
        estado: 'disponible'
      };
    });
  }

  selectDoctor(docId: number) {
    this.selectedDoctorId = docId;
    this.loadAppointments();
  }

  getWhatsAppReminderUrl(s: any): string {
    const phone = (s?.patient_phone || '').replace(/\D/g, '');
    const doc = this.selectedDoctorId === 2 ? 'Dra. Norma Cortina' : 'Dr. Ricardo Ramírez';
    const msg = `Hola ${s?.patient_name || ''}, te recordamos tu cita en Consultorio Sagrada Familia el ${this.selectedDate} a las ${s?.hora || ''} con ${doc}.`;
    const prefix = phone ? `52${phone}` : '';
    return `https://wa.me/${prefix}?text=${encodeURIComponent(msg)}`;
  }

  selectDay(day: any) {
    this.weekDays.forEach(d => d.active = false);
    day.active = true;
    this.selectedDate = day.iso;
    this.loadAppointments();
  }

  addAllergy() {
    if (this.newAllergyInput.trim()) {
      this.selectedAllergies.push(this.newAllergyInput.trim());
      this.newAllergyInput = '';
    }
  }

  quickAddAllergy(name: string) {
    if (!this.selectedAllergies.includes(name)) {
      this.selectedAllergies.push(name);
    }
  }

  removeAllergy(index: number) {
    this.selectedAllergies.splice(index, 1);
  }

  calcAge() {
    if (this.newPatient.fecha_nacimiento) {
      const birth = new Date(this.newPatient.fecha_nacimiento);
      const diff = Date.now() - birth.getTime();
      const ageDate = new Date(diff);
      this.newPatient.edad = Math.abs(ageDate.getUTCFullYear() - 1970);
    }
  }

  cleanForm() {
    this.newPatient = {
      nombre_completo: '',
      telefono: '',
      fecha_nacimiento: '',
      edad: 30,
      sexo: 'Femenino',
      antecedentes: '',
      doctor_asignado: this.selectedDoctorId === 1 ? 'Dr. Ricardo Ramírez García' : 'Dra. Norma Angelina Cortina García'
    };
    this.selectedAllergies = [];
  }

  savePatient() {
    if (!this.newPatient.nombre_completo || !this.newPatient.nombre_completo.trim()) {
      this.notify.warning('Por favor ingrese el nombre completo del paciente.', 'Campo requerido');
      return;
    }
    this.saving = true;

    const payload = {
      nombre_completo: this.newPatient.nombre_completo,
      telefono: this.newPatient.telefono,
      fecha_nacimiento: this.newPatient.fecha_nacimiento || '1995-01-01',
      edad: this.newPatient.edad || 30,
      sexo: this.newPatient.sexo,
      tipo_sangre: 'O+',
      alergias: this.selectedAllergies.join(', ') || 'Ninguna conocida',
      antecedentes: this.newPatient.antecedentes,
      doctor_asignado: this.selectedDoctorId === 1 ? 'Dr. Ricardo Ramírez García' : 'Dra. Norma Angelina Cortina García'
    };

    this.api.createPatient(payload).subscribe({
      next: (res) => {
        this.saving = false;
        this.notify.success(`Folio asignado: ${res.folio}`, 'Paciente registrado');
        this.cleanForm();
        this.router.navigate(['/expediente'], { queryParams: { patientId: res.id } });
      },
      error: (err) => {
        this.saving = false;
        this.notify.error(err.error?.detail || err.message, 'Error al registrar paciente');
      }
    });
  }

  sendWhatsAppConfirm(appointmentId: number) {
    this.api.getAppointmentWhatsApp(appointmentId).subscribe({
      next: (res) => {
        window.open(res.whatsapp_url, '_blank');
      }
    });
  }

  openQuickBook(hora: string) {
    const nombre = prompt(`Agendar cita para las ${hora}. Ingrese el Nombre del Paciente:`);
    if (!nombre) return;
    const tel = prompt('Ingrese Teléfono / WhatsApp del Paciente:') || '2281234567';

    const docName = this.selectedDoctorId === 1 ? 'Dr. Ricardo Ramírez García' : 'Dra. Norma Angelina Cortina García';
    const spec = this.selectedDoctorId === 1 ? 'Medicina General y Naturista' : 'Psicología Clínica';

    const now = new Date();
    const todayIso = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    const payload = {
      patient_name: nombre,
      patient_phone: tel,
      doctor_id: this.selectedDoctorId,
      doctor_name: docName,
      specialty: spec,
      fecha: this.selectedDate || todayIso,
      hora: hora,
      motivo: 'Consulta de control y revisión',
      origen: 'recepcion'
    };

    this.api.createAppointment(payload).subscribe({
      next: () => {
        this.loadAppointments();
      }
    });
  }

  openScheduleModal() {
    this.openQuickBook('11:00 AM');
  }

  // Configuración de Tarifas de Consulta
  showSettingsModal = false;
  clinicSettings = {
    precio_consulta_general: '',
    precio_consulta_psicologia: '',
    mostrar_precios_portal: '0'
  };
  savingSettings = false;

  openSettingsModal() {
    this.api.getClinicSettings().subscribe({
      next: (res) => {
        this.clinicSettings = {
          precio_consulta_general: res.precio_consulta_general || '',
          precio_consulta_psicologia: res.precio_consulta_psicologia || '',
          mostrar_precios_portal: res.mostrar_precios_portal || '0'
        };
        this.showSettingsModal = true;
      },
      error: () => {
        this.showSettingsModal = true;
      }
    });
  }

  saveSettings() {
    this.savingSettings = true;
    this.api.updateClinicSettings(this.clinicSettings).subscribe({
      next: () => {
        this.savingSettings = false;
        this.showSettingsModal = false;
        this.notify.success('Tarifas de consulta actualizadas exitosamente.', 'Tarifas guardadas');
      },
      error: (err) => {
        this.savingSettings = false;
        this.notify.error(err.error?.detail || err.message, 'Error al guardar configuración');
      }
    });
  }

  formatSlotState(st: string): string {
    switch (st) {
      case 'confirmada': return 'Confirmada';
      case 'pendiente_whatsapp': return 'Pendiente WhatsApp';
      case 'disponible': return 'Disponible';
      default: return st;
    }
  }
}
