import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { BehaviorSubject, Observable, tap } from 'rxjs';
import { environment } from '../../environments/environment';

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: 'medico_general' | 'psicologia' | 'recepcion' | 'farmacia' | 'paciente' | 'superadmin';
  cedula?: string;
  specialty?: string;
  must_change_password?: boolean;
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private get apiUrl(): string {
    return environment.apiUrl;
  }
  private currentUserSubject = new BehaviorSubject<User | null>(null);
  public currentUser$ = this.currentUserSubject.asObservable();

  constructor(private http: HttpClient) {
    const saved = localStorage.getItem('sf_user');
    const token = localStorage.getItem('sf_token');
    if (saved && token) {
      try {
        this.currentUserSubject.next(JSON.parse(saved));
      } catch (e) {
        this.logout();
      }
    } else {
      this.logout();
    }
  }

  get currentUser(): User | null {
    return this.currentUserSubject.value;
  }

  login(username: string, password: string): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/auth/login`, { username, password }).pipe(
      tap(res => {
        if (res && res.user) {
          localStorage.setItem('sf_token', res.access_token);
          this.setUser(res.user);
        }
      })
    );
  }

  setUser(user: User) {
    localStorage.setItem('sf_user', JSON.stringify(user));
    this.currentUserSubject.next(user);
  }

  changePassword(newPassword: string, currentPassword?: string): Observable<any> {
    return this.http.post<any>(`${this.apiUrl}/auth/change-password`, {
      current_password: currentPassword,
      new_password: newPassword
    }).pipe(
      tap(res => {
        if (res && res.access_token) {
          localStorage.setItem('sf_token', res.access_token);
        }
        if (res && res.user) {
          this.setUser(res.user);
        } else if (this.currentUser) {
          this.setUser({ ...this.currentUser, must_change_password: false });
        }
      })
    );
  }

  logout() {
    localStorage.removeItem('sf_token');
    localStorage.removeItem('sf_user');
    this.currentUserSubject.next(null);
  }

  hasRole(roles: string[]): boolean {
    const user = this.currentUser;
    if (!user) return false;
    return roles.includes(user.role);
  }
}
