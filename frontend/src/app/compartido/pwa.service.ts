import { Injectable, computed, inject, signal } from '@angular/core';
import { SwUpdate } from '@angular/service-worker';

type Plataforma = 'ios' | 'android' | 'escritorio';

/**
 * PWA: todo lo de la app instalable.
 *  - guarda el evento «beforeinstallprompt» para mostrar nuestro propio botón «Instalar la app»
 *    (index.html lo captura en window.__eventoInstalar porque puede llegar antes que Angular)
 *  - sabe si ya se abrió como app instalada
 *  - avisa cuando se publicó una versión nueva (después de 4-compilar-cambios.bat)
 */
@Injectable({ providedIn: 'root' })
export class PwaService {
  private sw = inject(SwUpdate);
  private evento = signal<any>((window as any).__eventoInstalar ?? null);

  readonly instalada = signal(
    matchMedia('(display-mode: standalone)').matches || (navigator as any).standalone === true);
  readonly plataforma: Plataforma =
    /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
      ? 'ios' : /android/i.test(navigator.userAgent) ? 'android' : 'escritorio';
  /** Sin HTTPS (o localhost) el navegador no deja instalar la app ni usar el modo sin conexión. */
  readonly seguro = window.isSecureContext;
  readonly mostrarBoton = computed(() => !this.instalada());
  readonly hayActualizacion = signal(false);

  constructor() {
    addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); this.evento.set(e); });
    addEventListener('appinstalled', () => { this.instalada.set(true); this.evento.set(null); });
    matchMedia('(display-mode: standalone)').addEventListener('change', (e) => this.instalada.set(e.matches));

    if (this.sw.isEnabled) {
      this.sw.versionUpdates.subscribe((e) => { if (e.type === 'VERSION_READY') this.hayActualizacion.set(true); });
      setInterval(() => this.sw.checkForUpdate().catch(() => {}), 30 * 60 * 1000);
    }
  }

  /** Abre el cuadro de instalación del navegador. Regresa false si hay que mostrar los pasos a mano. */
  async instalar(): Promise<boolean> {
    const e = this.evento();
    if (!e) return false;
    e.prompt();
    const { outcome } = await e.userChoice;
    this.evento.set(null);
    if (outcome === 'accepted') this.instalada.set(true);
    return true;
  }

  async actualizar() {
    try { await this.sw.activateUpdate(); } finally { location.reload(); }
  }
}
