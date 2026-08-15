<template>
  <div class="card">
    <div class="kepala">
      <button class="nav" @click="geserBulan(-1)" aria-label="Bulan sebelumnya">‹</button>
      <h3 class="card-title">{{ namaBulanPanjang(bulan) }} {{ tahun }}</h3>
      <button class="nav" @click="geserBulan(1)" aria-label="Bulan berikutnya">›</button>
    </div>

    <div class="kal">
      <div v-for="(h, i) in NAMA_HARI" :key="i" class="hd">{{ h }}</div>
      <button
        v-for="(p, i) in petak"
        :key="i"
        class="d"
        :class="{ on: p.aktif, kosong: !p.bulanIni, terpilih: p.tanggal === tanggalTerpilih }"
        :disabled="!p.aktif"
        @click="pilihTanggal(p)"
      >
        <span>{{ p.hari }}</span>
        <span v-if="p.jumlahSesi > 1" class="titik" aria-hidden="true"></span>
      </button>
    </div>

    <div v-if="detailTerpilih" class="detail">
      <p class="detail-judul">{{ formatTanggalId(tanggalTerpilih) }}</p>
      <div v-for="(s, i) in detailTerpilih.sesi" :key="i" class="detail-baris">
        <span>
          {{ formatJarak(s.jarakKm) }} km · {{ formatDurasi(s.detik) }}
          <template v-if="s.kkal !== null"> · {{ s.kkal }} kkal</template>
          · {{ formatLangkah(s.langkah ?? null) }} langkah
          · {{ formatPace(s.detik, s.jarakKm) ?? '—' }}
        </span>
        <button class="btn-hapus" @click="mintaHapus(i)">Hapus</button>
      </div>
      <p v-if="catatanTerpilih" class="text-sm text-muted">{{ catatanTerpilih }}</p>
    </div>
  </div>

  <div class="card">
    <div class="tab">
      <button class="tb" :class="{ ak: periode === 'minggu' }" @click="periode = 'minggu'">Minggu ini</button>
      <button class="tb" :class="{ ak: periode === 'bulan' }" @click="periode = 'bulan'">Bulan ini</button>
    </div>

    <div v-if="ringkas.hariAktif > 0" class="stat">
      <div>
        <div class="sl">Jarak</div>
        <div class="sv">{{ formatJarak(ringkas.km) }} km</div>
      </div>
      <div>
        <div class="sl">Waktu</div>
        <div class="sv">{{ formatDurasi(ringkas.detik) }}</div>
      </div>
      <div>
        <div class="sl">Kalori</div>
        <div class="sv">{{ ringkas.kkal === null ? '—' : ringkas.kkal }}</div>
      </div>
    </div>
    <p v-else class="text-sm text-muted">Belum ada catatan jalan di periode ini.</p>

    <p v-if="streak > 0" class="streak">{{ streak }} minggu berturut-turut</p>

    <DialogKonfirmasi
      v-if="hapusIndeks !== null"
      judul="Hapus sesi ini?"
      labelYa="Ya, hapus"
      labelBatal="Batal"
      @konfirmasi="lanjutHapus"
      @batal="hapusIndeks = null"
    >
      Sesi ini akan dihapus dari catatan. Tindakan ini tidak bisa dibatalkan.
    </DialogKonfirmasi>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useTrackingStore } from '../stores/tracking'
import { formatTanggalId } from '../data/program'
import DialogKonfirmasi from './DialogKonfirmasi.vue'
import {
  tanggalLokal, petakKalender, ringkasMingguIni, ringkasBulanIni,
  streakMingguan, formatDurasi, formatJarak, formatPace, formatLangkah,
  namaBulanPanjang, NAMA_HARI,
} from '../lib/jalan'

const tracking = useTrackingStore()

const hariIni = tanggalLokal()
const tahun = ref(Number(hariIni.slice(0, 4)))
const bulan = ref(Number(hariIni.slice(5, 7)))
const periode = ref('minggu')
const tanggalTerpilih = ref(null)
const hapusIndeks = ref(null)

const riwayat = computed(() => tracking.getRiwayatJalan())
const petak = computed(() => petakKalender(riwayat.value, tahun.value, bulan.value))

const ringkas = computed(() =>
  periode.value === 'minggu'
    ? ringkasMingguIni(riwayat.value, hariIni)
    : ringkasBulanIni(riwayat.value, hariIni)
)

const streak = computed(() => streakMingguan(riwayat.value, hariIni))

const detailTerpilih = computed(
  () => riwayat.value.find(e => e.tanggal === tanggalTerpilih.value) ?? null
)

const catatanTerpilih = computed(() =>
  (detailTerpilih.value?.sesi ?? [])
    .map(s => s.catatan)
    .filter(Boolean)
    .join(' · ')
)

function geserBulan(arah) {
  let b = bulan.value + arah
  let t = tahun.value
  if (b < 1) { b = 12; t -= 1 }
  if (b > 12) { b = 1; t += 1 }
  bulan.value = b
  tahun.value = t
  tanggalTerpilih.value = null
}

function pilihTanggal(p) {
  if (!p.aktif) return
  tanggalTerpilih.value = tanggalTerpilih.value === p.tanggal ? null : p.tanggal
}

function mintaHapus(i) {
  hapusIndeks.value = i
}

function lanjutHapus() {
  tracking.hapusSesiJalan(tanggalTerpilih.value, hapusIndeks.value)
  hapusIndeks.value = null
  if (!detailTerpilih.value) tanggalTerpilih.value = null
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
.kepala {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}
.card-title { font-size: 1rem; }
.nav {
  width: 32px;
  height: 32px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--text-muted);
  font-size: 1.1rem;
  line-height: 1;
}
.kal {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 5px;
}
.hd {
  text-align: center;
  font-size: .625rem;
  color: var(--text-muted);
  padding-bottom: 4px;
}
.d {
  position: relative;
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: transparent;
  color: var(--text-muted);
  font-size: .6875rem;
}
.d.on {
  background: var(--primary);
  border-color: var(--primary);
  color: var(--on-primary);
  font-weight: 600;
}
.d.kosong { border-color: transparent; color: transparent; }
.d.terpilih { outline: 2px solid var(--accent); outline-offset: 1px; }
.titik {
  position: absolute;
  top: 2px;
  right: 2px;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--on-primary);
}
.detail {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}
.detail-judul { font-size: .8125rem; font-weight: 600; margin-bottom: 6px; }
.detail-baris {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: .8125rem;
  padding: 4px 0;
}
.btn-hapus {
  padding: 3px 10px;
  border: 1px solid var(--line);
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--danger);
  font-size: .75rem;
  font-weight: 600;
}
.tab { display: flex; gap: 6px; margin-bottom: 12px; }
.tb {
  padding: 4px 12px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: transparent;
  color: var(--text-muted);
  font-size: .75rem;
}
.tb.ak {
  background: var(--primary);
  border-color: var(--primary);
  color: var(--on-primary);
  font-weight: 600;
}
.stat { display: flex; gap: 20px; }
.sl {
  font-size: .625rem;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: .04em;
}
.sv { font-family: var(--font-head); font-size: 1.125rem; font-weight: 600; }
.streak {
  margin-top: 12px;
  font-size: .8125rem;
  color: var(--accent);
  font-weight: 600;
}
.text-sm { font-size: .8125rem; }
.text-muted { color: var(--text-muted); }
</style>
