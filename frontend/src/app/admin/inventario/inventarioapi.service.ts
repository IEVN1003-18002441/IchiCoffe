import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

/** Existencias, insumos, Kardex, mermas, ajustes y traspasos (módulo 7). */
@Injectable({
  providedIn: 'root',
})
export class InventarioapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  getExistencias(sucursalId: number | null): Observable<any> {
    return this.http.get<any>(`${this.api}/inventario/${sucursalId ? '?sucursal_id=' + sucursalId : ''}`);
  }

  modificarMinimo(existenciaId: number, stockMinimo: number): Observable<any> {
    return this.http.put<any>(`${this.api}/inventario/${existenciaId}`, { stock_minimo: stockMinimo });
  }

  registrarMerma(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/inventario/merma`, datos);
  }

  registrarAjuste(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/inventario/ajuste`, datos);
  }

  registrarTraspaso(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/inventario/traspaso`, datos);
  }

  getKardex(sucursalId: number | null, tipo: string, desde: string, hasta: string): Observable<any> {
    const p: string[] = [];
    if (sucursalId) p.push('sucursal_id=' + sucursalId);
    if (tipo) p.push('tipo=' + tipo);
    if (desde) p.push('desde=' + desde);
    if (hasta) p.push('hasta=' + hasta);
    return this.http.get<any>(`${this.api}/inventario/kardex?${p.join('&')}`);
  }

  // ---------- Insumos ----------
  getInsumos(): Observable<any> {
    return this.http.get<any>(`${this.api}/insumos/`);
  }

  agregarInsumo(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/insumos/`, datos);
  }

  modificarInsumo(id: number, datos: any): Observable<any> {
    return this.http.put<any>(`${this.api}/insumos/${id}`, datos);
  }

  eliminarInsumo(id: number): Observable<any> {
    return this.http.delete<any>(`${this.api}/insumos/${id}`);
  }

  getSucursales(): Observable<any> {
    return this.http.get<any>(`${this.api}/sucursales/`);
  }
}
