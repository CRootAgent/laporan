# Laporan Proyek II D4 Teknik Informatika ULBI

Laporan Proyek II Sarjana Terapan Teknik Informatika Universitas Logistik dan Bisnis Internasional (ULBI) Bandung, Tahun 2026, disusun mengikuti pedoman penyusunan laporan pada **BAB IV Buku Pedoman Proyek II (CRUD & Code Coverage)** dan **Lampiran Glosarium**.

## Identitas Laporan

- **Judul:** Rancang Bangun Lontar CLI dan Ekosistem Multi-Platform: Asisten Baris Perintah Berbasis Rust untuk Manajemen Dokumen Belajar dan Pengujian Kode Multi-Model AI
- **Penyusun:** Ahmad Zakky Nurfauzan (NPM: 714250028) & Izat Ibrahimovic Irawan (NPM: 714250024)
- **Kelas:** D4 Teknik Informatika 2B
- **Institusi:** Universitas Logistik dan Bisnis Internasional (ULBI), Bandung
- **Dosen Pembimbing:** Rolly Maulana Awangga, S.T., M.T., CAIP. (NIK: 117.86.219 / NIDN: 0410118609)
- **Ketua Program Studi D4 Teknik Informatika:** Roni Andarsyah, S.T., M.Kom. (NIK: 115.88.193 / NIDN: 0420058801)

## Cara Kompilasi Dokumen LaTeX

### Di Linux / macOS (Bash)
```bash
chmod +x compile-latex.sh
./compile-latex.sh
# Menghasilkan berkas laporan.pdf
```

### Di Windows (PowerShell)
```powershell
.\compile-latex.ps1
```

## Struktur Dokumen (Sesuai BAB IV Pedoman)

- `laporan.tex` : Konfigurasi A4, margin kiri 4 cm / kanan 2,5 cm / atas 3 cm / bawah 3 cm, font Times New Roman 12pt (judul bab 14pt), spasi 1,5, penomoran halaman per bab (`I-1`, `II-1`, dst.), serta daftar pustaka IEEE.
- **Bagian Awal (`chapters/lembar_muka.tex`, `pengesahan.tex`, `plagiarisme.tex`, `abstrak.tex`, `abstract.tex`, `kata_pengantar.tex`, `daftar_simbol.tex`):** Lembar muka, pengesahan, surat pernyataan bebas plagiarisme, abstrak Indonesia & Inggris ($\le 200$ kata, 1 spasi), kata pengantar, daftar isi, gambar, tabel, simbol, dan daftar lampiran.
- `chapters/bab1.tex` : BAB I PENDAHULUAN (`1.1` s/d `1.4`).
- `chapters/bab2.tex` : BAB II LANDASAN TEORI.
- `chapters/bab3.tex` : BAB III ANALISIS DAN PERANCANGAN (`3.1` s/d `3.2.4` lengkap dengan diagram alir & ERD SQLite).
- `chapters/bab4.tex` : BAB IV IMPLEMENTASI DAN PENGUJIAN (`4.1` kode per modul + IPO, `4.2` 203 kasus uji & tolok ukur empiris Lontar v5.0).
- `chapters/bab5.tex` : BAB V KESIMPULAN DAN SARAN (`5.1` dan `5.2`).
- **Bagian Akhir (`references.bib`, `chapters/lampiran_coverage.tex`, `chapters/glosarium.tex`):** Daftar Pustaka IEEE (50 referensi ilmiah & standar regulasi), Lampiran Code Coverage Lengkap (`llvm-cov` baseline 60 berkas Rust, Web 82,47%, dan Android JaCoCo 39,97%), serta Glosarium Teknis dan Non Teknis sesuai Lampiran 3 Pedoman.
- **Draf Artikel Ilmiah IEEE Access (`artikel_ieee_access/`):** Manuskrip artikel berbahasa Inggris versi Lontar v5.0 menggunakan template resmi IEEE Access (`ieeeaccess.cls`), dilengkapi formulasi matematis, DSRM, matriks keterlacakan, gambar vektor dan tangkapan layar 300 DPI, serta 44 referensi ilmiah. Dikompilasi otomatis bersama laporan melalui GitHub Actions.

## Lisensi

Dokumen ini dilisensikan di bawah **GNU General Public License v3.0 (GPL-3.0)**.
