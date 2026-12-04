import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

/** Órdenes de compra y proveedores (módulo 8). */
@Injectable({
  providedIn: 'root',
})
export class ComprasapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  getCompras(sucursalId: number | null, estado: string): Observable<any> {
    const p: string[] = [];
    if (sucursalId) p.push('sucursal_id=' + sucursalId);
    if (estado) p.push('estado=' + estado);
    return this.http.get<any>(`${this.api}/compras/?${p.join('&')}`);
  }

  getCompra(id: number): Observable<any> {
    return this.http.get<any>(`${this.api}/compras/${id}`);
  }

  agregarCompra(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/compras/`, datos);
  }

  recibirCompra(id: number, usuarioId: number): Observable<any> {
    return this.http.put<any>(`${this.api}/compras/${id}/recibir`, { usuario_id: usuarioId });
  }

  cancelarCompra(id: number, usuarioId: number): Observable<any> {
    return this.http.put<any>(`${this.api}/compras/${id}/cancelar`, { usuario_id: usuarioId });
  }

  // ---------- Proveedores ----------
  getProveedores(): Observable<any> {
    return this.http.get<any>(`${this.api}/proveedores/`);
  }

  agregarProveedor(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/proveedores/`, datos);
  }

  modificarProveedor(id: number, datos: any): Observable<any> {
    return this.http.put<any>(`${this.api}/proveedores/${id}`, datos);
  }

  eliminarProveedor(id: number): Observable<any> {
    return this.http.delete<any>(`${this.api}/proveedores/${id}`);
  }

  // ---------- Catálogos para las líneas ----------
  getInsumos(): Observable<any> {
    return this.http.get<any>(`${this.api}/insumos/`);
  }

  getProductos(): Observable<any> {
    return this.http.get<any>(`${this.api}/productos/`);
  }

  getSucursales(): Observable<any> {
    return this.http.get<any>(`${this.api}/sucursales/`);
  }
}
