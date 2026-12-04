import { Pipe, PipeTransform } from '@angular/core';
import { Producto } from './modelos';

export interface FiltrosCatalogo {
  texto: string;
  categoriaId: number | null;
  tipo: '' | 'PREPARADO' | 'REVENTA';    // bebidas para tomar ya / productos para llevar a casa
  precioMax: number | null;
  soloPromo: boolean;
  soloDisponibles: boolean;
  minCalificacion: number;               // 0 = todas, 4 = 4 estrellas o más
  orden: 'recomendados' | 'populares' | 'precio_asc' | 'precio_desc' | 'calificacion';
}

/** Igual que alumnos-filter.pipe, pero con todos los filtros del catálogo y el orden. */
@Pipe({
  name: 'productosFilter',
  standalone: true,
})
export class ProductosFilterPipe implements PipeTransform {
  transform(value: Producto[], f: FiltrosCatalogo): Producto[] {
    const texto = f.texto ? f.texto.toLocaleLowerCase() : '';
    const lista = value.filter(
      (p) =>
        (!texto || p.nombre.toLocaleLowerCase().includes(texto) || (p.descripcion || '').toLocaleLowerCase().includes(texto)) &&
        (!f.categoriaId || p.categoria_id === f.categoriaId) &&
        (!f.tipo || p.tipo === f.tipo) &&
        (!f.precioMax || p.precio_vigente <= f.precioMax) &&
        (!f.soloPromo || !!p.en_promocion) &&
        (!f.soloDisponibles || p.disponibles > 0) &&
        (!f.minCalificacion || (p.calificacion ?? 0) >= f.minCalificacion),
    );
    const orden: Record<string, (a: Producto, b: Producto) => number> = {
      recomendados: (a, b) => Number(b.disponibles > 0) - Number(a.disponibles > 0) || Number(b.en_promocion) - Number(a.en_promocion),
      populares: (a, b) => b.vendidos - a.vendidos,
      precio_asc: (a, b) => a.precio_vigente - b.precio_vigente,
      precio_desc: (a, b) => b.precio_vigente - a.precio_vigente,
      calificacion: (a, b) => (b.calificacion ?? 0) - (a.calificacion ?? 0),
    };
    return [...lista].sort(orden[f.orden]);
  }
}
