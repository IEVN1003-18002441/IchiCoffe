import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

@Injectable({
  providedIn: 'root',
})
export class PedidosapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  getBarra(sucursalId: number | null): Observable<any> {
    return this.http.get<any>(`${this.api}/pedidos/barra${sucursalId ? '?sucursal_id=' + sucursalId : ''}`);
  }

  getPedidos(sucursalId: number | null, estado: string): Observable<any> {
    const params: string[] = [];
    if (sucursalId) params.push('sucursal_id=' + sucursalId);
    if (estado) params.push('estado=' + estado);
    return this.http.get<any>(`${this.api}/pedidos/?${params.join('&')}`);
  }

  getPedido(id: number): Observable<any> {
    return this.http.get<any>(`${this.api}/pedidos/${id}`);
  }

  avanzarPedido(id: number, usuarioId: number): Observable<any> {
    return this.http.put<any>(`${this.api}/pedidos/${id}/avanzar`, { usuario_id: usuarioId });
  }

  cancelarPedido(id: number, usuarioId: number, motivo: string): Observable<any> {
    return this.http.put<any>(`${this.api}/pedidos/${id}/cancelar`, { usuario_id: usuarioId, motivo });
  }

  getSucursales(): Observable<any> {
    return this.http.get<any>(`${this.api}/sucursales/`);
  }
}
