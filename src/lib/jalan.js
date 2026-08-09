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
