# Pembuat klip peraga gerak

Menghasilkan `public/gerakan-video/<id>.mp4` (480×480, 30 fps, loop, tanpa suara) dan
`public/gerakan-video/index.json` (daftar id yang punya klip). App membaca manifes itu di
`src/components/PeragaVideo.vue`; id yang tak ada di manifes turun ke animasi rig / foto.

## Prasyarat
- Python 3.9+ dengan Pillow
- ffmpeg dengan encoder libx264

## Pakai (dari root repo)
```bash
python3 -I scripts/peraga-video/render.py                      # semua gerakan
python3 -I scripts/peraga-video/render.py squat-kursi plank    # sebagian
python3 -I scripts/peraga-video/render.py --kontak /tmp/kontak # + lembar kontak 5 bingkai per gerakan
```
Render semua ±5 menit di HP. Selalu periksa lembar kontak sebelum commit: pagar angka tidak
menjamin gerakan terbaca.

## Berkas
- `rig.py`: kinematika. Frame badan x = depan, y = atas, z = sisi `d` (dekat kamera). Orientasi
  global (`berdiri`/`telentang`/`telungkup`/`miring`), penyelesai `kontak` (memutar badan sampai
  dua kelompok titik menapak sama tinggi, dihitung di permukaan bawah, bukan sumbu), lalu
  `tambatkan` (bagian terendah = lantai).
- `render.py`: gaya gambar (palet, bayangan dua warna, wajah, alat peraga), kamera auto-bingkai,
  encode ffmpeg, pagar keselamatan.
- `gerakan.py`: 49 definisi `pose(t)` + konfigurasi klip (kamera, durasi, alat, `batas_lutut`).

## Pagar
- `batas_lutut=95` pada gerakan berbeban lutut (squat-kursi, goblet, sumo-goblet, reverse-lunge,
  wall-sit). Render gagal (exit 1) bila tekuk lutut melewati batas, sesuai pantangan lutut paypey.

## Catatan gaya
Proporsi "dewasa" (kepala R 18, paha/kering 33) disetujui Reza 2026-12-17, dipilih dari
pembanding versi chibi. Mengubah warna/proporsi cukup di `render.py`/`rig.py` lalu render ulang;
definisi gerakan tak perlu disentuh.
