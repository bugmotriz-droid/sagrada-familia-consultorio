import { Component, OnInit, OnDestroy, ChangeDetectorRef } from '@angular/core';
import { Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { ApiService } from '../services/api.service';
import { AuthService } from '../services/auth.service';
import { AppointmentAlertsService } from '../services/appointment-alerts.service';

export interface DoctorScheduleConfig {
  id: number;
  name: string;
  specialty: string;
  description: string;
  active: boolean;
  cost: string;
  show_cost: boolean;
  days: number[];
  morning_enabled: boolean;
  morning_start: string;
  morning_end: string;
  afternoon_enabled: boolean;
  afternoon_start: string;
  afternoon_end: string;
  slot_interval_minutes: number;
  blocked_dates: string[];
  newBlockedDate?: string;
}

@Component({
  selector: 'app-dashboard',
  templateUrl: './dashboard.page.html',
  styleUrls: ['./dashboard.page.scss'],
  standalone: false,
})
export class DashboardPage implements OnInit, OnDestroy {
  kpis = {
    consultas_hoy: 0,
    pacientes_activos: 0,
    recetas_emitidas: 0,
    nuevos_registros: 0
  };

  waitingPatients: any[] = [];
  statusFilter = 'todos';
  groupBy: 'estatus' | 'doctor' = 'estatus';
  collapsedGroups: Record<string, boolean> = {
    wait_atendido: true
  };
  mexicoTimeNow = '';
  private mxClockTimer: any = null;

  // Bandeja de Citas del Sistema (visible en tiempo real para el Dr. Ricardo)
  systemAppointments: any[] = [];
  appointmentFilter: 'todas' | 'dr_ricardo' | 'portal_web' = 'todas';
  private apptSub?: Subscription;

  // Panel de configuración exclusivo del Dr. Ricardo Ramírez
  showScheduleModal = false;
  loadingSchedule = false;
  savingSchedule = false;
  scheduleMessage = '';
  scheduleError = '';
  minLeadMinutes = 15;
  mostrarPreciosPortal = true;
  scheduleDoctors: DoctorScheduleConfig[] = [];

  readonly weekDays = [
    { id: 0, label: 'Lun' },
    { id: 1, label: 'Mar' },
    { id: 2, label: 'Mié' },
    { id: 3, label: 'Jue' },
    { id: 4, label: 'Vie' },
    { id: 5, label: 'Sáb' },
    { id: 6, label: 'Dom' },
  ];

  constructor(
    private api: ApiService,
    private router: Router,
    private auth: AuthService,
    private appointmentAlerts: AppointmentAlertsService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit() {
    this.updateMexicoClock();
    this.mxClockTimer = setInterval(() => this.updateMexicoClock(), 30000);
    this.loadDashboardData();
    this.appointmentAlerts.markAllRead();
    this.apptSub = this.appointmentAlerts.appointments$.subscribe(list => {
      this.systemAppointments = list;
      this.cdr.detectChanges();
    });
  }

  private updateMexicoClock() {
    this.mexicoTimeNow = new Date().toLocaleTimeString('es-MX', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
      timeZone: 'America/Mexico_City'
    });
  }

  ionViewWillEnter() {
    this.loadDashboardData();
  }

  ngOnDestroy() {
    if (this.mxClockTimer) {
      clearInterval(this.mxClockTimer);
    }
    this.apptSub?.unsubscribe();
  }

  get filteredAppointments(): any[] {
    let list = [...this.systemAppointments];
    if (this.appointmentFilter === 'dr_ricardo') {
      list = list.filter(a => a.doctor_id === 1 || (a.doctor_name || '').toLowerCase().includes('ricardo'));
    } else if (this.appointmentFilter === 'portal_web') {
      list = list.filter(a => a.origen === 'portal_web');
    }
    return list;
  }

  updateAppointmentState(appt: any, nuevoEstado: string) {
    this.api.updateAppointmentStatus(appt.id, nuevoEstado).subscribe({
      next: () => {
        appt.estado = nuevoEstado;
        this.appointmentAlerts.pollNow();
        this.cdr.detectChanges();
      }
    });
  }

  formatAppointmentOrigin(origen: string): string {
    return origen === 'portal_web' ? 'Portal Web' : 'Clínica';
  }

  formatAppointmentState(estado: string): string {
    switch (estado) {
      case 'confirmada': return 'Confirmada';
      case 'atendida': return 'Atendida';
      case 'cancelada': return 'Cancelada';
      case 'pendiente_whatsapp': return 'Pendiente';
      default: return estado;
    }
  }

  get isDrRicardo(): boolean {
    const user = this.auth.currentUser;
    if (!user) return false;
    return (user.username || '').toLowerCase() === 'dr.ricardo' || user.role === 'medico_general' || user.role === 'superadmin';
  }

  loadDashboardData() {
    this.api.getKPIs().subscribe({
      next: (res) => {
        this.kpis = res;
        this.cdr.detectChanges();
      },
      error: (e) => console.log('KPI fallback', e)
    });

    this.api.getWaitingRoom().subscribe({
      next: (res) => {
        this.waitingPatients = res;
        this.cdr.detectChanges();
      },
      error: (e) => console.log('Waiting room fallback', e)
    });

    this.api.getAppointments().subscribe({
      next: (res) => {
        this.systemAppointments = Array.isArray(res) ? res : [];
        this.cdr.detectChanges();
      },
      error: () => {}
    });
  }

  openScheduleModal() {
    if (!this.isDrRicardo) return;
    this.showScheduleModal = true;
    this.loadingSchedule = true;
    this.scheduleMessage = '';
    this.scheduleError = '';
    this.cdr.detectChanges();

    this.api.getScheduleConfig().subscribe({
      next: (res) => {
        this.loadingSchedule = false;
        this.minLeadMinutes = Number(res?.min_lead_minutes ?? 15);
        this.mostrarPreciosPortal = res?.mostrar_precios_portal !== false;
        this.scheduleDoctors = (res?.doctors || []).map((d: any) => ({
          ...d,
          cost: d.cost !== undefined && d.cost !== null ? String(d.cost) : '',
          show_cost: d.show_cost !== false,
          days: Array.isArray(d.days) ? [...d.days] : [0, 1, 2, 3, 4, 5],
          blocked_dates: Array.isArray(d.blocked_dates) ? [...d.blocked_dates] : [],
          newBlockedDate: ''
        }));
        this.cdr.detectChanges();
      },
      error: () => {
        this.loadingSchedule = false;
        this.scheduleError = 'No se pudo cargar la configuración de horarios.';
        this.cdr.detectChanges();
      }
    });
  }

  closeScheduleModal() {
    this.showScheduleModal = false;
    this.scheduleMessage = '';
    this.scheduleError = '';
    this.cdr.detectChanges();
  }

  toggleDoctorDay(doc: DoctorScheduleConfig, dayId: number) {
    const idx = doc.days.indexOf(dayId);
    if (idx >= 0) {
      doc.days = doc.days.filter(d => d !== dayId);
    } else {
      doc.days = [...doc.days, dayId].sort((a, b) => a - b);
    }
    this.cdr.detectChanges();
  }

  hasDay(doc: DoctorScheduleConfig, dayId: number): boolean {
    return doc.days.includes(dayId);
  }

  addBlockedDate(doc: DoctorScheduleConfig) {
    const val = (doc.newBlockedDate || '').trim();
    if (!val) return;
    if (!doc.blocked_dates.includes(val)) {
      doc.blocked_dates = [...doc.blocked_dates, val].sort();
    }
    doc.newBlockedDate = '';
    this.cdr.detectChanges();
  }

  removeBlockedDate(doc: DoctorScheduleConfig, dateStr: string) {
    doc.blocked_dates = doc.blocked_dates.filter(d => d !== dateStr);
    this.cdr.detectChanges();
  }

  addNewDoctor() {
    const maxId = this.scheduleDoctors.reduce((acc, d) => Math.max(acc, d.id || 0), 0);
    this.scheduleDoctors.push({
      id: maxId + 1,
      name: '',
      specialty: 'Medicina General',
      description: 'Atención médica profesional en Centro Médico Sagrada Familia.',
      active: true,
      cost: '',
      show_cost: true,
      days: [0, 1, 2, 3, 4, 5],
      morning_enabled: true,
      morning_start: '09:00',
      morning_end: '13:30',
      afternoon_enabled: true,
      afternoon_start: '16:30',
      afternoon_end: '19:00',
      slot_interval_minutes: 30,
      blocked_dates: [],
      newBlockedDate: ''
    });
    this.cdr.detectChanges();
  }

  removeDoctor(index: number) {
    if (this.scheduleDoctors.length <= 1) return;
    this.scheduleDoctors.splice(index, 1);
    this.cdr.detectChanges();
  }

  saveScheduleConfig() {
    this.scheduleError = '';
    this.scheduleMessage = '';

    for (const d of this.scheduleDoctors) {
      if (!d.name || !d.name.trim()) {
        this.scheduleError = 'Todos los doctores deben tener un nombre.';
        this.cdr.detectChanges();
        return;
      }
      if (d.morning_enabled && d.morning_start >= d.morning_end) {
        this.scheduleError = `Horario matutino inválido para ${d.name}: la hora de inicio debe ser menor a la de fin.`;
        this.cdr.detectChanges();
        return;
      }
      if (d.afternoon_enabled && d.afternoon_start >= d.afternoon_end) {
        this.scheduleError = `Horario vespertino inválido para ${d.name}: la hora de inicio debe ser menor a la de fin.`;
        this.cdr.detectChanges();
        return;
      }
    }

    this.savingSchedule = true;
    this.cdr.detectChanges();

    const payload = {
      min_lead_minutes: Number(this.minLeadMinutes) || 15,
      mostrar_precios_portal: this.mostrarPreciosPortal,
      doctors: this.scheduleDoctors.map(({ newBlockedDate, ...rest }) => ({
        ...rest,
        cost: (rest.cost || '').toString().trim(),
        show_cost: Boolean(rest.show_cost),
        slot_interval_minutes: Number(rest.slot_interval_minutes) || 30
      }))
    };

    this.api.updateScheduleConfig(payload).subscribe({
      next: () => {
        this.savingSchedule = false;
        this.scheduleMessage = 'Configuración guardada. El Portal de Pacientes ya aplica los nuevos costos, horarios, días y doctores.';
        this.cdr.detectChanges();
      },
      error: (err) => {
        this.savingSchedule = false;
        this.scheduleError = err?.error?.detail || 'No se pudo guardar la configuración.';
        this.cdr.detectChanges();
      }
    });
  }

  get filteredWaitingPatients() {
    if (this.statusFilter === 'todos') {
      return this.waitingPatients;
    }
    return this.waitingPatients.filter(p => p.estado_atencion === this.statusFilter);
  }

  get groupedWaitingPatients(): { key: string; label: string; items: any[] }[] {
    const list = this.filteredWaitingPatients;
    if (this.groupBy === 'doctor') {
      const map = new Map<string, any[]>();
      for (const p of list) {
        const doc = (p.doctor_asignado || 'Dr. Ricardo Ramírez').trim();
        if (!map.has(doc)) map.set(doc, []);
        map.get(doc)!.push(p);
      }
      return Array.from(map.entries()).map(([label, items]) => ({
        key: `doc_${label}`,
        label,
        items
      }));
    }

    const order = [
      { key: 'en_consulta', label: 'En Consulta' },
      { key: 'en_espera', label: 'En Espera' },
      { key: 'atendido', label: 'Atendidos' }
    ];
    const groups: { key: string; label: string; items: any[] }[] = [];
    for (const o of order) {
      const items = list.filter(p => p.estado_atencion === o.key);
      if (items.length > 0) {
        groups.push({ key: o.key, label: o.label, items });
      }
    }
    const others = list.filter(p => !order.some(o => o.key === p.estado_atencion));
    if (others.length > 0) {
      groups.push({ key: 'otros', label: 'Otros', items: others });
    }
    return groups;
  }

  get groupedAppointments(): { key: string; label: string; items: any[] }[] {
    const list = this.filteredAppointments;
    const map = new Map<string, any[]>();
    for (const a of list) {
      const fecha = a.fecha || 'Sin fecha';
      if (!map.has(fecha)) map.set(fecha, []);
      map.get(fecha)!.push(a);
    }
    return Array.from(map.entries()).map(([label, items]) => ({
      key: `appt_${label}`,
      label,
      items
    }));
  }

  toggleGroup(key: string) {
    this.collapsedGroups[key] = !this.collapsedGroups[key];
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
          this.cdr.detectChanges();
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
