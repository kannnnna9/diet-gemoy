// Klip peraga gerak (MP4 loop) di public/gerakan-video/, dihasilkan scripts/peraga-video/render.py.
// Manifes index.json = daftar id yang punya klip; id di luar manifes jatuh ke lapis media berikutnya.

export function adaVideo(manifes, id) {
  return Array.isArray(manifes) && typeof id === 'string' && manifes.includes(id)
}

export function urlVideo(base, id) {
  const akar = base && base.endsWith('/') ? base : `${base || '.'}/`
  return `${akar}gerakan-video/${encodeURIComponent(id)}.mp4`
}

export function urlManifes(base) {
  const akar = base && base.endsWith('/') ? base : `${base || '.'}/`
  return `${akar}gerakan-video/index.json`
}
