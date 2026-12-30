# Instrumen Uji Penerimaan Pengguna (UAT) & System Usability Scale (SUS) — Lontar v5.0

Panduan singkat ini dirancang untuk pengujian kebergunaan (*task-based usability study*) ekosistem Lontar v5.0 terhadap minimal **10–15 responden** (mahasiswa/developer di luar tim pengembang). Kombinasi **UAT (Task Completion + Waktu)** dan **SUS (10 butir standar Brooke, 1996)** jauh lebih kuat secara metodologis dibanding kuesioner pendapat tanpa praktik langsung.

---

## Bagian A — Skenario Praktik UAT (Wajib Dicoba Sebelum Mengisi Kuesioner)

Minta setiap responden menyelesaikan 4 tugas berikut tanpa bantuan langsung (catat **Berhasil / Gagal** dan **durasi detik**):

| Kode | Tugas Nyata | Kriteria Berhasil |
| :--- | :--- | :--- |
| **UAT-1** | Jalankan `lontar doctor` lalu buka `lontar chat` dan ubah pengaturan `Reasoning Effort` via `/settings` | Responden melihat status dokter sehat dan berhasil menyimpan pengaturan baru |
| **UAT-2** | Tambahkan 1 dokumen PDF/Markdown dengan `/context add <berkas>` lalu ajukan 1 pertanyaan spesifik tentang isi dokumen | Jawaban agen merujuk isi dokumen dengan sitasi yang sesuai |
| **UAT-3** | Ekspor konfigurasi terenkripsi (`lontar config export --qr`) lalu impor ke Lontar Web Console atau Lontar Android memakai PIN | Konfigurasi penyedia tampil aktif di perangkat penerima tanpa mengetik ulang API key |
| **UAT-4** | Uji sunting berkas lokal atau pembuatan artefak (`/prd` atau `/study-guide`) dan tinjau pratinjau diff HITL `[Y/n]` | Responden memahami perubahan sebelum menyetujui/menolak |

**Metrik UAT yang dicatat:**
- **Task Completion Rate (TCR):** `(Jumlah tugas berhasil / Total tugas) × 100%`
- **Rata-rata waktu penyelesaian per tugas** (detik)
- **Jumlah kesalahan/kebingungan kritis** (*critical incidents*)

---

## Bagian B — Kuesioner System Usability Scale (SUS, Skala Likert 1–5)

Skala: **1 = Sangat Tidak Setuju**, **2 = Tidak Setuju**, **3 = Netral**, **4 = Setuju**, **5 = Sangat Setuju**.

1. Saya merasa akan sering menggunakan ekosistem Lontar ini untuk belajar atau mengerjakan proyek kode.
2. Saya merasa sistem ini terlalu rumit tanpa alasan yang jelas.
3. Saya merasa sistem ini mudah digunakan.
4. Saya merasa membutuhkan bantuan teknis dari orang lain untuk dapat menggunakan sistem ini.
5. Saya merasa berbagai fitur di sistem ini (CLI, RAG dokumen, failover, sinkronisasi QR) terintegrasi dengan baik.
6. Saya merasa terlalu banyak inkonsistensi di dalam sistem ini.
7. Saya membayangkan sebagian besar mahasiswa/pengembang dapat belajar memakai sistem ini dengan cepat.
8. Saya merasa sistem ini sangat merepotkan untuk digunakan.
9. Saya merasa percaya diri saat menggunakan sistem ini.
10. Saya perlu mempelajari banyak hal terlebih dahulu sebelum dapat mulai menggunakan sistem ini.

---

## Bagian C — Rumus Perhitungan Skor SUS & Interpretasi

Untuk setiap responden:
- **Butir ganjil (1, 3, 5, 7, 9):** `Skor = Jawaban - 1`
- **Butir genap (2, 4, 6, 8, 10):** `Skor = 5 - Jawaban`
- **Skor SUS Responden:** `(Jumlah seluruh skor butir) × 2.5` (rentang `0` sampai `100`)

**Acuan Bangor dkk. (2008):**
- `< 50`: Tidak dapat diterima (*Not Acceptable*)
- `50 – 67,9`: Marginal (*Marginal*)
- `>= 68`: Di atas rata-rata industri (*Acceptable / Good*)
- `>= 80,3`: Sangat baik (*Excellent*, Grade A)

### Pertanyaan Terbuka Singkat (Opsional, 2 Butir)
1. Bagian mana yang paling membantu alur kerja Anda?
2. Kendala atau kebingungan apa yang pertama kali Anda temui saat mencoba 4 skenario di atas?
