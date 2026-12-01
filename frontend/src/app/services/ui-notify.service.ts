import { Injectable } from '@angular/core';
import { BehaviorSubject } from 'rxjs';

export type ToastType = 'success' | 'error' | 'warning' | 'info';

export interface UiToast {
  id: number;
  type: ToastType;
  title: string;
  message: string;
  durationMs: number;
}

export interface UiConfirmOptions {
  title: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
  danger?: boolean;
}

export interface UiConfirmState extends UiConfirmOptions {
  confirmText: string;
  cancelText: string;
  danger: boolean;
}

@Injectable({
  providedIn: 'root'
})
export class UiNotifyService {
  private nextId = 1;
  private toastsSubject = new BehaviorSubject<UiToast[]>([]);
  toasts$ = this.toastsSubject.asObservable();

  private confirmSubject = new BehaviorSubject<UiConfirmState | null>(null);
  confirm$ = this.confirmSubject.asObservable();
  private confirmResolver: ((val: boolean) => void) | null = null;

  private push(type: ToastType, message: string, title: string, durationMs: number) {
    const id = this.nextId++;
    const toast: UiToast = { id, type, title, message, durationMs };
    const current = this.toastsSubject.value;
    this.toastsSubject.next([...current, toast].slice(-4));
    if (durationMs > 0) {
      setTimeout(() => this.dismissToast(id), durationMs);
    }
  }

  success(message: string, title = 'Listo', durationMs = 4500) {
    this.push('success', message, title, durationMs);
  }

  error(message: string, title = 'Error', durationMs = 6000) {
    this.push('error', message, title, durationMs);
  }

  warning(message: string, title = 'Atención', durationMs = 5000) {
    this.push('warning', message, title, durationMs);
  }

  info(message: string, title = 'Aviso', durationMs = 4500) {
    this.push('info', message, title, durationMs);
  }

  dismissToast(id: number) {
    this.toastsSubject.next(this.toastsSubject.value.filter(t => t.id !== id));
  }

  confirm(options: UiConfirmOptions): Promise<boolean> {
    if (this.confirmResolver) {
      this.confirmResolver(false);
      this.confirmResolver = null;
    }
    this.confirmSubject.next({
      title: options.title,
      message: options.message,
      confirmText: options.confirmText || 'Confirmar',
      cancelText: options.cancelText || 'Cancelar',
      danger: !!options.danger
    });
    return new Promise<boolean>((resolve) => {
      this.confirmResolver = resolve;
    });
  }

  resolveConfirm(result: boolean) {
    this.confirmSubject.next(null);
    if (this.confirmResolver) {
      const fn = this.confirmResolver;
      this.confirmResolver = null;
      fn(result);
    }
  }
}
