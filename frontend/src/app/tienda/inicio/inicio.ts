import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CurrencyPipe } from '@angular/common';
import { Router, RouterLink } from '@angular/router';

import { ImagenPipe } from '../../compartido/imagen.pipe';
import { InstalarApp } from '../../compartido/instalar-app';
import { Mapa } from '../../compartido/mapa/mapa';
import { SucursalService } from '../../compartido/sucursal.service';
import { Producto } from '../modelos';
import { TiendaapiService } from '../tiendaapi.service';

/** Página de inicio: presentación de la marca Ichi Coffee (una taza a la vez). */
@Component({
  selector: 'app-inicio',
  imports: [CurrencyPipe, RouterLink, ImagenPipe, Mapa, InstalarApp],
  templateUrl: './inicio.html',
})
export class Inicio implements OnInit {
  private api = inject(TiendaapiService);
  private router = inject(Router);
  suc = inject(SucursalService);

  productos = signal<Producto[]>([]);
  resenas = signal<any[]>([]);

  /** Los 4 más pedidos (ventas reales, sin cancelados) */
  favoritos = computed(() => [...this.productos()].sort((a, b) => b.vendidos - a.vendidos).slice(0, 4));
  promedio = computed(() => {
    const r = this.resenas();
    return r.length ? (r.reduce((s, x) => s + x.calificacion, 0) / r.length).toFixed(1) : '—';
  });
  destacadas = computed(() => this.resenas().filter((r) => r.calificacion >= 4 && r.comentario).slice(0, 3));

  pilares = [
    { titulo: 'Una taza a la vez', color: 'bg-shu-50 text-shu-600', icono: 'M5 8h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5V8Zm11 1h1.5a2.5 2.5 0 0 1 0 5H16M8 2v3m3-3v3m3-3v3',
      texto: 'Nada se prepara antes de que lo pidas. Cada bebida se hace al momento, para ti.' },
    { titulo: 'Ingredientes frescos', color: 'bg-matcha-50 text-matcha-600', icono: 'M5 19c8 0 14-6 14-14C11 5 5 11 5 19Zm0 0 7-7',
      texto: 'Café mexicano de altura, matcha ceremonial, leche fresca y postres del día.' },
    { titulo: 'Siempre igual de rico', color: 'bg-kraft-100 text-kraft-700', icono: 'M9 5h10M9 12h10M9 19h10M4 5h.01M4 12h.01M4 19h.01',
      texto: 'Cada bebida tiene receta y pasos: sabe igual en las tres sucursales.' },
    { titulo: 'Atención honesta', color: 'bg-sky-50 text-sky-700', icono: 'M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10Z',
      texto: 'Te decimos qué hay antes de pagar y te cobramos el envío justo por distancia.' },
  ];

  /** Portada: una bebida grande y dos antojos (latte, cheesecake y matcha si existen) */
  destacadoHero = computed(() => {
    const lista = this.productos();
    const buscar = (texto: string) => lista.find((p) => p.nombre.toLowerCase().startsWith(texto));
    return [buscar('latte 12'), buscar('cheesecake'), buscar('matcha latte')].filter((p): p is Producto => !!p);
  });

  ngOnInit(): void {
    this.suc.cargar();
    this.api.getProductos(this.suc.elegidaId()).subscribe({ next: (r) => this.productos.set(r.productos) });
    this.api.getResenas().subscribe({ next: (r) => this.resenas.set(r.resenas.filter((x: any) => x.visible)) });
  }

  /** "Pedir aquí": deja elegida la sucursal y abre el menú */
  pedirEn(id: number): void {
    this.suc.elegir(id);
    this.router.navigate(['/catalogo']);
  }

  /** "Ana López Vega" → "Ana L." */
  nombreCorto(n: string): string {
    const [nombre, apellido] = n.split(' ');
    return apellido ? `${nombre} ${apellido[0]}.` : nombre;
  }
}
