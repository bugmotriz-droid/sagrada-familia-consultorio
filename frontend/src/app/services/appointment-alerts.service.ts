import { Injectable, ApplicationRef } from '@angular/core';
import { BehaviorSubject } from 'rxjs';
import { ApiService } from './api.service';

export interface AppointmentAlert {
  id: number;
  patient_name: string;
  patient_phone: string;
  doctor_name: string;
  fecha: string;
  hora: string;
  motivo: string;
  origen: string;
}

@Injectable({
  providedIn: 'root'
})
export class AppointmentAlertsService {
  private pollTimer: any = null;
  private initialized = false;
  private seenIds = new Set<number>();

  public latestAlert$ = new BehaviorSubject<AppointmentAlert | null>(null);
  public unreadCount$ = new BehaviorSubject<number>(0);
  public appointments$ = new BehaviorSubject<any[]>([]);

  constructor(private api: ApiService, private appRef: ApplicationRef) {}

  startMonitoring() {
    if (typeof window === 'undefined' || this.pollTimer) return;
    this.pollNow();
    this.pollTimer = setInterval(() => this.pollNow(), 15000);
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') {
        this.pollNow();
      }
    });
  }

  stopMonitoring() {
    if (this.pollTimer) {
      clearInterval(this.pollTimer);
      this.pollTimer = null;
    }
    this.initialized = false;
    this.seenIds.clear();
    this.latestAlert$.next(null);
    this.unreadCount$.next(0);
  }

  pollNow() {
    const token = localStorage.getItem('sf_token');
    if (!token) return;

    this.api.getAppointments().subscribe({
      next: (list) => {
        const items = Array.isArray(list) ? list : [];
        this.appointments$.next(items);

        if (!this.initialized) {
          items.forEach(a => {
            if (a && typeof a.id === 'number') this.seenIds.add(a.id);
          });
          this.initialized = true;
          return;
        }

        const newItems = items.filter(a => a && typeof a.id === 'number' && !this.seenIds.has(a.id) && a.estado !== 'cancelada');
        if (newItems.length > 0) {
          newItems.forEach(a => this.seenIds.add(a.id));
          const newest = newItems[0];
          this.unreadCount$.next(this.unreadCount$.value + newItems.length);
          this.latestAlert$.next({
            id: newest.id,
            patient_name: newest.patient_name,
            patient_phone: newest.patient_phone,
            doctor_name: newest.doctor_name,
            fecha: newest.fecha,
            hora: newest.hora,
            motivo: newest.motivo || 'Consulta médica',
            origen: newest.origen || 'portal_web'
          });
          try {
            this.appRef.tick();
          } catch {}
        }
      },
      error: () => {}
    });
  }

  dismissAlert() {
    this.latestAlert$.next(null);
    try {
      this.appRef.tick();
    } catch {}
  }

  markAllRead() {
    this.unreadCount$.next(0);
    this.latestAlert$.next(null);
    try {
      this.appRef.tick();
    } catch {}
  }
}
