import { Component, OnDestroy, OnInit, computed, inject, signal } from '@angular/core';
import { CurrencyPipe, DatePipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { AvisoService } from '../../compartido/aviso.service';
import { SesionService } from '../../compartido/sesion.service';
import { ESTADOS } from '../../tienda/modelos';
import { DashboardapiService } from './dashboardapi.service';

@Component({
  selector: 'app-dashboard',
  imports: [CurrencyPipe, DatePipe, DecimalPipe, FormsModule, RouterLink],
  templateUrl: './dashboard.html',
})
export class Dashboard implements OnInit, OnDestroy {
  private api = inject(DashboardapiService);
  private aviso = inject(AvisoService);
  sesion = inject(SesionService);

  ESTADOS = ESTADOS;
  colores = ['#1D4ED8', '#16A34A', '#F59E0B', '#7C3AED', '#0891B2'];   // azul, verde, ámbar, violeta, cian (paleta del panel)
  pestana = signal<'resumen' | 'reportes'>('resumen');
  datos = signal<any | null>(null);
  reportes = signal<any | null>(null);
  sucursales = signal<any[]>([]);

  sucursalId: number | null = null;
  desde = this.fecha(-30);
  hasta = this.fecha(0);
  private intervalo: ReturnType<typeof setInterval> | undefined;

  /** Últimos 7 días (aunque algún día no tenga ventas) para la gráfica de barras */
  semana = computed(() => {
    const ventas = this.datos()?.ventas_semana || [];
    const dias = [];
    for (let i = 6; i >= 0; i--) {
      const f = this.fecha(-i);
      const v = ventas.find((x: any) => x.fecha === f);
      dias.push({ fecha: f, ventas: v ? Number(v.ventas) : 0 });
    }
    const max = Math.max(...dias.map((d) => d.ventas), 1);
    return dias.map((d) => ({ ...d, alto: Math.round((d.ventas / max) * 100) }));
  });

  /** Dona de ventas por categoría hecha con CSS (conic-gradient), sin librerías */
  dona = computed(() => {
    const cats = this.datos()?.ventas_categoria || [];
    const total = cats.reduce((s: number, c: any) => s + Number(c.ventas), 0) || 1;
    let acumulado = 0;
    const partes = cats.map((c: any, i: number) => {
      const inicio = (acumulado / total) * 100;
      acumulado += Number(c.ventas);
      return { ...c, porcentaje: Math.round((Number(c.ventas) / total) * 100), color: this.colores[i % 5], inicio, fin: (acumulado / total) * 100 };
    });
    const gradiente = partes.map((p: any) => `${p.color} ${p.inicio}% ${p.fin}%`).join(', ');
    return { partes, fondo: `conic-gradient(${gradiente || '#eee 0 100%'})` };
  });

  /** Nombre de la sucursal que se está viendo (o "Todas las sucursales") */
  nombreSucursal(): string {
    if (!this.sucursalId) return 'Todas las sucursales';
    return this.sucursales().find((s: any) => s.id === this.sucursalId)?.nombre ?? this.sesion.usuario()?.sucursal ?? '';
  }

  ngOnInit(): void {
    this.sucursalId = this.sesion.veTodas() ? null : this.sesion.sucursalFiltro();   // Admin y Gerente empiezan con las 3 sucursales
    if (this.sesion.veTodas()) {
      this.api.getSucursales().subscribe({ next: (r) => this.sucursales.set(r.sucursales.filter((s: any) => s.activo)) });
    }
    this.cargar();
    this.intervalo = setInterval(() => this.pestana() === 'resumen' && this.cargar(), 30000);
  }

  ngOnDestroy(): void {
    clearInterval(this.intervalo);
  }

  cargar(): void {
    this.api.getDashboard(this.sucursalId).subscribe({
      next: (r) => this.datos.set(r),
      error: (err) => this.aviso.error(err, 'No se pudo cargar el dashboard'),
    });
  }

  cargarReportes(): void {
    this.pestana.set('reportes');
    this.api.getReportes(this.desde, this.hasta, this.sucursalId).subscribe({
      next: (r) => this.reportes.set(r),
      error: (err) => this.aviso.error(err, 'No se pudieron generar los reportes'),
    });
  }

  cambiarSucursal(): void {
    this.pestana() === 'resumen' ? this.cargar() : this.cargarReportes();
  }

  maxUnidades(): number {
    return Math.max(...(this.reportes()?.top_productos || []).map((p: any) => Number(p.unidades)), 1);
  }

  totalMermas(): number {
    return (this.reportes()?.mermas || []).reduce((s: number, m: any) => s + Number(m.costo), 0);
  }

  descargando = signal<'excel' | 'pdf' | null>(null);

  /** Reporte ejecutivo con gráficas: Excel (.xlsx) o PDF, del periodo y sucursal elegidos */
  descargar(formato: 'excel' | 'pdf'): void {
    this.descargando.set(formato);
    this.api.descargarReporte(formato, this.desde, this.hasta, this.sucursalId).subscribe({
      next: (archivo) => {
        const enlace = document.createElement('a');
        enlace.href = URL.createObjectURL(archivo);
        enlace.download = `Ichi-Coffee_reporte_${this.desde}_a_${this.hasta}.${formato === 'excel' ? 'xlsx' : 'pdf'}`;
        enlace.click();
        setTimeout(() => URL.revokeObjectURL(enlace.href), 5000);
        this.descargando.set(null);
        this.aviso.exito(formato === 'excel' ? 'Reporte en Excel descargado' : 'Reporte en PDF descargado');
      },
      error: (err) => {
        this.descargando.set(null);
        this.aviso.error(err, 'No se pudo generar el reporte');
      },
    });
  }

  private fecha(dias: number): string {
    const d = new Date();
    d.setDate(d.getDate() + dias);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }
}
