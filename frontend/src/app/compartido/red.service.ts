import { Injectable, signal } from '@angular/core';

/** PWA: sabe si hay internet para mostrar el aviso "Sin conexión" y bloquear lo que necesita red. */
@Injectable({ providedIn: 'root' })
export class RedService {
  enLinea = signal(navigator.onLine);

  constructor() {
    window.addEventListener('online', () => this.enLinea.set(true));
    window.addEventListener('offline', () => this.enLinea.set(false));
  }
}
