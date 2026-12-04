import { Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { CurrencyPipe, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';

import { AvisoService } from '../../compartido/aviso.service';
import { CarritoService } from '../../compartido/carrito.service';
import { ImagenPipe } from '../../compartido/imagen.pipe';
import { Modal } from '../../compartido/modal/modal';
import { SesionService } from '../../compartido/sesion.service';
import { SucursalService } from '../../compartido/sucursal.service';
import { CambioPedido, TiempoRealService } from '../../compartido/tiempo-real.service';
import { DireccionForm } from '../direccion-form/direccion-form';
import { DetallePedido, Direccion, ESTADOS, Pedido } from '../modelos';
import { TiendaapiService } from '../tiendaapi.service';

@Component({
  selector: 'app-mi-cuenta',
  imports: [CurrencyPipe, DatePipe, FormsModule, RouterLink, ImagenPipe, Modal, DireccionForm],
  templateUrl: './mi-cuenta.html',
})
export class MiCuenta implements OnInit, OnDestroy {
  private api = inject(TiendaapiService);
  private ruta = inject(ActivatedRoute);
  private suc = inject(SucursalService);
  private aviso = inject(AvisoService);
  private carrito = inject(CarritoService);
  private router = inject(Router);
  private tiempoReal = inject(TiempoRealService);
  sesion = inject(SesionService);

  ESTADOS = ESTADOS;
  pestana = signal<'pedidos' | 'direcciones'>('pedidos');
  pedidos = signal<Pedido[]>([]);
  direcciones = signal<Direccion[]>([]);
  cargando = signal(true);
  abierto = signal<number | null>(null);         // pedido desplegado en el historial

  activos = computed(() => this.pedidos().filter((p) => !['ENTREGADO', 'CANCELADO'].includes(p.estado)));
  historial = computed(() => this.pedidos().filter((p) => ['ENTREGADO', 'CANCELADO'].includes(p.estado)));

  // Modal de dirección (el formulario con mapa es el componente app-direccion-form)
  modalDireccion = signal(false);
  editando = signal<Direccion | null>(null);

  // Modal de reseña
  resenando = signal<{ pedido: Pedido; item: DetallePedido } | null>(null);
  calificacion = 5;
  comentario = '';

  private intervalo: ReturnType<typeof setInterval> | undefined;
  private cerrarTiempoReal: () => void = () => {};
  private estadosPrevios = new Map<number, string>();   // para avisar "tu pedido ya está listo"

  ngOnInit(): void {
    if (this.ruta.snapshot.queryParamMap.get('seccion') === 'direcciones') this.pestana.set('direcciones');
    this.cargarPedidos();
    this.cargarDirecciones();
    // Tiempo real: en cuanto la barra cambia el estado, se actualiza aquí sin F5
    this.cerrarTiempoReal = this.tiempoReal.escucharPedidos(
      { cliente_id: this.sesion.usuario()!.id },
      (lista) => this.alCambiarPedidos(lista),
    );
    // Respaldo por si la conexión en tiempo real no está disponible
    this.intervalo = setInterval(() => {
      if (this.activos().length) this.cargarPedidos();
    }, 60000);
  }

  ngOnDestroy(): void {
    clearInterval(this.intervalo);
    this.cerrarTiempoReal();
  }

  /** Llega cada vez que Flask detecta un cambio en mis pedidos */
  private alCambiarPedidos(lista: CambioPedido[]): void {
    const primeraVez = this.estadosPrevios.size === 0;
    let hayCambio = false;
    for (const p of lista) {
      const antes = this.estadosPrevios.get(p.id);
      if (antes !== p.estado) {
        hayCambio = true;
        if (!primeraVez && antes) this.aviso.exito(`Tu pedido ${p.folio} ahora está: ${ESTADOS[p.estado]}`);
      }
      this.estadosPrevios.set(p.id, p.estado);
    }
    if (hayCambio && !primeraVez) this.cargarPedidos();
  }

  cargarPedidos(): void {
    this.api.getMisPedidos(this.sesion.usuario()!.id).subscribe({
      next: (r) => {
        this.pedidos.set(r.pedidos);
        this.cargando.set(false);
      },
      error: (err) => {
        this.cargando.set(false);
        this.aviso.error(err, 'No se pudieron cargar tus pedidos');
      },
    });
  }

  cargarDirecciones(): void {
    this.api.getDirecciones(this.sesion.usuario()!.id).subscribe({
      next: (r) => this.direcciones.set(r.direcciones),
    });
  }

  /** Para la línea de tiempo del pedido activo */
  pasos(p: Pedido): string[] {
    return p.tipo_entrega === 'DOMICILIO'
      ? ['PENDIENTE', 'EN_PREPARACION', 'LISTO', 'EN_CAMINO', 'ENTREGADO']
      : ['PENDIENTE', 'EN_PREPARACION', 'LISTO', 'ENTREGADO'];
  }

  avance(p: Pedido): number {
    return this.pasos(p).indexOf(p.estado);
  }

  cancelar(p: Pedido): void {
    if (!confirm(`¿Cancelar el pedido ${p.folio}?`)) return;
    this.api.cancelarPedido(p.id, this.sesion.usuario()!.id).subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.cargarPedidos();
      },
      error: (err) => this.aviso.error(err, 'No se pudo cancelar'),
    });
  }

  /** "Volver a comprar": pasa los productos del pedido al carrito con el precio de hoy */
  repetir(p: Pedido): void {
    this.api.getProductos(this.suc.elegidaId()).subscribe({
      next: (r) => {
        let agregados = 0;
        for (const d of p.detalle) {
          const producto = r.productos.find((x: any) => x.id === d.producto_id);
          if (producto && producto.disponibles > 0) {
            this.carrito.agregar(producto, d.cantidad);
            agregados++;
          }
        }
        if (agregados) {
          this.aviso.exito('Productos agregados al carrito');
          this.router.navigate(['/carrito']);
        } else {
          this.aviso.error(null, 'Esos productos no están disponibles en tu sucursal');
        }
      },
    });
  }

  // ---------- Reseñas ----------
  abrirResena(pedido: Pedido): void {
    // El detalle del historial no trae "puede_resenar"; lo pedimos al abrir
    this.api.getPedido(pedido.id).subscribe({
      next: (r) => {
        const pendiente = r.pedido.detalle.find((d: DetallePedido) => d.puede_resenar);
        if (!pendiente) {
          this.aviso.exito('Ya calificaste todos los productos de este pedido');
          return;
        }
        this.calificacion = 5;
        this.comentario = '';
        this.resenando.set({ pedido, item: pendiente });
      },
    });
  }

  enviarResena(): void {
    const actual = this.resenando();
    if (!actual) return;
    this.api
      .agregarResena({
        cliente_id: this.sesion.usuario()!.id,
        pedido_id: actual.pedido.id,
        producto_id: actual.item.producto_id,
        calificacion: this.calificacion,
        comentario: this.comentario,
      })
      .subscribe({
        next: (r) => {
          this.aviso.exito(r.mensaje);
          this.resenando.set(null);
          this.abrirResena(actual.pedido);       // si hay otro producto por calificar, sigue con ese
        },
        error: (err) => this.aviso.error(err, 'No se pudo guardar la reseña'),
      });
  }

  // ---------- Direcciones ----------
  nuevaDireccion(): void {
    this.editando.set(null);
    this.modalDireccion.set(true);
  }

  editarDireccion(d: Direccion): void {
    this.editando.set(d);
    this.modalDireccion.set(true);
  }

  direccionGuardada(): void {
    this.modalDireccion.set(false);
    this.cargarDirecciones();
  }

  eliminarDireccion(d: Direccion): void {
    if (!confirm(`¿Eliminar la dirección "${d.alias}"?`)) return;
    this.api.eliminarDireccion(d.id!).subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.cargarDirecciones();
      },
      error: (err) => this.aviso.error(err),
    });
  }

  /** Texto corto de los productos: "2× Latte, 1× Pastel" */
  resumen(p: Pedido): string {
    return p.detalle.map((d) => `${d.cantidad}× ${d.nombre_producto}`).join(', ');
  }

  minutosEstimados(p: Pedido): number {
    return p.tipo_entrega === 'DOMICILIO' ? 20 + Math.ceil((p.distancia_km || 0) * 4) : 15;
  }
}
