export const todayWib = (now = new Date()) => now.toLocaleDateString('en-CA', { timeZone: 'Asia/Jakarta' });

// Penanda yang berlaku untuk hari ini saja. Memori = cadangan bila penyimpanan browser diblokir.
export function catatanHarian(ambilStorage) {
  const memori = new Map();
  const tulis = (kunci, nilai) => {
    memori.set(kunci, nilai);
    try { ambilStorage().setItem(kunci, nilai); } catch { /* penyimpanan diblokir: cukup di memori */ }
  };
  return {
    sudah(kunci) {
      try { return ambilStorage().getItem(kunci) === todayWib(); } catch { return memori.get(kunci) === todayWib(); }
    },
    tandai: (kunci) => tulis(kunci, todayWib()),
    hapus: (kunci) => tulis(kunci, ''),
  };
}
