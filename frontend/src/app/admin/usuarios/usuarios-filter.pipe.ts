import { Pipe, PipeTransform } from '@angular/core';
import { Usuario } from './usuario';

@Pipe({
  name: 'usuariosFilter',
  standalone: true,
})
export class UsuariosFilterPipe implements PipeTransform {
  transform(value: Usuario[], texto: string, rolId: number | null): Usuario[] {
    const filtro = texto ? texto.toLocaleLowerCase() : '';
    return value.filter(
      (u) =>
        (!rolId || u.rol_id === rolId) &&
        (!filtro || `${u.nombre} ${u.apellidos} ${u.email}`.toLocaleLowerCase().includes(filtro)),
    );
  }
}
