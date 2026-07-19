# Sistem Informasi Penitipan Helm Kampus

Aplikasi web sederhana berbasis **Python Flask** untuk mengelola penitipan helm di lingkungan
kampus. Dibuat untuk memenuhi tugas UAS Berbasis Project mata kuliah Pengantar Pemrograman.

## Fitur

- **Sisi Publik**
  - Beranda berisi info layanan & statistik ringkas (total anggota, helm sedang dititipkan).
  - Cek status penitipan berdasarkan NIM (riwayat & status: Dititipkan / Sudah Diambil).
- **Sisi Admin** (setelah login)
  - Autentikasi admin berbasis session, halaman dashboard dilindungi (tidak bisa diakses tanpa login).
  - **Dashboard**: statistik total anggota, helm aktif dititipkan, penitipan hari ini, pendapatan
    hari ini/total (dihitung langsung dari database), grafik jumlah penitipan 7 hari terakhir,
    dan daftar transaksi terbaru.
  - **CRUD Data Pemilik** (mahasiswa/civitas pemilik helm): tambah, lihat, cari, ubah, hapus.
  - **CRUD Data Penitipan** (transaksi, relasi ke Pemilik): tambah penitipan baru, tandai
    "Ambil" saat helm diambil kembali, ubah, hapus, filter berdasarkan status.
  - Validasi input di sisi client (HTML5 required/pattern) maupun server (Python), termasuk
    pengecekan NIM unik dan kode helm yang masih aktif dititipkan.
  - Flash message untuk setiap aksi (berhasil/gagal).

## Teknologi

- Python 3 + Flask
- Flask-SQLAlchemy (ORM) + SQLite
- Bootstrap 5 (tampilan) + Chart.js (grafik dashboard)

## Struktur Proyek

```
penitipan_helm/
├── app.py                  # routes, model, dan logic utama
├── requirements.txt        # daftar dependensi Python
├── database.db             # dibuat otomatis saat pertama kali dijalankan
├── static/
│   └── css/style.css
└── templates/
    ├── base.html
    ├── index.html
    ├── cek_status.html
    ├── login.html
    ├── dashboard.html
    ├── pemilik_list.html
    ├── pemilik_form.html
    ├── penitipan_list.html
    └── penitipan_form.html
```

## Cara Instalasi & Menjalankan

1. **Clone / ekstrak project**, lalu masuk ke folder project:
   ```bash
   cd penitipan_helm
   ```

2. **(Opsional tapi disarankan) buat virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

3. **Install dependensi:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Jalankan aplikasi** (database SQLite & akun admin default akan dibuat otomatis saat
   pertama kali dijalankan):
   ```bash
   python app.py
   ```

5. Buka browser ke **http://127.0.0.1:5000**

6. **Login admin default:**
   - Username: `admin`
   - Password: `admin123`

   > Disarankan mengganti password admin default sebelum digunakan secara publik/dideploy.

## Alur Penggunaan Singkat

1. Login sebagai admin.
2. Tambahkan data **Pemilik** (mahasiswa yang akan menitipkan helm) di menu *Data Pemilik*.
3. Saat mahasiswa menitipkan helm, tambahkan transaksi baru di menu *Data Penitipan* (pilih
   pemilik, isi kode helm, dan biaya).
4. Saat mahasiswa mengambil kembali helmnya, klik tombol **Ambil** pada baris transaksi terkait
   — status otomatis berubah menjadi "Sudah Diambil" beserta waktu pengambilan.
5. Mahasiswa dapat mengecek status penitipan helmnya sendiri secara mandiri lewat menu
   **Cek Status** di halaman publik menggunakan NIM.
6. Statistik dan grafik pada **Dashboard** akan otomatis ter-update mengikuti data terbaru.

## Deployment

Untuk keperluan pengumpulan tugas, aplikasi ini perlu di-deploy ke hosting dengan domain
berakhiran `.my.id`. Beberapa opsi yang umum dipakai mahasiswa: PythonAnywhere, Railway, Render,
atau VPS pribadi — sesuaikan dengan `SECRET_KEY` produksi dan gunakan WSGI server
(misal `gunicorn`) alih-alih `app.run(debug=True)` saat live.

## Catatan Pengembangan Lanjutan

- Menambahkan role/level admin (super admin vs petugas jaga).
- Notifikasi otomatis (email/WA) saat helm sudah lama dititipkan.
- Export laporan ke Excel/PDF.
- Upload foto helm sebagai bukti tambahan saat penitipan.
