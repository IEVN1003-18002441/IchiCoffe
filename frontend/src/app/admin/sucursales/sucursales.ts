import { Component, OnInit, inject, signal } from '@angular/core';
import { CurrencyPipe } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';

import { AvisoService } from '../../compartido/aviso.service';
import { GeocodificarService } from '../../compartido/geocodificar.service';
import { Mapa, PuntoMapa } from '../../compartido/mapa/mapa';
import { Modal } from '../../compartido/modal/modal';
import { SucursalAdmin } from './sucursal';
import { SucursalesapiService } from './sucursalesapi.service';

@Component({
  selector: 'app-sucursales',
  imports: [CurrencyPipe, ReactiveFormsModule, Modal, Mapa],
  templateUrl: './sucursales.html',
})
export class Sucursales implements OnInit {
  private api = inject(SucursalesapiService);
  private fb = inject(FormBuilder);
  private aviso = inject(AvisoService);
  private geo = inject(GeocodificarService);

  dataSource = signal<SucursalAdmin[]>([]);
  modal = signal(false);
  editandoId: number | null = null;

  formulario: FormGroup = this.fb.group({
    nombre: ['', Validators.required],
    direccion: ['', Validators.required],
    codigo_postal: ['', [Validators.required, Validators.pattern(/^\d{5}$/)]],
    telefono: ['', [Validators.required, Validators.pattern(/^\d{10}$/)]],
    hora_apertura: ['07:00', Validators.required],
    hora_cierre: ['21:00', Validators.required],
    latitud: [null, Validators.required],          // se llenan al marcar el mapa
    longitud: [null, Validators.required],
    costo_envio: [25, [Validators.required, Validators.min(0)]],   // tarifa base
    costo_km: [7, [Validators.required, Validators.min(0)]],
    radio_km: [27, [Validators.required, Validators.min(0.5)]],
    activo: [1],
  });

  ngOnInit(): void {
    this.cargarSucursales();
  }

  cargarSucursales(): void {
    this.api.getSucursales().subscribe({
      next: (r) => this.dataSource.set(r.sucursales),
      error: (err) => this.aviso.error(err, 'Error al consultar sucursales'),
    });
  }

  nueva(): void {
    this.editandoId = null;
    this.formulario.reset({ nombre: 'Ichi Coffee ', hora_apertura: '07:00', hora_cierre: '21:00', costo_envio: 25, costo_km: 7, radio_km: 6, activo: 1 });
    this.modal.set(true);
  }

  editar(s: SucursalAdmin): void {
    this.editandoId = s.id!;
    this.formulario.reset(s);
    this.modal.set(true);
  }

  /** El admin marca la sucursal en el mapa */
  /** Al marcar el mapa se guardan las coordenadas y se llenan dirección y CP solos (editables). */
  marcar(punto: PuntoMapa): void {
    this.formulario.patchValue(punto);
    this.geo.direccionDe(punto.latitud, punto.longitud).subscribe((d) => {
      if (!d) return;
      const direccion = [d.calle, d.colonia].filter(Boolean).join(', ');
      this.formulario.patchValue({
        ...(direccion ? { direccion } : {}),
        ...(d.codigo_postal ? { codigo_postal: d.codigo_postal } : {}),
      });
    });
  }

  /** Ejemplo para explicar la tarifa en el modal */
  ejemploEnvio(km: number): number {
    const f = this.formulario.value;
    return Math.ceil(Number(f.costo_envio || 0) + Number(f.costo_km || 0) * km);
  }

  guardar(): void {
    if (this.formulario.get('latitud')!.invalid) {
      this.aviso.error(null, 'Marca la ubicación de la sucursal en el mapa');
      return;
    }
    if (this.formulario.invalid) {
      this.formulario.markAllAsTouched();
      return;
    }
    const datos = this.formulario.getRawValue();
    if (datos.hora_cierre <= datos.hora_apertura) {
      this.aviso.error(null, 'La hora de cierre debe ser después de la apertura');
      return;
    }
    const peticion = this.editandoId ? this.api.modificarSucursal(this.editandoId, datos) : this.api.agregarSucursal(datos);
    peticion.subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.modal.set(false);
        this.cargarSucursales();
      },
      error: (err) => this.aviso.error(err, 'No se pudo guardar la sucursal'),
    });
  }

  cambiarEstado(s: SucursalAdmin): void {
    if (s.activo) {
      if (!confirm(`¿Desactivar ${s.nombre}? Dejará de aparecer en la tienda.`)) return;
      this.api.eliminarSucursal(s.id!).subscribe({
        next: (r) => { this.aviso.exito(r.mensaje); this.cargarSucursales(); },
        error: (err) => this.aviso.error(err),
      });
    } else {
      this.api.modificarSucursal(s.id!, { ...s, activo: 1 }).subscribe({
        next: () => { this.aviso.exito('Sucursal reactivada'); this.cargarSucursales(); },
        error: (err) => this.aviso.error(err),
      });
    }
  }
}
