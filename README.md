# CoolYa!

CoolYa! adalah platform digital untuk membantu mahasiswa mengelola aktivitas perkuliahan dan bekerja sama dalam kelompok secara lebih teratur. CoolYa! menyediakan fitur KerKool untuk membuat kelompok, membagi tugas, memantau progres, mengunggah evidence, mencatat Activity Log, serta melakukan Peer Review dan kontribusi pribadi. Selain itu, CoolYa! juga dilengkapi fitur pengingat jadwal melalui WhatsApp, Lost & Found, dan Games untuk mendukung kebutuhan mahasiswa dalam satu website.

## Kelompok 13 | DDP 1 - B

| No. | Nama anggota | NPM |
| --- | --- | --- |
| 1 | Lusiana Cendra Sari      | 2606806553 |
| 2 | Joe Adrian               | 2606748452 |
| 3 | Syabil Rifky Athallah    | 2606888502 |
| 4 | Stevanus Herdi Pamungkas | 2606806156 |

## Fitur dan pembagian tugas

| Anggota | Fitur atau bagian yang dikerjakan |
| --- | --- |
| Lusiana Cendra Sari      | KerKool |
| Joe Adrian               | Games |
| Syabil Rifky Athallah    | Pengingat WhatsApp |
| Stevanus Herdi Pamungkas | Lost & Found |

## Fitur utama

### KerKool

KerKool adalah ruang kolaborasi kelompok. Fitur yang tersedia:

- Membuat kelompok dan bergabung menggunakan kode undangan.
- Menambahkan anggota kelompok.
- Membuat tugas dan menentukan anggota yang bertanggung jawab.
- Memperbarui progres, catatan kontribusi pribadi, dan evidence pekerjaan.
- Activity Log otomatis untuk progres, status, evidence, dan perubahan deadline.
- Mengubah deadline tugas oleh pembuat tugas.
- Deadline Peer Review setelah deadline tugas.
- Peer Review anonim dengan skor 0-100 dan komentar kontribusi.
- Self-review berupa catatan kontribusi pribadi tanpa skor.

Halaman KerKool:

```text
http://127.0.0.1:8000/participation/
```
### Games

Games menyediakan aktivitas singkat untuk dimainkan dan mencatat hasil permainan pada leaderboard.

- Game mengetik: mengetik mengikuti teks yang tersedia dalam waktu tertentu. Hasil permainan disimpan dan ditampilkan pada leaderboard.
- Puzzle blok 4×4: menyusun lima piece di papan sebelum waktu habis. Hasil penyelesaian dicatat pada leaderboard puzzle.

### Pengingat WhatsApp

Pengguna dapat membuat pengingat jadwal yang dikirim melalui WhatsApp Cloud API. Pengingat yang sudah tersimpan diproses oleh worker notifikasi.

- Membuat dan mengubah jadwal pengingat.
- Melihat status pengiriman pengingat.
- Memasukkan pengingat yang gagal kembali ke antrean melalui tombol Coba lagi.

Bantuan AI untuk menulis pengingat

Pengguna dapat menulis topik atau catatan singkat dan meminta Gemini membuat draf pesan WhatsApp. Draf tersebut masuk ke kolom pesan dan masih dapat diedit sebelum disimpan.

Bantuan AI memerlukan GEMINI_API_KEY. Tanpa key, pengguna tetap dapat menulis pesan pengingat sendiri. Jangan masukkan informasi pribadi atau sensitif ke dalam catatan yang dikirim ke AI.

### Lost & Found

Lost & Found membantu pengguna melaporkan barang hilang atau ditemukan, lalu mengelola proses pengembaliannya.

- Membuat laporan barang hilang atau ditemukan.
- Mencari dan menyaring laporan barang.
- Melihat detail laporan dan status barang.
- Mengatur serah terima menggunakan kode konfirmasi.
- Mengajukan atau menanggapi sengketa serah terima sesuai alur aplikasi.

## Persyaratan

- Python 3.12 atau versi kompatibel dengan environment project.
- Django 5.2.
- Project Supabase dengan database PostgreSQL.
- Akun Meta WhatsApp Business Platform jika ingin mengirim pengingat WhatsApp.

Dependensi tersedia di [requirements.txt](requirements.txt).

## Konfigurasi database Supabase

Aplikasi menggunakan PostgreSQL dari Supabase. Setelah menyalin `.env.example` menjadi `.env`, isi variabel database berdasarkan **Connect** di Supabase Dashboard. Untuk Transaction Pooler, gunakan host pooler, port `6543`, dan username dengan format `postgres.<project-ref>`. `DB_PASSWORD` adalah password database Supabase, bukan password akun Supabase atau API key.

Variabel yang perlu diisi:

```dotenv
DB_NAME=postgres
DB_USER=postgres.<project-ref>
DB_PASSWORD=<password-database-supabase>
DB_HOST=<host-transaction-pooler>
DB_PORT=6543
```

Ganti semua nilai contoh dengan nilai dari project Supabase milikmu. Jangan menaruh password atau kredensial asli di README, dan jangan commit file `.env` ke GitHub.

## Instalasi lokal

1. Clone repository dan masuk ke folder project:

   ```powershell
   git clone <url-repository>
   cd proyek-akhir-kelompok-13-ddp1-b
   ```

2. Buat dan aktifkan virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Pasang dependensi:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Salin konfigurasi environment, lalu isi konfigurasi Supabase seperti dijelaskan di bagian **Konfigurasi database Supabase**:

   ```powershell
   Copy-Item .env.example .env
   ```

5. Uji koneksi database:

   ```powershell
   python manage.py shell -c "from django.db import connection; connection.ensure_connection(); print('Supabase connected')"
   ```

6. Jalankan migration:

   ```powershell
   python manage.py migrate
   ```

7. Buat akun administrator jika diperlukan:

   ```powershell
   python manage.py createsuperuser
   ```

Jika virtual environment tidak diaktifkan, gunakan `\.venv\Scripts\python.exe` sebagai pengganti `python`.

## Menjalankan website

Jalankan server development dari folder yang berisi `manage.py`:

```powershell
python manage.py runserver
```

Buka alamat berikut di browser:

| Halaman | URL |
| --- | --- |
| Beranda | `http://127.0.0.1:8000/` |
| KerKool | `http://127.0.0.1:8000/participation/` |
| Pengingat | `http://127.0.0.1:8000/notifikasi/` |
| Lost & Found | `http://127.0.0.1:8000/lost-found/` |
| Games | `http://127.0.0.1:8000/games/` |
| Admin | `http://127.0.0.1:8000/admin/` |

Sebagian halaman memerlukan login.

## Konfigurasi WhatsApp Cloud API

Isi file `.env` berdasarkan konfigurasi Meta WhatsApp Business Platform:

```dotenv
WHATSAPP_ACCESS_TOKEN=
WHATSAPP_PHONE_NUMBER_ID=
WHATSAPP_API_VERSION=vXX.X
WHATSAPP_TEMPLATE_NAME=
WHATSAPP_TEMPLATE_LANGUAGE=
```

Jangan commit atau membagikan file `.env` dan access token.

Template pesan WhatsApp harus sudah disetujui Meta dan memiliki dua parameter body:

- `{{1}}` untuk judul pengingat.
- `{{2}}` untuk waktu pengingat.

Tanpa konfigurasi WhatsApp, halaman pengingat tetap dapat digunakan untuk membuat dan menyimpan jadwal. Pengiriman yang jatuh tempo akan gagal dengan keterangan konfigurasi yang sesuai. Pengingat gagal dapat dimasukkan kembali ke antrean melalui tombol **Coba lagi**.

## Menjalankan pemeriksa pengingat

Jalankan di terminal kedua setelah server aktif dan WhatsApp Cloud API selesai dikonfigurasi:

```powershell
python manage.py process_due_reminders --watch
```

Pemeriksa mengecek jadwal setiap 30 detik. Hentikan dengan `Ctrl+C`.

Untuk pemeriksaan satu kali tanpa mengirim pesan atau mengubah status:

```powershell
python manage.py process_due_reminders --dry-run
```

Interval pemeriksaan dapat diubah, dengan batas minimal 5 detik:

```powershell
python manage.py process_due_reminders --watch --interval 60
```

## Alur KerKool

1. Buka halaman KerKool.
2. Buat kelompok baru atau masukkan kode undangan.
3. Buat tugas dan pilih anggota yang bertanggung jawab.
4. Anggota memperbarui progres, kontribusi pribadi, dan evidence.
5. Activity Log mencatat perubahan yang terjadi.
6. Setelah deadline tugas, anggota dapat memberikan Peer Review anonim selama periode review masih terbuka.
7. Pembuat tugas dapat mengubah deadline jika ada perubahan jadwal dari dosen.

## Testing dan pengembangan

Periksa konfigurasi Django:

```powershell
python manage.py check
```

Jalankan test aplikasi participation:

```powershell
python manage.py test participation
```

Jika ada perubahan model, buat dan terapkan migration:

```powershell
python manage.py makemigrations
python manage.py migrate
```

## Catatan keamanan

- Jangan commit `.env`, access token, password, atau data pribadi.
- Gunakan database dan credentials terpisah untuk pengembangan lokal.
- Gunakan template WhatsApp yang sudah disetujui Meta.
- Jangan memasukkan data sensitif ke layanan pihak ketiga yang belum disetujui tim.

> Catatan: integrasi Gemini/AI belum tersedia pada source code saat ini, sehingga belum dicantumkan sebagai fitur aktif.
