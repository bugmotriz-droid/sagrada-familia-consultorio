import { NgModule, CUSTOM_ELEMENTS_SCHEMA } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { IonicModule } from '@ionic/angular/lazy';
import { RouterModule, Routes } from '@angular/router';
import { ErroresPage } from './errores.page';

const routes: Routes = [
  {
    path: '',
    component: ErroresPage
  }
];

@NgModule({
  imports: [
    CommonModule,
    FormsModule,
    IonicModule,
    RouterModule.forChild(routes)
  ],
  declarations: [ErroresPage],
  schemas: [CUSTOM_ELEMENTS_SCHEMA]
})
export class ErroresPageModule {}
