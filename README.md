# SIGAB-KT

Prototipe estimasi sumber daya batubara berbasis peta untuk tugas mata kuliah Kolaborasi dan Jejaring, Kelompok 8, Fakultas Teknik UGM.

Program membaca data titik bor, menghitung tonase per kelas sumber daya (terukur, tertunjuk, tereka) dengan metode lingkaran daerah pengaruh mengacu SNI 5015:2019, lalu menampilkan hasilnya dalam tabel Excel dan peta interaktif.

## Cara menjalankan

1. Pasang Python 3.11 atau lebih baru.
2. Pasang library yang dibutuhkan:
   ```
   pip install pandas openpyxl folium pyproj
   ```
3. Letakkan `data_bor.csv` (atau `data_bor.xlsx`) satu folder dengan `sistem_sumberdaya.py`.
4. Jalankan:
   ```
   python sistem_sumberdaya.py
   ```

Hasilnya berupa `hasil_sumberdaya.xlsx` dan `peta_sumberdaya.html` (buka dengan browser).

## Format data

| Kolom | Isi | Satuan |
|---|---|---|
| kode_bor | nama titik bor | - |
| easting | koordinat X UTM | m |
| northing | koordinat Y UTM | m |
| tebal_m | tebal lapisan batubara | m |
| densitas | berat jenis batubara | ton/m³ |
| kalori | nilai kalori (opsional) | kkal/kg |

## Pengaturan

Jari-jari daerah pengaruh, tebal minimum, ukuran grid, dan sistem koordinat (EPSG) dapat diubah di bagian atas `sistem_sumberdaya.py`.

## Catatan

`data_bor.csv` berisi data sintetis untuk uji coba dan tidak menggambarkan potensi sumber daya pada lokasi mana pun.

## Anggota

Fitria Dinda Kartika (Teknik Industri), Jumiyati (Teknologi Informasi), Muhammad Rifa'i Mukti (Teknik Geologi), Zenedine Zidane (Teknik Geomatika)
