import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { forkJoin } from 'rxjs';
import { CurrencyPipe, DatePipe, DecimalPipe } from '@angular/common';
import { FormArray, FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';

import { AvisoService } from '../../compartido/aviso.service';
import { Modal } from '../../compartido/modal/modal';
import { SesionService } from '../../compartido/sesion.service';
import { ComprasapiService } from './comprasapi.service';

@Component({
  selector: 'app-compras',
  imports: [CurrencyPipe, DatePipe, DecimalPipe, FormsModule, ReactiveFormsModule, Modal],
  templateUrl: './compras.html',
})
export class Compras implements OnInit {
  private api = inject(ComprasapiService);
  private fb = inject(FormBuilder);
  private aviso = inject(AvisoService);
  sesion = inject(SesionService);

  pestana = signal<'ordenes' | 'proveedores'>('ordenes');
  compras = signal<any[]>([]);
  proveedores = signal<any[]>([]);
  insumos = signal<any[]>([]);
  reventa = signal<any[]>([]);
  sucursales = signal<any[]>([]);
  detalle = signal<any | null>(null);
  modalCompra = signal(false);
  modalProveedor = signal(false);
  totalNueva = signal(0);

  sucursalId: number | null = null;
  estado = '';
  editandoProveedor: number | null = null;

  tiposSuministro = [
    { valor: 'CAFE', texto: 'Café', icono: '☕' },
    { valor: 'LACTEOS', texto: 'Lácteos', icono: '🥛' },
    { valor: 'SABORIZANTES', texto: 'Saborizantes', icono: '🍯' },
    { valor: 'REPOSTERIA', texto: 'Repostería', icono: '🍰' },
    { valor: 'DESECHABLES', texto: 'Desechables', icono: '🥤' },
    { valor: 'ACCESORIOS', texto: 'Accesorios', icono: '🧉' },
  ];

  resumen = computed(() => {
    const c = this.compras();
    return {
      pendientes: c.filter((x) => x.estado === 'PENDIENTE').length,
      recibidas: c.filter((x) => x.estado === 'RECIBIDA').length,
      montoRecibido: c.filter((x) => x.estado === 'RECIBIDA').reduce((s, x) => s + Number(x.total), 0),
    };
  });

  formCompra: FormGroup = this.fb.group({
    proveedor_id: [null, Validators.required],
    sucursal_id: [null, Validators.required],
    detalle: this.fb.array([]),
  });

  formProveedor: FormGroup = this.fb.group({
    nombre: ['', Validators.required],
    contacto: [''],
    telefono: ['', Validators.pattern(/^[0-9]{10}$/)],
    email: ['', Validators.email],
    tipo_suministro: ['CAFE', Validators.required],
    activo: [1],
  });

  get lineas(): FormArray {
    return this.formCompra.get('detalle') as FormArray;
  }

  ngOnInit(): void {
    this.sucursalId = this.sesion.sucursalFiltro();
    this.api.getSucursales().subscribe({ next: (r) => this.sucursales.set(r.sucursales.filter((s: any) => s.activo)) });
    this.cargarCompras();
    this.cargarProveedores();
    this.abrirReabastecimiento();
  }

  cargarCompras(): void {
    this.api.getCompras(this.sucursalId, this.estado).subscribe({
      next: (r) => this.compras.set(r.compras),
      error: (err) => this.aviso.error(err, 'Error al consultar compras'),
    });
  }

  cargarProveedores(): void {
    this.api.getProveedores().subscribe({ next: (r) => this.proveedores.set(r.proveedores) });
  }

  filtrarEstado(e: string): void {
    this.estado = e;
    this.cargarCompras();
  }

  verDetalle(c: any): void {
    this.api.getCompra(c.id).subscribe({
      next: (r) => this.detalle.set(r.compra),
      error: (err) => this.aviso.error(err),
    });
  }

  recibir(c: any): void {
    if (!confirm(`¿Confirmas que llegó la mercancía de ${c.folio}? Se sumará al inventario de ${c.sucursal}.`)) return;
    this.api.recibirCompra(c.id, this.sesion.usuario()!.id).subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.detalle.set(null);
        this.cargarCompras();
      },
      error: (err) => this.aviso.error(err, 'No se pudo recibir la compra'),
    });
  }

  cancelar(c: any): void {
    if (!confirm(`¿Cancelar la orden ${c.folio}?`)) return;
    this.api.cancelarCompra(c.id, this.sesion.usuario()!.id).subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.detalle.set(null);
        this.cargarCompras();
      },
      error: (err) => this.aviso.error(err),
    });
  }

  colorEstado(e: string): string {
    return { PENDIENTE: 'bg-amber-100 text-amber-700', RECIBIDA: 'bg-matcha/10 text-matcha', CANCELADA: 'bg-sumi-200 text-sumi-500' }[e] || '';
  }

  // ---------- Nueva orden de compra ----------
  /** Carga insumos y productos de reventa (una sola vez) y luego ejecuta 'despues' */
  private cargarCatalogos(despues: () => void): void {
    if (this.insumos().length) {
      despues();
      return;
    }
    forkJoin([this.api.getInsumos(), this.api.getProductos()]).subscribe({
      next: ([i, p]) => {
        this.insumos.set(i.insumos.filter((x: any) => x.activo));
        this.reventa.set(p.productos.filter((x: any) => x.tipo === 'REVENTA' && x.activo));
        despues();
      },
      error: (err) => this.aviso.error(err),
    });
  }

  nuevaCompra(): void {
    this.cargarCatalogos(() => {
      this.lineas.clear();
      this.formCompra.reset({ sucursal_id: this.sucursalId ?? this.sesion.usuario()?.sucursal_id ?? null });
      this.agregarLinea();
      this.modalCompra.set(true);
    });
  }

  /** Viene de Inventario → "Reabastecer": la orden ya trae lo que está bajo el mínimo */
  private abrirReabastecimiento(): void {
    const guardado = sessionStorage.getItem('ichi_reabastecer');
    if (!guardado) return;
    sessionStorage.removeItem('ichi_reabastecer');
    const { sucursal_id, lineas } = JSON.parse(guardado);
    this.cargarCatalogos(() => {
      this.lineas.clear();
      this.formCompra.reset({ sucursal_id });
      for (const l of lineas) {
        const articulo = l.insumo_id ? 'i-' + l.insumo_id : 'p-' + l.producto_id;
        this.agregarLinea(articulo);
        const fila = this.lineas.at(this.lineas.length - 1);
        fila.patchValue({ cantidad: Math.ceil(l.faltante / fila.value.factor_conversion) });
      }
      this.recalcular();
      this.modalCompra.set(true);
      this.aviso.exito(`Orden armada con ${lineas.length} artículo(s) bajo el mínimo. Elige el proveedor.`);
    });
  }

  agregarLinea(articulo = ''): void {
    this.lineas.push(
      this.fb.group({
        articulo: [articulo, Validators.required], // 'i-3' = insumo 3, 'p-9' = producto 9
        presentacion: ['', Validators.required],
        cantidad: [1, [Validators.required, Validators.min(0.01)]],
        factor_conversion: [1, [Validators.required, Validators.min(0.0001)]],
        costo_presentacion: [null, [Validators.required, Validators.min(0)]],
      }),
    );
    if (articulo) this.autollenar(this.lineas.length - 1);
    this.recalcular();
  }

  /**
   * Al elegir el artículo se llena la presentación de compra más común y su costo:
   * gramos → bolsa de 1 kg (1000 g), mililitros → litro (1000 ml), piezas → pieza.
   * Se puede cambiar a mano (ej. caja de 50 vasos = 50 pza).
   */
  autollenar(i: number): void {
    const fila = this.lineas.at(i);
    const art: string = fila.value.articulo || '';
    if (art.startsWith('p-')) {
      const p = this.reventa().find((x) => 'p-' + x.id === art);
      fila.patchValue({ presentacion: 'Pieza', factor_conversion: 1, costo_presentacion: p?.costo ?? null });
    } else {
      const ins = this.insumos().find((x) => 'i-' + x.id === art);
      if (!ins) return;
      const [presentacion, factor] = ins.unidad === 'g' ? ['Bolsa 1 kg', 1000] : ins.unidad === 'ml' ? ['Litro', 1000] : ['Pieza', 1];
      fila.patchValue({ presentacion, factor_conversion: factor, costo_presentacion: +(Number(ins.costo_unitario) * factor).toFixed(2) });
    }
    this.recalcular();
  }

  quitarLinea(i: number): void {
    this.lineas.removeAt(i);
    this.recalcular();
  }

  recalcular(): void {
    const total = this.lineas.controls.reduce((s, c) => s + (Number(c.value.cantidad) || 0) * (Number(c.value.costo_presentacion) || 0), 0);
    this.totalNueva.set(total);
  }

  /** Unidad base del artículo elegido (para explicar el factor) */
  unidad(i: number): string {
    const art: string = this.lineas.at(i).value.articulo || '';
    if (art.startsWith('p-')) return 'pza';
    const insumo = this.insumos().find((x) => 'i-' + x.id === art);
    return insumo ? insumo.unidad : '';
  }

  guardarCompra(): void {
    if (this.formCompra.invalid || !this.lineas.length) {
      this.formCompra.markAllAsTouched();
      this.aviso.error(null, 'Completa proveedor, sucursal y todas las líneas');
      return;
    }
    const valor = this.formCompra.getRawValue();
    const datos = {
      proveedor_id: valor.proveedor_id,
      sucursal_id: valor.sucursal_id,
      usuario_id: this.sesion.usuario()!.id,
      detalle: valor.detalle.map((l: any) => ({
        insumo_id: l.articulo.startsWith('i-') ? Number(l.articulo.slice(2)) : null,
        producto_id: l.articulo.startsWith('p-') ? Number(l.articulo.slice(2)) : null,
        presentacion: l.presentacion,
        cantidad: l.cantidad,
        factor_conversion: l.factor_conversion,
        costo_presentacion: l.costo_presentacion,
      })),
    };
    this.api.agregarCompra(datos).subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.modalCompra.set(false);
        this.cargarCompras();
      },
      error: (err) => this.aviso.error(err, 'No se pudo registrar la compra'),
    });
  }

  // ---------- Proveedores ----------
  proveedoresDe(tipo: string): any[] {
    return this.proveedores().filter((p) => p.tipo_suministro === tipo);
  }

  nuevoProveedor(): void {
    this.editandoProveedor = null;
    this.formProveedor.reset({ tipo_suministro: 'CAFE', activo: 1 });
    this.modalProveedor.set(true);
  }

  editarProveedor(p: any): void {
    this.editandoProveedor = p.id;
    this.formProveedor.reset(p);
    this.modalProveedor.set(true);
  }

  guardarProveedor(): void {
    if (this.formProveedor.invalid) {
      this.formProveedor.markAllAsTouched();
      return;
    }
    const datos = this.formProveedor.getRawValue();
    const peticion = this.editandoProveedor ? this.api.modificarProveedor(this.editandoProveedor, datos) : this.api.agregarProveedor(datos);
    peticion.subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.modalProveedor.set(false);
        this.cargarProveedores();
      },
      error: (err) => this.aviso.error(err, 'No se pudo guardar el proveedor'),
    });
  }

  estadoProveedor(p: any): void {
    const peticion = p.activo ? this.api.eliminarProveedor(p.id) : this.api.modificarProveedor(p.id, { ...p, activo: 1 });
    peticion.subscribe({
      next: () => { this.aviso.exito(p.activo ? 'Proveedor desactivado' : 'Proveedor activado'); this.cargarProveedores(); },
      error: (err) => this.aviso.error(err),
    });
  }
}
