import { Component, OnInit, computed, effect, inject, signal } from '@angular/core';
import { CurrencyPipe } from '@angular/common';
import { FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { AvisoService } from '../../compartido/aviso.service';
import { CarritoService } from '../../compartido/carrito.service';
import { ImagenPipe } from '../../compartido/imagen.pipe';
import { Modal } from '../../compartido/modal/modal';
import { RedService } from '../../compartido/red.service';
import { SesionService } from '../../compartido/sesion.service';
import { SucursalService } from '../../compartido/sucursal.service';
import { DireccionForm } from '../direccion-form/direccion-form';
import { CotizacionEnvio, Direccion } from '../modelos';
import { TiendaapiService } from '../tiendaapi.service';

/**
 * Checkout en UNA página: 1. tu pedido · 2. entrega · 3. pago, y el resumen fijo a la derecha.
 * Reglas:
 *  - Recoger: el cliente elige la sucursal (solo las abiertas).
 *  - Domicilio: el servidor elige la sucursal más cercana con cobertura y cobra por distancia.
 *  - Antes de pagar se revisa que la sucursal que lo prepara tenga todo lo del carrito.
 */
@Component({
  selector: 'app-carrito',
  imports: [CurrencyPipe, FormsModule, ReactiveFormsModule, RouterLink, ImagenPipe, Modal, DireccionForm],
  templateUrl: './carrito.html',
})
export class Carrito implements OnInit {
  private api = inject(TiendaapiService);
  private fb = inject(FormBuilder);
  private aviso = inject(AvisoService);
  carrito = inject(CarritoService);
  sesion = inject(SesionService);
  suc = inject(SucursalService);
  red = inject(RedService);

  tipoEntrega = signal<'PICKUP' | 'DOMICILIO'>('PICKUP');
  sucursalId = signal<number | null>(null);
  direccionId = signal<number | null>(null);
  metodoPago = signal<'TARJETA_SIMULADA' | 'PAGO_EN_SUCURSAL'>('TARJETA_SIMULADA');
  notas = '';

  direcciones = signal<Direccion[]>([]);
  cotizacion = signal<CotizacionEnvio | null>(null);
  sinCobertura = signal<string | null>(null);
  calculando = signal(false);
  disponibles = signal<Record<number, number>>({});   // producto_id → lo que hay en la sucursal que prepara
  modalDireccion = signal(false);
  enviando = signal(false);
  confirmado = signal<{ folio: string; total: number; sucursal: string; minutos: number } | null>(null);

  // PWA: misma clave en cada reintento, así Flask no duplica el pedido si se cae la conexión
  private claveIdempotencia = crypto.randomUUID();

  formTarjeta: FormGroup = this.fb.group({
    numero: ['4242 4242 4242 4242', [Validators.required, Validators.pattern(/^[\d ]{16,19}$/)]],
    titular: ['', Validators.required],
    vencimiento: ['12/30', [Validators.required, Validators.pattern(/^(0[1-9]|1[0-2])\/\d{2}$/)]],
    cvv: ['123', [Validators.required, Validators.pattern(/^\d{3}$/)]],
  });

  /** Sucursal que preparará el pedido */
  sucursalDestino = computed(() =>
    this.tipoEntrega() === 'PICKUP' ? this.sucursalId() : (this.cotizacion()?.sucursal_id ?? null),
  );
  envio = computed(() => (this.tipoEntrega() === 'DOMICILIO' ? (this.cotizacion()?.costo_envio ?? 0) : 0));
  total = computed(() => this.carrito.subtotal() + this.envio());
  /** Productos del carrito que no alcanzan en la sucursal que lo prepara */
  faltantes = computed(() => {
    const d = this.disponibles();
    if (!this.sucursalDestino() || !Object.keys(d).length) return [];
    return this.carrito.items().filter((i) => (d[i.producto_id] ?? 0) < i.cantidad);
  });
  /** Qué le falta al cliente para poder pagar (se muestra en el botón) */
  pendiente = computed(() => {
    if (!this.carrito.items().length) return 'Tu carrito está vacío';
    if (!this.sesion.esCliente()) return 'Inicia sesión para pagar';
    if (this.tipoEntrega() === 'PICKUP' && !this.sucursalId()) return 'Elige dónde recoges';
    if (this.tipoEntrega() === 'DOMICILIO' && !this.cotizacion()) return 'Elige una dirección con cobertura';
    if (this.faltantes().length) return 'Hay productos agotados';
    return '';
  });

  constructor() {
    // Cada vez que cambia la sucursal que prepara, se revisa qué hay disponible ahí
    effect(() => {
      const destino = this.sucursalDestino();
      if (!destino) return;
      this.api.getProductos(destino).subscribe({
        next: (r) => this.disponibles.set(Object.fromEntries(r.productos.map((p: any) => [p.id, p.disponibles]))),
      });
    });
  }

  ngOnInit(): void {
    this.suc.cargar();
    const elegida = this.suc.elegida();
    this.sucursalId.set(elegida?.abierta_ahora ? elegida.id : null);
    const u = this.sesion.usuario();
    if (u?.rol === 'Cliente') {
      this.formTarjeta.patchValue({ titular: `${u.nombre} ${u.apellidos}` });
      this.cargarDirecciones();
    }
  }

  cargarDirecciones(elegir?: number): void {
    this.api.getDirecciones(this.sesion.usuario()!.id).subscribe({
      next: (r) => {
        this.direcciones.set(r.direcciones);
        const id = elegir ?? this.direccionId() ?? (r.direcciones.find((d: Direccion) => d.es_principal) || r.direcciones[0])?.id;
        if (id && this.tipoEntrega() === 'DOMICILIO') this.elegirDireccion(id);
        else if (id) this.direccionId.set(id);
      },
    });
  }

  cambiarEntrega(tipo: 'PICKUP' | 'DOMICILIO'): void {
    this.tipoEntrega.set(tipo);
    if (tipo === 'DOMICILIO') {
      this.metodoPago.set('TARJETA_SIMULADA');            // pagar en sucursal solo aplica al recoger
      if (this.direccionId()) this.elegirDireccion(this.direccionId()!);
    }
  }

  elegirSucursal(id: number): void {
    this.sucursalId.set(id);
    this.suc.elegir(id);                                    // también actualiza el menú
  }

  /** Al elegir dirección se pide a Flask qué sucursal la atiende y cuánto cuesta */
  elegirDireccion(id: number): void {
    this.direccionId.set(id);
    this.cotizacion.set(null);
    this.sinCobertura.set(null);
    this.calculando.set(true);
    this.api.cotizarEnvio(id).subscribe({
      next: (r) => {
        this.calculando.set(false);
        if (r.envio) this.cotizacion.set(r.envio);
        else this.sinCobertura.set(r.mensaje);
      },
      error: (err) => {
        this.calculando.set(false);
        this.aviso.error(err, 'No se pudo calcular el envío');
      },
    });
  }

  direccionGuardada(id: number): void {
    this.modalDireccion.set(false);
    this.cargarDirecciones(id);
  }

  pagar(): void {
    if (this.pendiente()) {
      this.aviso.error(null, this.pendiente());
      return;
    }
    if (this.metodoPago() === 'TARJETA_SIMULADA' && this.formTarjeta.invalid) {
      this.formTarjeta.markAllAsTouched();
      this.aviso.error(null, 'Revisa los datos de la tarjeta');
      return;
    }
    const pedido = {
      cliente_id: this.sesion.usuario()!.id,
      sucursal_id: this.tipoEntrega() === 'PICKUP' ? this.sucursalId() : null,
      tipo_entrega: this.tipoEntrega(),
      direccion_id: this.tipoEntrega() === 'DOMICILIO' ? this.direccionId() : null,
      metodo_pago: this.metodoPago(),
      tarjeta: this.metodoPago() === 'TARJETA_SIMULADA' ? this.formTarjeta.getRawValue() : null,
      notas: this.notas,
      clave_idempotencia: this.claveIdempotencia,
      items: this.carrito.items().map((i) => ({ producto_id: i.producto_id, cantidad: i.cantidad })),
    };
    this.enviando.set(true);
    this.api.crearPedido(pedido).subscribe({
      next: (r) => {
        this.confirmado.set({
          folio: r.folio,
          total: Number(r.total ?? this.total()),
          sucursal: r.sucursal,
          minutos: this.tipoEntrega() === 'DOMICILIO' ? (this.cotizacion()?.minutos ?? 30) : 15,
        });
        this.carrito.vaciar();
        this.claveIdempotencia = crypto.randomUUID();
        this.enviando.set(false);
        window.scrollTo({ top: 0, behavior: 'smooth' });
      },
      error: (err) => {
        this.enviando.set(false);
        this.aviso.error(err, 'No se pudo completar el pedido');
      },
    });
  }
}
