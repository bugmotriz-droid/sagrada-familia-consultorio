import { NgModule, CUSTOM_ELEMENTS_SCHEMA } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { IonicModule } from '@ionic/angular/lazy';
import { RouterModule, Routes } from '@angular/router';
import { RecepcionPage } from './recepcion.page';

const routes: Routes = [
  {
    path: '',
    component: RecepcionPage
  }
];

@NgModule({
  imports: [
    CommonModule,
    FormsModule,
    IonicModule,
    RouterModule.forChild(routes)
  ],
  declarations: [RecepcionPage],
  schemas: [CUSTOM_ELEMENTS_SCHEMA]
})
export class RecepcionPageModule {}
