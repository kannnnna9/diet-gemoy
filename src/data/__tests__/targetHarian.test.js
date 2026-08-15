import { describe, it, expect } from 'vitest'
import { getTargetHarian } from '../program.js'

describe('getTargetHarian', () => {
  it('profil dikenal → mengembalikan targetHarHarian dari program.json', () => {
    // program.json v1.7.0 berisi aturanLangkah.targetHarian = 10000 (bentuk flat).
    expect(getTargetHarian('paypey')).toBe(10000)
    expect(getTargetHarian('ffazeyall')).toBe(10000)
  })

  it('profil tak dikenal → tetap 10000 (fallback default WHO)', () => {
    expect(getTargetHarian('xxx')).toBe(10000)
    expect(getTargetHarian('fazdaam')).toBe(10000)
  })
})
