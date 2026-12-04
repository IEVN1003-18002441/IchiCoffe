import { Component, inject, input, signal } from '@angular/core';
import { Modal } from './modal/modal';
import { PwaService } from './pwa.service';

/**
 * Botón «Instalar la app». Si el navegador lo permite abre su cuadro de instalación;
 * si no (iPhone, Firefox, o se entró por http), muestra los pasos.
 *   <app-instalar-app variante="menu" />   en menús desplegables
 *   <app-instalar-app variante="banner" /> sobre fondos oscuros
 */
@Component({
  selector: 'app-instalar-app',
  imports: [Modal],
  template: `
    @if (pwa.mostrarBoton()) {
      @switch (variante()) {
        @case ('menu') {
          <button type="button" (click)="instalar()" class="flex w-full items-center gap-2 rounded-sm p-2 text-left text-body hover:bg-neutral-tertiary-medium hover:text-heading">
            <svg class="h-4 w-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M8 2.5h8a1.5 1.5 0 0 1 1.5 1.5v16a1.5 1.5 0 0 1-1.5 1.5H8A1.5 1.5 0 0 1 6.5 20V4A1.5 1.5 0 0 1 8 2.5ZM12 7v7m-3-3 3 3 3-3M11 18h2"/></svg>
            Instalar la app
          </button>
        }
        @case ('banner') {
          <button type="button" (click)="instalar()" class="rounded-base border border-white/60 px-6 py-3 font-medium text-white hover:bg-white/10">Instalar la app</button>
        }
        @default {
          <button type="button" (click)="instalar()" class="btn-secundario">Instalar la app</button>
        }
      }
    }

    @if (pasos()) {
      <app-modal titulo="Instala Ichi Coffee" ancho="sm:max-w-md" (cerrar)="pasos.set(false)">
        <div class="flex items-center gap-4">
          <img src="icons/icon-192x192.png" alt="" class="h-16 w-16 rounded-2xl border border-default" />
          <p class="text-sm text-body">Ábrela desde tu pantalla de inicio como cualquier app, a pantalla completa y con el menú disponible aunque se vaya el internet.</p>
        </div>
        @if (!pwa.seguro) {
          <div class="mt-5 rounded-base bg-neutral-secondary-medium p-4 text-sm text-body">
            <p class="font-medium text-heading">Primero abre la dirección segura</p>
            <p class="mt-1">Estás entrando por <code>http</code>. Abre la página de instalación que muestra la ventana del servidor
              (<code>http://IP-DE-LA-PC:5001</code>), instala el certificado y entra por <code>https</code>.</p>
          </div>
        } @else {
          <ol class="mt-5 list-decimal space-y-2 pl-5 text-sm text-body">
            @switch (pwa.plataforma) {
              @case ('ios') {
                <li>Abre esta página en <b>Safari</b>.</li>
                <li>Toca el botón <b>Compartir</b> (el cuadro con la flecha hacia arriba).</li>
                <li>Elige <b>Agregar a pantalla de inicio</b> y luego <b>Agregar</b>.</li>
              }
              @case ('android') {
                <li>Abre el menú <b>⋮</b> de Chrome (arriba a la derecha).</li>
                <li>Toca <b>Instalar app</b> o <b>Agregar a la pantalla principal</b>.</li>
              }
              @default {
                <li>En <b>Chrome</b> o <b>Edge</b>, da clic en el ícono de instalar al final de la barra de direcciones.</li>
                <li>Si no aparece, abre el menú del navegador y elige <b>Instalar Ichi Coffee</b> (en Edge: Aplicaciones, Instalar este sitio como aplicación).</li>
              }
            }
          </ol>
        }
        <div class="mt-6 flex justify-end"><button type="button" class="btn-primario" (click)="pasos.set(false)">Entendido</button></div>
      </app-modal>
    }`,
})
export class InstalarApp {
  variante = input<'boton' | 'menu' | 'banner'>('boton');
  pwa = inject(PwaService);
  pasos = signal(false);

  async instalar() {
    if (!(await this.pwa.instalar())) this.pasos.set(true);
  }
}
