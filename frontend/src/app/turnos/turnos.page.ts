import { Component, OnInit, OnDestroy, ChangeDetectorRef } from '@angular/core';
import { ApiService } from '../services/api.service';
import { AuthService } from '../services/auth.service';
import { UiNotifyService } from '../services/ui-notify.service';

@Component({
  selector: 'app-turnos',
  templateUrl: './turnos.page.html',
  styleUrls: ['./turnos.page.scss'],
  standalone: false,
})
export class TurnosPage implements OnInit, OnDestroy {
  allPatients: any[] = [];
  loading = true;
  currentTimeStr = '';
  private pollTimer: any;
  private clockTimer: any;

  constructor(
    private api: ApiService,
    public auth: AuthService,
    private notify: UiNotifyService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit() {
    this.updateClock();
    this.loadTurns();
    this.clockTimer = setInterval(() => this.updateClock(), 1000);
    this.pollTimer = setInterval(() => this.loadTurns(), 10000);
  }

  ionViewWillEnter() {
    this.loadTurns();
  }

  ngOnDestroy() {
    if (this.pollTimer) clearInterval(this.pollTimer);
    if (this.clockTimer) clearInterval(this.clockTimer);
  }

  private updateClock() {
    const now = new Date();
    this.currentTimeStr = now.toLocaleTimeString('es-MX', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: true
    });
    this.cdr.detectChanges();
  }

  loadTurns() {
    this.api.getWaitingRoom().subscribe({
      next: (res) => {
        this.allPatients = Array.isArray(res) ? res : [];
        this.loading = false;
        this.cdr.detectChanges();
      },
      error: () => {
        this.loading = false;
        this.cdr.detectChanges();
      }
    });
  }

  get inConsultation(): any[] {
    return this.allPatients.filter(p => p.estado_atencion === 'en_consulta');
  }

  get waitingQueue(): any[] {
    return this.allPatients.filter(p => p.estado_atencion === 'en_espera');
  }

  get attendedList(): any[] {
    return this.allPatients.filter(p => p.estado_atencion === 'atendido');
  }

  get canManage(): boolean {
    return !!this.auth.currentUser;
  }

  changeStatus(patient: any, newStatus: 'en_consulta' | 'en_espera' | 'atendido') {
    this.api.updatePatientStatus(patient.id, newStatus).subscribe({
      next: () => {
        const label = newStatus === 'en_consulta' ? 'llamado a consulta' : newStatus === 'atendido' ? 'marcado como atendido' : 'regresado a espera';
        this.notify.success(`${patient.nombre_completo} ${label}.`, 'Turno actualizado');
        this.loadTurns();
      },
      error: () => {
        this.notify.error('No se pudo actualizar el turno.', 'Error');
      }
    });
  }

  toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.();
    } else {
      document.exitFullscreen?.();
    }
  }
}
