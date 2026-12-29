// Menandai permintaan yang sudah digantikan permintaan lebih baru, supaya responsnya diabaikan.
export function buatPenjaga() {
  let terakhir = 0;
  return () => {
    const nomor = ++terakhir;
    return () => nomor === terakhir;
  };
}
