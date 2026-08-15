/**
 * Logika murni untuk fitur Jalan. Tanpa Vue, tanpa jaringan, tanpa localStorage
 * supaya semua perhitungan bisa diuji tanpa merender apa pun.
 */

/**
 * Tanggal ISO (YYYY-MM-DD) menurut waktu LOKAL perangkat.
 *
 * Sengaja tidak memakai toISOString(): itu menghasilkan tanggal UTC, sehingga
 * sesi jalan pagi jam 5 WIB akan tercatat di tanggal kemarin.
 */
export function tanggalLokal(d = new Date()) {
  const th = d.getFullYear()
  const bl = String(d.getMonth() + 1).padStart(2, '0')
  const tg = String(d.getDate()).padStart(2, '0')
  return `${th}-${bl}-${tg}`
}

/** Jarak dari input pengguna. Menerima koma, menolak nol dan negatif. null bila tidak sah. */
export function uraiJarak(nilai) {
  if (nilai === null || nilai === undefined) return null
  const teks = String(nilai).trim().replace(',', '.')
  if (teks === '') return null
  const angka = Number(teks)
  if (!Number.isFinite(angka) || angka <= 0) return null
  return angka
}

/**
 * Langkah dari input pengguna jadi bilangan bulat >= 1.
 *
 * Titik dibaca sebagai pemisah ribuan (konvensi Indonesia: "6.500" = 6500),
 * bukan desimal — beda dengan uraiJarak yang justru memakai koma sebagai desimal.
 * Koma ditolak mentah-mentah: tebak "6,5" jadi 65 atau 6500 hanya menambah
 * kebingungan, lebih baik minta pengguna menulis ulang. Nol bukan sesi jalan.
 * Tidak melempar error apa pun; null bila input tidak sah atau kosong.
 */
export function uraiLangkah(teks) {
  if (teks === null || teks === undefined) return null
  const bersih = String(teks).trim().replace(/\./g, '')
  if (bersih === '') return null
  // /^\d+$/ menolak koma, minus, spasi dalam, dan teks non-angka sekaligus.
  if (!/^\d+$/.test(bersih)) return null
  const n = Number(bersih)
  if (!Number.isFinite(n) || n < 1) return null
  return n
}

/** Jam + menit dari dua kolom input menjadi detik. */
export function keDetik(jam, menit) {
  const j = Number(jam) || 0
  const m = Number(menit) || 0
  return j * 3600 + m * 60
}

/** Durasi detik menjadi teks ringkas: "4j 24m", "38m", "2j". */
export function formatDurasi(detik) {
  const totalMenit = Math.floor((Number(detik) || 0) / 60)
  const j = Math.floor(totalMenit / 60)
  const m = totalMenit % 60
  if (j === 0) return `${m}m`
  if (m === 0) return `${j}j`
  return `${j}j ${m}m`
}

/** Jarak menjadi teks dengan koma, maksimal satu desimal. */
export function formatJarak(km) {
  const angka = Number(km) || 0
  const dibulatkan = Math.round(angka * 10) / 10
  return String(dibulatkan).replace('.', ',')
}

/**
 * Tanggal ISO menjadi Date pada tengah hari waktu lokal.
 *
 * Tengah hari dipilih supaya penambahan/pengurangan hari tidak pernah
 * tergelincir akibat pergeseran waktu; jam 12 memberi jarak 12 jam ke kedua
 * batas hari.
 */
function keTanggal(iso) {
  const [th, bl, tg] = iso.split('-').map(Number)
  return new Date(th, bl - 1, tg, 12, 0, 0)
}

/** Geser tanggal ISO sebanyak n hari (boleh negatif). */
export function geserHari(iso, n) {
  const d = keTanggal(iso)
  d.setDate(d.getDate() + n)
  return tanggalLokal(d)
}

/**
 * Hari Senin pada minggu yang memuat tanggal ini.
 * getDay(): 0=Minggu, 1=Senin ... 6=Sabtu. Minggu digeser 6 hari ke belakang,
 * bukan 0, supaya hari Minggu masuk ke minggu yang baru saja lewat.
 */
export function awalMinggu(iso) {
  const hari = keTanggal(iso).getDay()
  const geser = hari === 0 ? 6 : hari - 1
  return geserHari(iso, -geser)
}

/** Hari Minggu pada minggu yang memuat tanggal ini. */
export function akhirMinggu(iso) {
  return geserHari(awalMinggu(iso), 6)
}

/** Apakah tanggal ISO berada di dalam rentang, batas ikut terhitung. */
export function dalamRentang(iso, dari, sampai) {
  return iso >= dari && iso <= sampai
}

/** Bulatkan ke satu desimal supaya penjumlahan pecahan tidak meninggalkan ekor float. */
function bulatkanKm(n) {
  return Math.round(n * 10) / 10
}

/**
 * Jumlahkan sesi dalam satu hari.
 * kkal bernilai null berarti Strava tidak menampilkannya; nilai itu dilewati.
 * Bila SEMUA sesi tanpa kalori, hasilnya null (bukan 0) supaya tampilan bisa
 * membedakan "belum ada data" dari "nol kalori".
 */
export function jumlahkanSesi(sesi = []) {
  let km = 0
  let detik = 0
  let kkal = null
  let langkah = 0
  for (const s of sesi) {
    km += Number(s.jarakKm) || 0
    detik += Number(s.detik) || 0
    langkah += Number(s.langkah ?? 0) || 0
    if (s.kkal !== null && s.kkal !== undefined && Number.isFinite(Number(s.kkal))) {
      kkal = (kkal ?? 0) + Number(s.kkal)
    }
  }
  return { km: bulatkanKm(km), detik, kkal, langkah, jumlahSesi: sesi.length }
}

/** Ringkas seluruh hari di dalam rentang tanggal (batas ikut terhitung). */
export function ringkasPeriode(riwayat = [], dari, sampai) {
  let km = 0
  let detik = 0
  let kkal = null
  let langkah = 0
  let hariAktif = 0
  let jumlahSesi = 0

  for (const hari of riwayat) {
    if (!dalamRentang(hari.tanggal, dari, sampai)) continue
    const sesi = hari.sesi ?? []
    if (sesi.length === 0) continue
    const t = jumlahkanSesi(sesi)
    km += t.km
    detik += t.detik
    langkah += t.langkah
    if (t.kkal !== null) kkal = (kkal ?? 0) + t.kkal
    hariAktif += 1
    jumlahSesi += t.jumlahSesi
  }

  return { km: bulatkanKm(km), detik, kkal, langkah, hariAktif, jumlahSesi }
}

/** Ringkasan minggu (Senin–Minggu) yang memuat tanggal acuan. */
export function ringkasMingguIni(riwayat = [], acuan = tanggalLokal()) {
  return ringkasPeriode(riwayat, awalMinggu(acuan), akhirMinggu(acuan))
}

/** Ringkasan bulan kalender yang memuat tanggal acuan. */
export function ringkasBulanIni(riwayat = [], acuan = tanggalLokal()) {
  const [th, bl] = acuan.split('-')
  const dari = `${th}-${bl}-01`
  const sampai = `${th}-${bl}-31`
  return ringkasPeriode(riwayat, dari, sampai)
}

/**
 * Jumlah minggu berturut-turut (Senin–Minggu) yang punya minimal satu sesi,
 * dihitung mundur dari minggu acuan.
 *
 * Minggu berjalan yang masih kosong TIDAK memutus streak: hitungan lanjut dari
 * minggu sebelumnya. Tanpa aturan ini angka akan terlihat jatuh ke nol setiap
 * Senin pagi, padahal pengguna belum melewatkan apa pun.
 *
 * Batas 520 minggu (~10 tahun) mencegah perulangan tak berujung.
 */
export function streakMingguan(riwayat = [], acuan = tanggalLokal()) {
  const mingguBerisi = new Set()
  for (const hari of riwayat) {
    if ((hari.sesi ?? []).length === 0) continue
    mingguBerisi.add(awalMinggu(hari.tanggal))
  }
  if (mingguBerisi.size === 0) return 0

  let kursor = awalMinggu(acuan)

  // Minggu berjalan yang kosong dilewati sekali, bukan dianggap putus.
  if (!mingguBerisi.has(kursor)) {
    kursor = geserHari(kursor, -7)
  }

  let streak = 0
  for (let i = 0; i < 520; i++) {
    if (!mingguBerisi.has(kursor)) break
    streak += 1
    kursor = geserHari(kursor, -7)
  }
  return streak
}

/** Label baris hari pada kalender, dimulai Senin (mengikuti acuan Strava). */
export const NAMA_HARI = ['S', 'S', 'R', 'K', 'J', 'S', 'M']

/**
 * Susun petak kalender satu bulan, rata kelipatan tujuh, kolom pertama Senin.
 *
 * @param riwayat array entri Jalan
 * @param tahun   empat digit, mis. 2026
 * @param bulan   1–12 (bukan indeks 0-based ala Date)
 * @returns array petak: { tanggal, hari, bulanIni, aktif, km, detik, kkal, jumlahSesi }
 */
export function petakKalender(riwayat = [], tahun, bulan) {
  const perTanggal = new Map()
  for (const hari of riwayat) {
    const sesi = hari.sesi ?? []
    if (sesi.length > 0) perTanggal.set(hari.tanggal, jumlahkanSesi(sesi))
  }

  const jumlahHari = new Date(tahun, bulan, 0).getDate()
  const hariPertama = new Date(tahun, bulan - 1, 1).getDay() // 0=Minggu
  const kosongDepan = hariPertama === 0 ? 6 : hariPertama - 1

  const petak = []

  for (let i = 0; i < kosongDepan; i++) {
    petak.push({ tanggal: null, hari: null, bulanIni: false, aktif: false, km: 0, detik: 0, kkal: null, langkah: 0, jumlahSesi: 0 })
  }

  const blStr = String(bulan).padStart(2, '0')
  for (let t = 1; t <= jumlahHari; t++) {
    const tanggal = `${tahun}-${blStr}-${String(t).padStart(2, '0')}`
    const total = perTanggal.get(tanggal)
    petak.push({
      tanggal,
      hari: t,
      bulanIni: true,
      aktif: Boolean(total),
      km: total?.km ?? 0,
      detik: total?.detik ?? 0,
      kkal: total?.kkal ?? null,
      langkah: total?.langkah ?? 0,
      jumlahSesi: total?.jumlahSesi ?? 0,
    })
  }

  while (petak.length % 7 !== 0) {
    petak.push({ tanggal: null, hari: null, bulanIni: false, aktif: false, km: 0, detik: 0, kkal: null, langkah: 0, jumlahSesi: 0 })
  }

  return petak
}

const BULAN_PANJANG = [
  'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
  'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember',
]

/**
 * Pace per kilometer dalam format mm:ss/km (standar Strava/Garmin).
 *
 * Mengembalikan null bila jarak atau durasi nol — angka tersebut tidak
 * bermakna untuk pace dan UI menampilkan "—".
 */
export function formatPace(detik, jarakKm) {
  const d = Number(detik)
  const km = Number(jarakKm)
  if (!Number.isFinite(d) || !Number.isFinite(km) || d <= 0 || km <= 0) return null
  const detikPerKm = d / km
  const menit = Math.floor(detikPerKm / 60)
  const sisa = Math.floor(detikPerKm % 60)
  return `${menit}:${String(sisa).padStart(2, '0')}/km`
}

/**
 * Format bilangan bulat dengan pemisah ribuan titik (Indonesia).
 *
 * null/undefined → "—" (membedakan "belum ada data" dari "nol langkah").
 * Input tidak valid → "0" (bukan "—"), supaya ringkasan tidak menggantung.
 */
export function formatLangkah(angka) {
  if (angka === null || angka === undefined) return '—'
  const n = Number(angka)
  if (!Number.isFinite(n)) return '0'
  return Math.round(n).toLocaleString('id-ID')
}

/** Nama bulan lengkap untuk judul kalender. Argumen 1–12, bukan indeks. */
export function namaBulanPanjang(bulan) {
  return BULAN_PANJANG[bulan - 1] ?? ''
}
