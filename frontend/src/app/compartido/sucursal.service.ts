import { Injectable, computed, inject, signal } from '@angular/core';
import { TiendaapiService } from '../tienda/tiendaapi.service';
import { Sucursal } from '../tienda/modelos';

/**
 * Sucursal elegida por el cliente ("¿Dónde recoges?").
 * Con ella el catálogo muestra lo que de verdad hay en esa sucursal
 * y el checkout la propone para recoger. Se recuerda en localStorage.
 */
@Injectable({ providedIn: 'root' })
export class SucursalService {
  private api = inject(TiendaapiService);
  private readonly clave = 'ichi_sucursal';

  sucursales = signal<Sucursal[]>([]);
  elegidaId = signal<number>(Number(localStorage.getItem(this.clave)) || 1);
  elegida = computed(() => this.sucursales().find((s) => s.id === this.elegidaId()) ?? null);

  cargar(): void {
    if (this.sucursales().length) return;
    this.api.getSucursales().subscribe({
      next: (r) => {
        this.sucursales.set(r.sucursales);
        if (!r.sucursales.some((s: Sucursal) => s.id === this.elegidaId()) && r.sucursales.length) {
          this.elegir(r.sucursales[0].id);
        }
      },
    });
  }

  elegir(id: number): void {
    localStorage.setItem(this.clave, String(id));
    this.elegidaId.set(id);
  }
}
