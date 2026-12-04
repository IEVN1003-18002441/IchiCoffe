import { Pipe, PipeTransform } from '@angular/core';
import { environment } from '../../environments/environment';

/**
 * Las fotos de ejemplo viven en Angular (/assets/...) y las que sube el admin
 * viven en Flask (/uploads/...). Este pipe arma la dirección correcta:
 *   <img [src]="p.imagen_url | imagen" />
 */
@Pipe({ name: 'imagen' })
export class ImagenPipe implements PipeTransform {
  transform(url: string | null | undefined): string {
    if (!url) return 'assets/productos/sin-foto.svg';
    return url.startsWith('/uploads/') ? environment.servidor + url : url;
  }
}
