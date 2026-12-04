import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CurrencyPipe, DatePipe, DecimalPipe } from '@angular/common';
import { FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';

import { Router } from '@angular/router';

import { AvisoService } from '../../compartido/aviso.service';
import { Modal } from '../../compartido/modal/modal';
import { SesionService } from '../../compartido/sesion.service';
import { InventarioapiService } from './inventarioapi.service';

type Accion = 'merma' | 'ajuste' | 'minimo' | 'traspaso';

@Component({
  selector: 'app-inventario',
  imports: [CurrencyPipe, DatePipe, DecimalPipe, FormsModule, ReactiveFormsModule, Modal],
  templateUrl: './inventario.html',
})
export class Inventario implements OnInit {
  private api = inject(InventarioapiService);
  private fb = inject(FormBuilder);
  private aviso = inject(AvisoService);
  private router = inject(Router);
  sesion = inject(SesionService);

  pestana = signal<'existencias' | 'insumos' | 'kardex'>('existencias');
  existencias = signal<any[]>([]);
  insumos = signal<any[]>([]);
  movimientos = signal<any[]>([]);
  sucursales = signal<any[]>([]);
  accion = signal<{ tipo: Accion; fila: any } | null>(null);
  modalInsumo = signal(false);

  sucursalId: number | null = null;
  soloAlertas = false;
  listFilter = '';
  kardexTipo = '';
  kardexDesde = '';
  kardexHasta = '';
  cantidad: number | null = null;
  motivo = '';
  destinoId: number | null = null;
  editandoInsumo: number | null = null;

  alertas = computed(() => this.existencias().filter((e) => e.en_alerta).length);

  /**
   * Vista principal del admin: las 3 sucursales a la vez.
   * Un renglón por artículo y una columna por sucursal, para ver de un vistazo quién necesita qué.
   */
  matriz = computed(() => {
    const filas = new Map<string, any>();
    for (const e of this.existencias()) {
      const clave = e.insumo_id ? 'i' + e.insumo_id : 'p' + e.producto_id;
      if (!filas.has(clave)) {
        filas.set(clave, { clave, articulo: e.articulo, tipo_articulo: e.tipo_articulo, clase_abc: e.clase_abc, unidad: e.unidad, porSucursal: {}, total: 0, alertas: 0 });
      }
      const f = filas.get(clave);
      f.porSucursal[e.sucursal_id] = e;
      f.total += Number(e.stock_actual);
      if (e.en_alerta) f.alertas++;
    }
    return [...filas.values()].sort((a, b) => b.alertas - a.alertas || a.articulo.localeCompare(b.articulo));
  });

  /** Resumen por sucursal: cuántas alertas tiene cada una */
  resumen = computed(() =>
    this.sucursales().map((s) => ({
      ...s,
      alertas: this.existencias().filter((e) => e.sucursal_id === s.id && e.en_alerta).length,
    })),
  );
  textos: Record<Accion, { titulo: string; cantidad: string; ayuda: string }> = {
    merma: { titulo: 'Registrar merma', cantidad: 'Cantidad perdida', ayuda: 'Se tiró, caducó o se rompió. Sale del inventario.' },
    ajuste: { titulo: 'Ajuste por conteo físico', cantidad: 'Cantidad contada físicamente', ayuda: 'Contaste el anaquel y no coincide con el sistema.' },
    traspaso: { titulo: 'Traspaso a otra sucursal', cantidad: 'Cantidad a enviar', ayuda: 'Sale de esta sucursal y entra a la otra con folio TR.' },
    minimo: { titulo: 'Cambiar stock mínimo', cantidad: 'Nuevo stock mínimo', ayuda: 'Debajo de este número se enciende la alerta.' },
  };
  acciones: { tipo: Accion; texto: string }[] = [
    { tipo: 'merma', texto: 'Merma' }, { tipo: 'ajuste', texto: 'Ajuste' },
    { tipo: 'traspaso', texto: 'Traspaso' }, { tipo: 'minimo', texto: 'Mínimo' },
  ];
  tipos = ['INVENTARIO_INICIAL', 'COMPRA', 'VENTA', 'CANCELACION', 'MERMA', 'AJUSTE', 'TRASPASO_SALIDA', 'TRASPASO_ENTRADA'];

  formInsumo: FormGroup = this.fb.group({
    nombre: ['', Validators.required],
    unidad: ['g', Validators.required],
    clase_abc: ['B', Validators.required],
    costo_unitario: [null, [Validators.required, Validators.min(0)]],
    stock_minimo: [0],
    activo: [1],
  });

  ngOnInit(): void {
    // Gerente: solo su sucursal. Admin: empieza viendo las 3 sucursales juntas (null = todas)
    this.sucursalId = this.sesion.veTodas() ? null : this.sesion.sucursalFiltro();   // Admin y Gerente empiezan con las 3 sucursales
    this.api.getSucursales().subscribe({ next: (r) => this.sucursales.set(r.sucursales.filter((s: any) => s.activo)) });
    this.cargarExistencias();
  }

  cambiarPestana(p: 'existencias' | 'insumos' | 'kardex'): void {
    this.pestana.set(p);
    if (p === 'existencias') this.cargarExistencias();
    if (p === 'insumos') this.cargarInsumos();
    if (p === 'kardex') this.cargarKardex();
  }

  cambiarSucursal(): void {
    this.cambiarPestana(this.pestana());
  }

  cargarExistencias(): void {
    this.api.getExistencias(this.sucursalId).subscribe({
      next: (r) => this.existencias.set(r.existencias),
      error: (err) => this.aviso.error(err, 'Error al consultar el inventario'),
    });
  }

  cargarInsumos(): void {
    this.api.getInsumos().subscribe({ next: (r) => this.insumos.set(r.insumos) });
  }

  cargarKardex(): void {
    this.api.getKardex(this.sucursalId, this.kardexTipo, this.kardexDesde, this.kardexHasta).subscribe({
      next: (r) => this.movimientos.set(r.movimientos),
      error: (err) => this.aviso.error(err),
    });
  }

  visibles(): any[] {
    const f = this.listFilter.toLocaleLowerCase();
    return this.existencias().filter((e) => (!this.soloAlertas || e.en_alerta) && (!f || e.articulo.toLocaleLowerCase().includes(f)));
  }

  filasMatriz(): any[] {
    const f = this.listFilter.toLocaleLowerCase();
    return this.matriz().filter((r) => (!this.soloAlertas || r.alertas) && (!f || r.articulo.toLocaleLowerCase().includes(f)));
  }

  /** Desde la vista de todas: entrar al detalle de una sucursal */
  verSucursal(id: number): void {
    this.sucursalId = id;
    this.cambiarSucursal();
  }

  /** Barra de stock: 100% = 3 veces el mínimo */
  porcentaje(e: any): number {
    const min = Number(e.stock_minimo);
    if (!min) return 100;
    return Math.min(100, Math.round((Number(e.stock_actual) / (min * 3)) * 100));
  }

  colorBarra(e: any): string {
    if (e.en_alerta) return 'bg-shu';
    return this.porcentaje(e) < 50 ? 'bg-amber-500' : 'bg-matcha';
  }

  // ---------- Acciones sobre un renglón ----------
  abrirAccion(tipo: Accion, fila: any): void {
    this.cantidad = tipo === 'minimo' ? Number(fila.stock_minimo) : tipo === 'ajuste' ? Number(fila.stock_actual) : null;
    this.motivo = '';
    this.destinoId = this.sucursales().find((s) => s.id !== fila.sucursal_id)?.id ?? null;
    this.accion.set({ tipo, fila });
  }

  confirmarAccion(): void {
    const a = this.accion();
    if (!a || this.cantidad === null || this.cantidad < 0) {
      this.aviso.error(null, 'Escribe una cantidad válida');
      return;
    }
    const base = {
      sucursal_id: a.fila.sucursal_id,          // la sucursal del renglón (sirve en la vista de todas)
      insumo_id: a.fila.insumo_id,
      producto_id: a.fila.producto_id,
      usuario_id: this.sesion.usuario()!.id,
      motivo: this.motivo,
    };
    let peticion;
    if (a.tipo === 'minimo') {
      peticion = this.api.modificarMinimo(a.fila.id, this.cantidad);
    } else if (a.tipo === 'merma') {
      if (!this.motivo.trim()) { this.aviso.error(null, 'Escribe el motivo de la merma'); return; }
      peticion = this.api.registrarMerma({ ...base, cantidad: this.cantidad });
    } else if (a.tipo === 'ajuste') {
      peticion = this.api.registrarAjuste({ ...base, conteo: this.cantidad });
    } else {
      peticion = this.api.registrarTraspaso({ ...base, sucursal_origen_id: a.fila.sucursal_id, sucursal_destino_id: this.destinoId, cantidad: this.cantidad });
    }
    peticion.subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.accion.set(null);
        this.cargarExistencias();
      },
      error: (err) => this.aviso.error(err, 'No se pudo registrar'),
    });
  }

  /** Inventario → Compras: manda lo que está bajo el mínimo a una orden de compra nueva */
  reabastecer(sucursalId: number | null = this.sucursalId): void {
    if (!sucursalId) return;
    const lineas = this.existencias()
      .filter((e) => e.en_alerta && e.sucursal_id === sucursalId)
      .map((e) => ({
        insumo_id: e.insumo_id,
        producto_id: e.producto_id,
        unidad: e.unidad,
        // pedimos lo necesario para llegar al doble del mínimo
        faltante: Math.max(Number(e.stock_minimo) * 2 - Number(e.stock_actual), 1),
      }));
    sessionStorage.setItem('ichi_reabastecer', JSON.stringify({ sucursal_id: sucursalId, lineas }));
    this.router.navigate(['/admin/compras']);
  }

  // ---------- Insumos ----------
  nuevoInsumo(): void {
    this.editandoInsumo = null;
    this.formInsumo.reset({ unidad: 'g', clase_abc: 'B', stock_minimo: 0, activo: 1 });
    this.modalInsumo.set(true);
  }

  editarInsumo(i: any): void {
    this.editandoInsumo = i.id;
    this.formInsumo.reset(i);
    this.modalInsumo.set(true);
  }

  guardarInsumo(): void {
    if (this.formInsumo.invalid) {
      this.formInsumo.markAllAsTouched();
      return;
    }
    const datos = this.formInsumo.getRawValue();
    const peticion = this.editandoInsumo ? this.api.modificarInsumo(this.editandoInsumo, datos) : this.api.agregarInsumo(datos);
    peticion.subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.modalInsumo.set(false);
        this.cargarInsumos();
      },
      error: (err) => this.aviso.error(err, 'No se pudo guardar el insumo'),
    });
  }

  estadoInsumo(i: any): void {
    const peticion = i.activo ? this.api.eliminarInsumo(i.id) : this.api.modificarInsumo(i.id, { ...i, activo: 1 });
    peticion.subscribe({
      next: () => { this.aviso.exito(i.activo ? 'Insumo desactivado' : 'Insumo activado'); this.cargarInsumos(); },
      error: (err) => this.aviso.error(err),
    });
  }

  colorTipo(tipo: string): string {
    if (['VENTA', 'MERMA', 'TRASPASO_SALIDA'].includes(tipo)) return 'bg-shu/10 text-shu';
    if (tipo === 'AJUSTE') return 'bg-amber-100 text-amber-700';
    return 'bg-matcha/10 text-matcha';
  }

  colorClase(c: string): string {
    return { A: 'bg-sumi text-white', B: 'bg-kraft text-white', C: 'bg-sumi-200 text-sumi-700' }[c] || 'bg-sumi-100';
  }
}
