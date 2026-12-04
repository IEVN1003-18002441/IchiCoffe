import { Component, OnInit, inject, signal } from '@angular/core';
import { FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';

import { AvisoService } from '../../compartido/aviso.service';
import { Modal } from '../../compartido/modal/modal';
import { SesionService } from '../../compartido/sesion.service';
import { Usuario } from './usuario';
import { UsuariosFilterPipe } from './usuarios-filter.pipe';
import { UsuariosapiService } from './usuariosapi.service';

@Component({
  selector: 'app-usuarios',
  imports: [FormsModule, ReactiveFormsModule, Modal, UsuariosFilterPipe],
  templateUrl: './usuarios.html',
})
export class Usuarios implements OnInit {
  private api = inject(UsuariosapiService);
  private fb = inject(FormBuilder);
  private aviso = inject(AvisoService);
  sesion = inject(SesionService);

  dataSource = signal<Usuario[]>([]);
  roles = signal<any[]>([]);
  sucursales = signal<any[]>([]);
  modal = signal(false);

  listFilter = '';
  rolFiltro: number | null = null;
  editandoId: number | null = null;

  formulario: FormGroup = this.fb.group({
    rol_id: [4, Validators.required],
    sucursal_id: [null],
    nombre: ['', Validators.required],
    apellidos: ['', Validators.required],
    email: ['', [Validators.required, Validators.email]],
    telefono: [''],
    password: [''],
    activo: [1],
  });

  ngOnInit(): void {
    this.cargarUsuarios();
    this.api.getRoles().subscribe({ next: (r) => this.roles.set(r.roles) });
    this.api.getSucursales().subscribe({ next: (r) => this.sucursales.set(r.sucursales) });
  }

  cargarUsuarios(): void {
    this.api.getUsuarios().subscribe({
      next: (r) => this.dataSource.set(r.usuarios),
      error: (err) => this.aviso.error(err, 'Error al consultar usuarios'),
    });
  }

  contar(rolId: number): number {
    return this.dataSource().filter((u) => u.rol_id === rolId).length;
  }

  /** Gerente (2) y Barista (3) necesitan sucursal */
  necesitaSucursal(): boolean {
    return [2, 3].includes(Number(this.formulario.value.rol_id));
  }

  nuevo(): void {
    this.editandoId = null;
    this.formulario.reset({ rol_id: 3, sucursal_id: this.sucursales()[0]?.id ?? null, activo: 1 });
    this.formulario.get('password')!.setValidators([Validators.required, Validators.minLength(8)]);
    this.formulario.get('password')!.updateValueAndValidity();
    this.modal.set(true);
  }

  editar(u: Usuario): void {
    this.editandoId = u.id!;
    this.formulario.reset({ ...u, password: '' });
    this.formulario.get('password')!.setValidators([Validators.minLength(8)]);   // opcional al editar
    this.formulario.get('password')!.updateValueAndValidity();
    this.modal.set(true);
  }

  guardar(): void {
    if (this.formulario.invalid) {
      this.formulario.markAllAsTouched();
      return;
    }
    const datos: Usuario = this.formulario.getRawValue();
    if (!this.necesitaSucursal()) datos.sucursal_id = null;
    const peticion = this.editandoId ? this.api.modificarUsuario(this.editandoId, datos) : this.api.agregarUsuario(datos);
    peticion.subscribe({
      next: (r) => {
        this.aviso.exito(r.mensaje);
        this.modal.set(false);
        this.cargarUsuarios();
      },
      error: (err) => this.aviso.error(err, 'No se pudo guardar el usuario'),
    });
  }

  cambiarEstado(u: Usuario): void {
    if (u.id === this.sesion.usuario()?.id) {
      this.aviso.error(null, 'No puedes desactivar tu propia cuenta');
      return;
    }
    if (u.activo) {
      if (!confirm(`¿Desactivar a ${u.nombre} ${u.apellidos}? Ya no podrá iniciar sesión.`)) return;
      this.api.eliminarUsuario(u.id!).subscribe({
        next: (r) => { this.aviso.exito(r.mensaje); this.cargarUsuarios(); },
        error: (err) => this.aviso.error(err),
      });
    } else {
      this.api.modificarUsuario(u.id!, { ...u, activo: 1 }).subscribe({
        next: () => { this.aviso.exito('Usuario reactivado'); this.cargarUsuarios(); },
        error: (err) => this.aviso.error(err),
      });
    }
  }

  colorRol(rol: string | undefined): string {
    return { Admin: 'bg-sumi text-white', Gerente: 'bg-sumi-700 text-white', Barista: 'bg-kraft/30 text-sumi' }[rol || ''] || 'bg-sumi-100 text-sumi-600';
  }
}
