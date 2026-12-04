import { Component, OnDestroy, OnInit, inject, signal } from '@angular/core';
import { CurrencyPipe, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';

import { AvisoService } from '../../compartido/aviso.service';
import { Modal } from '../../compartido/modal/modal';
import { SesionService } from '../../compartido/sesion.service';
import { TiempoRealService } from '../../compartido/tiempo-real.service';
import { ESTADOS } from '../../tienda/modelos';
import { PedidosapiService } from './pedidosapi.service';

@Component({
  selector: 'app-barra',
  imports: [CurrencyPipe, DatePipe, FormsModule, Modal],
  templateUrl: './barra.html',
})
export class Barra implements OnInit, OnDestroy {
  private api = inject(PedidosapiService);
  private aviso = inject(AvisoService);
  private tiempoReal = inject(TiempoRealService);
  sesion = inject(SesionService);

  ESTADOS = ESTADOS;
  columnas = [
    { estado: 'PENDIENTE', titulo: 'Recibidos', color: 'bg-amber-500' },
    { estado: 'EN_PREPARACION', titulo: 'En preparación', color: 'bg-sumi-700' },
    { estado: 'LISTO', titulo: 'Listos', color: 'bg-matcha' },
    { estado: 'EN_CAMINO', titulo: 'En camino', color: 'bg-sky-600' },
  ];

  vista = signal<'tablero' | 'lista'>('tablero');
  tablero = signal<any>({ PENDIENTE: [], EN_PREPARACION: [], LISTO: [], EN_CAMINO: [] });
  total = signal(0);
  pedidos = signal<any[]>([]);
  sucursales = signal<any[]>([]);
  ticket = signal<any | null>(null);
  actualizado = signal<Date | null>(null);
  ocupado = signal<number | null>(null);

  sucursalId: number | null = null;
  estadoFiltro = '';
  verPasos: Record<number, boolean> = {};
  private intervalo: ReturnType<typeof setInterval> | undefined;
  private cerrarTiempoReal: () => void = () => {};
  private primerAviso = true;

  ngOnInit(): void {
    // Admin elige sucursal; Gerente y Barista ven la suya
    this.sucursalId = this.sesion.sucursalFiltro() ?? 1;
    if (this.sesion.esAdmin()) {
      this.api.getSucursales().subscribe({ next: (r) => this.sucursales.set(r.sucursales) });
    }
    this.cargar();
    // Tiempo real: un pedido nuevo de la tienda o un cambio en otra caja aparece al instante
    this.cerrarTiempoReal = this.tiempoReal.escucharPedidos(
      { sucursal_id: this.sesion.sucursalFiltro() },
      () => {
        if (this.primerAviso) { this.primerAviso = false; return; }   // el primero es la foto inicial
        this.cargar();
      },
    );
    // Respaldo cada 60 s (además el contador de minutos se refresca)
    this.intervalo = setInterval(() => this.cargar(), 60000);
  }

  ngOnDestroy(): void {
    clearInterval(this.intervalo);
    this.cerrarTiempoReal();
  }

  cargar(): void {
    if (this.vista() === 'tablero') {
      this.api.getBarra(this.sucursalId).subscribe({
        next: (r) => {
          this.tablero.set(r.columnas);
          this.total.set(r.total);
          this.actualizado.set(new Date());
        },
        error: (err) => this.aviso.error(err, 'No se pudo cargar la barra'),
      });
    } else {
      this.api.getPedidos(this.sucursalId, this.estadoFiltro).subscribe({
        next: (r) => {
          this.pedidos.set(r.pedidos);
          this.actualizado.set(new Date());
        },
        error: (err) => this.aviso.error(err),
      });
    }
  }

  cambiarVista(v: 'tablero' | 'lista'): void {
    this.vista.set(v);
    this.cargar();
  }

  avanzar(p: any): void {
    this.ocupado.set(p.id);
    this.api.avanzarPedido(p.id, this.sesion.usuario()!.id).subscribe({
      next: (r) => {
        this.aviso.exito(`${p.folio}: ${ESTADOS[r.estado]}`);
        this.ocupado.set(null);
        this.cargar();
      },
      error: (err) => {
        this.ocupado.set(null);
        this.aviso.error(err, 'No se pudo avanzar el pedido');
      },
    });
  }

  verTicket(id: number): void {
    this.api.getPedido(id).subscribe({ next: (r) => this.ticket.set(r.pedido) });
  }

  /** Solo el Admin puede cancelar desde aquí */
  cancelar(p: any): void {
    const motivo = prompt(`Motivo para cancelar ${p.folio}:`, 'El cliente no pasó a recoger');
    if (motivo === null) return;
    this.api.cancelarPedido(p.id, this.sesion.usuario()!.id, motivo).subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.ticket.set(null);
        this.cargar();
      },
      error: (err) => this.aviso.error(err, 'No se pudo cancelar'),
    });
  }

  urgencia(minutos: number): string {
    if (minutos >= 20) return 'text-shu';
    if (minutos >= 10) return 'text-amber-600';
    return 'text-matcha';
  }
}
