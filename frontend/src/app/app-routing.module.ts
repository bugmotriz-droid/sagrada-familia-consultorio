import { NgModule } from '@angular/core';
import { PreloadAllModules, RouterModule, Routes } from '@angular/router';
import { AuthGuard } from './guards/auth.guard';
import { RoleGuard } from './guards/role.guard';

const routes: Routes = [
  {
    path: '',
    redirectTo: 'login',
    pathMatch: 'full'
  },
  {
    path: 'login',
    loadChildren: () => import('./login/login.module').then(m => m.LoginPageModule)
  },
  {
    path: 'dashboard',
    loadChildren: () => import('./dashboard/dashboard.module').then(m => m.DashboardPageModule),
    canActivate: [AuthGuard]
  },
  {
    path: 'acciones',
    loadChildren: () => import('./acciones/acciones.module').then(m => m.AccionesPageModule),
    canActivate: [AuthGuard]
  },
  {
    path: 'turnos',
    loadChildren: () => import('./turnos/turnos.module').then(m => m.TurnosPageModule)
  },
  {
    path: 'expediente',
    loadChildren: () => import('./expediente/expediente.module').then(m => m.ExpedientePageModule),
    canActivate: [AuthGuard]
  },
  {
    path: 'consulta',
    loadChildren: () => import('./consulta/consulta.module').then(m => m.ConsultaPageModule),
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['medico_general', 'psicologia', 'superadmin'] }
  },
  {
    path: 'recepcion',
    loadChildren: () => import('./recepcion/recepcion.module').then(m => m.RecepcionPageModule),
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['recepcion', 'medico_general', 'psicologia', 'superadmin'] }
  },
  {
    path: 'portal',
    loadChildren: () => import('./portal/portal.module').then(m => m.PortalPageModule)
    // Público para autoservicio de pacientes
  },
  {
    path: 'farmacia',
    loadChildren: () => import('./farmacia/farmacia.module').then(m => m.FarmaciaPageModule),
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['farmacia', 'medico_general', 'superadmin'] }
  },
  {
    path: 'errores',
    loadChildren: () => import('./errores/errores.module').then(m => m.ErroresPageModule),
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['superadmin', 'medico_general'] }
  },
  {
    path: '**',
    redirectTo: 'dashboard'
  }
];

@NgModule({
  imports: [
    RouterModule.forRoot(routes, { preloadingStrategy: PreloadAllModules })
  ],
  exports: [RouterModule]
})
export class AppRoutingModule {}
