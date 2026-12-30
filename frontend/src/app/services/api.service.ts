import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  public get apiUrl(): string {
    return environment.apiUrl;
  }

  constructor(private http: HttpClient) {}

  // Dashboard
  getKPIs(): Observable<any> {
    return this.http.get(`${this.apiUrl}/dashboard/kpis`);
  }

  getWaitingRoom(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/dashboard/waiting-room`);
  }

  updatePatientStatus(patientId: number, estado: string): Observable<any> {
    return this.http.patch(`${this.apiUrl}/dashboard/patients/${patientId}/status`, { estado_atencion: estado });
  }

  getTrends(): Observable<any> {
    return this.http.get(`${this.apiUrl}/dashboard/trends`);
  }

  // Pacientes & Expediente
  getPatients(query: string = ''): Observable<any[]> {
    const q = query ? `?query=${encodeURIComponent(query)}` : '';
    return this.http.get<any[]>(`${this.apiUrl}/patients${q}`);
  }

  getPatientDetail(id: number, role: string = '', username: string = ''): Observable<any> {
    const params: string[] = [];
    if (role) params.push(`role=${encodeURIComponent(role)}`);
    if (username) params.push(`username=${encodeURIComponent(username)}`);
    const qs = params.length ? `?${params.join('&')}` : '';
    return this.http.get(`${this.apiUrl}/patients/${id}${qs}`);
  }

  createPatient(patient: any): Observable<any> {
    return this.http.post(`${this.apiUrl}/patients`, patient);
  }

  updatePatient(id: number, patient: any): Observable<any> {
    return this.http.put(`${this.apiUrl}/patients/${id}`, patient);
  }

  deletePatient(id: number): Observable<any> {
    return this.http.delete(`${this.apiUrl}/patients/${id}`);
  }

  recordVitalSigns(patientId: number, vs: any): Observable<any> {
    return this.http.post(`${this.apiUrl}/patients/${patientId}/vital-signs`, vs);
  }

  // Consultas, CIE-10 y Medicamentos
  searchCIE10(query: string = ''): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/cie10?q=${encodeURIComponent(query)}`);
  }

  searchMedications(query: string = ''): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/medications/search?q=${encodeURIComponent(query)}`);
  }

  createConsultation(data: any): Observable<any> {
    return this.http.post(`${this.apiUrl}/consultations`, data);
  }

  // Recetas & Descarga PDF (ReportLab)
  getPrescriptions(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/prescriptions`);
  }

  getPrescription(id: number): Observable<any> {
    return this.http.get(`${this.apiUrl}/prescriptions/${id}`);
  }

  private withPrintToken(url: string): string {
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('sf_token') : null;
    return token ? `${url}?token=${encodeURIComponent(token)}` : url;
  }

  getPrescriptionPrintUrl(id: number): string {
    return this.withPrintToken(`${this.apiUrl}/prescriptions/${id}/print-html`);
  }

  getPrescriptionPdfUrl(id: number): string {
    return this.withPrintToken(`${this.apiUrl}/prescriptions/${id}/pdf`);
  }

  getBlankPrescriptionHtmlUrl(): string {
    return `${this.apiUrl}/prescriptions/template/blank-html`;
  }

  getBlankPrescriptionPdfUrl(): string {
    return `${this.apiUrl}/prescriptions/template/blank-pdf`;
  }

  getPrescriptionWhatsApp(id: number): Observable<any> {
    return this.http.get(`${this.apiUrl}/prescriptions/${id}/whatsapp-link`);
  }

  getAuditLogs(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/audit/logs`);
  }

  // Agenda de citas
  getAppointments(doctorId?: number, fecha?: string): Observable<any[]> {
    let params: string[] = [];
    if (doctorId) params.push(`doctor_id=${doctorId}`);
    if (fecha) params.push(`fecha=${encodeURIComponent(fecha)}`);
    const qs = params.length ? `?${params.join('&')}` : '';
    return this.http.get<any[]>(`${this.apiUrl}/appointments${qs}`);
  }

  createAppointment(data: any): Observable<any> {
    return this.http.post(`${this.apiUrl}/appointments`, data);
  }

  updateAppointmentStatus(id: number, estado: string): Observable<any> {
    return this.http.patch(`${this.apiUrl}/appointments/${id}/status?estado=${estado}`, {});
  }

  getAppointmentWhatsApp(id: number): Observable<any> {
    return this.http.get(`${this.apiUrl}/appointments/${id}/whatsapp-confirmation`);
  }

  // Farmacia
  getPharmacyStock(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/pharmacy/stock`);
  }

  findPharmacyProductByBarcode(code: string): Observable<any> {
    return this.http.get<any>(`${this.apiUrl}/pharmacy/barcode/${encodeURIComponent(code)}`);
  }

  createPharmacyProduct(data: any): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/pharmacy/stock`, data);
  }

  updatePharmacyProduct(id: number, data: any): Observable<any> {
    return this.http.put<any>(`${this.apiUrl}/pharmacy/stock/${id}`, data);
  }

  createPharmacySale(data: any): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/pharmacy/sales`, data);
  }

  getPharmacySales(limit: number = 50, fecha?: string): Observable<any[]> {
    const f = fecha ? `&fecha=${encodeURIComponent(fecha)}` : '';
    return this.http.get<any[]>(`${this.apiUrl}/pharmacy/sales?limit=${limit}${f}`);
  }

  getPharmacyPurchases(limit: number = 50, fecha?: string): Observable<any[]> {
    const f = fecha ? `&fecha=${encodeURIComponent(fecha)}` : '';
    return this.http.get<any[]>(`${this.apiUrl}/pharmacy/purchases?limit=${limit}${f}`);
  }

  createPharmacyPurchase(purchase: any): Observable<any> {
    return this.http.post(`${this.apiUrl}/pharmacy/purchases`, purchase);
  }

  getPharmacySaleTicketUrl(saleId: number): string {
    return this.withPrintToken(`${this.apiUrl}/pharmacy/sales/${saleId}/ticket`);
  }

  cancelPharmacySale(saleId: number): Observable<any> {
    return this.http.post(`${this.apiUrl}/pharmacy/sales/${saleId}/cancel`, {});
  }

  cancelPharmacyPurchase(purchaseId: number): Observable<any> {
    return this.http.post(`${this.apiUrl}/pharmacy/purchases/${purchaseId}/cancel`, {});
  }

  getDailyCutUrl(fecha?: string): string {
    const q = fecha ? `?fecha=${encodeURIComponent(fecha)}` : '';
    return this.withPrintToken(`${this.apiUrl}/pharmacy/daily-cut-html${q}`);
  }

  exportReportCsv(kind: 'inventario' | 'ventas' | 'compras' | 'pacientes', fecha?: string): Observable<Blob> {
    const q = fecha ? `?fecha=${encodeURIComponent(fecha)}` : '';
    return this.http.get(`${this.apiUrl}/reports/export/${kind}${q}`, { responseType: 'blob' });
  }

  dispensePrescription(id: number): Observable<any> {
    return this.http.post(`${this.apiUrl}/pharmacy/dispense/${id}`, {});
  }

  // Portal de pacientes
  getPortalDoctors(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/portal/doctors`);
  }

  getClinicSettings(): Observable<any> {
    return this.http.get(`${this.apiUrl}/config/settings`);
  }

  updateClinicSettings(settings: any): Observable<any> {
    return this.http.put(`${this.apiUrl}/config/settings`, settings);
  }

  getScheduleConfig(): Observable<any> {
    return this.http.get(`${this.apiUrl}/config/schedule`);
  }

  updateScheduleConfig(config: any): Observable<any> {
    return this.http.put(`${this.apiUrl}/config/schedule`, config);
  }

  getPortalSlots(doctorId: number, fecha: string): Observable<any> {
    return this.http.get(`${this.apiUrl}/portal/available-slots?doctor_id=${doctorId}&fecha=${fecha}`);
  }

  bookPortalAppointment(data: any): Observable<any> {
    return this.http.post(`${this.apiUrl}/portal/book-appointment`, data);
  }

  // Importador y Analizador de Recetas Word (.docx y texto)
  parseWordFile(file: File): Observable<any> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post(`${this.apiUrl}/prescriptions/parse-word-file`, formData);
  }

  parseWordText(rawText: string, doctorId: number = 1): Observable<any> {
    return this.http.post(`${this.apiUrl}/prescriptions/parse-word-text`, { raw_text: rawText, doctor_id: doctorId });
  }

  importWordFile(file: File, patientId?: number | null): Observable<any> {
    const formData = new FormData();
    formData.append('file', file);
    const qs = patientId ? `?patient_id=${patientId}` : '';
    return this.http.post(`${this.apiUrl}/prescriptions/import-word-file${qs}`, formData);
  }

  importWordText(rawText: string, doctorId: number = 1, patientId?: number | null): Observable<any> {
    return this.http.post(`${this.apiUrl}/prescriptions/import-word-text`, {
      raw_text: rawText,
      doctor_id: doctorId,
      patient_id: patientId || null
    });
  }

  // Monitor de Errores y Salud del Sistema (Exclusivo superadmin)
  getAdminErrors(source: string = '', onlyUnresolved: boolean = false): Observable<any> {
    const params: string[] = [];
    if (source) params.push(`source=${encodeURIComponent(source)}`);
    if (onlyUnresolved) params.push('only_unresolved=true');
    const qs = params.length ? `?${params.join('&')}` : '';
    return this.http.get(`${this.apiUrl}/admin/errors${qs}`);
  }

  resolveAdminError(id: number, resolved: boolean): Observable<any> {
    return this.http.patch(`${this.apiUrl}/admin/errors/${id}/resolve?resolved=${resolved ? 1 : 0}`, {});
  }

  clearResolvedAdminErrors(): Observable<any> {
    return this.http.delete(`${this.apiUrl}/admin/errors/clear-resolved`);
  }

  getSystemHealth(): Observable<any> {
    return this.http.get(`${this.apiUrl}/admin/system-health`);
  }

  // Gestión de Usuarios y Respaldos (Exclusivo superadmin)
  getAdminUsers(): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/admin/users`);
  }

  createAdminUser(payload: any): Observable<any> {
    return this.http.post(`${this.apiUrl}/admin/users`, payload);
  }

  resetAdminUserPassword(userId: number, newPassword: string, mustChange: boolean = true): Observable<any> {
    return this.http.patch(`${this.apiUrl}/admin/users/${userId}/reset-password`, {
      new_password: newPassword,
      must_change_password: mustChange
    });
  }

  deleteAdminUser(userId: number): Observable<any> {
    return this.http.delete(`${this.apiUrl}/admin/users/${userId}`);
  }

  downloadAdminFile(endpoint: string): Observable<Blob> {
    return this.http.get(`${this.apiUrl}${endpoint}`, { responseType: 'blob' });
  }

  clearClinicalData(): Observable<any> {
    return this.http.post(`${this.apiUrl}/admin/data/clear`, {});
  }

  seedDemoData(): Observable<any> {
    return this.http.post(`${this.apiUrl}/admin/data/seed-demo`, {});
  }
}
