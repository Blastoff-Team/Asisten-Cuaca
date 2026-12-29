// Pembungkus Leaflet untuk halaman Peta. Komponen hanya memanggil fungsi yang dikembalikan buatPeta().
import L from 'leaflet';
import { cssVar, esc, fmt } from './format.js';
import { popupKota, popupLaporan, popupPeringatan } from './popup.js';

const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/';
// Kota di Jawa berdekatan; arah label dipisah supaya tidak bertumpuk.
const LABEL_DIR = { jakarta: 'top', bogor: 'left', bandung: 'right', semarang: 'top', yogyakarta: 'bottom' };
const LABEL_OFFSET = { top: [0, -10], bottom: [0, 10], left: [-10, 0], right: [10, 0] };
const radius = (mm) => 7 + 10 * Math.sqrt(Math.max(0, mm || 0));
const kepekatan = (mm) => Math.min(.9, .22 + .55 * Math.min(1, (mm || 0) / 4));

// prediksi(slug) → {rain, risk}, dibaca saat popup dibuka supaya selalu data terbaru.
export function buatPeta(elemen, { onPilihKota, prediksi }) {
  const map = L.map(elemen, { minZoom: 4, maxZoom: 11, zoomSnap: .5 });
  // Peta dasar Esri Dark Gray (tanpa API key). CARTO kini mewajibkan key.
  // Kalau Esri gagal, pindah ke OpenStreetMap yang digelapkan dengan filter CSS.
  const dasar = L.tileLayer(ESRI + 'World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 16, attribution: 'Peta dasar &copy; Esri, HERE, Garmin, &copy; OpenStreetMap',
  }).addTo(map);
  let gagalDasar = 0;
  dasar.on('tileerror', () => {
    if (++gagalDasar !== 4) return;
    map.removeLayer(dasar);
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, className: 'osm-dark', attribution: '&copy; OpenStreetMap' }).addTo(map);
  });
  map.createPane('labels').style.zIndex = 450; // nama tempat di atas radar, di bawah penanda
  map.getPane('labels').style.pointerEvents = 'none';
  L.tileLayer(ESRI + 'World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}', { pane: 'labels', minZoom: 7, maxZoom: 16 }).addTo(map);
  map.fitBounds([[-8.6, 97.5], [4.6, 120.5]]);

  const lapisan = { kota: L.layerGroup().addTo(map), banjir: L.layerGroup().addTo(map), peringatan: L.layerGroup().addTo(map), radar: null };
  const nyala = { kota: true, banjir: true, peringatan: true, radar: true };
  let penanda = [], jam = 0;

  // Fase capture: Leaflet menghentikan klik di dalam popup sebelum sampai ke elemen peta.
  elemen.addEventListener('click', (e) => {
    const tombol = e.target.closest('[data-slug]');
    if (tombol) onPilihKota(tombol.dataset.slug);
  }, true);

  return {
    isiKota(kota) {
      penanda = kota.map((c) => {
        const mk = L.circleMarker([c.lat, c.lon], { radius: 8, color: cssVar('--rain'), weight: 1.5, fillColor: cssVar('--rain'), fillOpacity: .3 });
        const arah = LABEL_DIR[c.slug] || 'bottom';
        mk.bindTooltip('', { permanent: true, direction: arah, offset: LABEL_OFFSET[arah], className: 'map-label' });
        mk.bindPopup(() => { const { rain, risk } = prediksi(c.slug); return popupKota(c, c.hours[jam], rain, risk); });
        mk.addTo(lapisan.kota);
        return { c, mk };
      });
    },
    aturJam(i) {
      jam = i;
      for (const { c, mk } of penanda) {
        const mm = c.hours[i] ? c.hours[i].precip_mm : null;
        mk.setRadius(radius(mm));
        mk.setStyle({ fillOpacity: kepekatan(mm), opacity: mm > 0 ? .9 : .45 });
        mk.setTooltipContent(`${esc(c.city)}<span>${mm == null ? '–' : fmt(mm) + ' mm/jam'}</span>`);
        if (mk.isPopupOpen()) mk.getPopup().update();
      }
    },
    isiBanjir(laporan) {
      for (const rp of laporan) {
        L.circleMarker([rp.lat, rp.lon], { radius: 5, color: cssVar('--water'), weight: 2, fillColor: cssVar('--src-warga'), fillOpacity: .95 })
          .bindPopup(popupLaporan(rp)).addTo(lapisan.banjir);
      }
    },
    isiPeringatan(geojson) {
      lapisan.peringatan.clearLayers();
      L.geoJSON(geojson, {
        style: () => ({ color: cssVar('--mid'), weight: 1.5, fillColor: cssVar('--mid'), fillOpacity: .16 }),
        onEachFeature: (f, layer) => layer.bindPopup(popupPeringatan(f.properties)),
      }).addTo(lapisan.peringatan);
    },
    // Mengembalikan jam citra radar terakhir (WIB). Melempar error kalau RainViewer tidak bisa dihubungi.
    async muatRadar() {
      const d = await (await fetch('https://api.rainviewer.com/public/weather-maps.json')).json();
      const citra = d.radar.past[d.radar.past.length - 1];
      lapisan.radar = L.tileLayer(`${d.host}${citra.path}/256/{z}/{x}/{y}/2/1_1.png`, {
        opacity: .75, maxNativeZoom: 7, maxZoom: 19, zIndex: 5, attribution: 'Radar &copy; <a href="https://www.rainviewer.com/">RainViewer</a>',
      });
      if (nyala.radar) lapisan.radar.addTo(map);
      return new Intl.DateTimeFormat('id-ID', { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Jakarta' }).format(new Date(citra.time * 1000)).replace(':', '.');
    },
    aturLapisan(nama, aktif) {
      nyala[nama] = aktif;
      const l = lapisan[nama];
      if (l) aktif ? l.addTo(map) : map.removeLayer(l);
    },
    segarkanUkuran: () => map.invalidateSize(),
  };
}
