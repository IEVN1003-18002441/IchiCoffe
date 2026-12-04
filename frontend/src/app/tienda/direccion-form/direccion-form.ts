import { Component, OnInit, inject, input, output, signal } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';

import { AvisoService } from '../../compartido/aviso.service';
import { GeocodificarService } from '../../compartido/geocodificar.service';
import { Mapa, PuntoMapa } from '../../compartido/mapa/mapa';
import { SesionService } from '../../compartido/sesion.service';
import { SucursalService } from '../../compartido/sucursal.service';
import { Direccion } from '../modelos';
import { TiendaapiService } from '../tiendaapi.service';

/**
 * Formulario de dirección con mapa. Lo usan el checkout y "Mis direcciones".
 * El punto del mapa es obligatorio: con él se calcula la distancia y el costo de envío.
 */
@Component({
  selector: 'app-direccion-form',
  imports: [ReactiveFormsModule, Mapa],
  template: `
    <form [formGroup]="form" (ngSubmit)="guardar()" class="space-y-4">
      <div>
        <label class="etiqueta">1. Marca tu puerta en el mapa *</label>
        <app-mapa [latitud]="punto()?.latitud ?? null" [longitud]="punto()?.longitud ?? null"
                  [sucursales]="suc.sucursales()" (cambio)="alMoverPunto($event)" />
        @if (intento() && !punto()) { <p class="mt-1 text-sm text-fg-danger">Marca el punto en el mapa para calcular tu envío.</p> }
        <p class="mt-1 text-xs text-body-subtle">Los círculos punteados son la zona de entrega de cada sucursal.</p>
      </div>
      <p class="etiqueta !mb-0">2. Datos para el repartidor</p>
      @if (buscando()) {
        <p class="flex items-center gap-2 rounded-base bg-neutral-secondary-medium px-3 py-2 text-sm text-body">
          <svg class="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9" stroke="currentColor" stroke-opacity=".25" stroke-width="3"/><path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
          Buscando la dirección del punto…
        </p>
      } @else if (autollenado()) {
        <p class="rounded-base border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900">
          Llenamos los datos con la dirección del mapa.
          <strong>{{ sinNumero() ? 'Escribe tu número exterior' : 'Revisa que el número de tu casa sea correcto' }}</strong>
          y corrige lo que haga falta.
        </p>
      }
      <div class="grid gap-3 sm:grid-cols-2">
        <div>
          <label class="mb-1 block text-xs text-body">Nombre de la dirección *</label>
          <input formControlName="alias" class="campo" placeholder="Casa, Oficina…" />
        </div>
        <div>
          <label class="mb-1 block text-xs text-body">Código postal *</label>
          <input formControlName="codigo_postal" class="campo" maxlength="5" inputmode="numeric" placeholder="37000" />
        </div>
        <div class="sm:col-span-2">
          <label class="mb-1 block text-xs text-body">Calle y número *</label>
          <input formControlName="calle" class="campo" placeholder="Calle Madero 615"
                 [class.!border-amber-400]="sinNumero()" />
        </div>
        <div>
          <label class="mb-1 block text-xs text-body">Colonia *</label>
          <input formControlName="colonia" class="campo" placeholder="Zona Centro" />
        </div>
        <div>
          <label class="mb-1 block text-xs text-body">Referencias</label>
          <input formControlName="referencias" class="campo" placeholder="Portón negro, depto 4" />
        </div>
      </div>
      <label class="flex items-center gap-2 text-sm text-heading">
        <input type="checkbox" formControlName="es_principal" class="h-4 w-4 rounded-xs border-default-medium text-brand focus:ring-brand-soft" />
        Usar como dirección principal
      </label>
      <div class="flex justify-end gap-2 border-t border-default pt-4">
        <button type="button" class="btn-secundario" (click)="cancelar.emit()">Cancelar</button>
        <button type="submit" class="btn-primario" [disabled]="guardando()">Guardar dirección</button>
      </div>
    </form>
  `,
})
export class DireccionForm implements OnInit {
  private api = inject(TiendaapiService);
  private fb = inject(FormBuilder);
  private aviso = inject(AvisoService);
  private sesion = inject(SesionService);
  private geo = inject(GeocodificarService);
  suc = inject(SucursalService);

  direccion = input<Direccion | null>(null);        // null = nueva
  principal = input(false);
  guardada = output<number>();
  cancelar = output<void>();

  punto = signal<PuntoMapa | null>(null);
  intento = signal(false);
  guardando = signal(false);
  buscando = signal(false);       // consultando la dirección del punto
  autollenado = signal(false);    // los campos se llenaron solos desde el mapa
  sinNumero = signal(false);      // OpenStreetMap no conoce el número de esa casa
  private consulta = 0;           // si el cliente mueve el pin rápido, solo vale la última respuesta

  form: FormGroup = this.fb.group({
    alias: ['Casa', Validators.required],
    calle: ['', Validators.required],
    colonia: ['', Validators.required],
    codigo_postal: ['', [Validators.required, Validators.pattern(/^\d{5}$/)]],
    referencias: [''],
    es_principal: [false],
  });

  ngOnInit(): void {
    this.suc.cargar();
    const d = this.direccion();
    if (d) {
      this.form.patchValue({ ...d, es_principal: !!d.es_principal });
      if (d.latitud && d.longitud) this.punto.set({ latitud: d.latitud, longitud: d.longitud });
    } else {
      this.form.patchValue({ es_principal: this.principal() });
    }
  }

  /** Al poner o mover el marcador: guardamos el punto y llenamos calle, colonia y CP solos.
   *  Los campos siguen editables por si el número de casa no coincide. */
  alMoverPunto(p: PuntoMapa): void {
    this.punto.set(p);
    const yo = ++this.consulta;
    this.buscando.set(true);
    this.geo.direccionDe(p.latitud, p.longitud).subscribe((d) => {
      if (yo !== this.consulta) return;
      this.buscando.set(false);
      if (!d) {
        this.autollenado.set(false);
        return;
      }
      const cambios: Record<string, string> = {};
      if (d.calle) cambios['calle'] = d.calle;
      if (d.colonia) cambios['colonia'] = d.colonia;
      if (d.codigo_postal) cambios['codigo_postal'] = d.codigo_postal;
      this.form.patchValue(cambios);
      this.sinNumero.set(!d.numero);
      this.autollenado.set(true);
    });
  }

  guardar(): void {
    this.intento.set(true);
    if (this.form.invalid || !this.punto()) {
      this.form.markAllAsTouched();
      return;
    }
    const datos = { ...this.form.getRawValue(), ...this.punto(), usuario_id: this.sesion.usuario()!.id };
    const id = this.direccion()?.id;
    const peticion = id ? this.api.modificarDireccion(id, datos) : this.api.agregarDireccion(datos);
    this.guardando.set(true);
    peticion.subscribe({
      next: (r) => {
        this.guardando.set(false);
        this.aviso.exito(r.mensaje);
        this.guardada.emit(id ?? r.id);
      },
      error: (err) => {
        this.guardando.set(false);
        this.aviso.error(err, 'No se pudo guardar la dirección');
      },
    });
  }
}
