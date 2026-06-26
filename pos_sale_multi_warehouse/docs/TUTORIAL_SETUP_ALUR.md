# Tutorial Setup dan Alur Kerja POS Sale Multi Warehouse

Modul ini dipakai untuk alur penjualan yang dibayar lewat POS, tetapi barang
diambil dari beberapa gudang berbeda. Tujuannya:

- Setiap sales order line menyimpan gudang fulfillment masing-masing.
- Setelah dibayar lewat POS, route line berubah ke route POS sesuai gudangnya.
- POS picking tidak digabung semua ke gudang Toko kalau line berasal dari gudang berbeda.
- Checker tetap bisa memvalidasi pengambilan barang sesuai workflow cashier-checker.

## Modul Terkait

Pastikan modul berikut terpasang dan aktif:

- `sale_cashier_checker`
- `pos_sale_multi_warehouse`
- `point_of_sale`
- `sale_stock`
- `stock`

## Setup Gudang

1. Buka `Inventory > Configuration > Warehouses`.
2. Pastikan setiap gudang punya operation type POS.
   Contoh:
   - Toko memakai sequence `TKDA/POS/...`
   - Basement memakai sequence `GBDA/POS/...`
   - Lesanpuro memakai sequence `GLDA/POS/...`
3. Pastikan lokasi stock masing-masing gudang benar.
   Contoh:
   - Toko -> `TKDA/Stock`
   - Basement -> `GBDA/Stock`
   - Lesanpuro -> `GLDA/Stock`

## Setup Route POS

Setiap gudang harus punya route POS aktif dan selectable di sales order line.

Contoh route:

- `Toko: POS`
- `Basement: POS`
- `Parfum: POS`
- `nuskam: POS`
- `lesanpuro: POS`

Checklist route:

- `Active` harus aktif.
- `Selectable on Sales Order Line` harus aktif.
- Stock rule route harus mengambil barang dari lokasi stock gudang yang benar.
  Contoh `Basement: POS` harus memakai source location `GBDA/Stock`.

## Setup POS Config

1. Buka `Point of Sale > Configuration > Point of Sale`.
2. Pilih POS yang dipakai cashier, misalnya `Shop`.
3. Pastikan field warehouse tetap warehouse utama POS, misalnya `Toko`.
4. Isi route POS default, misalnya `Toko: POS`.

Catatan: route POS default ini dipakai untuk line biasa. Untuk line yang berasal
dari sales order multi warehouse, modul akan mencari route POS berdasarkan
warehouse line tersebut.

## Setup Sales Order

1. Buat quotation.
2. Aktifkan `Multi Warehouse` jika barang diambil dari lebih dari satu gudang.
3. Pada setiap order line, isi `Fulfillment Warehouse`.
   Contoh:
   - Line 1 qty 5 dari `Toko`
   - Line 2 qty 7 dari `Basement`
   - Line 3 qty 8 dari `Lesanpuro`
4. Klik `Send to Cashier`.

Pada tahap ini belum ada picking yang divalidasi. Order menunggu pembayaran.

## Alur Pembayaran POS

1. Cashier membuka POS.
2. Cashier memanggil order dari POS Sale.
3. Customer membayar.
4. Saat POS order menjadi paid:
   - Sistem membuat cashier payment.
   - Sales order dikonfirmasi jika masih draft/sent.
   - Sales order line dipaksa memakai route POS sesuai warehouse line.
   - Link delivery POS standar ke sale order line dilepas supaya delivered qty tidak otomatis naik sebelum checker selesai.

## Cara Kerja Route

Untuk order multi warehouse, route tidak boleh menjadi satu route `Toko: POS`
untuk semua line.

Mapping yang benar:

- Line warehouse `Toko` -> route `Toko: POS`
- Line warehouse `Basement` -> route `Basement: POS`
- Line warehouse `Lesanpuro` -> route `lesanpuro: POS`

Jika route POS gudang tidak ditemukan, sistem akan menolak proses dan meminta
route POS dikonfigurasi.

## Cara Kerja POS Picking

Odoo standar membuat POS picking dari warehouse POS Config. Jika POS Config
warehouse adalah `Toko`, semua line bisa masuk ke satu picking `TKDA/POS/...`.

Modul ini memperbaiki alur tersebut:

- POS line yang berasal dari sales order line dibaca warehouse fulfillment-nya.
- POS line dikelompokkan per warehouse.
- Sistem membuat picking POS per warehouse.

Contoh hasil yang benar:

- Barang dari Toko -> `TKDA/POS/...`
- Barang dari Basement -> `GBDA/POS/...`
- Barang dari Lesanpuro -> `GLDA/POS/...`

Dengan begitu stock keluar dari lokasi gudang yang benar.

## Alur Checker

1. Setelah pembayaran confirmed, delivery/picking yang relevan masuk status checker.
2. Inventory Checker melihat picking yang perlu dicek.
3. Checker memastikan barang fisik sesuai.
4. Checker klik `Items Checked`.
5. Checker melakukan validate picking.

Sales user tidak bisa memvalidasi delivery cashier-checker sebelum pembayaran
dan sebelum checker menandai barang sudah dicek.

## Validasi Setelah Setup

Gunakan skenario uji berikut:

1. Buat quotation multi warehouse:
   - 5 pcs Toko
   - 7 pcs Basement
   - 8 pcs Lesanpuro
2. Send to Cashier.
3. Bayar dari POS.
4. Cek sales order line:
   - Toko harus route `Toko: POS`
   - Basement harus route `Basement: POS`
   - Lesanpuro harus route `lesanpuro: POS`
5. Cek picking POS:
   - Jangan hanya ada satu `TKDA/POS/...` untuk semua barang.
   - Harus ada picking sesuai gudang asal barang.

## Troubleshooting

### Semua barang masuk ke `TKDA/POS/...`

Penyebab:

- POS line tidak punya relasi ke sales order line.
- Sales order line tidak punya fulfillment warehouse.
- Modul belum di-upgrade atau Odoo belum direstart setelah update.

Solusi:

1. Upgrade modul `pos_sale_multi_warehouse`.
2. Restart service Odoo.
3. Pastikan POS order dibuat dari sales order, bukan input manual produk biasa.

### Route masih `Deliver in 2 steps`

Penyebab:

- Payment belum diproses dari POS.
- Route POS gudang belum aktif atau belum sale selectable.
- Order dibuat sebelum perbaikan modul dan belum dikoreksi.

Solusi:

1. Pastikan route POS per gudang aktif.
2. Upgrade modul.
3. Untuk data lama yang sudah paid, koreksi route line secara terkontrol.

### Route semua line menjadi `Toko: POS`

Penyebab:

- POS Config route dipakai sebagai fallback untuk semua line.

Solusi:

- Pastikan modul versi terbaru sudah aktif. Modul sekarang memilih route POS
  berdasarkan warehouse setiap sales order line.

## Catatan Data Lama

Picking yang sudah `done` tidak boleh diedit langsung. Jika ada POS picking lama
yang salah gudang, buat picking koreksi:

- Return/masukkan kembali qty yang salah keluar dari gudang asal yang keliru.
- Buat outgoing picking dari gudang yang benar.

Contoh koreksi yang pernah dilakukan:

- `TKDA/POS/00087`: mengembalikan qty 15 dari Customer ke Toko.
- `GBDA/POS/00003`: mengeluarkan qty 7 dari Basement.
- `GLDA/POS/00001`: mengeluarkan qty 8 dari Lesanpuro.
