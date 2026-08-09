import { describe, it, expect, vi, afterEach } from 'vitest'
import { tanggalLokal, uraiJarak, keDetik, formatDurasi, formatJarak } from '../jalan.js'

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