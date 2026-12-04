import { Component, OnInit, computed, effect, inject, signal } from '@angular/core';
import { CurrencyPipe, DatePipe, NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';

import { AvisoService } from '../../compartido/aviso.service';
import { CarritoService } from '../../compartido/carrito.service';
import { ImagenPipe } from '../../compartido/imagen.pipe';
import { Modal } from '../../compartido/modal/modal';
import { SucursalService } from '../../compartido/sucursal.service';
import { Categoria, Producto } from '../modelos';
import { FiltrosCatalogo, ProductosFilterPipe } from '../productos-filter.pipe';
import { TiendaapiService } from '../tiendaapi.service';

const SIN_FILTROS: FiltrosCatalogo = {
  texto: '', categoriaId: null, tipo: '', precioMax: null,
  soloPromo: false, soloDisponibles: false, minCalificacion: 0, orden: 'recomendados',
};

@Component({
  selector: 'app-catalogo',
  imports: [FormsModule, NgTemplateOutlet, CurrencyPipe, DatePipe, ProductosFilterPipe, ImagenPipe, Modal],
  templateUrl: './catalogo.html',
})
export class Catalogo implements OnInit {
  private api = inject(TiendaapiService);
  private aviso = inject(AvisoService);
  private router = inject(Router);
  carrito = inject(CarritoService);
  suc = inject(SucursalService);

  // signal = el dato llega de Flask y la pantalla se actualiza sola (sin detectChanges)
  productos = signal<Producto[]>([]);
  categorias = signal<Categoria[]>([]);
  cargando = signal(true);
  filtros = signal<FiltrosCatalogo>({ ...SIN_FILTROS });
  filtrosMovil = signal(false);

  destacado = computed(() => this.productos().find((p) => p.en_promocion && p.disponibles > 0) ?? this.productos()[0]);
  precioTope = computed(() => Math.ceil(Math.max(0, ...this.productos().map((p) => p.precio_vigente)) / 10) * 10);
  masVendidos = computed(() => [...this.productos()].sort((a, b) => b.vendidos - a.vendidos).slice(0, 3).map((p) => p.id));
  /** Cuántos filtros hay activos (para el botón "Filtros" y para "Limpiar") */
  activos = computed(() => {
    const f = this.filtros();
    return [f.categoriaId, f.tipo, f.precioMax, f.soloPromo, f.soloDisponibles, f.minCalificacion].filter(Boolean).length;
  });

  ordenes = [
    { valor: 'recomendados', texto: 'Recomendados' },
    { valor: 'populares', texto: 'Más pedidos' },
    { valor: 'calificacion', texto: 'Mejor calificados' },
    { valor: 'precio_asc', texto: 'Precio: menor a mayor' },
    { valor: 'precio_desc', texto: 'Precio: mayor a menor' },
  ];

  // Detalle del producto (modal centrado)
  detalle = signal<Producto | null>(null);
  cantidad = signal(1);

  constructor() {
    // Si el cliente cambia de sucursal, se vuelve a pedir el menú con la disponibilidad de esa sucursal
    effect(() => this.cargarProductos(this.suc.elegidaId()));
  }

  ngOnInit(): void {
    this.api.getCategorias().subscribe({ next: (r) => this.categorias.set(r.categorias) });
  }

  cargarProductos(sucursalId: number): void {
    this.api.getProductos(sucursalId).subscribe({
      next: (r) => {
        this.productos.set(r.productos);
        this.cargando.set(false);
      },
      error: (err) => {
        this.cargando.set(false);
        this.aviso.error(err, 'No se pudo cargar el menú');
      },
    });
  }

  /** Cambia un filtro: filtros es un signal, así el pipe se vuelve a ejecutar */
  filtrar<K extends keyof FiltrosCatalogo>(campo: K, valor: FiltrosCatalogo[K]): void {
    this.filtros.update((f) => ({ ...f, [campo]: valor }));
  }

  limpiar(): void {
    this.filtros.set({ ...SIN_FILTROS, texto: this.filtros().texto, orden: this.filtros().orden });
  }

  contar(categoriaId: number): number {
    return this.productos().filter((p) => p.categoria_id === categoriaId).length;
  }

  nombreCategoria(id: number | null): string {
    return this.categorias().find((c) => c.id === id)?.nombre ?? '';
  }

  descuento(p: Producto): number {
    return Math.round((1 - p.precio_vigente / p.precio) * 100);
  }

  verDetalle(p: Producto): void {
    this.cantidad.set(1);
    this.detalle.set(p);                                        // se abre con lo que ya tenemos
    this.api.getProducto(p.id, this.suc.elegidaId()).subscribe({ // y se completa con reseñas e ingredientes
      next: (r) => this.detalle.set({ ...p, ...r.producto }),
    });
  }

  cambiarCantidad(delta: number, max: number): void {
    this.cantidad.set(Math.min(Math.max(1, this.cantidad() + delta), Math.max(1, Math.min(max, 20))));
  }

  agregar(p: Producto, cantidad = 1): void {
    const enCarrito = this.carrito.items().find((i) => i.producto_id === p.id)?.cantidad ?? 0;
    if (enCarrito + cantidad > p.disponibles) {
      this.aviso.error(null, `Solo quedan ${p.disponibles} en ${this.suc.elegida()?.nombre}`);
      return;
    }
    this.carrito.agregar(p, cantidad);
    this.aviso.exito(`${p.nombre} está en tu carrito`);
    this.detalle.set(null);
  }

  irAlCarrito(p: Producto): void {
    this.agregar(p, this.cantidad());
    this.router.navigate(['/carrito']);
  }

  estrellas(n: number | null): number[] {
    return [1, 2, 3, 4, 5].map((i) => (n && i <= Math.round(n) ? 1 : 0));
  }
}
