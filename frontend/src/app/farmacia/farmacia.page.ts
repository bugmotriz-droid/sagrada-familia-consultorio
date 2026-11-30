import { Component, OnInit } from '@angular/core';
import { ApiService } from '../services/api.service';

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

  constructor(public api: ApiService) {}

  ngOnInit() {
    this.loadData();
  }

  loadData() {
    this.api.getPrescriptions().subscribe({
      next: (res) => this.prescriptions = res
    });

    this.api.getPharmacyStock().subscribe({
      next: (res) => this.stockList = res
    });
  }

  get pendingPrescriptions() {
    return this.prescriptions.filter(p => p.estado_dispensario !== 'surtida_total');
  }

  dispense(rxId: number) {
    this.api.dispensePrescription(rxId).subscribe({
      next: () => {
        alert('Receta marcada como surtida en dispensario de Sagrada Familia.');
        this.loadData();
      }
    });
  }
}
