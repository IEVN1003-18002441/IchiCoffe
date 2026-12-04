import { NgTemplateOutlet } from '@angular/common';
import { Component, input, output } from '@angular/core';

/**
 * Ventana flotante (modal de Flowbite) centrada en la pantalla. Uso:
 *   @if (modalAbierto()) {
 *     <app-modal titulo="Nuevo producto" (cerrar)="modalAbierto.set(false)"> ...formulario... </app-modal>
 *   }
 * Sin titulo solo muestra la X (para el detalle del producto).
 */
@Component({
  selector: 'app-modal',
  template: `
    <div class="fixed inset-0 z-50 flex items-end justify-center overflow-y-auto bg-dark-backdrop/60 backdrop-blur-[2px] sm:items-center sm:p-4"
         role="dialog" aria-modal="true" (click)="cerrar.emit()">
      <div class="relative max-h-[94vh] w-full overflow-y-auto rounded-t-2xl border border-default bg-neutral-primary-soft shadow-sm sm:rounded-base"
           [class]="ancho()" (click)="$event.stopPropagation()">
        @if (titulo()) {
          <div class="sticky top-0 z-10 flex items-center justify-between border-b border-default bg-neutral-primary-soft p-4 md:px-6 md:py-5">
            <div>
              <h3 class="text-lg font-medium text-heading">{{ titulo() }}</h3>
              @if (subtitulo()) {
                <p class="mt-0.5 text-sm text-body-subtle">{{ subtitulo() }}</p>
              }
            </div>
            <ng-container *ngTemplateOutlet="botonCerrar" />
          </div>
        } @else {
          <div class="absolute top-3 right-3 z-20"><ng-container *ngTemplateOutlet="botonCerrar" /></div>
        }
        <div [class]="titulo() ? 'p-4 md:p-6' : ''">
          <ng-content />
        </div>
      </div>
    </div>
    <ng-template #botonCerrar>
      <button type="button" (click)="cerrar.emit()" aria-label="Cerrar"
              class="inline-flex h-9 w-9 items-center justify-center rounded-base bg-neutral-primary-soft/80 text-sm text-body hover:bg-neutral-tertiary hover:text-heading">
        <svg class="h-5 w-5" aria-hidden="true" fill="none" viewBox="0 0 24 24"><path stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18 17.94 6M18 18 6.06 6"/></svg>
      </button>
    </ng-template>
  `,
  imports: [NgTemplateOutlet],
})
export class Modal {
  titulo = input<string>('');
  subtitulo = input<string>('');
  ancho = input<string>('sm:max-w-lg');
  cerrar = output<void>();
}
