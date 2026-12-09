# Aplikasi Web Semantik: Domain Perlengkapan Kos

Proyek akhir mata kuliah **Semantic Web (TIK4091)** — Program Studi Teknik Informatika, Jurusan Teknik Elektro, Fakultas Teknik, Universitas Sam Ratulangi (2026).

Aplikasi ini mengimplementasikan ontologi **`PerlengkapanKos.owl`** dengan penalaran deduktif (*OWL-RL Reasoning*) dan kueri **SPARQL** menggunakan kerangka kerja **Python Flask**, **`rdflib`**, dan **`owlrl`**.

---

## Video Demo
[![Video Demo Perlengkapan Kos](https://img.youtube.com/vi/XGFY_oabE_U/hqdefault.jpg)](https://youtu.be/XGFY_oabE_U)

Tautan: https://youtu.be/XGFY_oabE_U

---

## Anggota Kelompok 4
* **Delon Poluakan** (240211060020)
* **Noveria Mumek** (240211060024)
* **Cristalia Ambarita** (240211060029)

---

## Struktur Ontologi & Aksioma OWL
Ontologi `data/PerlengkapanKos.owl` memodelkan ekosistem inventaris dan hunian rumah kos dengan **12 kelas**, **6 object property**, **4 data property**, dan **31 individu**:
* **`rdfs:subClassOf` (Hierarki Kelas):** Mengelompokkan kategori perlengkapan (`AlatMasak`, `ElektronikKecil` ⊑ `ElektronikKos`; `AlatKebersihan`, `PerlengkapanTidur` ⊑ `NonElektronikKos`) serta lokasi (`GedungKos`, `KamarKos` ⊑ `LokasiKos`).
* **`owl:inverseOf` (Properti Kebalikan):** Menghubungkan relasi dua arah antara paket dan barang (`ex:hasPerlengkapan` ≡ `ex:termasukDalamPaket⁻¹`) serta penghuni dan paket (`ex:hasPaketKos` ≡ `ex:dimilikiOleh⁻¹`).
* **`owl:TransitiveProperty` (Properti Transitif):** Menelusuri lokasi berantai melalui `ex:beradaDi` (`Kamar A1` → `Gedung Kos Melati` → `Area Kampus`).

---

## Daftar Fitur & Route Aplikasi
| Route | Nama Fitur | Keterangan |
| :--- | :--- | :--- |
| `/` | Halaman Utama | Menu pencarian dinamis dengan *dropdown* otomatis dari ontologi |
| `/paket` | Isi Paket Kos | Menampilkan daftar item, harga, dan daya listrik per paket |
| `/kategori` | Perlengkapan per Kategori | Pencarian barang berbasis inferensi hierarki `rdfs:subClassOf` |
| `/pemilik` | Pemilik Barang | Pelacakan pemilik dan paket barang via `owl:inverseOf` |
| `/kamar` | Penghuni Kamar | Menampilkan daftar mahasiswa penghuni kamar tertentu |
| `/lokasi` | Lokasi Anak Kos | Penelusuran lokasi bertingkat via `owl:TransitiveProperty` |
| `/hemat` | Filter Daya Maksimal | Penyaringan perlengkapan berdasarkan batas konsumsi daya (Watt) |
| `/total` | Rekap Harga & Daya Paket | Agregasi jumlah item, total harga, dan total daya tiap paket |
| `/banding` | Perbandingan Reasoning | Perbandingan hasil kueri graf asli (`G_ASLI`) vs inferensi (`G_INFER`) |
| `/kualitas` | Audit Kualitas Data | Deteksi individu tanpa label `ex:nama` (`FILTER NOT EXISTS`) |
| `/api/<fitur>` | Ekspor REST API JSON | Keluaran data hasil kueri dalam format JSON terstruktur |

---

## Struktur Folder Repositori
```text
web_semantic/
├── data/
│   └── PerlengkapanKos.owl     
├── docs/
│   ├── PerlengkapanKos.xlsx    
│   └── Tugas_Kelompok_Semantic Web.pdf    
├── static/                      
├── templates/                   
├── app.py                      
└── requirements.txt           
```

---

## Cara Menjalankan Aplikasi Secara Lokal
1. **Clone repositori:**
   git clone https://github.com/athaxnasia/web_semantic.git
   cd web_semantic
2. **Instal dependensi Python:** `pip install -r requirements.txt`
3. **Jalankan server Flask:** `python app.py`
4. Buka browser dan akses `http://127.0.0.1:5000`
