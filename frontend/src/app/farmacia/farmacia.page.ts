import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { ApiService } from '../services/api.service';
import { UiNotifyService } from '../services/ui-notify.service';

@Component({
  selector: 'app-farmacia',
  templateUrl: './farmacia.page.html',
  styleUrls: ['./farmacia.page.scss'],
  standalone: false
})
export class FarmaciaPage implements OnInit {
  activeTab: 'recetas' | 'inventario' = 'recetas';
  prescriptions: any[] = [];
  stockList: any[] = [];

  constructor(
    public api: ApiService,
    private notify: UiNotifyService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit() {
    this.loadData();
  }

  ionViewWillEnter() {
    this.loadData();
  }

  loadData() {
    this.api.getPrescriptions().subscribe({
      next: (res) => {
        this.prescriptions = res;
        this.cdr.detectChanges();
      }
    });

    this.api.getPharmacyStock().subscribe({
      next: (res) => {
        this.stockList = res;
        this.cdr.detectChanges();
      }
    });
  }

  get pendingPrescriptions() {
    return this.prescriptions.filter(p => p.estado_dispensario !== 'surtida_total');
  }

  dispense(rxId: number) {
    this.api.dispensePrescription(rxId).subscribe({
      next: () => {
        this.notify.success('Receta marcada como surtida en dispensario de Sagrada Familia.', 'Receta surtida');
        this.loadData();
      }
    });
  }
}
