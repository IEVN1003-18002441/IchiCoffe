import { Component, input } from '@angular/core';

/**
 * Logo oficial de Ichi Coffee (taza con el trazo de pincel 一 = "uno").
 * Imagen: public/assets/marca/logo.webp (sin fondo).
 * El nombre se escribe como en el logo: "ichi – coffee" en minúsculas con la raya verde.
 */
@Component({
  selector: 'app-logo',
  template: `
    <span class="inline-flex items-center gap-2.5">
      <img src="assets/marca/logo.webp" alt="" aria-hidden="true" class="shrink-0 object-contain"
           [class]="tamano() === 'grande' ? 'h-16 w-16' : 'h-11 w-11'" width="44" height="44" />
      @if (!soloSello()) {
        <span class="leading-none">
          <span class="flex items-center gap-1.5 font-sans font-medium tracking-tight"
                [class]="(claro() ? 'text-washi ' : 'text-[#1C1C1E] ') + (tamano() === 'grande' ? 'text-3xl' : 'text-xl')">
            ichi<span class="inline-block h-[0.18em] w-[0.5em] -skew-x-12 rounded-full bg-[#6B8E55]"></span>coffee
          </span>
          <span class="mt-1 block text-[10px] tracking-[0.3em]" [class]="claro() ? 'text-kraft' : 'text-body-subtle'">CAFÉ · LEÓN</span>
        </span>
      }
    </span>
  `,
})
export class Logo {
  claro = input(false);        // true sobre fondo oscuro
  soloSello = input(false);    // solo la taza (barra lateral del admin)
  tamano = input<'normal' | 'grande'>('normal');
}
