<template>
  <div class="card">
    <h3 class="card-title">Catat Jalan</h3>

    <label class="label" for="jalan-tanggal">Tanggal</label>
    <input id="jalan-tanggal" v-model="tanggal" type="date" class="input" :max="hariIni" />

    <div v-if="sesiHariIni.length" class="sudah-ada">
      <p class="text-sm text-muted">Sudah tercatat di tanggal ini:</p>
      <div v-for="(s, i) in sesiHariIni" :key="i" class="sesi-baris">
        <span>
          {{ formatJarak(s.jarakKm) }} km · {{ formatDurasi(s.detik) }}
          · {{ formatLangkah(s.langkah ?? null) }} langkah
        </span>
        <button class="btn-kecil" @click="siapkanGanti(i)">Ganti</button>
      </div>
    </div>

    <label class="label" for="jalan-jarak">Jarak (km)</label>
    <input id="jalan-jarak" v-model="jarak" type="text" inputmode="decimal" class="input" placeholder="5,2" />

    <label class="label">Waktu</label>
    <div class="field-row">
      <input v-model="jam" type="number" min="0" class="input" placeholder="jam" />
      <input v-model="menit" type="number" min="0" max="59" class="input" placeholder="menit" />
    </div>

    <label class="label" for="jalan-langkah">Langkah (bulat, wajib)</label>
    <input id="jalan-langkah" v-model="langkah" type="text" inputmode="numeric" class="input" placeholder="6.500" />

    <label class="label" for="jalan-kkal">Kalori (boleh kosong)</label>
    <input id="jalan-kkal" v-model="kkal" type="number" min="0" class="input" placeholder="410" />

    <label class="label" for="jalan-catatan">Catatan</label>
    <input id="jalan-catatan" v-model="catatan" type="text" class="input" placeholder="rute komplek" />

    <p v-if="galat" class="text-sm text-galat">{{ galat }}</p>

    <button class="btn" @click="simpan">
      {{ modeGanti === null ? 'Simpan' : 'Ganti sesi ini' }}
    </button>
    <button v-if="modeGanti !== null" class="btn-batal-ganti" @click="batalGanti">Batal ganti</button>

    <DialogKonfirmasi
      v-if="perluKonfirmasi"
      judul="Angka terlihat tidak wajar"
      @konfirmasi="lanjutSimpan"
      @batal="perluKonfirmasi = false"
    >
      {{ pesanKonfirmasi }}
    </DialogKonfirmasi>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useTrackingStore } from '../stores/tracking'
import { tanggalLokal, uraiJarak, keDetik, formatDurasi, formatJarak, formatLangkah, geserHari } from '../lib/jalan'
import DialogKonfirmasi from './DialogKonfirmasi.vue'

const tracking = useTrackingStore()

const hariIni = tanggalLokal()
const tanggal = ref(hariIni)
const jarak = ref('')
const jam = ref('')
const menit = ref('')
const kkal = ref('')
const langkah = ref('')
const catatan = ref('')
const galat = ref('')
const perluKonfirmasi = ref(false)
const pesanKonfirmasi = ref('')
const modeGanti = ref(null)

const riwayat = computed(() => tracking.getRiwayatJalan())
const sesiHariIni = computed(
  () => riwayat.value.find(e => e.tanggal === tanggal.value)?.sesi ?? []
)

function siapkanGanti(i) {
  const s = sesiHariIni.value[i]
  jarak.value = formatJarak(s.jarakKm)
  jam.value = Math.floor(s.detik / 3600) || ''
  menit.value = Math.floor((s.detik % 3600) / 60) || ''
  kkal.value = s.kkal ?? ''
  langkah.value = s.langkah != null ? formatLangkah(s.langkah) : ''
  catatan.value = s.catatan ?? ''
  modeGanti.value = i
  galat.value = ''
}

function batalGanti() {
  modeGanti.value = null
  kosongkanAngka()
}

function kosongkanAngka() {
  jarak.value = ''
  jam.value = ''
  menit.value = ''
  kkal.value = ''
  langkah.value = ''
  catatan.value = ''
}

function simpan() {
  galat.value = ''

  if (!tanggal.value) {
    galat.value = 'Tanggal wajib diisi.'
    return
  }
  if (tanggal.value > hariIni) {
    galat.value = 'Tanggal tidak boleh di masa depan.'
    return
  }

  const km = uraiJarak(jarak.value)
  if (km === null) {
    galat.value = 'Jarak wajib diisi dan harus lebih dari nol.'
    return
  }

  const detik = keDetik(jam.value, menit.value)
  if (detik <= 0) {
    galat.value = 'Waktu wajib diisi.'
    return
  }

  // Pagar salah ketik: bukan penolakan, hanya satu ketukan tambahan supaya
  // kelebihan satu digit tidak diam-diam mengacaukan rata-rata sebulan.
  if (km > 50) {
    pesanKonfirmasi.value = `Yakin jaraknya ${formatJarak(km)} km? Cek lagi kalau kelebihan satu angka.`
    perluKonfirmasi.value = true
    return
  }
  if (detik > 8 * 3600) {
    pesanKonfirmasi.value = `Yakin durasinya ${formatDurasi(detik)}? Cek lagi kalau kelebihan satu angka.`
    perluKonfirmasi.value = true
    return
  }

  const langkahNum = Number(String(langkah.value).replace(/\./g, ''))
  if (!langkah.value || !Number.isInteger(langkahNum) || langkahNum < 1) {
    galat.value = 'Langkah wajib diisi (bilangan bulat).'
    return
  }
  if (langkahNum > 100000) {
    pesanKonfirmasi.value = `Yakin langkahnya ${formatLangkah(langkahNum)}? Cek lagi kalau kelebihan satu angka.`
    perluKonfirmasi.value = true
    return
  }

  lanjutSimpan()
}

function lanjutSimpan() {
  perluKonfirmasi.value = false

  const sesi = {
    jarakKm: uraiJarak(jarak.value),
    detik: keDetik(jam.value, menit.value),
    kkal: kkal.value === '' ? null : Number(kkal.value),
    catatan: catatan.value.trim(),
    langkah: Math.round(Number(String(langkah.value).replace(/\./g, ''))),
  }

  if (modeGanti.value !== null) {
    tracking.gantiSesiJalan(tanggal.value, modeGanti.value, sesi)
    modeGanti.value = null
    kosongkanAngka()
    return
  }

  tracking.tambahJalan(tanggal.value, sesi)

  // Form sengaja TIDAK ditutup: tanggal maju satu hari supaya mengisi
  // nunggakan beberapa hari terasa lancar tanpa membuka ulang apa pun.
  // Tidak pernah melewati hari ini.
  if (tanggal.value < hariIni) {
    tanggal.value = geserHari(tanggal.value, 1)
  }
  kosongkanAngka()
}
</script>

<style scoped>
.card {
  background: var(--card);
  border-radius: var(--r-md);
  padding: 16px;
  margin-bottom: 12px;
  box-shadow: var(--shadow-soft);
}
.card-title { font-size: 1rem; margin-bottom: 12px; }
.label {
  display: block;
  font-size: .75rem;
  color: var(--text-muted);
  margin: 10px 0 4px;
}
.input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text);
  font-size: .875rem;
}
.field-row { display: flex; gap: 8px; }
.btn {
  width: 100%;
  margin-top: 14px;
  padding: 10px 16px;
  background: var(--primary);
  color: var(--on-primary);
  border: none;
  border-radius: var(--r-sm);
  font-weight: 600;
  font-size: .875rem;
}
.btn-batal-ganti {
  width: 100%;
  margin-top: 8px;
  padding: 8px 16px;
  background: transparent;
  color: var(--text-muted);
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  font-size: .8125rem;
}
.sudah-ada {
  margin-top: 10px;
  padding: 10px;
  background: var(--bg);
  border-radius: var(--r-sm);
}
.sesi-baris {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: .8125rem;
  padding: 4px 0;
}
.btn-kecil {
  padding: 3px 10px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--accent);
  font-size: .75rem;
  font-weight: 600;
}
.text-sm { font-size: .8125rem; }
.text-muted { color: var(--text-muted); }
.text-galat { color: var(--danger); margin-top: 8px; }
</style>
