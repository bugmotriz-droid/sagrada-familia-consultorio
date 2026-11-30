import { Component, OnInit } from '@angular/core';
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

  bookingDate = '2026-11-26';
  availableSlots: string[] = [];
  selectedSlot = '10:30 AM';

  patientName = '';
  patientPhone = '';
  consultReason = '';
  bookingInProgress = false;

  constructor(private api: ApiService) {}

  ngOnInit() {
    this.api.getPortalDoctors().subscribe({
      next: (res) => {
        this.doctors = res;
        if (this.doctors.length > 0) {
          this.selectDoctor(this.doctors[0]);
        }
      }
    });
  }

  selectDoctor(doc: any) {
    this.selectedDoctor = doc;
    this.loadSlots();
  }

  loadSlots() {
    if (!this.selectedDoctor) return;
    this.api.getPortalSlots(this.selectedDoctor.id, this.bookingDate).subscribe({
      next: (res) => {
        this.availableSlots = res.available_slots || ['09:30 AM', '10:30 AM', '12:00 PM', '04:30 PM'];
        if (this.availableSlots.length > 0 && !this.availableSlots.includes(this.selectedSlot)) {
          this.selectedSlot = this.availableSlots[0];
        }
      }
    });
  }

  confirmBooking() {
    this.bookingInProgress = true;
    const payload = {
      doctor_id: this.selectedDoctor.id,
      doctor_name: this.selectedDoctor.name,
      fecha: this.bookingDate,
      hora: this.selectedSlot,
      nombre_completo: this.patientName,
      telefono: this.patientPhone,
      motivo: this.consultReason || 'Consulta agendada en línea'
    };

    this.api.bookPortalAppointment(payload).subscribe({
      next: (res) => {
        this.bookingInProgress = false;
        alert('¡Cita agendada con éxito! Redirigiendo a WhatsApp para confirmar los detalles.');
        window.open(res.whatsapp_url, '_blank');
      },
      error: (err) => {
        this.bookingInProgress = false;
        alert('Error al reservar cita: ' + (err.error?.detail || err.message));
      }
    });
  }
}
