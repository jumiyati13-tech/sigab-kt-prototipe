"""
SIGAB-KT: estimasi sumber daya batubara dan peta interaktif.

Jalankan: python sistem_sumberdaya.py
Input  : data_bor.csv atau data_bor.xlsx
Output : hasil_sumberdaya.xlsx dan peta_sumberdaya.html
"""

import os
import time

import numpy as np
import pandas as pd

# --- pengaturan ---
FILE_DATA = "data_bor"          # tanpa ekstensi
EPSG_UTM = 32750                # WGS 84 / UTM 50S (49S = 32749)

# jari-jari daerah pengaruh (m), sesuaikan dengan kompleksitas geologi
JARI_JARI = {
    "Terukur": 250,
    "Tertunjuk": 500,
    "Tereka": 1000,
}
TEBAL_MINIMUM = 1.0             # m
UKURAN_GRID = 10                # m

FILE_EXCEL = "hasil_sumberdaya.xlsx"
FILE_PETA = "peta_sumberdaya.html"

KOLOM_WAJIB = ["kode_bor", "easting", "northing", "tebal_m", "densitas"]
URUTAN_KELAS = ["Terukur", "Tertunjuk", "Tereka"]
WARNA_KELAS = {"Terukur": "#1a9850", "Tertunjuk": "#fdae61", "Tereka": "#d73027"}


def baca_data():
    if os.path.exists(FILE_DATA + ".xlsx"):
        df = pd.read_excel(FILE_DATA + ".xlsx")
        sumber = FILE_DATA + ".xlsx"
    elif os.path.exists(FILE_DATA + ".csv"):
        # pemisah koma / titik koma
        df = pd.read_csv(FILE_DATA + ".csv", sep=None, engine="python")
        sumber = FILE_DATA + ".csv"
    else:
        raise SystemExit(f"File {FILE_DATA}.csv atau {FILE_DATA}.xlsx tidak ditemukan di folder ini.")

    df.columns = [str(c).strip().lower() for c in df.columns]
    kurang = [k for k in KOLOM_WAJIB if k not in df.columns]
    if kurang:
        raise SystemExit(f"Kolom berikut tidak ada di {sumber}: {', '.join(kurang)}")

    for k in ["easting", "northing", "tebal_m", "densitas"] + (["kalori"] if "kalori" in df.columns else []):
        # dukung koma desimal
        df[k] = pd.to_numeric(df[k].astype(str).str.replace(",", ".", regex=False), errors="coerce")

    kosong = df[["easting", "northing", "tebal_m", "densitas"]].isna().any(axis=1)
    if kosong.any():
        print(f"Peringatan: {kosong.sum()} baris dilewati karena ada angka yang kosong/tidak valid: "
              f"{', '.join(df.loc[kosong, 'kode_bor'].astype(str))}")
        df = df[~kosong]

    df = df.reset_index(drop=True)
    print(f"Data terbaca dari {sumber}: {len(df)} titik bor")
    return df


def hitung_sumberdaya(df):
    r_maks = max(JARI_JARI.values())
    xmin, xmax = df.easting.min() - r_maks, df.easting.max() + r_maks
    ymin, ymax = df.northing.min() - r_maks, df.northing.max() + r_maks

    xs = np.arange(xmin + UKURAN_GRID / 2, xmax, UKURAN_GRID)
    ys = np.arange(ymin + UKURAN_GRID / 2, ymax, UKURAN_GRID)
    gx, gy = np.meshgrid(xs, ys)
    gx, gy = gx.ravel(), gy.ravel()

    # titik bor terdekat untuk tiap sel
    jarak_min = np.full(gx.shape, np.inf)
    terdekat = np.zeros(gx.shape, dtype=int)
    for i, (bx, by) in enumerate(zip(df.easting.values, df.northing.values)):
        d = np.hypot(gx - bx, gy - by)
        lebih_dekat = d < jarak_min
        jarak_min[lebih_dekat] = d[lebih_dekat]
        terdekat[lebih_dekat] = i

    # kelas menurut jarak
    kelas = np.full(gx.shape, "", dtype=object)
    for nama in reversed(URUTAN_KELAS):
        kelas[jarak_min <= JARI_JARI[nama]] = nama

    luas_kotak = UKURAN_GRID * UKURAN_GRID
    tebal = df.tebal_m.values[terdekat]
    dens = df.densitas.values[terdekat]
    dihitung = (kelas != "") & (tebal >= TEBAL_MINIMUM)
    tonase = np.where(dihitung, luas_kotak * tebal * dens, 0.0)

    sel = pd.DataFrame({"bor": terdekat, "kelas": kelas, "tonase": tonase, "dihitung": dihitung})
    sel = sel[sel.dihitung]

    per_bor = (sel.pivot_table(index="bor", columns="kelas", values="tonase", aggfunc="sum", fill_value=0)
               .reindex(columns=URUTAN_KELAS, fill_value=0)
               .reindex(range(len(df)), fill_value=0))
    per_bor["Total"] = per_bor.sum(axis=1)
    per_bor.insert(0, "kode_bor", df.kode_bor.values)
    per_bor.insert(1, "tebal_m", df.tebal_m.values)
    per_bor.insert(2, "densitas", df.densitas.values)
    if "kalori" in df.columns:
        per_bor.insert(3, "kalori", df.kalori.values)
    per_bor = per_bor.reset_index(drop=True)

    rows = []
    for nama in URUTAN_KELAS:
        s = sel[sel.kelas == nama]
        rows.append({
            "Kelas": nama,
            "Jari-jari (m)": JARI_JARI[nama],
            "Luas (ha)": len(s) * luas_kotak / 10_000,
            "Tonase (ton)": s.tonase.sum(),
        })
    ringkas = pd.DataFrame(rows)
    ringkas.loc[len(ringkas)] = {"Kelas": "Total", "Jari-jari (m)": None,
                                 "Luas (ha)": ringkas["Luas (ha)"].sum(),
                                 "Tonase (ton)": ringkas["Tonase (ton)"].sum()}
    return ringkas, per_bor


def simpan_excel(df, ringkas, per_bor, waktu):
    parameter = pd.DataFrame([
        ["Sistem koordinat (EPSG)", str(EPSG_UTM)],
        ["Jari-jari terukur (m)", str(JARI_JARI["Terukur"])],
        ["Jari-jari tertunjuk (m)", str(JARI_JARI["Tertunjuk"])],
        ["Jari-jari tereka (m)", str(JARI_JARI["Tereka"])],
        ["Tebal minimum (m)", str(TEBAL_MINIMUM)],
        ["Ukuran grid (m)", str(UKURAN_GRID)],
        ["Jumlah titik bor", str(len(df))],
        ["Waktu hitung (detik)", f"{waktu:.2f}"],
    ], columns=["Parameter", "Nilai"])
    with pd.ExcelWriter(FILE_EXCEL, engine="openpyxl") as w:
        ringkas.round(2).to_excel(w, sheet_name="Ringkasan", index=False)
        per_bor.round(2).to_excel(w, sheet_name="Per Titik Bor", index=False)
        df.to_excel(w, sheet_name="Data Masukan", index=False)
        parameter.to_excel(w, sheet_name="Parameter", index=False)
        for ws in w.book.worksheets:
            for col in ws.columns:
                lebar = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(lebar + 3, 40)
    print(f"Tabel hasil disimpan: {FILE_EXCEL}")


def ke_lintang_bujur(df):
    from pyproj import Transformer
    t = Transformer.from_crs(f"EPSG:{EPSG_UTM}", "EPSG:4326", always_xy=True)
    lon, lat = t.transform(df.easting.values, df.northing.values)
    return np.asarray(lat), np.asarray(lon)


def fmt(angka):
    return f"{angka:,.0f}".replace(",", ".")


def buat_peta(df, ringkas, per_bor):
    import folium

    lat, lon = ke_lintang_bujur(df)
    peta = folium.Map(location=[lat.mean(), lon.mean()], zoom_start=15, tiles=None)
    folium.TileLayer("OpenStreetMap", name="Peta jalan").add_to(peta)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery", name="Citra satelit").add_to(peta)

    for nama in reversed(URUTAN_KELAS):
        grup = folium.FeatureGroup(name=f"Daerah pengaruh {nama} ({JARI_JARI[nama]} m)")
        for la, lo in zip(lat, lon):
            folium.Circle(location=[la, lo], radius=JARI_JARI[nama], color=WARNA_KELAS[nama],
                          weight=1, fill=True, fill_color=WARNA_KELAS[nama], fill_opacity=0.12).add_to(grup)
        grup.add_to(peta)

    grup_bor = folium.FeatureGroup(name="Titik bor")
    for i, row in per_bor.iterrows():
        isi = (f"<b>{row.kode_bor}</b><br>"
               f"Tebal: {row.tebal_m} m<br>Densitas: {row.densitas} ton/m&sup3;<br>")
        if "kalori" in per_bor.columns:
            isi += f"Kalori: {fmt(row.kalori)} kkal/kg<br>"
        isi += (f"<hr style='margin:4px 0'>"
                f"Terukur: {fmt(row.Terukur)} ton<br>Tertunjuk: {fmt(row.Tertunjuk)} ton<br>"
                f"Tereka: {fmt(row.Tereka)} ton<br><b>Total: {fmt(row.Total)} ton</b>")
        folium.CircleMarker(location=[lat[i], lon[i]], radius=6, color="#000", weight=1,
                            fill=True, fill_color="#222", fill_opacity=0.9,
                            tooltip=row.kode_bor, popup=folium.Popup(isi, max_width=250)).add_to(grup_bor)
    grup_bor.add_to(peta)
    folium.LayerControl(collapsed=False).add_to(peta)

    baris = "".join(
        f"<tr><td><span style='display:inline-block;width:12px;height:12px;background:{WARNA_KELAS[k]};"
        f"opacity:.7;margin-right:6px'></span>{k}</td>"
        f"<td style='text-align:right;padding-left:10px'>{fmt(t)} ton</td></tr>"
        for k, t in zip(ringkas.Kelas[:-1], ringkas["Tonase (ton)"][:-1]))
    total = ringkas["Tonase (ton)"].iloc[-1]
    kotak = f"""
    <div style="position:fixed;bottom:24px;left:24px;z-index:9999;background:white;padding:10px 14px;
                border-radius:8px;box-shadow:0 1px 6px rgba(0,0,0,.3);font:13px Arial,sans-serif">
      <b>Estimasi Sumberdaya Batubara</b><br>
      <span style="color:#666">SIGAB-KT &middot; Kelompok 8</span>
      <table style="margin-top:6px">{baris}
        <tr><td><b>Total</b></td><td style="text-align:right;padding-left:10px"><b>{fmt(total)} ton</b></td></tr>
      </table>
    </div>"""
    peta.get_root().html.add_child(folium.Element(kotak))
    peta.fit_bounds([[lat.min(), lon.min()], [lat.max(), lon.max()]], padding=(40, 40))
    peta.save(FILE_PETA)
    print(f"Peta disimpan: {FILE_PETA}")


if __name__ == "__main__":
    data = baca_data()
    mulai = time.perf_counter()
    ringkasan, per_titik = hitung_sumberdaya(data)
    durasi = time.perf_counter() - mulai

    print("\nRINGKASAN ESTIMASI SUMBERDAYA")
    tampil = ringkasan.copy()
    tampil["Luas (ha)"] = tampil["Luas (ha)"].map(lambda v: f"{v:,.2f}")
    tampil["Tonase (ton)"] = tampil["Tonase (ton)"].map(fmt)
    tampil["Jari-jari (m)"] = tampil["Jari-jari (m)"].map(lambda v: "" if pd.isna(v) else int(v))
    print(tampil.to_string(index=False))
    print(f"\nWaktu hitung: {durasi:.2f} detik\n")

    simpan_excel(data, ringkasan, per_titik, durasi)
    buat_peta(data, ringkasan, per_titik)
