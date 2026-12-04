import { Component, inject, signal } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AvisoService } from '../compartido/aviso.service';
import { SesionService } from '../compartido/sesion.service';
import { TiendaapiService } from '../tienda/tiendaapi.service';
import { Logo } from '../compartido/logo/logo';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink, Logo],
  templateUrl: './login.html',
})
export class Login {
  private fb = inject(FormBuilder);
  private api = inject(TiendaapiService);
  private sesion = inject(SesionService);
  private aviso = inject(AvisoService);
  private router = inject(Router);
  private ruta = inject(ActivatedRoute);

  vista = signal<'login' | 'registro'>('login');
  cargando = signal(false);
  error = signal('');
  verPassword = signal(false);

  beneficios = [
    { texto: 'Tu pedido en vivo, sin recargar', icono: 'M12 7v5l3 2M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z' },
    { texto: 'Direcciones guardadas con mapa', icono: 'M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11Zm0-8.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z' },
    { texto: 'Repite tu favorito en un clic', icono: 'M4 4v6h6M20 20v-6h-6M5.5 15A7 7 0 0 0 19 13M18.5 9A7 7 0 0 0 5 11' },
  ];

  /** Botones de prueba para la demo */
  cuentasPrueba = [
    { rol: 'Cliente', email: 'ana.lopez@correo.com', icono: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 8a7 7 0 0 1 14 0' },
    { rol: 'Admin', email: 'admin@ichicoffee.mx', icono: 'M12 3l7 3v5c0 4.5-3 8.5-7 10-4-1.5-7-5.5-7-10V6l7-3Z' },
    { rol: 'Gerente', email: 'gerente.centro@ichicoffee.mx', icono: 'M4 20V10l8-6 8 6v10h-5v-6H9v6H4Z' },
    { rol: 'Barista', email: 'barista.centro@ichicoffee.mx', icono: 'M5 8h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5V8Zm11 1h1.5a2.5 2.5 0 0 1 0 5H16' },
  ];

  formLogin: FormGroup = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', Validators.required],
  });

  formRegistro: FormGroup = this.fb.group({
    nombre: ['', Validators.required],
    apellidos: ['', Validators.required],
    email: ['', [Validators.required, Validators.email]],
    telefono: ['', [Validators.pattern(/^\d{10}$/)]],
    password: ['', [Validators.required, Validators.minLength(8)]],
    confirmar: ['', Validators.required],
    acepta_terminos: [false, Validators.requiredTrue],
  });

  cambiarVista(v: 'login' | 'registro'): void {
    this.vista.set(v);
    this.error.set('');
  }

  probar(email: string): void {
    this.formLogin.setValue({ email, password: 'Ichi2026!' });
  }

  entrar(): void {
    if (this.formLogin.invalid) {
      this.formLogin.markAllAsTouched();
      return;
    }
    const { email, password } = this.formLogin.getRawValue();
    this.cargando.set(true);
    this.error.set('');
    this.api.login(email, password).subscribe({
      next: (respuesta) => {
        this.sesion.iniciar(respuesta.usuario);
        this.aviso.exito(`Bienvenido, ${respuesta.usuario.nombre}`);
        // Si venía del carrito, regresa ahí; si no, a su pantalla de inicio según su rol
        const regresar = this.ruta.snapshot.queryParamMap.get('regresar');
        this.router.navigateByUrl(regresar && this.sesion.esCliente() ? regresar : this.sesion.inicio());
      },
      error: (err) => {
        this.error.set(err.status === 0 ? 'No hay conexión con el servidor' : err.error?.mensaje || 'No se pudo iniciar sesión');
        this.cargando.set(false);
      },
    });
  }

  registrar(): void {
    if (this.formRegistro.invalid) {
      this.formRegistro.markAllAsTouched();
      return;
    }
    const datos = this.formRegistro.getRawValue();
    if (datos.password !== datos.confirmar) {
      this.error.set('Las contraseñas no coinciden');
      return;
    }
    this.cargando.set(true);
    this.error.set('');
    this.api.registro(datos).subscribe({
      next: (respuesta) => {
        this.sesion.iniciar(respuesta.usuario);
        this.aviso.exito('¡Cuenta creada! Ya puedes hacer tu pedido');
        this.router.navigateByUrl(this.ruta.snapshot.queryParamMap.get('regresar') || '/catalogo');
      },
      error: (err) => {
        this.error.set(err.error?.mensaje || 'No se pudo crear la cuenta');
        this.cargando.set(false);
      },
    });
  }

  invalido(form: FormGroup, campo: string): boolean {
    const c = form.get(campo);
    return !!c && c.invalid && c.touched;
  }
}
