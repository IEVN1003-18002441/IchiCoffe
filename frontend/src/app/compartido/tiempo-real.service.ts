import { Injectable } from '@angular/core';
import { environment } from '../../environments/environment';

export interface CambioPedido {
  id: number;
  folio: string;
  estado: string;
  actualizado_en: string;
}

/**
 * Tiempo real sin F5: se conecta a /api/pedidos/eventos (Server-Sent Events).
 * Flask avisa en cuanto un pedido cambia de estado y aquí llamamos a "alCambiar".
 * EventSource se reconecta solo si se cae la red o se reinicia Flask.
 */
@Injectable({ providedIn: 'root' })
export class TiempoRealService {
  /** Devuelve una función para cerrar la conexión (se llama en ngOnDestroy). */
  escucharPedidos(filtro: { cliente_id?: number; sucursal_id?: number | null },
                  alCambiar: (pedidos: CambioPedido[]) => void): () => void {
    if (typeof EventSource === 'undefined') return () => {};
    const params = new URLSearchParams({ 'ngsw-bypass': 'true' });   // que el service worker no la intercepte
    if (filtro.cliente_id) params.set('cliente_id', String(filtro.cliente_id));
    if (filtro.sucursal_id) params.set('sucursal_id', String(filtro.sucursal_id));

    const fuente = new EventSource(`${environment.apiUrl}/pedidos/eventos?${params}`);
    fuente.addEventListener('pedidos', (e) => {
      try {
        alCambiar(JSON.parse((e as MessageEvent).data).pedidos);
      } catch { /* mensaje incompleto: se ignora */ }
    });
    return () => fuente.close();
  }
}
