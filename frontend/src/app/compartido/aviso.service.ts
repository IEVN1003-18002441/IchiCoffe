import { Injectable, signal } from '@angular/core';

export interface Aviso {
  texto: string;
  tipo: 'exito' | 'error';
}

/** Mensajes flotantes (toast) en lugar de alert(): no bloquean la pantalla. */
@Injectable({ providedIn: 'root' })
export class AvisoService {
  aviso = signal<Aviso | null>(null);
  private temporizador: ReturnType<typeof setTimeout> | undefined;

  exito(texto: string): void {
    this.mostrar({ texto, tipo: 'exito' });
  }

  /** Recibe el error de HttpClient y muestra el 'mensaje' que manda Flask. */
  error(error: any, porDefecto = 'Ocurrió un error'): void {
    let texto = error?.error?.mensaje || porDefecto;
    if (error?.status === 0) {
      texto = 'No hay conexión con el servidor';
    }
    this.mostrar({ texto, tipo: 'error' });
  }

  private mostrar(aviso: Aviso): void {
    this.aviso.set(aviso);
    clearTimeout(this.temporizador);
    this.temporizador = setTimeout(() => this.aviso.set(null), 4000);
  }
}
