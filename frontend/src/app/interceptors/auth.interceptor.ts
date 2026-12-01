import { Injectable, ApplicationRef } from '@angular/core';
import { HttpInterceptor, HttpRequest, HttpHandler, HttpEvent, HttpErrorResponse } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError, finalize } from 'rxjs/operators';
import { Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

@Injectable()
export class AuthInterceptor implements HttpInterceptor {
  constructor(
    private router: Router,
    private auth: AuthService,
    private appRef: ApplicationRef
  ) {}

  intercept(request: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    const token = localStorage.getItem('sf_token');

    let authReq = request;
    if (token) {
      authReq = request.clone({
        setHeaders: {
          Authorization: `Bearer ${token}`
        }
      });
    }

    return next.handle(authReq).pipe(
      catchError((error: HttpErrorResponse) => {
        if (error.status === 401 && !request.url.includes('/portal/') && !request.url.includes('/version')) {
          // Token expirado o inválido: cerrar sesión por seguridad
          this.auth.logout();
          this.router.navigate(['/login'], { queryParams: { expired: '1' } });
        }
        return throwError(() => error);
      }),
      finalize(() => {
        // En Angular 22 zoneless garantiza que toda la UI se refresque al concluir cualquier petición HTTP
        setTimeout(() => {
          try {
            this.appRef.tick();
          } catch {}
        }, 0);
      })
    );
  }
}
