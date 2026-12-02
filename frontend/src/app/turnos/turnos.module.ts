import { NgModule, CUSTOM_ELEMENTS_SCHEMA } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { IonContent, IonIcon } from '@ionic/angular';
import { TurnosPage } from './turnos.page';

@NgModule({
  imports: [
    CommonModule,
    IonContent,
    IonIcon,
    RouterModule.forChild([{ path: '', component: TurnosPage }])
  ],
  declarations: [TurnosPage],
  schemas: [CUSTOM_ELEMENTS_SCHEMA]
})
export class TurnosPageModule {}
