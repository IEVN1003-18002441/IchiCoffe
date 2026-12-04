import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CurrencyPipe, DatePipe } from '@angular/common';
import { FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';

import { AvisoService } from '../../compartido/aviso.service';
import { ImagenPipe } from '../../compartido/imagen.pipe';
import { Modal } from '../../compartido/modal/modal';
import { CategoriaAdmin, ProductoAdmin, ResenaAdmin } from './producto-admin';
import { ProductosapiService } from './productosapi.service';

@Component({
  selector: 'app-productos',
  imports: [CurrencyPipe, DatePipe, FormsModule, ReactiveFormsModule, Modal, ImagenPipe],
  templateUrl: './productos.html',
})
export class Productos implements OnInit {
  private api = inject(ProductosapiService);
  private fb = inject(FormBuilder);
  private aviso = inject(AvisoService);

  pestana = signal<'productos' | 'categorias' | 'resenas'>('productos');
  productos = signal<ProductoAdmin[]>([]);
  categorias = signal<CategoriaAdmin[]>([]);
  resenas = signal<ResenaAdmin[]>([]);
  modalProducto = signal(false);
  modalCategoria = signal(false);

  // Foto nueva elegida en el modal (se sube al guardar y Flask la convierte a WebP)
  archivoFoto: File | null = null;
  vistaPrevia = signal<string | null>(null);

  listFilter = '';
  categoriaFiltro: number | null = null;
  editandoId: number | null = null;
  respuestas: Record<number, string> = {};

  // Imágenes de ejemplo disponibles en public/assets/productos
  imagenes = ['espresso', 'americano', 'latte', 'capuchino', 'matcha', 'chai', 'malteada-vainilla', 'malteada-espresso',
              'pastel-zanahoria', 'cheesecake', 'termo', 'vaso-termico'].map((n) => `/assets/productos/${n}.webp`);

  filtrados = computed(() => this.productos());
  sinResponder = computed(() => this.resenas().filter((r) => r.visible && !r.respuesta).length);

  formProducto: FormGroup = this.fb.group({
    categoria_id: [null, Validators.required],
    nombre: ['', Validators.required],
    descripcion: [''],
    tipo: ['PREPARADO', Validators.required],
    precio: [null, [Validators.required, Validators.min(1)]],
    precio_promo: [null],
    promo_fin: [null],
    costo: [null],
    imagen_url: [this.imagenes[0]],
    stock_minimo: [5],
    activo: [1],
  });

  formCategoria: FormGroup = this.fb.group({
    nombre: ['', Validators.required],
    descripcion: [''],
    orden: [1],
    activo: [1],
  });

  ngOnInit(): void {
    this.cargarProductos();
    this.cargarCategorias();
    this.cargarResenas();
  }

  cargarProductos(): void {
    this.api.getProductos().subscribe({
      next: (r) => this.productos.set(r.productos),
      error: (err) => this.aviso.error(err, 'Error al consultar productos'),
    });
  }

  cargarCategorias(): void {
    this.api.getCategorias().subscribe({ next: (r) => this.categorias.set(r.categorias) });
  }

  cargarResenas(): void {
    this.api.getResenas().subscribe({ next: (r) => this.resenas.set(r.resenas) });
  }

  visibles(): ProductoAdmin[] {
    const f = this.listFilter.toLocaleLowerCase();
    return this.productos().filter(
      (p) => (!this.categoriaFiltro || p.categoria_id === this.categoriaFiltro) && (!f || p.nombre.toLocaleLowerCase().includes(f)),
    );
  }

  enPromo(p: ProductoAdmin): boolean {
    return !!p.precio_promo && !!p.promo_fin && new Date(p.promo_fin) > new Date();
  }

  // ---------- Productos ----------
  nuevoProducto(): void {
    this.editandoId = null;
    this.formProducto.reset({ tipo: 'PREPARADO', imagen_url: this.imagenes[0], stock_minimo: 5, activo: 1, categoria_id: this.categorias()[0]?.id });
    this.formProducto.get('tipo')!.enable();
    this.quitarFoto();
    this.modalProducto.set(true);
  }

  editarProducto(p: ProductoAdmin): void {
    this.editandoId = p.id!;
    this.formProducto.reset({ ...p, promo_fin: p.promo_fin ? p.promo_fin.slice(0, 16) : null });
    this.formProducto.get('tipo')!.disable();      // el tipo no se cambia después de crearlo
    this.quitarFoto();
    this.modalProducto.set(true);
  }

  guardarProducto(): void {
    if (this.formProducto.invalid) {
      this.formProducto.markAllAsTouched();
      return;
    }
    const datos = this.formProducto.getRawValue();
    if (datos.precio_promo && (Number(datos.precio_promo) >= Number(datos.precio) || !datos.promo_fin)) {
      this.aviso.error(null, 'La promoción debe ser menor al precio y tener fecha de fin');
      return;
    }
    if (!datos.precio_promo) {
      datos.precio_promo = null;
      datos.promo_fin = null;
    }
    const peticion = this.editandoId ? this.api.modificarProducto(this.editandoId, datos) : this.api.agregarProducto(datos);
    peticion.subscribe({
      next: (r) => {
        const id = this.editandoId ?? r.id;
        const mensaje = r.mensaje + (datos.tipo === 'PREPARADO' && !this.editandoId ? '. Ahora agrégale su receta.' : '.');
        this.modalProducto.set(false);
        if (this.archivoFoto) {
          // 2.º paso: la foto (necesita el id del producto)
          this.api.subirImagen(id, this.archivoFoto).subscribe({
            next: () => { this.aviso.exito(mensaje + ' Foto convertida a WebP.'); this.cargarProductos(); },
            error: (err) => { this.aviso.error(err, 'El producto se guardó, pero la foto no'); this.cargarProductos(); },
          });
        } else {
          this.aviso.exito(mensaje);
          this.cargarProductos();
        }
      },
      error: (err) => this.aviso.error(err, 'No se pudo guardar el producto'),
    });
  }

  /** Vista previa local de la foto elegida (todavía no se sube) */
  elegirFoto(evento: Event): void {
    const archivo = (evento.target as HTMLInputElement).files?.[0];
    if (!archivo) return;
    if (!archivo.type.startsWith('image/')) {
      this.aviso.error(null, 'Elige un archivo de imagen');
      return;
    }
    if (archivo.size > 10 * 1024 * 1024) {
      this.aviso.error(null, 'La foto pesa más de 10 MB');
      return;
    }
    this.archivoFoto = archivo;
    this.vistaPrevia.set(URL.createObjectURL(archivo));
  }

  quitarFoto(): void {
    this.archivoFoto = null;
    this.vistaPrevia.set(null);
  }

  usarEjemplo(img: string): void {
    this.quitarFoto();
    this.formProducto.patchValue({ imagen_url: img });
  }

  cambiarEstado(p: ProductoAdmin): void {
    if (p.activo) {
      if (!confirm(`¿Desactivar ${p.nombre}? Dejará de verse en la tienda.`)) return;
      this.api.eliminarProducto(p.id!).subscribe({
        next: (r) => { this.aviso.exito(r.mensaje); this.cargarProductos(); },
        error: (err) => this.aviso.error(err),
      });
    } else {
      this.api.modificarProducto(p.id!, { ...p, activo: 1 }).subscribe({
        next: () => { this.aviso.exito('Producto reactivado'); this.cargarProductos(); },
        error: (err) => this.aviso.error(err),
      });
    }
  }

  // ---------- Categorías ----------
  nuevaCategoria(): void {
    this.editandoId = null;
    this.formCategoria.reset({ orden: this.categorias().length + 1, activo: 1 });
    this.modalCategoria.set(true);
  }

  editarCategoria(c: CategoriaAdmin): void {
    this.editandoId = c.id!;
    this.formCategoria.reset(c);
    this.modalCategoria.set(true);
  }

  guardarCategoria(): void {
    if (this.formCategoria.invalid) {
      this.formCategoria.markAllAsTouched();
      return;
    }
    const datos = this.formCategoria.getRawValue();
    const peticion = this.editandoId ? this.api.modificarCategoria(this.editandoId, datos) : this.api.agregarCategoria(datos);
    peticion.subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.modalCategoria.set(false);
        this.cargarCategorias();
      },
      error: (err) => this.aviso.error(err, 'No se pudo guardar la categoría'),
    });
  }

  estadoCategoria(c: CategoriaAdmin): void {
    const peticion = c.activo ? this.api.eliminarCategoria(c.id!) : this.api.modificarCategoria(c.id!, { ...c, activo: 1 });
    peticion.subscribe({
      next: () => { this.aviso.exito(c.activo ? 'Categoría desactivada' : 'Categoría activada'); this.cargarCategorias(); },
      error: (err) => this.aviso.error(err),
    });
  }

  // ---------- Reseñas ----------
  alternarVisible(r: ResenaAdmin): void {
    this.api.moderarResena(r.id, { visible: r.visible ? 0 : 1 }).subscribe({
      next: () => { this.aviso.exito(r.visible ? 'Reseña ocultada' : 'Reseña visible'); this.cargarResenas(); },
      error: (err) => this.aviso.error(err),
    });
  }

  responder(r: ResenaAdmin): void {
    const texto = (this.respuestas[r.id] || '').trim();
    if (!texto) return;
    this.api.moderarResena(r.id, { respuesta: texto }).subscribe({
      next: () => { this.aviso.exito('Respuesta publicada'); this.respuestas[r.id] = ''; this.cargarResenas(); },
      error: (err) => this.aviso.error(err),
    });
  }

  estrellas(n: number): string {
    return '★'.repeat(n) + '☆'.repeat(5 - n);
  }
}
