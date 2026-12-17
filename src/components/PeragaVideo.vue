<template>
  <div ref="wadah" class="peraga-video">
    <video
      v-if="src"
      ref="video"
      :src="src"
      :aria-label="`Peraga gerakan ${nama || id}`"
      muted
      loop
      playsinline
      preload="metadata"
      disablepictureinpicture
      :controls="hematGerak"
      @error="emit('tak-ada')"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { adaVideo, urlVideo, urlManifes } from '../lib/peragaVideo.js'

const props = defineProps({
  id: { type: String, required: true },
  nama: { type: String, default: '' },
})
const emit = defineEmits(['tak-ada'])

const wadah = ref(null)
const video = ref(null)
const src = ref('')
const hematGerak = ref(false)

// Manifes dimuat sekali per sesi untuk semua kartu.
let cacheManifes = null
function muatManifes(base) {
  if (!cacheManifes) {
    cacheManifes = fetch(urlManifes(base))
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null)
  }
  return cacheManifes
}

let observer = null
let dibongkar = false

function putar() {
  const v = video.value
  if (!v || hematGerak.value || document.hidden) return
  const janji = v.play()
  if (janji && typeof janji.catch === 'function') janji.catch(() => {})
}

function jeda() {
  video.value?.pause()
}

function sinkronTab() {
  if (document.hidden) jeda()
  else if (terlihat) putar()
}

let terlihat = false

onMounted(async () => {
  const base = import.meta.env.BASE_URL || './'
  const manifes = await muatManifes(base)
  if (dibongkar) return
  if (!adaVideo(manifes, props.id)) {
    emit('tak-ada')
    return
  }
  hematGerak.value = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
  src.value = urlVideo(base, props.id)
  await nextTick()

  // Hemat baterai: hanya klip yang tampil di layar yang diputar.
  observer = new IntersectionObserver((entries) => {
    terlihat = entries[0].isIntersecting
    if (terlihat) putar()
    else jeda()
  })
  observer.observe(wadah.value)
  document.addEventListener('visibilitychange', sinkronTab)
})

onUnmounted(() => {
  dibongkar = true
  observer?.disconnect()
  document.removeEventListener('visibilitychange', sinkronTab)
})
</script>

<style scoped>
.peraga-video {
  width: 100%;
  height: 100%;
  /* sama dengan warna latar klip supaya sisi kosong tak tampak sebagai bingkai */
  background: #121833;
}
.peraga-video video {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}
</style>
