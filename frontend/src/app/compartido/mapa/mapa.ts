import { AfterViewInit, Component, ElementRef, OnDestroy, input, output, viewChild } from '@angular/core';
import * as L from 'leaflet';

export interface PuntoMapa {
  latitud: number;
  longitud: number;
}

/**
 * Mapa para marcar una ubicación (OpenStreetMap + Leaflet).
 * - Cliente: marca la puerta de su casa → con eso se calcula el envío por distancia.
 * - Admin: marca dónde está la sucursal y ve su zona de cobertura.
 * Uso: <app-mapa [latitud]="lat" [longitud]="lng" [sucursales]="lista" (cambio)="guardar($event)" />
 */
@Component({
  selector: 'app-mapa',
  template: `
    <div class="relative">
      <div #contenedor class="w-full overflow-hidden rounded-base border border-default-medium bg-neutral-tertiary" [class]="alto()"></div>
      @if (!soloLectura()) {
      <button type="button" (click)="miUbicacion()"
              class="absolute top-3 right-3 z-[500] inline-flex items-center gap-1.5 rounded-base border border-default-medium bg-neutral-primary-soft px-3 py-2 text-xs font-medium text-heading shadow-sm hover:bg-neutral-secondary-medium">
        <svg class="h-4 w-4 text-fg-brand" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>
        Usar mi ubicación
      </button>
      }
    </div>
    @if (!soloLectura()) {
      <p class="mt-1.5 text-xs text-body-subtle">Toca el mapa o arrastra el pin hasta el punto exacto.</p>
    }
  `,
})
export class Mapa implements AfterViewInit, OnDestroy {
  latitud = input<number | null>(null);
  longitud = input<number | null>(null);
  /** Sucursales a dibujar con su zona de envío (opcional) */
  sucursales = input<{ nombre: string; latitud: number; longitud: number; radio_km?: number }[]>([]);
  /** true = solo muestra las sucursales (página de inicio), no se marca nada */
  soloLectura = input(false);
  alto = input('h-64 sm:h-72');
  cambio = output<PuntoMapa>();

  private contenedor = viewChild.required<ElementRef<HTMLDivElement>>('contenedor');
  private mapa?: L.Map;
  private pin?: L.Marker;
  private static readonly LEON: L.LatLngTuple = [21.1250, -101.6860];

  ngAfterViewInit(): void {
    const inicio: L.LatLngTuple = this.latitud() && this.longitud() ? [this.latitud()!, this.longitud()!] : Mapa.LEON;
    this.mapa = L.map(this.contenedor().nativeElement, { zoomControl: true, attributionControl: true, scrollWheelZoom: !this.soloLectura() }).setView(inicio, this.soloLectura() ? 13 : 14);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '© OpenStreetMap',
    }).addTo(this.mapa);

    // Sucursales: sello rojo y círculo punteado con su cobertura (radio en línea recta ≈ km de calle / 1.3)
    for (const s of this.sucursales()) {
      L.marker([s.latitud, s.longitud], {
        icon: L.divIcon({
          className: '',
          html: '<div class="grid h-9 w-9 place-items-center rounded-full bg-white shadow-md ring-2 ring-shu"><img src="assets/marca/logo.webp" alt="" class="h-7 w-7" /></div>',
          iconSize: [36, 36],
          iconAnchor: [18, 18],
        }),
      }).addTo(this.mapa).bindTooltip(s.nombre.replace('Ichi Coffee ', ''), { permanent: this.soloLectura(), direction: this.soloLectura() ? 'right' : 'top', offset: this.soloLectura() ? [18, 0] : [0, -18] });
      if (s.radio_km) {
        L.circle([s.latitud, s.longitud], {
          radius: (s.radio_km / 1.3) * 1000,
          color: '#D9381E', weight: 1, dashArray: '4 6', fillOpacity: this.soloLectura() ? 0.02 : 0.04,
        }).addTo(this.mapa);
      }
    }

    if (this.latitud() && this.longitud()) {
      this.ponerPin(this.latitud()!, this.longitud()!);
    } else if (this.soloLectura() && this.sucursales().length) {
      // Página de inicio: encuadra todas las sucursales
      this.mapa.fitBounds(L.latLngBounds(this.sucursales().map((s) => [s.latitud, s.longitud] as L.LatLngTuple)), { padding: [60, 60] });
    }
    if (!this.soloLectura()) {
      this.mapa.on('click', (e: L.LeafletMouseEvent) => this.ponerPin(e.latlng.lat, e.latlng.lng, true));
    }
    // Dentro de un modal el tamaño cambia al abrir: se recalcula
    setTimeout(() => this.mapa?.invalidateSize(), 250);
  }

  miUbicacion(): void {
    navigator.geolocation?.getCurrentPosition(
      (pos) => {
        this.ponerPin(pos.coords.latitude, pos.coords.longitude, true);
        this.mapa?.setView([pos.coords.latitude, pos.coords.longitude], 16);
      },
      () => alert('No pudimos obtener tu ubicación. Marca el punto en el mapa.'),
    );
  }

  private ponerPin(lat: number, lng: number, avisar = false): void {
    if (!this.mapa) return;
    if (!this.pin) {
      this.pin = L.marker([lat, lng], {
        draggable: true,
        icon: L.divIcon({
          className: '',
          html: '<div class="h-8 w-8 -translate-y-1/2 rotate-45 rounded-full rounded-br-none bg-sumi shadow-lg ring-4 ring-white"><div class="m-2.5 h-3 w-3 rounded-full bg-kraft"></div></div>',
          iconSize: [32, 32],
          iconAnchor: [16, 24],
        }),
      }).addTo(this.mapa);
      this.pin.on('dragend', () => {
        const p = this.pin!.getLatLng();
        this.cambio.emit({ latitud: +p.lat.toFixed(6), longitud: +p.lng.toFixed(6) });
      });
    } else {
      this.pin.setLatLng([lat, lng]);
    }
    if (avisar) {
      this.cambio.emit({ latitud: +lat.toFixed(6), longitud: +lng.toFixed(6) });
    }
  }

  ngOnDestroy(): void {
    this.mapa?.remove();
  }
}
