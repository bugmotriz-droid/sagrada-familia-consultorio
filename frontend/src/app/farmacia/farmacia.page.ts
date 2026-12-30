import { Component, OnInit, OnDestroy, ChangeDetectorRef, ViewChild, ElementRef } from '@angular/core';
import { ApiService } from '../services/api.service';
import { AuthService } from '../services/auth.service';
import { UiNotifyService } from '../services/ui-notify.service';

export interface PosCartItem {
  product_id: number;
  codigo_barras: string;
  nombre: string;
  presentacion: string;
  precio_unitario: number;
  stock_actual: number;
  cantidad: number;
}

@Component({
  selector: 'app-farmacia',
  templateUrl: './farmacia.page.html',
  styleUrls: ['./farmacia.page.scss'],
  standalone: false
})
export class FarmaciaPage implements OnInit, OnDestroy {
  @ViewChild('barcodeInput') barcodeInput?: ElementRef<HTMLInputElement>;
  @ViewChild('scannerVideo') scannerVideo?: ElementRef<HTMLVideoElement>;

  activeTab: 'pos' | 'recetas' | 'inventario' | 'ventas' | 'compras' = 'pos';
  prescriptions: any[] = [];
  stockList: any[] = [];
  salesList: any[] = [];
  purchasesList: any[] = [];

  // Filtros de Ventas del Día / Corte
  salesFilterMode: 'hoy' | 'fecha' | 'todas' = 'hoy';
  salesDateFilter: string = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Mexico_City' });

  // Compras a Proveedores
  purchasesFilterMode: 'hoy' | 'fecha' | 'todas' = 'hoy';
  purchasesDateFilter: string = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Mexico_City' });
  showPurchaseForm = false;
  savingPurchase = false;
  purchaseForm = {
    proveedor: '',
    folio_factura: '',
    metodo_pago: 'efectivo',
    notas: '',
    fecha: new Date().toLocaleDateString('en-CA', { timeZone: 'America/Mexico_City' })
  };
  purchaseItems: any[] = [
    { product_id: null, codigo_barras: '', nombre: '', presentacion: '', cantidad: 1, costo_unitario: 0, precio_venta: null, lote: '', fecha_caducidad: '' }
  ];

  // POS State
  barcodeQuery = '';
  cart: PosCartItem[] = [];
  clienteNombre = 'Público en General';
  metodoPago: 'efectivo' | 'tarjeta' | 'transferencia' = 'efectivo';
  descuento = 0;
  montoRecibido: number | null = null;
  processingSale = false;
  lastCompletedSale: any = null;

  // Camera Barcode Scanner State
  scannerOpen = false;
  scannerTarget: 'pos' | 'product_form' | 'purchase_form' = 'pos';
  purchaseBarcode = '';
  scannerSupported = false;
  scannerError = '';
  private mediaStream: MediaStream | null = null;
  private scanTimer: any = null;
  private lastScannedCode = '';
  private lastScannedAt = 0;

  // Inventory Create / Edit Modal & Filters
  inventoryFilter: 'todos' | 'por_caducar' | 'caducados' | 'stock_bajo' = 'todos';
  showProductForm = false;
  savingProduct = false;
  editingProductId: number | null = null;
  productForm = {
    codigo_barras: '',
    nombre: '',
    sustancia_activa: '',
    presentacion: '',
    stock_actual: 10,
    stock_minimo: 5,
    precio_unitario: 0,
    lote: '',
    fecha_caducidad: ''
  };

  constructor(
    public api: ApiService,
    private auth: AuthService,
    private notify: UiNotifyService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit() {
    this.loadData();
  }

  ionViewWillEnter() {
    this.loadData();
    if (this.activeTab === 'pos') {
      this.focusBarcodeInput();
    }
  }

  ngOnDestroy() {
    this.stopCameraScanner();
  }

  setTab(tab: 'pos' | 'recetas' | 'inventario' | 'ventas' | 'compras') {
    this.activeTab = tab;
    if (tab === 'pos') {
      this.focusBarcodeInput();
    } else if (tab === 'ventas') {
      this.loadSales();
    } else if (tab === 'compras') {
      this.loadPurchases();
    }
    this.cdr.detectChanges();
  }

  focusBarcodeInput() {
    setTimeout(() => {
      try {
        this.barcodeInput?.nativeElement?.focus();
      } catch {}
    }, 80);
  }

  loadData() {
    this.api.getPrescriptions().subscribe({
      next: (res) => {
        this.prescriptions = Array.isArray(res) ? res : [];
        this.cdr.detectChanges();
      }
    });

    this.api.getPharmacyStock().subscribe({
      next: (res) => {
        this.stockList = Array.isArray(res) ? res : [];
        this.cdr.detectChanges();
      }
    });

    this.loadSales();
    this.loadPurchases();
  }

  private getMexicoToday(): string {
    return new Date().toLocaleDateString('en-CA', { timeZone: 'America/Mexico_City' });
  }

  loadSales() {
    const fecha =
      this.salesFilterMode === 'hoy'
        ? this.getMexicoToday()
        : this.salesFilterMode === 'fecha'
          ? this.salesDateFilter
          : undefined;
    this.api.getPharmacySales(100, fecha).subscribe({
      next: (res) => {
        this.salesList = Array.isArray(res) ? res : [];
        this.cdr.detectChanges();
      },
      error: () => {}
    });
  }

  setSalesFilter(mode: 'hoy' | 'fecha' | 'todas') {
    this.salesFilterMode = mode;
    if (mode === 'hoy') {
      this.salesDateFilter = this.getMexicoToday();
    }
    this.loadSales();
  }

  get salesSummary() {
    let total = 0;
    let efectivo = 0;
    let tarjeta = 0;
    let transferencia = 0;
    let activeCount = 0;
    for (const s of this.salesList) {
      if ((s.estado || 'completada') === 'cancelada') continue;
      activeCount++;
      const t = Number(s.total || 0);
      total += t;
      const m = (s.metodo_pago || 'efectivo').toLowerCase();
      if (m === 'tarjeta') tarjeta += t;
      else if (m === 'transferencia') transferencia += t;
      else efectivo += t;
    }
    return {
      count: activeCount,
      total: Math.round(total * 100) / 100,
      efectivo: Math.round(efectivo * 100) / 100,
      tarjeta: Math.round(tarjeta * 100) / 100,
      transferencia: Math.round(transferencia * 100) / 100
    };
  }

  loadPurchases() {
    const fecha =
      this.purchasesFilterMode === 'hoy'
        ? this.getMexicoToday()
        : this.purchasesFilterMode === 'fecha'
          ? this.purchasesDateFilter
          : undefined;
    this.api.getPharmacyPurchases(100, fecha).subscribe({
      next: (res) => {
        this.purchasesList = Array.isArray(res) ? res : [];
        this.cdr.detectChanges();
      },
      error: () => {}
    });
  }

  setPurchasesFilter(mode: 'hoy' | 'fecha' | 'todas') {
    this.purchasesFilterMode = mode;
    if (mode === 'hoy') {
      this.purchasesDateFilter = this.getMexicoToday();
    }
    this.loadPurchases();
  }

  get purchasesSummary() {
    const active = this.purchasesList.filter(p => (p.estado || 'completada') !== 'cancelada');
    const total = active.reduce((acc, p) => acc + Number(p.total || 0), 0);
    return {
      count: active.length,
      total: Math.round(total * 100) / 100
    };
  }

  cancelSale(sale: any) {
    if (!sale || (sale.estado || 'completada') === 'cancelada') return;
    if (!confirm(`¿Cancelar la venta ${sale.folio_venta} y devolver sus productos al inventario?`)) return;
    this.api.cancelPharmacySale(sale.id).subscribe({
      next: () => {
        this.notify.success(`Venta ${sale.folio_venta} cancelada e inventario restaurado.`, 'Venta cancelada');
        this.loadData();
      },
      error: (err) => this.notify.error(err?.error?.detail || 'No se pudo cancelar la venta.', 'Error')
    });
  }

  cancelPurchase(purchase: any) {
    if (!purchase || (purchase.estado || 'completada') === 'cancelada') return;
    if (!confirm(`¿Cancelar la compra ${purchase.folio_compra} y descontar sus unidades del inventario?`)) return;
    this.api.cancelPharmacyPurchase(purchase.id).subscribe({
      next: () => {
        this.notify.success(`Compra ${purchase.folio_compra} cancelada e inventario ajustado.`, 'Compra cancelada');
        this.loadData();
      },
      error: (err) => this.notify.error(err?.error?.detail || 'No se pudo cancelar la compra.', 'Error')
    });
  }

  openDailyCut() {
    const fecha =
      this.salesFilterMode === 'hoy'
        ? this.getMexicoToday()
        : this.salesFilterMode === 'fecha'
          ? this.salesDateFilter
          : this.getMexicoToday();
    window.open(this.api.getDailyCutUrl(fecha), '_blank');
  }

  downloadCsv(kind: 'inventario' | 'ventas' | 'compras') {
    const fecha =
      kind === 'ventas'
        ? (this.salesFilterMode === 'hoy' ? this.getMexicoToday() : this.salesFilterMode === 'fecha' ? this.salesDateFilter : undefined)
        : kind === 'compras'
          ? (this.purchasesFilterMode === 'hoy' ? this.getMexicoToday() : this.purchasesFilterMode === 'fecha' ? this.purchasesDateFilter : undefined)
          : undefined;
    this.api.exportReportCsv(kind, fecha).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `reporte_${kind}.csv`;
        a.click();
        URL.revokeObjectURL(url);
      },
      error: () => this.notify.error('No se pudo exportar el archivo CSV.', 'Error')
    });
  }

  onPurchaseBarcodeEnter(codeInput?: string) {
    const code = (codeInput ?? this.purchaseBarcode).trim();
    if (!code) return;
    const local = this.stockList.find(p => (p.codigo_barras || '').trim() === code);
    if (local) {
      this.applyScannedProductToPurchase(local);
      this.purchaseBarcode = '';
      this.playBeep();
      return;
    }
    this.api.findPharmacyProductByBarcode(code).subscribe({
      next: (prod) => {
        this.applyScannedProductToPurchase(prod);
        this.purchaseBarcode = '';
        this.playBeep();
      },
      error: () => {
        // Si es producto nuevo, crear renglón con el código escaneado listo para llenar nombre/costo
        this.purchaseItems.unshift({
          product_id: null,
          codigo_barras: code,
          nombre: '',
          presentacion: '',
          cantidad: 1,
          costo_unitario: 0,
          precio_venta: null,
          lote: '',
          fecha_caducidad: ''
        });
        this.purchaseBarcode = '';
        this.notify.info(`Código ${code} agregado. Completa nombre y costo del nuevo producto.`, 'Producto nuevo');
      }
    });
  }

  private applyScannedProductToPurchase(prod: any) {
    const existing = this.purchaseItems.find(it => Number(it.product_id) === Number(prod.id));
    if (existing) {
      existing.cantidad = Number(existing.cantidad || 0) + 1;
      return;
    }
    const emptyRow = this.purchaseItems.find(it => !it.product_id && !it.nombre?.trim());
    if (emptyRow) {
      emptyRow.product_id = prod.id;
      emptyRow.codigo_barras = prod.codigo_barras || '';
      emptyRow.nombre = prod.nombre || '';
      emptyRow.presentacion = prod.presentacion || '';
      emptyRow.lote = prod.lote || '';
      emptyRow.fecha_caducidad = prod.fecha_caducidad || '';
    } else {
      this.purchaseItems.push({
        product_id: prod.id,
        codigo_barras: prod.codigo_barras || '',
        nombre: prod.nombre || '',
        presentacion: prod.presentacion || '',
        cantidad: 1,
        costo_unitario: 0,
        precio_venta: null,
        lote: prod.lote || '',
        fecha_caducidad: prod.fecha_caducidad || ''
      });
    }
  }

  get purchaseDraftTotal(): number {
    return this.purchaseItems.reduce((acc, it) => acc + (Number(it.cantidad || 0) * Number(it.costo_unitario || 0)), 0);
  }

  addPurchaseItem() {
    this.purchaseItems.push({
      product_id: null,
      codigo_barras: '',
      nombre: '',
      presentacion: '',
      cantidad: 1,
      costo_unitario: 0,
      precio_venta: null,
      lote: '',
      fecha_caducidad: ''
    });
  }

  removePurchaseItem(idx: number) {
    if (this.purchaseItems.length > 1) {
      this.purchaseItems.splice(idx, 1);
    }
  }

  onPurchaseProductSelect(it: any) {
    if (!it.product_id) return;
    const found = this.stockList.find(s => Number(s.id) === Number(it.product_id));
    if (found) {
      it.nombre = found.nombre || '';
      it.presentacion = found.presentacion || '';
      it.codigo_barras = found.codigo_barras || '';
      it.lote = found.lote || '';
      it.fecha_caducidad = found.fecha_caducidad || '';
    }
  }

  savePurchase() {
    if (!this.purchaseForm.proveedor.trim()) {
      this.notify.warning('Ingresa el nombre del proveedor.', 'Dato requerido');
      return;
    }
    const validItems = this.purchaseItems.filter(it => it.nombre?.trim() && Number(it.cantidad) > 0);
    if (validItems.length === 0) {
      this.notify.warning('Agrega al menos un producto con nombre y cantidad mayor a 0.', 'Sin productos');
      return;
    }
    this.savingPurchase = true;
    const payload = {
      ...this.purchaseForm,
      items: validItems.map(it => ({
        product_id: it.product_id ? Number(it.product_id) : null,
        codigo_barras: it.codigo_barras || '',
        nombre: it.nombre.trim(),
        presentacion: it.presentacion || 'Pieza',
        cantidad: Number(it.cantidad),
        costo_unitario: Number(it.costo_unitario || 0),
        precio_venta: it.precio_venta !== null && it.precio_venta !== '' ? Number(it.precio_venta) : null,
        lote: it.lote || '',
        fecha_caducidad: it.fecha_caducidad || ''
      }))
    };
    this.api.createPharmacyPurchase(payload).subscribe({
      next: (res) => {
        this.savingPurchase = false;
        this.showPurchaseForm = false;
        this.purchaseForm = {
          proveedor: '',
          folio_factura: '',
          metodo_pago: 'efectivo',
          notas: '',
          fecha: this.getMexicoToday()
        };
        this.purchaseItems = [
          { product_id: null, codigo_barras: '', nombre: '', presentacion: '', cantidad: 1, costo_unitario: 0, precio_venta: null, lote: '', fecha_caducidad: '' }
        ];
        this.notify.success(`Compra ${res.folio_compra} registrada e inventario actualizado.`, 'Compra guardada');
        this.loadData();
      },
      error: (err) => {
        this.savingPurchase = false;
        this.notify.error(err?.error?.detail || 'No se pudo registrar la compra.', 'Error');
      }
    });
  }

  get pendingPrescriptions() {
    return this.prescriptions.filter(p => p.estado_dispensario !== 'surtida_total');
  }

  getExpiryStatus(fechaCaducidad?: string): { state: 'expired' | 'soon' | 'ok' | 'none'; label: string; daysLeft: number | null } {
    const raw = (fechaCaducidad || '').trim();
    if (!raw || !/^\d{4}-\d{2}-\d{2}$/.test(raw)) {
      return { state: 'none', label: 'Sin fecha', daysLeft: null };
    }
    const todayStr = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Mexico_City' });
    const [ty, tm, td] = todayStr.split('-').map(Number);
    const [ey, em, ed] = raw.split('-').map(Number);
    const todayMs = Date.UTC(ty, tm - 1, td);
    const expMs = Date.UTC(ey, em - 1, ed);
    const daysLeft = Math.round((expMs - todayMs) / 86400000);

    if (daysLeft < 0) {
      return { state: 'expired', label: 'Caducado', daysLeft };
    }
    if (daysLeft === 0) {
      return { state: 'soon', label: 'Vence hoy', daysLeft: 0 };
    }
    if (daysLeft <= 60) {
      return { state: 'soon', label: `Vence en ${daysLeft}d`, daysLeft };
    }
    return { state: 'ok', label: 'Vigente', daysLeft };
  }

  get expiredCount(): number {
    return this.stockList.filter(s => this.getExpiryStatus(s.fecha_caducidad).state === 'expired').length;
  }

  get expiringSoonCount(): number {
    return this.stockList.filter(s => this.getExpiryStatus(s.fecha_caducidad).state === 'soon').length;
  }

  get filteredInventoryList(): any[] {
    if (this.inventoryFilter === 'caducados') {
      return this.stockList.filter(s => this.getExpiryStatus(s.fecha_caducidad).state === 'expired');
    }
    if (this.inventoryFilter === 'por_caducar') {
      return this.stockList.filter(s => this.getExpiryStatus(s.fecha_caducidad).state === 'soon');
    }
    if (this.inventoryFilter === 'stock_bajo') {
      return this.stockList.filter(s => Number(s.stock_actual || 0) <= Number(s.stock_minimo || 0));
    }
    return this.stockList;
  }

  get filteredPosProducts(): any[] {
    const q = this.barcodeQuery.trim().toLowerCase();
    if (!q) return this.stockList;
    return this.stockList.filter(p =>
      (p.nombre || '').toLowerCase().includes(q) ||
      (p.sustancia_activa || '').toLowerCase().includes(q) ||
      (p.codigo_barras || '').toLowerCase().includes(q) ||
      (p.lote || '').toLowerCase().includes(q)
    );
  }

  onBarcodeEnter() {
    const code = this.barcodeQuery.trim();
    if (!code) return;

    // 1. Coincidencia exacta local por código de barras o lote
    const exactLocal = this.stockList.find(
      p => (p.codigo_barras || '').trim() === code || (p.lote || '').trim().toLowerCase() === code.toLowerCase()
    );
    if (exactLocal) {
      this.addToCart(exactLocal);
      this.barcodeQuery = '';
      this.playBeep();
      this.focusBarcodeInput();
      return;
    }

    // 2. Consultar en backend por código de barras
    this.api.findPharmacyProductByBarcode(code).subscribe({
      next: (prod) => {
        this.addToCart(prod);
        this.barcodeQuery = '';
        this.playBeep();
        this.focusBarcodeInput();
      },
      error: () => {
        // Si no es código exacto pero hay 1 coincidencia por nombre, agregarla
        const matches = this.filteredPosProducts;
        if (matches.length === 1) {
          this.addToCart(matches[0]);
          this.barcodeQuery = '';
          this.playBeep();
        } else {
          this.notify.warning(`No se encontró ningún medicamento con código "${code}".`, 'Código no registrado');
        }
        this.focusBarcodeInput();
      }
    });
  }

  addToCart(product: any) {
    if (!product || product.stock_actual <= 0) {
      this.notify.warning(`"${product?.nombre || 'Producto'}" no tiene existencias disponibles.`, 'Sin stock');
      return;
    }

    const exp = this.getExpiryStatus(product.fecha_caducidad);
    if (exp.state === 'expired') {
      this.notify.error(
        `"${product.nombre}" está caducado (${product.fecha_caducidad}) y no se puede vender.`,
        'Medicamento caducado'
      );
      return;
    }
    if (exp.state === 'soon') {
      this.notify.warning(
        `"${product.nombre}" está próximo a caducar (${exp.label} • ${product.fecha_caducidad}).`,
        'Próximo a caducar'
      );
    }

    const existing = this.cart.find(c => c.product_id === product.id);
    if (existing) {
      if (existing.cantidad >= product.stock_actual) {
        this.notify.warning(`Stock máximo alcanzado para ${product.nombre} (${product.stock_actual}).`, 'Stock límite');
        return;
      }
      existing.cantidad += 1;
    } else {
      this.cart.push({
        product_id: product.id,
        codigo_barras: product.codigo_barras || '',
        nombre: product.nombre,
        presentacion: product.presentacion || '',
        precio_unitario: Number(product.precio_unitario || 0),
        stock_actual: Number(product.stock_actual || 0),
        cantidad: 1
      });
    }
    this.cdr.detectChanges();
  }

  updateCartQty(item: PosCartItem, delta: number) {
    const nextQty = item.cantidad + delta;
    if (nextQty <= 0) {
      this.removeFromCart(item.product_id);
      return;
    }
    if (nextQty > item.stock_actual) {
      this.notify.warning(`Solo hay ${item.stock_actual} unidades en existencia.`, 'Stock máximo');
      return;
    }
    item.cantidad = nextQty;
    this.cdr.detectChanges();
  }

  removeFromCart(productId: number) {
    this.cart = this.cart.filter(c => c.product_id !== productId);
    this.cdr.detectChanges();
  }

  clearCart() {
    this.cart = [];
    this.descuento = 0;
    this.montoRecibido = null;
    this.clienteNombre = 'Público en General';
    this.cdr.detectChanges();
    this.focusBarcodeInput();
  }

  get cartSubtotal(): number {
    return this.cart.reduce((acc, it) => acc + it.precio_unitario * it.cantidad, 0);
  }

  get cartTotal(): number {
    return Math.max(0, this.cartSubtotal - Math.max(0, Number(this.descuento) || 0));
  }

  get cartChange(): number {
    if (this.metodoPago !== 'efectivo') return 0;
    const rec = Number(this.montoRecibido || 0);
    return rec > this.cartTotal ? rec - this.cartTotal : 0;
  }

  completeSale() {
    if (this.cart.length === 0 || this.processingSale) return;
    if (this.metodoPago === 'efectivo' && this.montoRecibido !== null && Number(this.montoRecibido) > 0 && Number(this.montoRecibido) < this.cartTotal) {
      this.notify.warning('El monto recibido es menor al total a cobrar.', 'Pago insuficiente');
      return;
    }

    this.processingSale = true;
    this.cdr.detectChanges();

    const payload = {
      cliente_nombre: (this.clienteNombre || 'Público en General').trim(),
      metodo_pago: this.metodoPago,
      descuento: Math.max(0, Number(this.descuento) || 0),
      monto_recibido: this.metodoPago === 'efectivo' ? (Number(this.montoRecibido) || this.cartTotal) : this.cartTotal,
      cajero: this.auth.currentUser?.full_name || this.auth.currentUser?.username || 'Farmacia',
      items: this.cart.map(c => ({ product_id: c.product_id, cantidad: c.cantidad }))
    };

    this.api.createPharmacySale(payload).subscribe({
      next: (res) => {
        this.processingSale = false;
        this.lastCompletedSale = res;
        this.notify.success(`Venta ${res.folio_venta} registrada por $${Number(res.total).toFixed(2)} MXN.`, 'Venta completada');
        this.clearCart();
        this.loadData();
      },
      error: (err) => {
        this.processingSale = false;
        this.notify.error(err?.error?.detail || 'No se pudo completar la venta.', 'Error en cobro');
        this.cdr.detectChanges();
      }
    });
  }

  // ==================== ESCÁNER CON CÁMARA DEL CELULAR ====================
  async openCameraScanner(target: 'pos' | 'product_form' | 'purchase_form' = 'pos') {
    this.scannerTarget = target;
    this.scannerOpen = true;
    this.scannerError = '';
    this.cdr.detectChanges();

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      this.scannerError = 'Este navegador no permite acceso a la cámara. Usa HTTPS o un lector USB/Bluetooth.';
      this.cdr.detectChanges();
      return;
    }

    const BarcodeDetectorCtor = (window as any).BarcodeDetector;
    this.scannerSupported = Boolean(BarcodeDetectorCtor);

    try {
      this.mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false
      });

      setTimeout(() => {
        const video = this.scannerVideo?.nativeElement;
        if (video && this.mediaStream) {
          video.srcObject = this.mediaStream;
          video.play().catch(() => {});
        }
      }, 60);

      if (!BarcodeDetectorCtor) {
        this.scannerError = 'Tu navegador móvil no incluye BarcodeDetector nativo (ej. iOS Safari antiguo). Puedes usar Chrome en Android o escribir/escanear con lector USB.';
        this.cdr.detectChanges();
        return;
      }

      const detector = new BarcodeDetectorCtor({
        formats: ['ean_13', 'ean_8', 'upc_a', 'upc_e', 'code_128', 'code_39', 'qr_code']
      });

      this.scanTimer = setInterval(async () => {
        const video = this.scannerVideo?.nativeElement;
        if (!video || video.readyState < 2) return;
        try {
          const codes = await detector.detect(video);
          if (codes && codes.length > 0) {
            const raw = (codes[0].rawValue || '').trim();
            const now = Date.now();
            if (raw && (raw !== this.lastScannedCode || now - this.lastScannedAt > 1800)) {
              this.lastScannedCode = raw;
              this.lastScannedAt = now;
              this.handleCameraScannedCode(raw);
            }
          }
        } catch {}
      }, 300);
    } catch (err: any) {
      this.scannerError = 'No se pudo abrir la cámara. Verifica los permisos de cámara del navegador.';
      this.cdr.detectChanges();
    }
  }

  private handleCameraScannedCode(code: string) {
    this.playBeep();
    if (navigator.vibrate) {
      try { navigator.vibrate(80); } catch {}
    }

    if (this.scannerTarget === 'product_form') {
      this.productForm.codigo_barras = code;
      this.notify.success(`Código capturado: ${code}`, 'Código escaneado');
      this.stopCameraScanner();
      return;
    }

    if (this.scannerTarget === 'purchase_form') {
      this.onPurchaseBarcodeEnter(code);
      this.stopCameraScanner();
      return;
    }

    this.barcodeQuery = code;
    this.onBarcodeEnter();
    this.stopCameraScanner();
  }

  stopCameraScanner() {
    if (this.scanTimer) {
      clearInterval(this.scanTimer);
      this.scanTimer = null;
    }
    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach(t => t.stop());
      this.mediaStream = null;
    }
    this.scannerOpen = false;
    this.cdr.detectChanges();
  }

  private playBeep() {
    try {
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(1180, ctx.currentTime);
      gain.gain.setValueAtTime(0.08, ctx.currentTime);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + 0.08);
    } catch {}
  }

  // ==================== INVENTARIO: CREAR / EDITAR PRODUCTO ====================
  openNewProductForm() {
    this.editingProductId = null;
    this.productForm = {
      codigo_barras: '',
      nombre: '',
      sustancia_activa: '',
      presentacion: '',
      stock_actual: 10,
      stock_minimo: 5,
      precio_unitario: 0,
      lote: '',
      fecha_caducidad: ''
    };
    this.showProductForm = true;
    this.cdr.detectChanges();
  }

  openEditProductForm(s: any) {
    this.editingProductId = s.id;
    this.productForm = {
      codigo_barras: s.codigo_barras || '',
      nombre: s.nombre || '',
      sustancia_activa: s.sustancia_activa || '',
      presentacion: s.presentacion || '',
      stock_actual: Number(s.stock_actual ?? 0),
      stock_minimo: Number(s.stock_minimo ?? 5),
      precio_unitario: Number(s.precio_unitario ?? 0),
      lote: s.lote || '',
      fecha_caducidad: s.fecha_caducidad || ''
    };
    this.showProductForm = true;
    this.cdr.detectChanges();
  }

  saveProduct() {
    if (!this.productForm.nombre.trim() || !this.productForm.presentacion.trim()) {
      this.notify.warning('Ingresa al menos nombre y presentación del medicamento.', 'Datos incompletos');
      return;
    }

    this.savingProduct = true;
    this.cdr.detectChanges();

    const req$ = this.editingProductId
      ? this.api.updatePharmacyProduct(this.editingProductId, this.productForm)
      : this.api.createPharmacyProduct(this.productForm);

    req$.subscribe({
      next: () => {
        this.savingProduct = false;
        this.showProductForm = false;
        this.notify.success('Producto guardado en el catálogo de farmacia.', 'Inventario actualizado');
        this.loadData();
      },
      error: (err) => {
        this.savingProduct = false;
        this.notify.error(err?.error?.detail || 'No se pudo guardar el producto.', 'Error');
        this.cdr.detectChanges();
      }
    });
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
