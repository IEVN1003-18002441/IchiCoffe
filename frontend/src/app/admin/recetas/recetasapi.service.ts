import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

@Injectable({
  providedIn: 'root',
})
export class RecetasapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  getRecetas(): Observable<any> {
    return this.http.get<any>(`${this.api}/recetas/`);
  }

  getReceta(productoId: number): Observable<any> {
    return this.http.get<any>(`${this.api}/recetas/${productoId}`);
  }

  guardarReceta(productoId: number, datos: { preparacion: string; insumos: { insumo_id: number; cantidad: number }[] }): Observable<any> {
    return this.http.put<any>(`${this.api}/recetas/${productoId}`, datos);
  }

  getInsumos(): Observable<any> {
    return this.http.get<any>(`${this.api}/insumos/`);
  }
}
