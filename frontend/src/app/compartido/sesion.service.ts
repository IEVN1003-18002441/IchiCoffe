import { Injectable, computed, signal } from '@angular/core';

// Lo que regresa Flask en /api/auth/login
export interface UsuarioSesion {
  id: number;
  nombre: string;
  apellidos: string;
  email: string;
  telefono: string | null;
  rol_id: number;
  rol: 'Admin' | 'Gerente' | 'Barista' | 'Cliente';
  sucursal_id: number | null;
  sucursal: string | null;
}

/**
 * Guarda quién inició sesión. Se guarda en localStorage para que la sesión
 * siga aunque se recargue la página o se abra la app instalada (PWA).
 */
@Injectable({ providedIn: 'root' })
export class SesionService {
  private readonly clave = 'ichi_usuario';

  // signal: cuando cambia, todas las pantallas que lo usan se actualizan solas
  usuario = signal<UsuarioSesion | null>(this.leer());

  esCliente = computed(() => this.usuario()?.rol === 'Cliente');
  esPersonal = computed(() => !!this.usuario() && this.usuario()!.rol !== 'Cliente');
  esAdmin = computed(() => this.usuario()?.rol === 'Admin');
  /** Admin y Gerente pueden consultar las 3 sucursales en Dashboard e Inventario */
  veTodas = computed(() => ['Admin', 'Gerente'].includes(this.usuario()?.rol ?? ''));

  iniciar(usuario: UsuarioSesion): void {
    localStorage.setItem(this.clave, JSON.stringify(usuario));
    this.usuario.set(usuario);
  }

  cerrar(): void {
    localStorage.removeItem(this.clave);
    this.usuario.set(null);
  }

  /** Admin ve todas las sucursales (null); Gerente y Barista solo la suya. */
  sucursalFiltro(): number | null {
    const u = this.usuario();
    return u && u.rol !== 'Admin' ? u.sucursal_id : null;
  }

  /** Pantalla de inicio según el rol. */
  inicio(): string {
    switch (this.usuario()?.rol) {
      case 'Admin':
      case 'Gerente':
        return '/admin/dashboard';
      case 'Barista':
        return '/admin/barra';
      default:
        return '/catalogo';
    }
  }

  private leer(): UsuarioSesion | null {
    try {
      const texto = localStorage.getItem(this.clave);
      return texto ? JSON.parse(texto) : null;
    } catch {
      return null;
    }
  }
}
