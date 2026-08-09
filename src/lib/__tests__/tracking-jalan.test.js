import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useTrackingStore } from '../../stores/tracking.js'
import { useProfileStore } from '../../stores/profile.js'
import { push } from '../sync.js'

vi.mock('../sync.js', () => ({
  pilihLww: vi.fn((lokal, cloud) => {
    if (!lokal) return cloud
    if (!cloud) return lokal
    return new Date(cloud.updated_at) > new Date(lokal.updated_at) ? cloud : lokal
  }),
  push: vi.fn(),
  initSync: vi.fn(),
  pullMine: vi.fn(),
  pullPartner: vi.fn(),
}))

const ls = {}
globalThis.localStorage = {
  getItem: (key) => ls[key] ?? null,
  setItem: (key, val) => { ls[key] = String(val) },
  removeItem: (key) => { delete ls[key] },
  clear: () => { Object.keys(ls).forEach(k => delete ls[k]) },
}

beforeEach(() => {
  Object.keys(ls).forEach(k => delete ls[k])
  ls['dg:_global:profilAktif'] = 'paypey'
  // clearAllMocks (bukan resetAllMocks): reset menghapus implementasi mock
  // pilihLww yang ditulis di mock factory, membuat rekonsiliasi LWW di
  // terimaDariCloud selalu undefined.
  vi.clearAllMocks()
  setActivePinia(createPinia())
})

const sesiContoh = { jarakKm: 5.2, detik: 2292, kkal: 410, catatan: 'pagi' }

describe('tambahJalan', () => {
  it('membuat entri baru pada tanggal yang diberikan', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    const r = t.getRiwayatJalan()
    expect(r).toHaveLength(1)
    expect(r[0].tanggal).toBe('2026-08-09')
    expect(r[0].sesi).toHaveLength(1)
    expect(r[0].sesi[0]).toEqual(sesiContoh)
  })

  it('sesi kedua di tanggal yang sama DITAMBAHKAN, bukan menimpa', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    t.tambahJalan('2026-08-09', { jarakKm: 2, detik: 1200, kkal: 150, catatan: 'sore' })
    const r = t.getRiwayatJalan()
    expect(r).toHaveLength(1)
    expect(r[0].sesi).toHaveLength(2)
    expect(r[0].sesi[1].catatan).toBe('sore')
  })

  it('array tetap urut tanggal meski dimasukkan acak', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-12', sesiContoh)
    t.tambahJalan('2026-08-03', sesiContoh)
    t.tambahJalan('2026-08-10', sesiContoh)
    expect(t.getRiwayatJalan().map(e => e.tanggal))
      .toEqual(['2026-08-03', '2026-08-10', '2026-08-12'])
  })

  it('mendorong seluruh sesi hari itu ke cloud', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    expect(push).toHaveBeenCalledWith('jalan', '2026-08-09', { sesi: [sesiContoh] })
  })

  it('menulis stempel waktu per hari untuk LWW', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    expect(ls['dg:paypey:jalan:2026-08-09:ts']).toBeTruthy()
  })

  it('kalori null tersimpan apa adanya', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', { jarakKm: 3, detik: 1800, kkal: null, catatan: '' })
    expect(t.getRiwayatJalan()[0].sesi[0].kkal).toBe(null)
  })
})

describe('gantiSesiJalan', () => {
  it('mengganti sesi pada indeks yang ditunjuk saja', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    t.tambahJalan('2026-08-09', { jarakKm: 2, detik: 1200, kkal: 150, catatan: 'sore' })
    t.gantiSesiJalan('2026-08-09', 0, { jarakKm: 9, detik: 3600, kkal: 700, catatan: 'diperbaiki' })
    const sesi = t.getRiwayatJalan()[0].sesi
    expect(sesi).toHaveLength(2)
    expect(sesi[0].jarakKm).toBe(9)
    expect(sesi[1].catatan).toBe('sore')
  })

  it('tanggal yang tidak ada tidak melempar error', () => {
    const t = useTrackingStore()
    expect(() => t.gantiSesiJalan('2026-08-09', 0, sesiContoh)).not.toThrow()
  })
})

describe('pemisahan profil', () => {
  it('data profil lain tidak ikut terbaca', () => {
    const profile = useProfileStore()
    const t = useTrackingStore()

    t.tambahJalan('2026-08-09', sesiContoh)
    expect(t.getRiwayatJalan()).toHaveLength(1)

    profile.gantiProfil('ffazeyall')
    expect(t.getRiwayatJalan()).toEqual([])

    t.tambahJalan('2026-08-09', { jarakKm: 1, detik: 600, kkal: 80, catatan: '' })
    expect(t.getRiwayatJalan()[0].sesi[0].jarakKm).toBe(1)

    profile.gantiProfil('paypey')
    expect(t.getRiwayatJalan()[0].sesi[0].jarakKm).toBe(5.2)
  })
})
describe('hapusSesiJalan', () => {
  it('membuang sesi pada indeks yang ditunjuk, sisanya tetap', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    t.tambahJalan('2026-08-09', { jarakKm: 2, detik: 1200, kkal: 150, catatan: 'sore' })
    t.hapusSesiJalan('2026-08-09', 0)
    const r = t.getRiwayatJalan()
    expect(r[0].sesi).toHaveLength(1)
    expect(r[0].sesi[0].catatan).toBe('sore')
  })

  it('sisa sesi didorong ke cloud', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    const sesiSore = { jarakKm: 2, detik: 1200, kkal: 150, catatan: 'sore' }
    t.tambahJalan('2026-08-09', sesiSore)
    vi.mocked(push).mockClear()
    t.hapusSesiJalan('2026-08-09', 0)
    expect(push).toHaveBeenCalledWith('jalan', '2026-08-09', { sesi: [sesiSore] })
  })

  it('menghapus sesi terakhir membuang hari itu dari array', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    t.hapusSesiJalan('2026-08-09', 0)
    expect(t.getRiwayatJalan()).toHaveLength(0)
  })

  it('hari yang jadi kosong TETAP didorong ke cloud sebagai sesi kosong', () => {
    // Tanpa ini, pullMine berikutnya menghidupkan lagi sesi yang sudah dihapus.
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    vi.mocked(push).mockClear()
    t.hapusSesiJalan('2026-08-09', 0)
    expect(push).toHaveBeenCalledWith('jalan', '2026-08-09', { sesi: [] })
  })

  it('stempel waktu diperbarui saat menghapus', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    ls['dg:paypey:jalan:2026-08-09:ts'] = '"1970-01-01T00:00:00.000Z"'
    t.hapusSesiJalan('2026-08-09', 0)
    expect(ls['dg:paypey:jalan:2026-08-09:ts']).not.toContain('1970')
  })

  it('tanggal atau indeks yang tidak ada tidak melempar error', () => {
    const t = useTrackingStore()
    expect(() => t.hapusSesiJalan('2026-01-01', 0)).not.toThrow()
    t.tambahJalan('2026-08-09', sesiContoh)
    expect(() => t.hapusSesiJalan('2026-08-09', 5)).not.toThrow()
    expect(t.getRiwayatJalan()[0].sesi).toHaveLength(1)
  })
})

describe('terimaDariCloud — jenis jalan', () => {
  it('data cloud masuk saat lokal belum punya apa-apa', () => {
    const t = useTrackingStore()
    t.terimaDariCloud('jalan', '2026-08-09', { sesi: [sesiContoh] }, '2026-08-09T10:00:00Z')
    const r = t.getRiwayatJalan()
    expect(r).toHaveLength(1)
    expect(r[0].sesi[0].jarakKm).toBe(5.2)
  })

  it('cloud lebih baru menang atas lokal', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    ls['dg:paypey:jalan:2026-08-09:ts'] = JSON.stringify('2026-08-09T08:00:00.000Z')
    const sesiCloud = { jarakKm: 9, detik: 3600, kkal: 700, catatan: 'dari HP lain' }
    t.terimaDariCloud('jalan', '2026-08-09', { sesi: [sesiCloud] }, '2026-08-09T12:00:00Z')
    expect(t.getRiwayatJalan()[0].sesi[0].jarakKm).toBe(9)
  })

  it('lokal lebih baru menang atas cloud', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    ls['dg:paypey:jalan:2026-08-09:ts'] = JSON.stringify('2026-08-09T20:00:00.000Z')
    const sesiCloud = { jarakKm: 9, detik: 3600, kkal: 700, catatan: 'basi' }
    t.terimaDariCloud('jalan', '2026-08-09', { sesi: [sesiCloud] }, '2026-08-09T12:00:00Z')
    expect(t.getRiwayatJalan()[0].sesi[0].jarakKm).toBe(5.2)
  })

  it('payload sesi kosong yang lebih baru MENGHAPUS hari itu', () => {
    // Ini yang membuat penghapusan di HP lain ikut menyebar ke sini.
    const t = useTrackingStore()
    t.tambahJalan('2026-08-09', sesiContoh)
    ls['dg:paypey:jalan:2026-08-09:ts'] = JSON.stringify('2026-08-09T08:00:00.000Z')
    t.terimaDariCloud('jalan', '2026-08-09', { sesi: [] }, '2026-08-09T12:00:00Z')
    expect(t.getRiwayatJalan()).toHaveLength(0)
  })

  it('payload rusak tanpa sesi tidak melempar error', () => {
    const t = useTrackingStore()
    expect(() => t.terimaDariCloud('jalan', '2026-08-09', {}, '2026-08-09T12:00:00Z')).not.toThrow()
    expect(t.getRiwayatJalan()).toHaveLength(0)
  })

  it('array tetap urut tanggal setelah menerima data cloud', () => {
    const t = useTrackingStore()
    t.tambahJalan('2026-08-12', sesiContoh)
    t.terimaDariCloud('jalan', '2026-08-03', { sesi: [sesiContoh] }, '2026-08-03T10:00:00Z')
    expect(t.getRiwayatJalan().map(e => e.tanggal)).toEqual(['2026-08-03', '2026-08-12'])
  })

  it('tidak mendorong balik ke cloud saat menerima', () => {
    const t = useTrackingStore()
    vi.mocked(push).mockClear()
    t.terimaDariCloud('jalan', '2026-08-09', { sesi: [sesiContoh] }, '2026-08-09T10:00:00Z')
    expect(push).not.toHaveBeenCalled()
  })
})
