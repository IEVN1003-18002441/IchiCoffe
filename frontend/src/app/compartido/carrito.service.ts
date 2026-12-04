import { Injectable, computed, effect, signal } from '@angular/core';

export interface ItemCarrito {
  producto_id: number;
  nombre: string;
  precio: number;
  imagen_url: string | null;
  cantidad: number;
}

/**
 * Carrito de compras. Vive en localStorage (no en la base de datos):
 * así funciona aunque no haya internet y no se pierde al recargar (PWA).
 * Se manda a Flask solo cuando el cliente paga.
 */
@Injectable({ providedIn: 'root' })
export class CarritoService {
  private readonly clave = 'ichi_carrito';

  items = signal<ItemCarrito[]>(this.leer());
  piezas = computed(() => this.items().reduce((s, i) => s + i.cantidad, 0));
  subtotal = computed(() => this.items().reduce((s, i) => s + i.precio * i.cantidad, 0));

  constructor() {
    // Cada vez que cambia el carrito, se guarda solo
    effect(() => localStorage.setItem(this.clave, JSON.stringify(this.items())));
  }

  agregar(producto: { id: number; nombre: string; precio_vigente: number; imagen_url: string | null }, cantidad = 1): void {
    const lista = [...this.items()];
    const existente = lista.find((i) => i.producto_id === producto.id);
    if (existente) {
      existente.cantidad = Math.min(existente.cantidad + cantidad, 20);
    } else {
      lista.push({ producto_id: producto.id, nombre: producto.nombre, precio: Number(producto.precio_vigente),
                   imagen_url: producto.imagen_url, cantidad });
    }
    this.items.set(lista);
  }

  cambiarCantidad(productoId: number, cantidad: number): void {
    if (cantidad < 1) {
      this.quitar(productoId);
      return;
    }
    this.items.set(this.items().map((i) => (i.producto_id === productoId ? { ...i, cantidad: Math.min(cantidad, 20) } : i)));
  }

  quitar(productoId: number): void {
    this.items.set(this.items().filter((i) => i.producto_id !== productoId));
  }

  vaciar(): void {
    this.items.set([]);
  }

  private leer(): ItemCarrito[] {
    try {
      return JSON.parse(localStorage.getItem(this.clave) || '[]');
    } catch {
      return [];
    }
  }
}
