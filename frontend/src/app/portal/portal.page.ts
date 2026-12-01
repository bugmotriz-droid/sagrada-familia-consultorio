import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { timeout } from 'rxjs/operators';
import { ApiService } from '../services/api.service';

@Component({
  selector: 'app-portal',
  templateUrl: './portal.page.html',
  styleUrls: ['./portal.page.scss'],
  standalone: false
})
export class PortalPage implements OnInit {
  currentStep = 1;
  doctors: any[] = [];
  selectedDoctor: any = null;

  todayDate = '';
  bookingDate = '';
  availableSlots: string[] = [];
  selectedSlot = '';
  slotReason = '';
  currentTimeMx = '';
  nextAvailableDate: string | null = null;

  patientName = '';
  patientPhone = '';
  consultReason = '';

  loadingDoctors = true;
  loadingSlots = false;
  bookingInProgress = false;
  errorMessage = '';
  bookingSuccess: {
    appointment_id?: number;
    doctor_name: string;
    specialty: string;
    fecha: string;
    hora: string;
    patient_name: string;
    patient_phone: string;
    whatsapp_url: string;
  } | null = null;

  constructor(private api: ApiService, private cdr: ChangeDetectorRef) {
    const now = new Date();
    const yyyy = now.getFullYear();
    const mm = String(now.getMonth() + 1).padStart(2, '0');
    const dd = String(now.getDate()).padStart(2, '0');
    this.todayDate = `${yyyy}-${mm}-${dd}`;
    this.bookingDate = this.todayDate;
  }

  ngOnInit() {
    this.loadDoctors();
  }

  loadDoctors() {
    this.loadingDoctors = true;
    this.errorMessage = '';
    this.cdr.detectChanges();
    this.api.getPortalDoctors().pipe(timeout(15000)).subscribe({
      next: (res) => {
        this.doctors = Array.isArray(res) ? res : [];
        this.loadingDoctors = false;
        this.cdr.detectChanges();
        if (this.doctors.length > 0 && !this.selectedDoctor) {
          this.selectDoctor(this.doctors[0]);
        }
      },
      error: () => {
        this.loadingDoctors = false;
        this.errorMessage = 'No fue posible cargar los doctores disponibles en este momento. Intente nuevamente.';
        this.cdr.detectChanges();
      }
    });
  }

  selectDoctor(doc: any) {
    this.selectedDoctor = doc;
    this.errorMessage = '';
    this.cdr.detectChanges();
    this.loadSlots();
  }

  loadSlots() {
    if (!this.selectedDoctor || !this.bookingDate) return;
    this.loadingSlots = true;
    this.errorMessage = '';
    this.slotReason = '';
    this.nextAvailableDate = null;
    this.cdr.detectChanges();
    this.api.getPortalSlots(this.selectedDoctor.id, this.bookingDate).pipe(timeout(15000)).subscribe({
      next: (res) => {
        this.loadingSlots = false;
        this.availableSlots = res?.available_slots || [];
        this.slotReason = res?.reason || '';
        this.currentTimeMx = res?.current_time_mx || '';
        this.nextAvailableDate = res?.next_available_date || null;
        if (res?.current_date_mx) {
          this.todayDate = res.current_date_mx;
        }
        if (this.availableSlots.length > 0) {
          if (!this.availableSlots.includes(this.selectedSlot)) {
            this.selectedSlot = this.availableSlots[0];
          }
        } else {
          this.selectedSlot = '';
        }
        this.cdr.detectChanges();
      },
      error: () => {
        this.loadingSlots = false;
        this.availableSlots = [];
        this.selectedSlot = '';
        this.errorMessage = 'Error al consultar horarios disponibles. Intente recargar.';
        this.cdr.detectChanges();
      }
    });
  }

  jumpToNextAvailableDate() {
    if (!this.nextAvailableDate) return;
    this.bookingDate = this.nextAvailableDate;
    this.loadSlots();
  }

  formatIsoDate(isoDate: string | null): string {
    if (!isoDate) return '';
    const parts = isoDate.split('-');
    if (parts.length !== 3) return isoDate;
    const months = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
    const mName = months[parseInt(parts[1], 10) - 1] || parts[1];
    return `${parseInt(parts[2], 10)} ${mName} ${parts[0]}`;
  }

  goToStep(step: number) {
    this.errorMessage = '';
    if (this.bookingSuccess) return;
    if (step === 1) {
      this.currentStep = 1;
      return;
    }
    if (step === 2 && this.selectedDoctor) {
      this.currentStep = 2;
      if (this.availableSlots.length === 0) {
        this.loadSlots();
      }
      return;
    }
    if (step === 3 && this.selectedDoctor && this.bookingDate && this.selectedSlot) {
      this.currentStep = 3;
    }
  }

  get cleanPhone(): string {
    return (this.patientPhone || '').replace(/\D/g, '');
  }

  get isPhoneValid(): boolean {
    return this.cleanPhone.length >= 10;
  }

  get canSubmit(): boolean {
    return Boolean(
      this.selectedDoctor &&
      this.bookingDate &&
      this.selectedSlot &&
      this.patientName.trim().length >= 3 &&
      this.isPhoneValid &&
      !this.bookingInProgress
    );
  }

  get formattedDate(): string {
    if (!this.bookingDate) return 'Por seleccionar';
    const parts = this.bookingDate.split('-');
    if (parts.length !== 3) return this.bookingDate;
    const months = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
    const mIdx = parseInt(parts[1], 10) - 1;
    const mName = months[mIdx] || parts[1];
    return `${parseInt(parts[2], 10)} ${mName} ${parts[0]}`;
  }

  confirmBooking() {
    this.errorMessage = '';

    if (!this.selectedDoctor) {
      this.currentStep = 1;
      this.errorMessage = 'Seleccione primero a un doctor.';
      return;
    }
    if (!this.bookingDate || !this.selectedSlot) {
      this.currentStep = 2;
      this.errorMessage = 'Seleccione una fecha y un horario disponible.';
      return;
    }
    if (this.currentStep < 3) {
      this.currentStep = 3;
      return;
    }
    if (this.patientName.trim().length < 3) {
      this.errorMessage = 'Por favor ingrese su nombre completo.';
      return;
    }
    if (!this.isPhoneValid) {
      this.errorMessage = 'Ingrese un número de WhatsApp válido a 10 dígitos (ej. 2281234567).';
      return;
    }

    this.bookingInProgress = true;
    const payload = {
      doctor_id: this.selectedDoctor.id,
      doctor_name: this.selectedDoctor.name,
      fecha: this.bookingDate,
      hora: this.selectedSlot,
      nombre_completo: this.patientName.trim(),
      telefono: this.cleanPhone,
      motivo: this.consultReason.trim() || 'Consulta agendada en línea'
    };

    this.api.bookPortalAppointment(payload).subscribe({
      next: (res) => {
        this.bookingInProgress = false;
        this.bookingSuccess = {
          appointment_id: res?.appointment_id,
          doctor_name: this.selectedDoctor.name,
          specialty: this.selectedDoctor.specialty,
          fecha: this.formattedDate,
          hora: this.selectedSlot,
          patient_name: this.patientName.trim(),
          patient_phone: this.cleanPhone,
          whatsapp_url: res?.whatsapp_url || ''
        };
        this.cdr.detectChanges();
      },
      error: (err) => {
        this.bookingInProgress = false;
        this.errorMessage = err?.error?.detail || 'No se pudo completar la reserva. Intente nuevamente.';
        this.cdr.detectChanges();
      }
    });
  }

  resetBooking() {
    this.bookingSuccess = null;
    this.currentStep = 1;
    this.patientName = '';
    this.patientPhone = '';
    this.consultReason = '';
    this.errorMessage = '';
    this.cdr.detectChanges();
    this.loadSlots();
  }
}
