import { describe, it, expect } from 'vitest'
import { readFileSync, existsSync } from 'node:fs'
import { adaVideo, urlVideo, urlManifes } from '../peragaVideo.js'
import program from '../../../content/program.json'

describe('peragaVideo', () => {
  it('adaVideo hanya benar untuk id di manifes', () => {
    expect(adaVideo(['squat-kursi'], 'squat-kursi')).toBe(true)
    expect(adaVideo(['squat-kursi'], 'plank')).toBe(false)
    expect(adaVideo(null, 'plank')).toBe(false)
    expect(adaVideo({}, 'plank')).toBe(false)
  })

  it('urlVideo & urlManifes menghormati base path Pages', () => {
    expect(urlVideo('/diet-gemoy/', 'cat-cow')).toBe('/diet-gemoy/gerakan-video/cat-cow.mp4')
    expect(urlVideo('/diet-gemoy', 'cat-cow')).toBe('/diet-gemoy/gerakan-video/cat-cow.mp4')
    expect(urlVideo('', 'cat-cow')).toBe('./gerakan-video/cat-cow.mp4')
    expect(urlManifes('/diet-gemoy/')).toBe('/diet-gemoy/gerakan-video/index.json')
  })

  it('manifes mencakup ke-49 gerakan program dan tiap klipnya ada', () => {
    const akar = new URL('../../../public/gerakan-video/', import.meta.url)
    const manifes = JSON.parse(readFileSync(new URL('index.json', akar), 'utf8'))
    const ids = program.gerakan.map((g) => g.id)
    expect(ids.length).toBe(49)
    for (const id of ids) {
      expect(manifes).toContain(id)
      expect(existsSync(new URL(`${id}.mp4`, akar))).toBe(true)
    }
  })
})
