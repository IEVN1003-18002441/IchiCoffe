import { Component, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { InstalarApp } from '../../compartido/instalar-app';
import { Logo } from '../../compartido/logo/logo';
import { SesionService } from '../../compartido/sesion.service';

interface OpcionMenu {
  ruta: string;
  texto: string;
  icono: string;      // path de un SVG
  roles: string[];
}

interface GrupoMenu {
  titulo: string;
  opciones: OpcionMenu[];
}

@Component({
  selector: 'app-admin-layout',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, DatePipe, Logo, InstalarApp],
  templateUrl: './admin-layout.html',
})
export class AdminLayout {
  sesion = inject(SesionService);
  private router = inject(Router);
  menuAbierto = signal(false);
  menuUsuario = signal(false);
  hoy = new Date();

  private grupos: GrupoMenu[] = [
    {
      titulo: 'Administración',
      opciones: [
        { ruta: '/admin/dashboard', texto: 'Dashboard', roles: ['Admin', 'Gerente'], icono: 'M3 13h8V3H3v10Zm0 8h8v-6H3v6Zm10 0h8V11h-8v10Zm0-18v6h8V3h-8Z' },
        { ruta: '/admin/usuarios', texto: 'Usuarios y roles', roles: ['Admin'], icono: 'M16 11a4 4 0 1 0-8 0 4 4 0 0 0 8 0ZM4 21a8 8 0 0 1 16 0' },
        { ruta: '/admin/sucursales', texto: 'Sucursales', roles: ['Admin'], icono: 'M3 21h18M5 21V7l7-4 7 4v14M9 21v-6h6v6' },
      ],
    },
    {
      titulo: 'Productos',
      opciones: [
        { ruta: '/admin/productos', texto: 'Productos', roles: ['Admin'], icono: 'M4 7h16M4 12h16M4 17h10' },
        { ruta: '/admin/recetas', texto: 'Recetas', roles: ['Admin', 'Gerente'], icono: 'M9 5h6m-6 4h6m-7 12h8a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2Z' },
      ],
    },
    {
      titulo: 'Inventario',
      opciones: [
        { ruta: '/admin/inventario', texto: 'Inventario y Kardex', roles: ['Admin', 'Gerente'], icono: 'M20 7 12 3 4 7m16 0-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4' },
        { ruta: '/admin/compras', texto: 'Compras', roles: ['Admin', 'Gerente'], icono: 'M3 3h2l2 12h11l3-8H6' },
      ],
    },
    {
      titulo: 'Ventas',
      opciones: [
        { ruta: '/admin/barra', texto: 'Pedidos / Barra', roles: ['Admin', 'Gerente', 'Barista'], icono: 'M18 8h1a4 4 0 0 1 0 8h-1M2 8h16v9a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V8Z' },
      ],
    },
  ];

  /** Cada rol ve solo sus opciones */
  menu = computed(() => {
    const rol = this.sesion.usuario()?.rol || '';
    return this.grupos
      .map((g) => ({ ...g, opciones: g.opciones.filter((o) => o.roles.includes(rol)) }))
      .filter((g) => g.opciones.length > 0);
  });

  salir(): void {
    this.menuUsuario.set(false);
    this.sesion.cerrar();
    this.router.navigate(['/login']);
  }
}
