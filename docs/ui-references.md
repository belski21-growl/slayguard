# UI References — SlayGuard polish (5 Des 2026)

Tiga referensi UI tool keamanan/audit modern. Setiap keputusan visual di
polish harus bisa dilacak ke salah satu pola di bawah ini. File gambar lokal
sudah diunduh dan diverifikasi (PNG asli) — builder WAJIB membuka ketiganya
sebelum menulis CSS.

## 1. GoPlus Token Security Detection

- Sumber: https://console.gopluslabs.io/token-security
- Gambar lokal: `docs/references/goplus-token-security.png` (850x396)
- Asal gambar: https://console.gopluslabs.io/static/png/token_example-BU5r_WCA.png
- Pola yang dipinjam:
  - Layout panel multi-kolom: Contract Security / Honeypot Risk / Basic Info /
    Token Holders Info / Other Risk dalam kartu-kartu gelap berdampingan.
  - Tiap cek = satu baris: ikon shield-check hijau + judul tebal + satu baris
    penjelasan kecil di bawahnya. Warning = segitiga oranye, bukan teks saja.
  - Header ringkasan di atas hasil: "0 risky items, 1 attention item".
  - Data holder (Top 10 Holders, ratio, alamat + persen) tampil sebagai tabel
    ringkas, bukan paragraf.

## 2. TokenSniffer — Smell Test (automated audit)

- Sumber: https://tokensniffer.com (contoh via https://dac.sg/blog/evaluate_crypto_projects)
- Gambar lokal: `docs/references/tokensniffer-smell-test.png` (1656x1267)
- Asal gambar: https://dac.sg/articles/evaluate_crypto_projects/assets/TokenSnifferAutoAudit.png
- Pola yang dipinjam:
  - Skor di depan: header besar "Smell Test (automated audit) 0/100" dengan
    angka skor berwarna sesuai verdict (merah = buruk) sebelum detail apa pun.
  - Hasil dikelompok jadi seksi bernama: Summary, Swap Analysis, Contract
    Analysis, Holder Analysis, Liquidity Analysis.
  - Tiap butir cek = ikon centang hijau / silang merah + judul + satu-dua baris
    penjelasan apa risikonya.
  - Summary jujur di atas: skor bukan nasihat, scanner otomatis punya batas.

## 3. CertiK Skynet — Centralization Scanning

- Sumber: https://www.certik.com/blog/skynet-puts-centralization-risks-front-and-center
- Gambar lokal: `docs/references/certik-skynet-centralization.png` (1600x365)
- Asal gambar: https://images.ctfassets.net/v0qht4wq59vi/2saArJcO6eZHDabX1zrZZf/fe2c7a03d4b6259de32967028b7844bf/unnamed_-_2023-08-01T143045.150.png
- Pola yang dipinjam:
  - Panel kategori berdampingan, tiap panel punya pill hitung
    "N Passed / M Attention" di atas daftar ceknya.
  - Kartu identitas token sebagai satu panel sendiri: alamat, Token Age,
    Owner Address, Creator Address.
  - Baris cek = nama cek + nilai (Yes/No/angka) + ikon centang hijau atau
    perhatian oranye di ujung kanan.

## Pola mayoritas (dipakai semua referensi)

- Tema gelap konsol keamanan, skor/verdict besar di depan, cek dikelompokkan
  per kategori dengan ikon lolos/perhatian, penjelasan satu baris per cek.
- SlayGuard mengikuti pola mayoritas ini. Tidak ada penyimpangan sadar.
