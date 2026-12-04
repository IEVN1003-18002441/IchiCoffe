import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

/** Productos, categorías y moderación de reseñas (módulo 5). */
@Injectable({
  providedIn: 'root',
})
export class ProductosapiService {
  private api = environment.apiUrl;

  constructor(private http: HttpClient) {}

  // ---------- Productos ----------
  getProductos(): Observable<any> {
    return this.http.get<any>(`${this.api}/productos/`);
  }

  agregarProducto(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/productos/`, datos);
  }

  modificarProducto(id: number, datos: any): Observable<any> {
    return this.http.put<any>(`${this.api}/productos/${id}`, datos);
  }

  /** Sube la foto como multipart/form-data; Flask la convierte a .webp */
  subirImagen(id: number, archivo: File): Observable<any> {
    const datos = new FormData();
    datos.append('imagen', archivo);
    return this.http.post<any>(`${this.api}/productos/${id}/imagen`, datos);
  }

  eliminarProducto(id: number): Observable<any> {
    return this.http.delete<any>(`${this.api}/productos/${id}`);
  }

  // ---------- Categorías ----------
  getCategorias(): Observable<any> {
    return this.http.get<any>(`${this.api}/categorias/`);
  }

  agregarCategoria(datos: any): Observable<any> {
    return this.http.post<any>(`${this.api}/categorias/`, datos);
  }

  modificarCategoria(id: number, datos: any): Observable<any> {
    return this.http.put<any>(`${this.api}/categorias/${id}`, datos);
  }

  eliminarCategoria(id: number): Observable<any> {
    return this.http.delete<any>(`${this.api}/categorias/${id}`);
  }

  // ---------- Reseñas ----------
  getResenas(): Observable<any> {
    return this.http.get<any>(`${this.api}/resenas/`);
  }

  moderarResena(id: number, datos: { visible?: number; respuesta?: string }): Observable<any> {
    return this.http.put<any>(`${this.api}/resenas/${id}`, datos);
  }
}
