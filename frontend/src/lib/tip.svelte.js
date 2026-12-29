export const tip = $state({ tampil: false, x: 0, y: 0, tebal: '', lanjutan: '', baris: [] });

export function tampilkanTip(e, tebal, lanjutan, baris = []) {
  Object.assign(tip, { tampil: true, x: e.pageX, y: e.pageY, tebal, lanjutan, baris });
}
export function sembunyikanTip() { tip.tampil = false; }
