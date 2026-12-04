import { Component, OnInit, inject, signal } from '@angular/core';
import { CurrencyPipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';

import { AvisoService } from '../../compartido/aviso.service';
import { ImagenPipe } from '../../compartido/imagen.pipe';
import { SesionService } from '../../compartido/sesion.service';
import { RecetasapiService } from './recetasapi.service';

interface RenglonReceta {
  insumo_id: number | null;
  cantidad: number | null;
}

@Component({
  selector: 'app-recetas',
  imports: [CurrencyPipe, DecimalPipe, FormsModule, ImagenPipe],
  templateUrl: './recetas.html',
})
export class Recetas implements OnInit {
  private api = inject(RecetasapiService);
  private aviso = inject(AvisoService);
  sesion = inject(SesionService);

  recetas = signal<any[]>([]);
  insumos = signal<any[]>([]);
  seleccionada = signal<any | null>(null);
  guardando = signal(false);

  listFilter = '';
  renglones: RenglonReceta[] = [];
  preparacion = '';

  ngOnInit(): void {
    this.cargarRecetas();
    this.api.getInsumos().subscribe({ next: (r) => this.insumos.set(r.insumos.filter((i: any) => i.activo)) });
  }

  cargarRecetas(): void {
    this.api.getRecetas().subscribe({
      next: (r) => {
        this.recetas.set(r.recetas);
        if (!this.seleccionada() && r.recetas.length) this.abrir(r.recetas[0].id);
      },
      error: (err) => this.aviso.error(err, 'Error al consultar recetas'),
    });
  }

  visibles(): any[] {
    const f = this.listFilter.toLocaleLowerCase();
    return this.recetas().filter((r) => !f || r.nombre.toLocaleLowerCase().includes(f));
  }

  abrir(productoId: number): void {
    this.api.getReceta(productoId).subscribe({
      next: (r) => {
        this.renglones = r.receta.insumos.map((i: any) => ({ insumo_id: i.insumo_id, cantidad: Number(i.cantidad) }));
        this.preparacion = r.receta.preparacion || '';
        this.seleccionada.set(r.receta);
      },
    });
  }

  insumo(id: number | null): any {
    return this.insumos().find((i) => i.id === Number(id));
  }

  /** Costo de un renglón = cantidad × costo por unidad del insumo (se recalcula al escribir) */
  costoRenglon(r: RenglonReceta): number {
    const i = this.insumo(r.insumo_id);
    return i && r.cantidad ? Number(r.cantidad) * Number(i.costo_unitario) : 0;
  }

  costoTotal(): number {
    return this.renglones.reduce((s, r) => s + this.costoRenglon(r), 0);
  }

  margen(): number {
    const precio = Number(this.seleccionada()?.precio || 0);
    return precio ? ((precio - this.costoTotal()) / precio) * 100 : 0;
  }

  agregarRenglon(): void {
    this.renglones.push({ insumo_id: null, cantidad: null });
  }

  quitarRenglon(i: number): void {
    this.renglones.splice(i, 1);
  }

  guardar(): void {
    const validos = this.renglones.filter((r) => r.insumo_id && Number(r.cantidad) > 0);
    if (!validos.length) {
      this.aviso.error(null, 'La receta necesita al menos un insumo con cantidad');
      return;
    }
    this.guardando.set(true);
    this.api
      .guardarReceta(this.seleccionada().id, {
        preparacion: this.preparacion,
        insumos: validos.map((r) => ({ insumo_id: Number(r.insumo_id), cantidad: Number(r.cantidad) })),
      })
      .subscribe({
        next: (r) => {
          this.aviso.exito(r.mensaje);
          this.guardando.set(false);
          this.cargarRecetas();
          this.abrir(this.seleccionada().id);
        },
        error: (err) => {
          this.guardando.set(false);
          this.aviso.error(err, 'No se pudo guardar la receta');
        },
      });
  }

  colorMargen(m: number): string {
    return m >= 65 ? 'text-matcha' : m >= 50 ? 'text-amber-600' : 'text-shu';
  }
}
