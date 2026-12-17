# Changelog

Format mengikuti [Keep a Changelog](https://keepachangelog.com/) & [SemVer](https://semver.org/).

## [1.8.0] — 2026-12-17

### Ditambahkan
- **Klip peraga gerak untuk ke-49 gerakan.** Tiap kartu gerakan kini memutar
  klip MP4 pendek bergaya flat explainer (figur proporsi dewasa, bayangan dua
  warna, latar navy) yang berulang tanpa suara. Total ±1,7 MB untuk 49 klip
  (11–66 KB per klip). Klip hanya diputar saat terlihat di layar dan dijeda
  saat tab disembunyikan; pengguna dengan `prefers-reduced-motion` mendapat
  kontrol putar manual alih-alih autoplay.
- **Pembuat klip `scripts/peraga-video/`** (Python + Pillow + ffmpeg): rig 3D
  dengan orientasi berdiri/telentang/telungkup/miring, penambatan lantai
  otomatis, penyelesai titik tumpu (bridge, plank, merangkak), IK tangan, alat
  peraga (kursi, tembok, kettlebell, dumbbell, band, ransel, matras), dan kamera
  per gerakan. Pagar lutut ikut terkunci: squat-kursi, goblet, sumo-goblet,
  reverse-lunge, dan wall-sit gagal dirender bila tekuk lutut > 95°.

### Diubah
- Urutan lapis media kartu gerakan: klip video → animasi rig lama → foto →
  placeholder. Id yang tak ada di `public/gerakan-video/index.json` otomatis
  turun ke lapis berikutnya, jadi aset lama tetap berfungsi.

## [1.7.1] — 2026-08-15

### Diperbaiki
- **Validasi langkah wajib bisa dilewati lewat dialog konfirmasi jarak/durasi.**
  Di v1.7.0, blok "langkah wajib" ada setelah pagar salah-ketik jarak (`> 50 km`)
  dan durasi (`> 8 jam`) — pagar itu `return` lebih dulu menampilkan dialog
  konfirmasi. Tombol konfirmasi terhubung ke `lanjutSimpan` yang tidak
  memvalidasi apa pun, sehingga mengisi jarak `60`, meninggalkan field langkah
  kosong, lalu menekan konfirmasi menghasilkan sesi tersimpan dengan
  `langkah: 0`. Field teks non-angka (`abc`) menghasilkan `NaN` → `null` di
  localStorage & payload jsonb Supabase. Sekarang langkah diperiksa lebih awal
  lewat `uraiLangkah` — bila null, galat muncul sebelum ada dialog konfirmasi
  apa pun. Test regresi 9 case dikunci di `jalan.test.js`.
- **`aria-valuenow` di progress bar Beranda di-cap ke target.** Sebelumnya
  memakai angka mentah, sehingga 15.000 langkah dari target 10.000
  menghasilkan `valuenow > valuemax` (di luar rentang ARIA yang sah).
- **Koreksi penyebutan format pace di CHANGELOG v1.7.0:** `mm:ss/km` →
  `m:ss/km` (menit tanpa nol depan, sama seperti Strava). Perilaku kode
  sebenarnya benar; hanya dokumen yang salah sebut.

## [1.7.0] — 2026-08-15

### Ditambahkan
- **Field langkah di Catat Jalan**: tiap sesi jalan wajib isi jumlah langkah
  (bilangan bulat, menerima titik ribuan). Langkah dipakai sebagai progress
  harian terhadap target 10.000 di Beranda.
- **Pace `m:ss/km` di detail sesi** pada halaman Progres. Pace dihitung
  dari durasi ÷ jarak — angka yang sudah ada — sehingga tampil untuk SEMUA
  sesi termasuk yang dicatat sebelum fitur ini.
- **Progress bar langkah** di kartu "Jalan hari ini" Beranda. Info biasa
  (tidak masuk checklist, tidak ada pengingat). Persen di-cap 100, warna
  tema profil saat capai target.

### Catatan
- Sesi jalan lama (sebelum v1.7.0) tidak punya angka langkah; tampil "—"
  di detail dan `0` di summary. Pace tetap tampil.
- Target 10.000 disimpan di `content/program.json` pada
  `aturanLangkah.targetHarian`. Helper `getTargetHarian(profilId)`
  mendukung bentuk flat dan per-profil untuk evolusi masa depan tanpa
  migrasi data.
- **Tidak ada migrasi Supabase** — field `langkah` masuk ke payload jsonb
  yang sudah ada. **Tidak ada migrasi localStorage** — sesi lama tetap
  valid lewat `?? 0` dan tampil "—".

## [1.6.0] — 2026-08-09

### Ditambahkan
- **Catat Jalan**: form di halaman Catat untuk mencatat sesi jalan dari Strava
  (tanggal, jarak, durasi, kalori). Jarak menerima titik maupun koma, durasi
  menerima jam:menit atau menit saja. Satu hari boleh berisi lebih dari satu
  sesi; tiap baris sesi bisa diganti atau dihapus sendiri.
- **Ringkasan Jalan** di halaman Progres: total jarak, waktu, dan kalori per
  minggu (Senin–Minggu) dan per bulan, plus kalender bulanan bertanda hari
  jalan.
- **Streak mingguan**: hitungan minggu berturut-turut yang ada sesi jalannya.
  Tidak putus di Senin pagi — minggu berjalan tidak dihitung gagal sebelum
  minggunya habis.
- **Ringkasan harian di Beranda** dan kartu **"Jalan minggu ini"** di halaman
  Pasangan, ikut tersinkronkan lewat Supabase.

### Diperbaiki
- **Tanggal sesi jalan memakai tanggal lokal (WIB), bukan UTC.** Sesi yang
  dicatat sebelum jam 7 pagi tidak lagi mundur ke hari sebelumnya.
- **Hapus sesi kini ikut terkirim ke cloud.** Sebelumnya penghapusan hanya
  berlaku di perangkat, dan sinkronisasi berikutnya menghidupkannya kembali.

### Catatan
- Butuh migrasi Supabase: constraint `jenis` pada tabel `tracking` harus
  menerima `'jalan'`. Tanpa itu, penyimpanan ditolak tanpa pesan dan data
  hanya bertahan di perangkat. Lihat blok migrasi di `supabase/schema.sql`.

## [1.5.0] — 2026-08-05

### Ditambahkan
- **2 animasi gerakan**: `pushup`, `plank`. Total aset animasi 8 → 10.
  Dihasilkan agent Perigel, lolos validator 10/10 + **uji visual mata langsung**.

### Diperbaiki
- **Proses produksi aset**: batch percontoh (5+9 aset) terbukti menyelamatkan 
  dari produksi massal cacat. Validator 17/17 LOLOS angka, tapi pemeriksaan 
  visual menemukan **hanya 5 dari 17 yang benar-benar terbaca** (`squat-kursi`, 
  `march`, `pushup`, `plank`, `glute-bridge`). Temuan: **pose berbaring gagal 
  terbaca** — figur diputar 90° jadi garis patah horizontal, mata tak bisa 
  menyusun jadi sosok manusia. 12 aset gagal dihapus dari build. Produksi 
  ditahan sampai pendekatan pose berbaring diputuskan.

## [1.4.0] — 2026-08-04

### Ditambahkan
- **5 animasi gerakan pemanasan**: `march`, `arm-circle`, `hip-circle`,
  `hip-hinge`, `cat-cow`. Total aset animasi 3 → 8. Dihasilkan agent Perigel
  (data sudut sendi murni angka), diverifikasi validator + tinjauan manual.
- **Jenis kontak baru `merangkak`** untuk pose cat-cow & bird-dog. Penambatannya
  sama dengan `tangan-kaki`, tapi `torsoCondong` boleh −40..90 karena melengkung
  dua arah memang inti gerakannya. `tangan-kaki` (plank/push-up) TETAP ketat —
  sengaja dipisah supaya pagar bentuk plank tidak ikut hilang.

### Diperbaiki
- **Aturan validator "pusat massa jatuh" tidak lagi salah tuduh pose bertumpu
  satu kaki.** Sebelumnya setiap fleksi pinggul >30° dianggap pola squat dan
  menuntut badan condong, sehingga marching di tempat ditolak — padahal kaki
  tumpu yang menahan beban, badan memang tegak. Pembedanya kini apakah tungkai
  satunya menapak TEGAK (pinggul 0–20°, lutut <20°), bukan berapa sisi yang
  menekuk: single-leg RDL (tungkai belakang menjulur, pinggul negatif) TETAP
  wajib condong dan tetap ditolak kalau tidak.

## [1.3.1] — 2026-08-04

### Diubah
- **Koreksi instruksi gerakan hasil audit teknis 49 gerakan.** Perbaikan
  konten (`content/program.json`), tanpa perubahan kode.
  - Klaim "double chin" dihapus dari `wall-angel` & `chin-tuck` — spot reduction
    tidak didukung bukti; postur memperjelas garis rahang, bukan membakar lemak.
  - `heel-tap`: "tekuk pinggang ke samping" → "gerakkan rusuk turun ke panggul"
    (arah gerak sudah benar, diksinya menyesatkan).
  - `squat-kursi`: cue "lutut tidak melewati jari kaki" dibuang — membatasi lutut
    justru memindahkan beban ke panggul & punggung bawah.
  - `backpack-row`: varian Superman dipisah (beda bidang gerak & otot sasaran);
    alternatif tanpa alat diarahkan ke band pull-apart / prone Y-T.
  - `bicycle-lambat`, `single-arm-press`, `triceps-kickback`: cue diperbaiki agar
    menangkap kesalahan yang sebenarnya (tarikan leher, hiperekstensi lumbal).
  - `side-leg-raise`: pengganti "ganti aman" `dead-bug` → `clamshell` (sesama
    abduktor panggul; dead-bug melatih core, sasaran otot tidak nyambung).

### Ditambahkan
- Cue keamanan yang sebelumnya hilang: `plank` (napas & leher netral),
  `plank-shoulder-tap`, `rdl` (batas ROM), `floor-press` (set skapula),
  `band-face-pull` (rotasi eksternal), `reverse-crunch`.
- `vacuum`: kontraindikasi (hernia, hipertensi, gangguan jantung/paru, hamil)
  + batas tahan 10–15 detik. Berlaku kedua profil.

## [1.3.0] — 2026-08-03

### Ditambahkan
- **Peraga Gerak — animasi tutorial 3 gerakan** (rig 2D SVG, nol dependency):
  `squat-kursi`, `dead-bug`, `glute-bridge` kini dianimasikan di kartu gerakan.
  Satu rig figur bersendi dibangun sekali (`lib/rig.js` + `RigFigur.vue`); tiap
  gerakan hanyalah file JSON sudut sendi di `public/gerakan-anim/`.
- Penambatan lantai otomatis: posisi panggul dihitung dari sudut tungkai +
  bagian tubuh yang menyentuh lantai (kaki/punggung/sisi/tangan-kaki/bebas) —
  figur tidak pernah melayang maupun menembus lantai.
- Hemat baterai: animasi berhenti saat di luar layar (IntersectionObserver),
  saat tab tak aktif, dan tidak beranimasi sama sekali pada
  `prefers-reduced-motion: reduce` (pose statis). Maksimal satu animasi per layar.
- Validator aset `npm run validasi:anim` (dan test sapuan otomatis di vitest):
  menolak angka sendi di luar rentang, fisik yang mustahil, dan deep squat
  (≤95°) — pantangan lutut pengguna dijadikan default terkunci.
- Halaman uji `#/dev-rig` (dev-only): 10 slider sendi + rotasi + kontak +
  tombol salin JSON keyframe — alat menyetel angka LLM tanpa GUI animasi.

## [1.2.2] — 2026-07-28

### Diperbaiki
- Redirect OAuth Supabase kini tidak lagi membuat `router-view` blank saat login ulang setelah logout.
- URL hash OAuth yang terbaca sebagai path tidak dikenal ditangkap dan diarahkan ke beranda.

## [1.2.1] — 2026-07-26

### Diperbaiki
- Flash portal login saat refresh di halaman dalam app (catat/program/progres/dll) kini
  digantikan splash "Diet Gemoy" sesaat sebelum halaman tujuan tampil.
- Init auth tidak lagi early-return tanpa menunggu — cache promise memastikan
  `await auth.init()` di guard router benar-benar menunggu sesi selesai dipulihkan.

### Ditambahkan
- Komponen SplashLoading: layar penuh bertema dengan logo teks "Diet Gemoy" + animasi
  tiga dot, dirender selama auth belum siap.

### Diubah
- `auth.init()` pakai cache promise (ganti flag `_initStarted` boolean).

## [1.2.0] — 2026-07-26

### Ditambahkan
- **Redirect balik ke halaman asal** saat refresh: guard login kini menyertakan query `redirect` dengan path semula; setelah sesi OAuth pulih, navigasi mengembalikan ke halaman itu (bukan selalu beranda). Login beneran tetap mendarat di beranda.
- **Riwayat BB & Ukuran reaktif**: simpan BB/ukuran kini langsung tampil di daftar riwayat & grafik Progres tanpa perlu refresh. Ganti profil tetap benar.
- **Konfirmasi sebelum simpan BB & Ukuran**: dialog in-app (bertema) menampilkan ringkasan nilai; "Periksa lagi" membatalkan tanpa menyimpan, "Ya, simpan" menyimpan & langsung tampil.
- **Tombol "Cari di YouTube" fallback** untuk gerakan tanpa `media.video`: membuka hasil pencarian YouTube dengan nama gerakan langsung dari browser. Slot `media.video` khusus tetap menampilkan "Lihat video" bila terisi di masa depan.

### Diubah
- Reaktivitas store tracking mengikuti pola `checklists` (ref maps key per profil).

## [1.1.3] — 2026-07-26

### Diperbaiki
- Logout kini langsung mental ke portal login (sebelumnya masih tertahan di menu Pengaturan sampai refresh/pindah menu). Navigasi bereaksi saat profil kosong secara in-place — cermin dari perbaikan login v1.1.2.

## [1.1.2] — 2026-07-26

### Diperbaiki
- Login tersangkut di portal setelah pilih akun Google (regresi v1.1.1): navigasi kini bereaksi saat sesi OAuth selesai secara async — begitu login sukses, langsung pindah ke beranda. Sebelumnya bergantung pada bottom-nav yang hilang di layar login full-screen.

## [1.1.1] — 2026-07-26

### Diubah
- Layar login jadi portal full-screen berdiri sendiri (tanpa header & bottom-nav).
- Desain login "Hero Organik" dengan palet warna acak tiap dibuka: Matcha (suami) atau Cranberry (istri).

## [1.1.0] — 2026-07-26

### Ditambahkan
- Login Google wajib (whitelist 2 akun via tabel `profiles`; email tak terdaftar ditolak).
- Sinkron data antar-HP: BB, ukuran, checklist (last-write-wins). Foto badan tetap lokal (tidak ikut sync, demi privasi).
- Panel "Pasangan" read-only: lihat BB terkini & ringkasan checklist pasangan.
- Antrean sync offline: perubahan saat offline dikirim otomatis saat online lagi.

### Catatan
- App tetap jalan tanpa kredensial Supabase (mode lokal Fase 1) untuk fork/dev.
- Arsitektur sync via satu pintu (`lib/sync.js`) agar mudah dimigrasikan ke Supabase-primary nanti.

## [1.0.2] — 2026-07-25

### Ditambahkan
- Kartu reminder "Sekarang waktunya" di Beranda: tampil dalam 90 menit setelah jam slot (ganjel, IF, snack, latihan, dst) + tombol nudge "Ingatkan aku" untuk pasang alarm HP sendiri.
- Tombol "Export ke Kalender (.ics)" di Pengaturan: unduh file jadwal jam-ketat berulang → impor ke Google Kalender, notif ditangani Google. Nol login tambahan.
- Blok data `slotHarian` per profil (jam penting terstruktur, diambil dari dokumen program).

## [1.0.1] — 2026-07-25

### Diperbaiki
- Checklist "Hari Ini" kini langsung tercoret saat diklik (sebelumnya harus refresh dulu).
- Toggle "Lagi haid" (profil ffazeyall) kini langsung memunculkan banner & mengoreksi kalori tanpa refresh.

### Diubah
- Kartu "Fokus 2 minggu pertama" jadi daftar poin biasa (bukan checklist). Badge hitungan hari & tombol Sembunyikan tetap.

## [1.0.0] — 2026-07-23

- Rilis awal Fase 1 (local-first, tanpa kredensial): beranda, program per fase, checklist harian,
  catat BB/ukuran, foto progres lokal, katalog gerakan (C-Hybrid), mode haid, pantangan lutut.
- Iterasi pra-launch (belum dinaikkan versinya): revisi 4 poin (tanggal fase, jadwal actionable,
  tab makan, 2 tema per profil) & revisi UI Program (stepper fase, bar takaran).
