import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of } from 'rxjs';

export interface DireccionAproximada {
  calle: string;          // "Calle Madero 615" (si OpenStreetMap conoce el número)
  numero: string;         // '' si no lo encontró: el cliente lo escribe
  colonia: string;
  codigo_postal: string;
  texto: string;          // dirección completa, para mostrarla
}

/**
 * "Geocodificación inversa": de un punto del mapa (lat, lng) a una dirección escrita.
 * Usa Nominatim, el buscador gratuito de OpenStreetMap (el mismo mapa que ya usamos).
 */
@Injectable({ providedIn: 'root' })
export class GeocodificarService {
  private http = inject(HttpClient);
  private url = 'https://nominatim.openstreetmap.org/reverse';

  direccionDe(latitud: number, longitud: number): Observable<DireccionAproximada | null> {
    const params = { format: 'jsonv2', lat: latitud, lon: longitud, addressdetails: 1, 'accept-language': 'es', zoom: 18 };
    return this.http.get<any>(this.url, { params }).pipe(
      map((r) => {
        const a = r?.address;
        if (!a) return null;
        const calle = a.road || a.pedestrian || a.footway || a.street || '';
        const numero = a.house_number || '';
        const cp = (a.postcode || '').replace(/\D/g, '').slice(0, 5);
        return {
          calle: [calle, numero].filter(Boolean).join(' '),
          numero,
          colonia: a.suburb || a.neighbourhood || a.quarter || a.residential || a.city_district || a.hamlet || '',
          codigo_postal: cp.length === 5 ? cp : '',
          texto: r.display_name || '',
        };
      }),
      catchError(() => of(null)),          // sin internet o sin respuesta: el cliente escribe a mano
    );
  }
}
