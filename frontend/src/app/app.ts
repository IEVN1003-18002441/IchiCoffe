import { Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { AvisoService } from './compartido/aviso.service';
import { PwaService } from './compartido/pwa.service';
import { RedService } from './compartido/red.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet],
  templateUrl: './app.html',
})
export class App {
  aviso = inject(AvisoService);
  red = inject(RedService);
  pwa = inject(PwaService);     // PWA: instalación y aviso de versión nueva

  actualizar(): void {
    this.pwa.actualizar();
  }
}
