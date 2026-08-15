import { describe, it, expect, vi, afterEach } from 'vitest'
import {
  tanggalLokal, uraiJarak, uraiLangkah, keDetik, formatDurasi, formatJarak,
  awalMinggu, akhirMinggu, dalamRentang, geserHari,
  jumlahkanSesi, ringkasPeriode, ringkasMingguIni, ringkasBulanIni,
  streakMingguan,
  petakKalender, NAMA_HARI,
  namaBulanPanjang, formatPace, formatLangkah,
} from '../jalan.js'

afterEach(() => {
  vi.useRealTimers()
})

describe('tanggalLokal', () => {
  it('memakai waktu lokal, bukan UTC (jam 02:00 WIB tetap hari itu)', () => {
    // Dibangun dari komponen waktu LOKAL, bukan string UTC, supaya uji ini
    // tidak bergantung pada zona waktu mesin yang menjalankannya.
    // Jam 02:00 pagi adalah kasus yang membedakan: toISOString() akan
    // menyebut tanggal kemarin di zona waktu mana pun yang lebih awal dari UTC.
    const pagiButa = new Date(2026, 7, 9, 2, 0, 0) // 9 Agustus 2026, 02:00 lokal
    expect(tanggalLokal(pagiButa)).toBe('2026-08-09')
  })

  it('menolak cara lama yang memakai UTC', () => {
    // Bukti bahwa bug-nya nyata: pada zona waktu lebih awal dari UTC,
    // toISOString() memberi tanggal kemarin untuk waktu dini hari yang sama.
    const pagiButa = new Date(2026, 7, 9, 2, 0, 0)
    const caraLama = pagiButa.toISOString().slice(0, 10)
    const offsetMenit = pagiButa.getTimezoneOffset() // WIB = -420
    if (offsetMenit < -120) {
      expect(caraLama).toBe('2026-08-08')
      expect(tanggalLokal(pagiButa)).not.toBe(caraLama)
    }
  })

  it('bulan dan tanggal satu digit diberi angka nol di depan', () => {
    expect(tanggalLokal(new Date(2026, 0, 5, 12, 0))).toBe('2026-01-05')
  })

  it('tanpa argumen memakai waktu sekarang', () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date(2026, 7, 9, 12, 0))
    expect(tanggalLokal()).toBe('2026-08-09')
  })
})

describe('uraiJarak', () => {
  it('menerima koma sebagai pemisah desimal', () => {
    expect(uraiJarak('5,2')).toBe(5.2)
  })
  it('menerima titik sebagai pemisah desimal', () => {
    expect(uraiJarak('5.2')).toBe(5.2)
  })
  it('menerima angka bulat', () => {
    expect(uraiJarak('5')).toBe(5)
  })
  it('membuang spasi di ujung', () => {
    expect(uraiJarak('  5,2  ')).toBe(5.2)
  })
  it('teks bukan angka → null', () => {
    expect(uraiJarak('abc')).toBe(null)
  })
  it('kosong → null', () => {
    expect(uraiJarak('')).toBe(null)
    expect(uraiJarak(null)).toBe(null)
    expect(uraiJarak(undefined)).toBe(null)
  })
  it('nol dan negatif → null (jarak harus lebih dari nol)', () => {
    expect(uraiJarak('0')).toBe(null)
    expect(uraiJarak('-3')).toBe(null)
  })
  it('angka yang sudah bertipe number diteruskan', () => {
    expect(uraiJarak(5.2)).toBe(5.2)
  })
})

describe('uraiLangkah', () => {
  // Satu case per baris tabel kontrak di spec — jangan digabung, tiap baris
  // mengikat satu perilaku yang berbeda. Penguncian eksplisit ini yang mencegah
  // bug v1.7.0 (langkah kosong lolos lewat dialog konfirmasi) balik lagi.
  it('kosong → null', () => {
    expect(uraiLangkah('')).toBe(null)
  })
  it('spasi-putih → null', () => {
    expect(uraiLangkah('   ')).toBe(null)
  })
  it('titik pemisah ribuan dibuang (6.500 → 6500)', () => {
    expect(uraiLangkah('6.500')).toBe(6500)
  })
  it('angka bulat tanpa pemisah → diterima', () => {
    expect(uraiLangkah('6500')).toBe(6500)
  })
  it('nol → null (nol langkah bukan sesi jalan)', () => {
    expect(uraiLangkah('0')).toBe(null)
  })
  it('negatif → null', () => {
    expect(uraiLangkah('-5')).toBe(null)
  })
  it('koma ditolak, bukan ditebak (6,5 → null)', () => {
    expect(uraiLangkah('6,5')).toBe(null)
  })
  it('teks non-angka → null', () => {
    expect(uraiLangkah('abc')).toBe(null)
  })
  it('null/undefined → null tanpa melempar error', () => {
    expect(uraiLangkah(null)).toBe(null)
    expect(uraiLangkah(undefined)).toBe(null)
  })
})

describe('keDetik', () => {
  it('jam dan menit dijumlahkan', () => {
    expect(keDetik(1, 5)).toBe(3900)
  })
  it('menit saja', () => {
    expect(keDetik(0, 38)).toBe(2280)
  })
  it('kosong dianggap nol', () => {
    expect(keDetik('', '')).toBe(0)
    expect(keDetik(null, 30)).toBe(1800)
  })
  it('teks angka diterima', () => {
    expect(keDetik('1', '5')).toBe(3900)
  })
})

describe('formatDurasi', () => {
  it('lebih dari satu jam → "4j 24m"', () => {
    expect(formatDurasi(15840)).toBe('4j 24m')
  })
  it('kurang dari satu jam → "38m"', () => {
    expect(formatDurasi(2280)).toBe('38m')
  })
  it('jam bulat → "2j"', () => {
    expect(formatDurasi(7200)).toBe('2j')
  })
  it('nol → "0m"', () => {
    expect(formatDurasi(0)).toBe('0m')
  })
  it('detik dibulatkan ke bawah ke menit terdekat', () => {
    expect(formatDurasi(2292)).toBe('38m')
  })
})

describe('formatJarak', () => {
  it('memakai koma sesuai kebiasaan Indonesia', () => {
    expect(formatJarak(5.2)).toBe('5,2')
  })
  it('membulatkan ke satu desimal', () => {
    expect(formatJarak(20.44)).toBe('20,4')
  })
  it('angka bulat tanpa desimal', () => {
    expect(formatJarak(5)).toBe('5')
  })
})
describe('awalMinggu — minggu dimulai hari Senin', () => {
  it('hari Rabu → Senin di minggu yang sama', () => {
    // 2026-08-12 adalah Rabu; Senin-nya 2026-08-10
    expect(awalMinggu('2026-08-12')).toBe('2026-08-10')
  })
  it('hari Senin → dirinya sendiri', () => {
    expect(awalMinggu('2026-08-10')).toBe('2026-08-10')
  })
  it('hari Minggu → Senin SEBELUMNYA, bukan Senin besoknya', () => {
    // 2026-08-09 adalah Minggu; Senin-nya 2026-08-03
    expect(awalMinggu('2026-08-09')).toBe('2026-08-03')
  })
  it('melewati batas bulan', () => {
    // 2026-08-01 adalah Sabtu; Senin-nya 2026-07-27
    expect(awalMinggu('2026-08-01')).toBe('2026-07-27')
  })
})

describe('akhirMinggu', () => {
  it('hari Rabu → Minggu di minggu yang sama', () => {
    expect(akhirMinggu('2026-08-12')).toBe('2026-08-16')
  })
  it('hari Minggu → dirinya sendiri', () => {
    expect(akhirMinggu('2026-08-09')).toBe('2026-08-09')
  })
})

describe('geserHari', () => {
  it('maju satu hari', () => {
    expect(geserHari('2026-08-09', 1)).toBe('2026-08-10')
  })
  it('maju melewati akhir bulan', () => {
    expect(geserHari('2026-08-31', 1)).toBe('2026-09-01')
  })
  it('mundur satu hari melewati awal bulan', () => {
    expect(geserHari('2026-08-01', -1)).toBe('2026-07-31')
  })
  it('mundur tujuh hari', () => {
    expect(geserHari('2026-08-10', -7)).toBe('2026-08-03')
  })
  it('tahun kabisat: 28 Feb 2028 maju satu hari jadi 29', () => {
    expect(geserHari('2028-02-28', 1)).toBe('2028-02-29')
  })
  it('bukan kabisat: 28 Feb 2026 maju satu hari jadi 1 Maret', () => {
    expect(geserHari('2026-02-28', 1)).toBe('2026-03-01')
  })
})

describe('dalamRentang', () => {
  it('tanggal di dalam rentang', () => {
    expect(dalamRentang('2026-08-12', '2026-08-10', '2026-08-16')).toBe(true)
  })
  it('batas awal dan akhir ikut terhitung', () => {
    expect(dalamRentang('2026-08-10', '2026-08-10', '2026-08-16')).toBe(true)
    expect(dalamRentang('2026-08-16', '2026-08-10', '2026-08-16')).toBe(true)
  })
  it('di luar rentang', () => {
    expect(dalamRentang('2026-08-09', '2026-08-10', '2026-08-16')).toBe(false)
    expect(dalamRentang('2026-08-17', '2026-08-10', '2026-08-16')).toBe(false)
  })
})

const contoh = [
  { tanggal: '2026-08-03', sesi: [{ jarakKm: 4, detik: 2400, kkal: 300, catatan: '' }] },
  { tanggal: '2026-08-10', sesi: [{ jarakKm: 5.2, detik: 2292, kkal: 410, catatan: 'pagi' }] },
  {
    tanggal: '2026-08-12',
    sesi: [
      { jarakKm: 3, detik: 1800, kkal: 200, catatan: 'pagi' },
      { jarakKm: 2, detik: 1200, kkal: 150, catatan: 'sore' },
    ],
  },
]

describe('jumlahkanSesi', () => {
  it('satu hari dengan dua sesi dijumlahkan', () => {
    expect(jumlahkanSesi(contoh[2].sesi)).toEqual({ km: 5, detik: 3000, kkal: 350, langkah: 0, jumlahSesi: 2 })
  })
  it('array kosong → semuanya nol dan kalori null', () => {
    expect(jumlahkanSesi([])).toEqual({ km: 0, detik: 0, kkal: null, langkah: 0, jumlahSesi: 0 })
  })
  it('kkal null dilewati, tidak menghasilkan NaN', () => {
    const sesi = [
      { jarakKm: 3, detik: 1800, kkal: null, catatan: '' },
      { jarakKm: 2, detik: 1200, kkal: 150, catatan: '' },
    ]
    expect(jumlahkanSesi(sesi).kkal).toBe(150)
  })
  it('semua kkal null → kkal tetap null, bukan nol', () => {
    const sesi = [
      { jarakKm: 3, detik: 1800, kkal: null, catatan: '' },
      { jarakKm: 2, detik: 1200, kkal: null, catatan: '' },
    ]
    expect(jumlahkanSesi(sesi).kkal).toBe(null)
  })
  it('dua sesi dengan langkah → jumlahkan', () => {
    const sesi = [
      { jarakKm: 3, detik: 1800, kkal: 200, catatan: 'pagi', langkah: 3000 },
      { jarakKm: 2, detik: 1200, kkal: 150, catatan: 'sore', langkah: 2000 },
    ]
    expect(jumlahkanSesi(sesi)).toEqual({
      km: 5, detik: 3000, kkal: 350, langkah: 5000, jumlahSesi: 2
    })
  })
  it('sesi lama tanpa langkah → langkah 0 (bukan NaN)', () => {
    const sesi = [
      { jarakKm: 3, detik: 1800, kkal: 200, catatan: 'pagi' },
    ]
    expect(jumlahkanSesi(sesi).langkah).toBe(0)
  })
  it('campuran sesi tua & baru — langkah hanya dari yang punya', () => {
    const sesi = [
      { jarakKm: 3, detik: 1800, kkal: 200, catatan: 'lama' },
      { jarakKm: 2, detik: 1200, kkal: 150, catatan: 'baru', langkah: 2000 },
    ]
    expect(jumlahkanSesi(sesi).langkah).toBe(2000)
  })
})

describe('ringkasPeriode', () => {
  it('menjumlahkan seluruh hari di dalam rentang', () => {
    const r = ringkasPeriode(contoh, '2026-08-10', '2026-08-16')
    expect(r.km).toBe(10.2)
    expect(r.detik).toBe(5292)
    expect(r.kkal).toBe(760)
    expect(r.hariAktif).toBe(2)
    expect(r.jumlahSesi).toBe(3)
  })
  it('hari di luar rentang tidak ikut', () => {
    const r = ringkasPeriode(contoh, '2026-08-10', '2026-08-16')
    expect(r.km).not.toBe(14.2) // 4 km tanggal 03 tidak boleh masuk
  })
  it('rentang tanpa data → nol dan kalori null', () => {
    const r = ringkasPeriode(contoh, '2026-09-01', '2026-09-07')
    expect(r).toEqual({ km: 0, detik: 0, kkal: null, langkah: 0, hariAktif: 0, jumlahSesi: 0 })
  })
  it('riwayat kosong tidak melempar error', () => {
    expect(ringkasPeriode([], '2026-08-10', '2026-08-16').km).toBe(0)
  })
  it('pembulatan jarak tidak meninggalkan ekor desimal panjang', () => {
    const data = [
      { tanggal: '2026-08-10', sesi: [{ jarakKm: 0.1, detik: 60, kkal: 5, catatan: '' }] },
      { tanggal: '2026-08-11', sesi: [{ jarakKm: 0.2, detik: 60, kkal: 5, catatan: '' }] },
    ]
    expect(ringkasPeriode(data, '2026-08-10', '2026-08-16').km).toBe(0.3)
  })
})

describe('ringkasMingguIni & ringkasBulanIni', () => {
  it('minggu yang memuat 2026-08-12 mencakup 10 dan 12, bukan 03', () => {
    const r = ringkasMingguIni(contoh, '2026-08-12')
    expect(r.hariAktif).toBe(2)
    expect(r.km).toBe(10.2)
  })
  it('bulan Agustus mencakup ketiga hari', () => {
    const r = ringkasBulanIni(contoh, '2026-08-12')
    expect(r.hariAktif).toBe(3)
    expect(r.km).toBe(14.2)
  })
  it('bulan lain tanpa data → nol', () => {
    expect(ringkasBulanIni(contoh, '2026-07-15').hariAktif).toBe(0)
  })
})

describe('streakMingguan', () => {
  const hariBerisi = (tanggal) => ({
    tanggal,
    sesi: [{ jarakKm: 3, detik: 1800, kkal: 200, catatan: '' }],
  })

  it('tiga minggu berturut-turut termasuk minggu ini → 3', () => {
    const data = [
      hariBerisi('2026-07-28'), // minggu 27 Jul
      hariBerisi('2026-08-04'), // minggu 3 Ags
      hariBerisi('2026-08-12'), // minggu 10 Ags (minggu acuan)
    ]
    expect(streakMingguan(data, '2026-08-12')).toBe(3)
  })

  it('MINGGU BERJALAN masih kosong TIDAK memutus streak', () => {
    // Acuan di minggu 10 Ags yang belum ada sesi; dua minggu sebelumnya berisi.
    const data = [hariBerisi('2026-07-28'), hariBerisi('2026-08-04')]
    expect(streakMingguan(data, '2026-08-12')).toBe(2)
  })

  it('satu minggu kosong di tengah memutus hitungan', () => {
    // Minggu 3 Ags kosong → streak berhenti di minggu 10 Ags saja.
    const data = [hariBerisi('2026-07-28'), hariBerisi('2026-08-12')]
    expect(streakMingguan(data, '2026-08-12')).toBe(1)
  })

  it('riwayat kosong → 0', () => {
    expect(streakMingguan([], '2026-08-12')).toBe(0)
  })

  it('hanya minggu lampau yang jauh → 0', () => {
    const data = [hariBerisi('2026-05-04')]
    expect(streakMingguan(data, '2026-08-12')).toBe(0)
  })

  it('dua sesi di minggu yang sama tetap dihitung satu minggu', () => {
    const data = [hariBerisi('2026-08-10'), hariBerisi('2026-08-12')]
    expect(streakMingguan(data, '2026-08-12')).toBe(1)
  })

  it('hari Minggu ikut ke minggu yang benar', () => {
    // 2026-08-16 adalah Minggu di minggu 10 Ags.
    const data = [hariBerisi('2026-08-16')]
    expect(streakMingguan(data, '2026-08-12')).toBe(1)
  })

  it('hari tanpa sesi (array kosong) tidak dihitung berisi', () => {
    const data = [{ tanggal: '2026-08-12', sesi: [] }]
    expect(streakMingguan(data, '2026-08-12')).toBe(0)
  })
})

describe('NAMA_HARI', () => {
  it('dimulai dari Senin sesuai acuan Strava', () => {
    expect(NAMA_HARI).toEqual(['S', 'S', 'R', 'K', 'J', 'S', 'M'])
  })
})

describe('petakKalender', () => {
  const data = [
    { tanggal: '2026-08-10', sesi: [{ jarakKm: 5.2, detik: 2292, kkal: 410, catatan: '' }] },
    {
      tanggal: '2026-08-12',
      sesi: [
        { jarakKm: 3, detik: 1800, kkal: 200, catatan: '' },
        { jarakKm: 2, detik: 1200, kkal: 150, catatan: '' },
      ],
    },
  ]

  it('jumlah petak selalu kelipatan tujuh', () => {
    const petak = petakKalender(data, 2026, 8)
    expect(petak.length % 7).toBe(0)
  })

  it('Agustus 2026 mulai hari Sabtu → lima petak kosong di depan', () => {
    // 2026-08-01 adalah Sabtu. Senin..Jumat = 5 petak bukan-bulan-ini.
    const petak = petakKalender(data, 2026, 8)
    expect(petak.slice(0, 5).every(p => p.bulanIni === false)).toBe(true)
    expect(petak[5].tanggal).toBe('2026-08-01')
  })

  it('menandai hari yang ada sesinya', () => {
    const petak = petakKalender(data, 2026, 8)
    const tgl10 = petak.find(p => p.tanggal === '2026-08-10')
    expect(tgl10.aktif).toBe(true)
    expect(tgl10.km).toBe(5.2)
    expect(tgl10.jumlahSesi).toBe(1)
  })

  it('hari dengan dua sesi ditandai jumlahSesi 2', () => {
    const petak = petakKalender(data, 2026, 8)
    const tgl12 = petak.find(p => p.tanggal === '2026-08-12')
    expect(tgl12.jumlahSesi).toBe(2)
    expect(tgl12.km).toBe(5)
  })

  it('hari tanpa sesi tidak aktif', () => {
    const petak = petakKalender(data, 2026, 8)
    const tgl11 = petak.find(p => p.tanggal === '2026-08-11')
    expect(tgl11.aktif).toBe(false)
    expect(tgl11.km).toBe(0)
  })

  it('Agustus (31 hari) menandai semua hari bulan ini', () => {
    const petak = petakKalender(data, 2026, 8)
    expect(petak.filter(p => p.bulanIni).length).toBe(31)
  })

  it('Februari 2028 (kabisat) punya 29 hari', () => {
    expect(petakKalender([], 2028, 2).filter(p => p.bulanIni).length).toBe(29)
  })

  it('Februari 2026 (bukan kabisat) punya 28 hari', () => {
    expect(petakKalender([], 2026, 2).filter(p => p.bulanIni).length).toBe(28)
  })

  it('bulan yang dimulai hari Minggu diberi enam petak kosong di depan', () => {
    // 2026-11-01 adalah Minggu → Senin..Sabtu = 6 petak kosong.
    const petak = petakKalender([], 2026, 11)
    expect(petak.slice(0, 6).every(p => p.bulanIni === false)).toBe(true)
    expect(petak[6].tanggal).toBe('2026-11-01')
  })

  it('bulan yang dimulai hari Senin tidak punya petak kosong di depan', () => {
    // 2026-06-01 adalah Senin.
    const petak = petakKalender([], 2026, 6)
    expect(petak[0].tanggal).toBe('2026-06-01')
    expect(petak[0].bulanIni).toBe(true)
  })
})

describe('namaBulanPanjang', () => {
  it('bulan 8 → Agustus', () => {
    expect(namaBulanPanjang(8)).toBe('Agustus')
  })
  it('bulan 1 → Januari', () => {
    expect(namaBulanPanjang(1)).toBe('Januari')
  })
  it('bulan 12 → Desember', () => {
    expect(namaBulanPanjang(12)).toBe('Desember')
  })
})

describe('formatPace', () => {
  it('durasi & jarak wajar → "mm:ss/km"', () => {
    expect(formatPace(2292, 5.2)).toBe('7:20/km')   // 440,77 d/km = 7m 20d
  })
  it('durasi panjang & jarak pendek → pace tinggi', () => {
    expect(formatPace(3870, 5.2)).toBe('12:24/km') // 744 d/km = 12m 24d
  })
  it('detik 0 → null (tidak ada pace)', () => {
    expect(formatPace(0, 5.2)).toBe(null)
  })
  it('jarak 0 → null (pembagian nol)', () => {
    expect(formatPace(3870, 0)).toBe(null)
  })
  it('pace sangat lambat tetap valid', () => {
    expect(formatPace(1, 1)).toBe('0:01/km')
  })
})

describe('formatLangkah', () => {
  it('ribuan ditandai titik (Indonesia)', () => {
    expect(formatLangkah(6500)).toBe('6.500')
  })
  it('10rb exact → "10.000"', () => {
    expect(formatLangkah(10000)).toBe('10.000')
  })
  it('nol → "0"', () => {
    expect(formatLangkah(0)).toBe('0')
  })
  it('null/undefined → "—"', () => {
    expect(formatLangkah(null)).toBe('—')
    expect(formatLangkah(undefined)).toBe('—')
  })
  it('input tidak valid → "0"', () => {
    expect(formatLangkah('abc')).toBe('0')
    expect(formatLangkah(NaN)).toBe('0')
  })
})
