import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { SucursalAdmin } from './sucursal';

@Injectable({
  providedIn: 'root',
})
export class SucursalesapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  getSucursales(): Observable<any> {
    return this.http.get<any>(`${this.api}/sucursales/`);
  }

  agregarSucursal(datos: SucursalAdmin): Observable<any> {
    return this.http.post<any>(`${this.api}/sucursales/`, datos);
  }

  modificarSucursal(id: number, datos: SucursalAdmin): Observable<any> {
    return this.http.put<any>(`${this.api}/sucursales/${id}`, datos);
  }

  eliminarSucursal(id: number): Observable<any> {
    return this.http.delete<any>(`${this.api}/sucursales/${id}`);
  }
}
