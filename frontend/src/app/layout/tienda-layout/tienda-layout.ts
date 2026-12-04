import { NgTemplateOutlet } from '@angular/common';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { CarritoService } from '../../compartido/carrito.service';
import { Logo } from '../../compartido/logo/logo';
import { SesionService } from '../../compartido/sesion.service';
import { SucursalService } from '../../compartido/sucursal.service';
import { InstalarApp } from '../../compartido/instalar-app';

@Component({
  selector: 'app-tienda-layout',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, NgTemplateOutlet, Logo, InstalarApp],
  templateUrl: './tienda-layout.html',
})
export class TiendaLayout implements OnInit {
  carrito = inject(CarritoService);
  sesion = inject(SesionService);
  suc = inject(SucursalService);
  private router = inject(Router);

  menuSucursal = signal(false);
  menuUsuario = signal(false);

  iniciales = computed(() => {
    const u = this.sesion.usuario();
    return u ? (u.nombre[0] + (u.apellidos?.[0] ?? '')).toUpperCase() : '';
  });

  ngOnInit(): void {
    this.suc.cargar();
  }

  elegirSucursal(id: number): void {
    this.suc.elegir(id);
    this.menuSucursal.set(false);
  }

  salir(): void {
    this.menuUsuario.set(false);
    this.sesion.cerrar();
    this.router.navigate(['/catalogo']);
  }
}
