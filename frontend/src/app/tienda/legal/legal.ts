import { HttpClient } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';

interface Seccion { titulo: string; parrafos: string[]; }
interface Documento { titulo: string; resumen: string; pdf: string; secciones: Seccion[]; }

/**
 * Términos y condiciones (/terminos) y Aviso de privacidad (/privacidad).
 * El texto vive en public/assets/legal/legales.json; los PDF descargables se generan
 * del mismo archivo con herramientas/generar_legales.py, así nunca se contradicen.
 */
@Component({
  selector: 'app-legal',
  imports: [RouterLink],
  template: `
    <section class="border-b border-default bg-gradient-to-br from-kraft-50 via-washi to-shu-50">
      <div class="mx-auto max-w-5xl px-4 py-10 md:py-14">
        <nav class="flex flex-wrap gap-2 text-sm">
          <a routerLink="/terminos" class="rounded-full px-3 py-1.5 font-medium"
             [class]="tipo() === 'terminos' ? 'bg-heading text-white' : 'bg-white text-body ring-1 ring-default hover:text-heading'">Términos y condiciones</a>
          <a routerLink="/privacidad" class="rounded-full px-3 py-1.5 font-medium"
             [class]="tipo() === 'privacidad' ? 'bg-heading text-white' : 'bg-white text-body ring-1 ring-default hover:text-heading'">Aviso de privacidad</a>
        </nav>
        @if (doc(); as d) {
          <h1 class="mt-6 font-display text-3xl font-extrabold text-heading md:text-4xl">{{ d.titulo }}</h1>
          <p class="mt-3 max-w-3xl leading-relaxed text-body">{{ d.resumen }}</p>
          <div class="mt-6 flex flex-wrap items-center gap-3">
            <a [href]="d.pdf" download class="inline-flex items-center gap-2 rounded-base bg-brand px-5 py-2.5 text-sm font-medium text-white shadow-xs hover:bg-brand-strong">
              <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path d="M12 4v11m0 0-4-4m4 4 4-4M5 20h14"/></svg>
              Descargar PDF
            </a>
            <span class="text-xs text-body-subtle">Última actualización: {{ actualizado() }}</span>
          </div>
        }
      </div>
    </section>

    @if (doc(); as d) {
      <div class="mx-auto grid max-w-5xl gap-10 px-4 py-10 lg:grid-cols-[14rem_1fr]">
        <aside class="hidden lg:block">
          <p class="mb-3 text-xs font-semibold tracking-wider text-body-subtle uppercase">Contenido</p>
          <ol class="sticky top-24 space-y-1.5 border-l border-default text-sm">
            @for (s of d.secciones; track s.titulo; let i = $index) {
              <li><a [href]="'#sec-' + i" (click)="irA($event, i)" class="-ml-px block border-l-2 border-transparent py-0.5 pl-3 text-body hover:border-brand hover:text-heading">{{ s.titulo }}</a></li>
            }
          </ol>
        </aside>
        <article class="min-w-0">
          <p class="mb-8 rounded-base border-l-4 border-brand bg-neutral-secondary-medium p-4 text-sm text-body">
            <b class="text-heading">Nota:</b> {{ avisoDemo() }}
          </p>
          @for (s of d.secciones; track s.titulo; let i = $index) {
            <section [id]="'sec-' + i" class="scroll-mt-24 border-b border-default py-6 first:pt-0 last:border-0">
              <h2 class="text-lg font-semibold text-heading">{{ s.titulo }}</h2>
              @for (p of s.parrafos; track $index) {
                <p class="mt-3 leading-relaxed text-body">{{ p }}</p>
              }
            </section>
          }
          <p class="mt-8 text-sm text-body-subtle">¿Dudas? Escríbenos a <a href="mailto:hola@ichicoffee.mx" class="font-medium text-fg-brand hover:underline">hola&#64;ichicoffee.mx</a>.</p>
        </article>
      </div>
    }
  `,
})
export class Legal {
  private http = inject(HttpClient);
  private ruta = inject(ActivatedRoute);

  tipo = signal<'terminos' | 'privacidad'>('terminos');
  doc = signal<Documento | null>(null);
  actualizado = signal('');
  avisoDemo = signal('');

  constructor() {
    this.ruta.data.subscribe((d) => {
      this.tipo.set(d['doc']);
      this.http.get<any>('assets/legal/legales.json').subscribe((todo) => {
        this.doc.set(todo[d['doc']]);
        this.actualizado.set(todo.actualizado);
        this.avisoDemo.set(todo.aviso_demo);
        window.scrollTo({ top: 0 });
      });
    });
  }

  irA(evento: Event, i: number): void {
    evento.preventDefault();
    document.getElementById('sec-' + i)?.scrollIntoView({ behavior: 'smooth' });
  }
}
