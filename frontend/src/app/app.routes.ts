import { Routes } from '@angular/router';
import { rolGuard } from './compartido/rol.guard';

export const routes: Routes = [
  // ================= TIENDA (clientes) =================
  {
    path: '',
    loadComponent: () => import('./layout/tienda-layout/tienda-layout').then((c) => c.TiendaLayout),
    children: [
      {
        path: '',
        pathMatch: 'full',
        loadComponent: () => import('./tienda/inicio/inicio').then((c) => c.Inicio),
        title: 'Ichi Coffee · Café de especialidad en León',
      },
      {
        path: 'catalogo',
        loadComponent: () => import('./tienda/catalogo/catalogo').then((c) => c.Catalogo),
        title: 'Menú | Ichi Coffee',
      },
      {
        path: 'carrito',
        loadComponent: () => import('./tienda/carrito/carrito').then((c) => c.Carrito),
        title: 'Carrito | Ichi Coffee',
      },
      {
        path: 'mi-cuenta',
        canActivate: [rolGuard(['Cliente'])],
        loadComponent: () => import('./tienda/mi-cuenta/mi-cuenta').then((c) => c.MiCuenta),
        title: 'Mi cuenta | Ichi Coffee',
      },
      {
        path: 'terminos',
        data: { doc: 'terminos' },
        loadComponent: () => import('./tienda/legal/legal').then((c) => c.Legal),
        title: 'Términos y condiciones | Ichi Coffee',
      },
      {
        path: 'privacidad',
        data: { doc: 'privacidad' },
        loadComponent: () => import('./tienda/legal/legal').then((c) => c.Legal),
        title: 'Aviso de privacidad | Ichi Coffee',
      },
    ],
  },
  {
    path: 'login',
    loadComponent: () => import('./login/login').then((c) => c.Login),
    title: 'Iniciar sesión | Ichi Coffee',
  },
  {
    path: 'sin-conexion',
    loadComponent: () => import('./sin-conexion/sin-conexion').then((c) => c.SinConexion),
    title: 'Sin conexión | Ichi Coffee',
  },

  // ================= ADMIN (personal) =================
  {
    path: 'admin',
    canActivate: [rolGuard(['Admin', 'Gerente', 'Barista'])],
    loadComponent: () => import('./layout/admin-layout/admin-layout').then((c) => c.AdminLayout),
    children: [
      { path: '', redirectTo: 'barra', pathMatch: 'full' },
      {
        path: 'dashboard',
        canActivate: [rolGuard(['Admin', 'Gerente'])],
        loadComponent: () => import('./admin/dashboard/dashboard').then((c) => c.Dashboard),
        title: 'Dashboard | Ichi Coffee',
      },
      {
        path: 'usuarios',
        canActivate: [rolGuard(['Admin'])],
        loadComponent: () => import('./admin/usuarios/usuarios').then((c) => c.Usuarios),
        title: 'Usuarios | Ichi Coffee',
      },
      {
        path: 'sucursales',
        canActivate: [rolGuard(['Admin'])],
        loadComponent: () => import('./admin/sucursales/sucursales').then((c) => c.Sucursales),
        title: 'Sucursales | Ichi Coffee',
      },
      {
        path: 'productos',
        canActivate: [rolGuard(['Admin'])],
        loadComponent: () => import('./admin/productos/productos').then((c) => c.Productos),
        title: 'Productos | Ichi Coffee',
      },
      {
        path: 'recetas',
        canActivate: [rolGuard(['Admin', 'Gerente'])],
        loadComponent: () => import('./admin/recetas/recetas').then((c) => c.Recetas),
        title: 'Recetas | Ichi Coffee',
      },
      {
        path: 'inventario',
        canActivate: [rolGuard(['Admin', 'Gerente'])],
        loadComponent: () => import('./admin/inventario/inventario').then((c) => c.Inventario),
        title: 'Inventario | Ichi Coffee',
      },
      {
        path: 'compras',
        canActivate: [rolGuard(['Admin', 'Gerente'])],
        loadComponent: () => import('./admin/compras/compras').then((c) => c.Compras),
        title: 'Compras | Ichi Coffee',
      },
      {
        path: 'barra',
        loadComponent: () => import('./admin/barra/barra').then((c) => c.Barra),
        title: 'Barra | Ichi Coffee',
      },
    ],
  },

  { path: '**', redirectTo: '' },
];
