# SIARJA (Sistem Informasi Arsip Jombang)

SIARJA adalah aplikasi manajemen kearsipan digital berbasis web yang dirancang khusus untuk mempermudah pencatatan, pencarian, pengelolaan, serta penetapan retensi dan status akhir arsip daerah (seperti **Musnah**, **Dipermanenkan**, atau **Dinilai Kembali**) secara otomatis dan terstruktur.

Sistem ini mengimplementasikan aturan **Jadwal Retensi Arsip (JRA)** berdasarkan regulasi kearsipan Pemerintah Kabupaten Jombang (**Peraturan Bupati Jombang Nomor 65 Tahun 2024**) serta dilengkapi mesin inferensi sistem pakar berbasis **Forward Chaining** (aturan R1 – R9) untuk membantu Arsiparis dan Kepala Dinas dalam tata kelola penyusutan arsip.

---

## 1. Ringkasan Stack Teknologi & Peran Pengguna

### Stack Teknologi
- **Backend**: Python 3.12+, Django 5.2.6, Django REST Framework (DRF) 3.16.1, `django-filter`, `django-cors-headers`.
- **Database**: MySQL via XAMPP (port default `3306`) menggunakan konektor `pymysql` dan modul `cryptography`.
- **Frontend Publik**: HTML5 semantic, Vanilla CSS3, Modern JavaScript (Fetch API asynchronous), Google Fonts (Poppins & Roboto).
- **Admin Dashboard**: Django Admin kustom (dilengkapi menu Sistem Pakar, Penetapan JRA massal, Berita Acara Pemusnahan, dan visualisasi status arsip).

### Peran Pengguna Utama
1. **Publik**: Dapat mengakses beranda dan katalog arsip digital, melakukan pencarian kata kunci, serta menyaring data berdasarkan Rak dan Tahun.
2. **Admin (Arsiparis)** (`admin`):
   - Hak akses penuh (CRUD) ke data master JRA, data Arsip, dan Berita Acara Pemusnahan.
   - Menjalankan sistem pakar penentuan status akhir arsip berbasis Forward Chaining.
   - Menetapkan JRA ke arsip dan membuat berita acara pemusnahan arsip.
3. **Kepala Dinas** (`kepaladinas`):
   - Akses staf dengan izin tinjau (*read-only*).
   - Setelah masuk (*login*), sistem otomatis mengarahkan Kepala Dinas langsung ke halaman **Daftar Arsip Musnah** untuk keperluan monitoring, validasi berkas, dan pengawasan retensi arsip.


---

## 2. Panduan Instalasi dari Awal (Setup Step-by-Step)

### Prasyarat Lingkungan
Pastikan perangkat Anda telah terpasang:
- **Git** (versi 2.30+).
- **Python** (versi 3.10, 3.11, atau 3.12).
- **XAMPP** dengan modul Apache dan MySQL (MariaDB).

---

### Langkah-Langkah Instalasi

#### 1. Clone Repositori & Masuk ke Folder Proyek
Buka terminal (PowerShell / Command Prompt / Bash):
```bash
git clone <URL_REPOSITORI_SIARJA>
cd SIARJA
```

#### 2. Buat dan Aktifkan Virtual Environment (venv)
- **Windows (PowerShell)**:
  ```powershell
  python -m venv venv
  .\venv\Scripts\Activate.ps1
  ```
  *(Jika muncul restriksi eksekusi skrip di PowerShell, jalankan sekali: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*
- **Linux / macOS**:
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

#### 3. Instal Dependensi
Pastikan `pip` telah diperbarui, lalu instal pustaka yang dibutuhkan:
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```
*Catatan: `requirements.txt` sudah mencakup `Django`, `djangorestframework`, `django-filter`, `django-cors-headers`, `pymysql`, dan `cryptography`.*

#### 4. Siapkan Database MySQL di XAMPP
1. Buka aplikasi **XAMPP Control Panel**.
2. Klik tombol **Start** pada modul **MySQL** (pastikan berjalan di port default `3306`).
3. Buka browser ke `http://localhost/phpmyadmin/` atau jalankan via terminal client MySQL:
   ```sql
   CREATE DATABASE siarja_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
4. Konfigurasi default di `my_archive_project/settings.py`:
   - Database Name: `siarja_db`
   - User: `root`
   - Password: `""` (kosong)
   - Host: `127.0.0.1`
   - Port: `3306`

*(Opsional: Anda dapat menyesuaikan konfigurasi database menggunakan variabel lingkungan seperti `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, dan `DB_PORT`).*

#### 5. Jalankan Migrasi Database
Buat dan terapkan seluruh tabel kearsipan ke MySQL:
```bash
python manage.py makemigrations
python manage.py migrate
```

#### 6. Siapkan Peran Pengguna & Impor Data Master (CSV)
Jalankan perintah kustom bawaan proyek secara berurutan:

1. **Membuat grup peran hak akses dan akun default**:
   ```bash
   python manage.py siapkan_peran
   ```
2. **Mengimpor 2.300+ data master Jadwal Retensi Arsip (Perbup Jombang 2024)**:
   ```bash
   python manage.py import_jra
   ```
3. **Mengimpor data contoh berkas arsip awal (26 arsip DPA 2012)**:
   ```bash
   python manage.py import_arsip DPA_2012_contoh_26arsip.csv
   ```

#### 7. Jalankan Server Pengembangan
```bash
python manage.py runserver
```
Aplikasi kini berjalan dan dapat diakses melalui browser:
- **Halaman Publik SIARJA**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Halaman Daftar Arsip Publik**: [http://127.0.0.1:8000/arsip/](http://127.0.0.1:8000/arsip/)
- **Panel Admin & Login**: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)
- **REST API Endpoint**: [http://127.0.0.1:8000/api/arsip/](http://127.0.0.1:8000/api/arsip/)

---

### Kredensial Akun Default

| Peran | Username | Password | Deskripsi Hak Akses |
|---|---|---|---|
| **Admin (Arsiparis)** | `admin` | `Admin123!` | Superuser & Staf. Memiliki akses CRUD penuh, penetapan JRA, sistem pakar, dan pencatatan berita acara. |
| **Kepala Dinas** | `kepaladinas` | `Kepala123!` | Staf (View-Only). Otomatis diarahkan ke halaman **Daftar Arsip Musnah** untuk verifikasi dan pemantauan. |

---

## 3. Penjelasan Fungsi Seluruh Folder & File Utama

### Peta Struktur Proyek
```text
SIARJA/
├── .gitignore                      # Daftar pengecualian pelacakan Git (venv, media, db.sqlite3, cache)
├── requirements.txt                # Dependensi Python yang wajib diinstal
├── manage.py                       # CLI perintah manajemen Django
├── JRA_Jombang_2024.csv            # Dataset CSV master Jadwal Retensi Arsip Pemkab Jombang 2024
├── DPA_2012_contoh_26arsip.csv     # Dataset CSV contoh berkas arsip DPA tahun 2012
├── logo-icon.png                   # Aset logo SIARJA
├── media/                          # Folder penyimpanan file dinamis (lampiran arsip dan dokumen PDF berita acara)
├── venv/                           # Virtual environment Python lokal
│
├── my_archive_project/             # Konfigurasi inti proyek Django
│   ├── __init__.py                 # Inisialisasi konektor pymysql.install_as_MySQLdb()
│   ├── settings.py                 # Pengaturan database MySQL, aplikasi terpasang, media root, & CORS
│   ├── urls.py                     # Router URL utama (Admin, API endpoints, dan serving halaman statis)
│   ├── wsgi.py                     # Entry point server WSGI
│   └── asgi.py                     # Entry point server ASGI
│
├── archive_app/                    # Modul aplikasi logika kearsipan & sistem pakar
│   ├── models.py                   # Definisi tabel: JRA, Arsip, BeritaAcara, KeputusanStatus
│   ├── services.py                 # Algoritma mesin inferensi Forward Chaining (Aturan R1 - R9)
│   ├── admin.py                    # Kustomisasi Django Admin, proteksi peran, aksi massal JRA & arsip musnah
│   ├── serializers.py              # Serializer Django REST Framework untuk model Arsip
│   ├── views.py                    # ViewSet API, fungsi unduh berkas lampiran, dan routing view frontend
│   ├── urls.py                     # Router URL internal modul archive_app
│   ├── apps.py                     # Konfigurasi app archive_app
│   ├── migrations/                 # File riwayat migrasi skema database
│   ├── templates/admin/            # Template kustom Django Admin:
│   │   ├── _menu_siarja.html       # Bilah navigasi cepat fitur kearsipan SIARJA
│   │   ├── index_custom.html       # Dashboard utama kustom Django Admin
│   │   ├── login_siarja.html       # Halaman autentikasi login bernuansa SIARJA
│   │   ├── penentuan_status.html   # Formulir interaktif sistem pakar penilaian arsip
│   │   ├── tetapkan_jra.html       # Formulir aksi penetapan JRA massal
│   │   ├── daftar_arsip_musnah.html# Antarmuka monitoring arsip musnah dan cetak daftar
│   │   └── catat_berita_acara.html # Formulir pencatatan berita acara pemusnahan
│   └── management/commands/        # Skrip manajemen otomatis CLI:
│       ├── siapkan_peran.py        # Inisialisasi grup peran dan akun bawaan admin & kepaladinas
│       ├── import_jra.py           # Parser dan pengimpor data JRA dari CSV ke database
│       └── import_arsip.py         # Parser dan pengimpor data berkas arsip dari CSV ke database
│
└── frontend/                       # Antarmuka web publik
    ├── index.html                  # Halaman beranda publik & penghitung statistik total arsip
    ├── arsip.html                  # Halaman katalog arsip dengan live filter dan pencarian
    ├── detail.html                 # Halaman detail berkas arsip dan tombol unduh dokumen
    ├── about.html                  # Halaman informasi tim pengembang dan FAQ
    ├── styles/
    │   └── style.css               # Berkas stylesheet utama antarmuka publik
    ├── scripts/
    │   ├── home.js                 # Handler pemanggilan API statistik beranda
    │   ├── arsip.js                # Handler pencarian, filter rak/tahun, dan render tabel arsip
    │   └── detail.js               # Handler pembacaan parameter URL (?id=) dan detail arsip
    └── images/                     # Direktori aset foto dan ikon frontend
```

### Rincian Fungsi File Penting

| File / Folder | Fungsi Utama |
|---|---|
| `my_archive_project/__init__.py` | Mendaftarkan `pymysql.install_as_MySQLdb()` agar Django mengenali driver `pymysql` sebagai `MySQLdb` tanpa perlu kompilasi native C. |
| `my_archive_project/settings.py` | Mengatur parameter koneksi MySQL XAMPP (`siarja_db`), registrasi aplikasi, konfigurasi `MEDIA_ROOT` untuk unggahan berkas, dan `CORS_ALLOW_ALL_ORIGINS`. |
| `archive_app/models.py` | Memuat entitas `JRA` (retensi aktif, inaktif, klausul), `Arsip` (metadata fisik & logis arsip), `BeritaAcara` (dokumen pemusnahan resmi), dan `KeputusanStatus` (jejak inferensi pakar). |
| `archive_app/services.py` | Mengimplementasikan fungsi `hitung_status_akhir_arsip()` yang mengeksekusi inferensi Forward Chaining (R1 – R9) berdasarkan umur arsip dan fakta hukum/operasional. |
| `archive_app/admin.py` | Mengatur hak akses peran, filter arsip, aksi massal penetapan JRA, pengalihan otomatis akun Kepala Dinas, serta integrasi halaman berita acara pemusnahan. |
| `archive_app/views.py` | Menyediakan endpoint REST API `/api/arsip/`, fungsi aman `download_file`, serta merender file HTML publik dari direktori `frontend/`. |

---

## 4. Gambaran Cara Kerja Sistem

```text
[ Dataset CSV: JRA & Arsip ]
         │
         ▼ (via management commands)
[ Database MySQL: siarja_db ]
         │
         ├─────────────────────────────────────────┐
         ▼                                         ▼
[ Django REST API /api/arsip/ ]           [ Django Admin & Sistem Pakar ]
         │                                         │
         ▼                                         ├─ Admin (Arsiparis):
[ Frontend Publik (HTML/CSS/JS) ]                  │  • Tetapkan JRA ke Arsip
  • Live search kata kunci                         │  • Jalankan Inferensi Pakar (R1 - R9)
  • Filter dinamis Rak & Kurun Waktu               │  • Status: Musnah / Permanen / Dinilai Kembali
  • Detail & Unduh Lampiran Berkas                 │  • Rekam Berita Acara Pemusnahan (PDF)
                                                   │
                                                   └─ Kepala Dinas:
                                                      • Login otomatis redirect
                                                      • Tinjau Daftar Arsip Musnah
```

### 1. Alur Publik & Katalog Arsip
- Pengunjung membuka beranda `index.html` dan disuguhkan total ketersediaan arsip yang diambil secara asinkron dari endpoint `/api/arsip/`.
- Pada menu **Archives** (`arsip.html`), pengunjung dapat mencari data secara cepat berdasarkan nomor berkas, uraian informasi, dan kode klasifikasi, serta memfilter berdasarkan Rak penyimpanan dan Kurun Waktu.
- Klik tautan **Detail** (`detail.html?id=<id>`) menyajikan metadata lengkap arsip serta tautan unduh dokumen fisik jika file lampiran tersedia pada penyimpanan media.

### 2. Otorisasi & Peran Pengguna
- Tautan **Login Admin** terletak di bilah navigasi header seluruh halaman publik.
- Pengguna yang masuk diautentikasi oleh subsistem `archive_app/admin.py`:
  - **Admin**: Diarahkan ke dashboard utama untuk mengelola entitas arsip, menjalankan sistem pakar, dan mencatat berita acara pemusnahan.
  - **Kepala Dinas**: Terdeteksi memiliki izin peninjauan (*view-only*), sehingga secara otomatis dialihkan (*redirect*) ke rute `/admin/archive_app/arsip/daftar-arsip-musnah/`.

### 3. Logika Mesin Inferensi Sistem Pakar (Forward Chaining)
Inferensi penentuan status akhir arsip diimplementasikan pada `archive_app/services.py`:
- **Tahap 1: Evaluasi Usia dan Masa Retensi (Aturan R1 & R9)**
  - Usia arsip dihitung: `Tahun Berjalan - Tahun Kurun Waktu`.
  - Jika `Usia < (Retensi Aktif + Retensi Inaktif)`, status arsip adalah **Belum Jatuh Tempo** (R9).
  - Jika `Usia >= (Retensi Aktif + Retensi Inaktif)`, maka `masa_retensi = "habis"` (R1).
- **Tahap 2: Pengujian Fakta Lapangan (Aturan R2 – R5)**
  - Jika keterangan JRA berbunyi "Musnah Kecuali" (R2) -> `perlu_penilaian = ya`.
  - Jika keterangan JRA "Musnah" namun arsip masih dipakai pemda, bernilai sejarah, atau bernilai guna berkelanjutan (R3) -> `perlu_penilaian = ya`.
  - Jika arsip masih terkait proses sengketa atau perkara hukum (R4) -> `perlu_penilaian = ya`.
  - Jika pemusnahan dilarang oleh peraturan perundang-undangan (R5) -> `perlu_penilaian = ya`.
- **Tahap 3: Keputusan Status Akhir (Aturan R6 – R8)**
  - **Dinilai Kembali** (R6): Terjadi jika retensi habis dan `perlu_penilaian = ya`.
  - **Dipermanenkan** (R7): Terjadi jika retensi habis, `perlu_penilaian = tidak`, dan klausul JRA adalah *Permanen*.
  - **Musnah** (R8): Terjadi jika retensi habis, `perlu_penilaian = tidak`, dan klausul JRA adalah *Musnah*.

### 4. Pengelolaan Arsip Musnah & Berita Acara
- Arsip yang telah diputuskan berstatus **Musnah** akan otomatis tampil pada halaman **Daftar Arsip Musnah** (`admin:daftar_arsip_musnah`).
- Arsiparis dapat menandai berkas-berkas tersebut dan mencatat **Berita Acara Pemusnahan** resmi (`BeritaAcara`), mengunggah bukti dokumen pindaian (PDF), serta menghubungkan berita acara tersebut ke data arsip terkait.

---

## 5. Catatan Penting & Troubleshooting (Notes)

1. **Pastikan Layanan MySQL XAMPP Aktif**
   - Sebelum menjalankan `python manage.py runserver`, pastikan MySQL pada XAMPP Control Panel dalam keadaan status **Running** (indikator hijau, port 3306).
   - Jika MySQL tidak aktif, Django akan menampilkan pesan error kegagalan koneksi soket (`Can't connect to MySQL server on '127.0.0.1'`).

2. **Driver Database Python (PyMySQL)**
   - Proyek ini menggunakan `pymysql` yang dikonfigurasi melalui `pymysql.install_as_MySQLdb()` pada `my_archive_project/__init__.py`. Hal ini memungkinkan proyek berjalan mulus di Windows tanpa membutuhkan instalasi kompilator C++ untuk `mysqlclient`.

3. **Keamanan Kredensial di Lingkungan Produksi**
   - Password default (`Admin123!` dan `Kepala123!`) **hanya ditujukan untuk demonstrasi lokal dan pengujian**.
   - Sebelum mendeploy ke server produksi, segera ubah kata sandi melalui panel admin Django atau gunakan perintah:
     ```bash
     python manage.py changepassword admin
     python manage.py changepassword kepaladinas
     ```
   - Selalu atur `DEBUG = False` di `settings.py` dan tetapkan `SECRET_KEY` unik melalui *environment variables*.

4. **Direktori Media dan Pengabaian Git (.gitignore)**
   - Direktori `media/` dan `venv/` masuk dalam `.gitignore` agar file unggahan lokal dan lingkungan virtual tidak tercampur ke riwayat git.
   - Jika berkas lampiran tidak ditemukan saat diunduh, pastikan file fisik lampiran tersimpan di folder `media/lampiran/` atau `media/berita_acara/`.

5. **Urutan Eksekusi Perintah Awal**
   - Pastikan database kosong sudah dibuat di MySQL (`siarja_db`) **sebelum** menjalankan `python manage.py migrate`.
   - Jalankan `python manage.py siapkan_peran` sebelum mengelola akun staf agar grup izin `Admin (Arsiparis)` dan `Kepala Dinas` terdaftar dengan benar pada database.


