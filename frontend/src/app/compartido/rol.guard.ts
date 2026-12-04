import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { SesionService } from './sesion.service';

/**
 * Protege rutas por rol. Uso en app.routes.ts:
 *   canActivate: [rolGuard(['Admin', 'Gerente'])]
 */
export function rolGuard(roles: string[]): CanActivateFn {
  return () => {
    const sesion = inject(SesionService);
    const router = inject(Router);
    const usuario = sesion.usuario();
    if (!usuario) {
      return router.parseUrl('/login');
    }
    if (!roles.includes(usuario.rol)) {
      return router.parseUrl(sesion.inicio());
    }
    return true;
  };
}
