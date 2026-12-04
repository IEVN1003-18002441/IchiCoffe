import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { RedService } from '../compartido/red.service';

/** PWA: pantalla que se ve cuando no hay internet y la página no estaba guardada. */
@Component({
  selector: 'app-sin-conexion',
  imports: [RouterLink],
  template: `
    <div class="relative flex min-h-screen flex-col items-center justify-center overflow-hidden p-6 text-center">
      <svg class="relative h-20 w-20 text-kraft-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M2 8.8a15 15 0 0 1 20 0M5 12.5a10 10 0 0 1 14 0M8.5 16a5 5 0 0 1 7 0M12 19.5h.01M3 3l18 18"/></svg>
      
      <h1 class="relative mt-6 font-display text-3xl font-extrabold text-heading">Sin conexión</h1>
      <p class="relative mt-2 max-w-sm text-body">
        No pudimos conectarnos. Tu carrito sigue guardado y puedes ver el menú que ya habías abierto.
        Para pagar o actualizar pedidos necesitas internet.
      </p>
      <div class="relative mt-6 flex gap-2">
        <a routerLink="/catalogo" class="btn-primario">Ver el menú guardado</a>
        <button class="btn-secundario" (click)="reintentar()">Reintentar</button>
      </div>
      <p class="relative mt-4 text-xs" [class.text-matcha]="red.enLinea()" [class.text-shu]="!red.enLinea()">
        {{ red.enLinea() ? 'La conexión regresó' : 'Esperando conexión…' }}
      </p>
    </div>
  `,
})
export class SinConexion {
  red = inject(RedService);

  reintentar(): void {
    location.reload();
  }
}
