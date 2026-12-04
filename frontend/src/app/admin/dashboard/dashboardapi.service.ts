import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

@Injectable({
  providedIn: 'root',
})
export class DashboardapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  getDashboard(sucursalId: number | null): Observable<any> {
    return this.http.get<any>(`${this.api}/dashboard/${sucursalId ? '?sucursal_id=' + sucursalId : ''}`);
  }

  getReportes(desde: string, hasta: string, sucursalId: number | null): Observable<any> {
    let url = `${this.api}/dashboard/reportes?desde=${desde}&hasta=${hasta}`;
    if (sucursalId) url += `&sucursal_id=${sucursalId}`;
    return this.http.get<any>(url);
  }

  /** Descarga el reporte ejecutivo como archivo (formato: 'excel' o 'pdf') */
  descargarReporte(formato: 'excel' | 'pdf', desde: string, hasta: string, sucursalId: number | null): Observable<Blob> {
    let url = `${this.api}/dashboard/reportes/${formato}?desde=${desde}&hasta=${hasta}&ngsw-bypass=true`;
    if (sucursalId) url += `&sucursal_id=${sucursalId}`;
    return this.http.get(url, { responseType: 'blob' });
  }

  getSucursales(): Observable<any> {
    return this.http.get<any>(`${this.api}/sucursales/`);
  }
}
