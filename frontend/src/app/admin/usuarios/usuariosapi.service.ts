import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { Usuario } from './usuario';

@Injectable({
  providedIn: 'root',
})
export class UsuariosapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  getUsuarios(): Observable<any> {
    return this.http.get<any>(`${this.api}/usuarios/`);
  }

  getRoles(): Observable<any> {
    return this.http.get<any>(`${this.api}/usuarios/roles`);
  }

  getSucursales(): Observable<any> {
    return this.http.get<any>(`${this.api}/sucursales/`);
  }

  agregarUsuario(datos: Usuario): Observable<any> {
    return this.http.post<any>(`${this.api}/usuarios/`, datos);
  }

  modificarUsuario(id: number, datos: Usuario): Observable<any> {
    return this.http.put<any>(`${this.api}/usuarios/${id}`, datos);
  }

  eliminarUsuario(id: number): Observable<any> {
    return this.http.delete<any>(`${this.api}/usuarios/${id}`);
  }
}
