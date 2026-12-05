# SlayGuard UI polish RONDE 2 — report (5 Des 2026)

## Referensi visual (dibuka sebelum tulis CSS)
- `docs/references/goplus-token-security.png` — panel multi-kolom gelap, baris cek ikon + penjelasan 1 baris, header ringkasan hitung.
- `docs/references/tokensniffer-smell-test.png` — skor besar berwarna di depan, seksi bernama, cek centang/silang + penjelasan, disclaimer jujur.
- `docs/references/certik-skynet-centralization.png` — panel kategori berdampingan + pill "N Passed / M Attention", kartu identitas token, baris cek nama + nilai + ikon.

Pola yang dipakai: skor/verdict besar di depan (kartu contoh + hero), seksi bernama, kartu gelap berdampingan, pill verdict berwarna. Tanpa penyimpangan sadar.

## Yang diubah (hanya `static/index.html`)
- Latar: `body::before` fixed, 3 radial glow (teal atas-kiri, biru kanan, teal bawah) + grid samar 44px, opacity lebih rendah di light mode. Panel audit diberi shadow + teal ring samar.
- Section "Example audits": kartu WBNB GO 100/100 (0 findings) + USDC CAUTION 75/100 (1 finding, proxy upgrade 0x3659cfe6, -25 pts), masing-masing link deep-link `?address=` + `chain` yang sudah ada. Alamat + chain persis dari `app.py`/`analyzer.py`, diverifikasi live.
- Section "How scoring works": pita GO 80-100 / CAUTION 55-79 / HOLD 0-54 + tabel biaya temuan dari `analyzer.py` (upgrade -25 high, supply 99% -20 high, proxy EIP-1967 -15 medium, pause/metadata/withdraw -10 medium, mint -5 low / -10 tanpa owner).
- FAQ 4 item (details/summary): butuh wallet? bukan nasihat finansial? data dari mana? LLM wajib? Semua fakta dari `app.py`/`analyzer.py`/`llm.py`.
- Footer: nama proyek, "Not financial advice", link repo https://github.com/belski21-growl/slayguard.
- Perbaikan bug ketemu saat review screenshot: class severity global `.high/.medium/.low` (border-left kartu) bocor ke teks biaya `.pts` dan menggambar bar vertikal palsu. Diperbaiki jadi `.card.high` dst. Kartu contoh dibuat sama tinggi (`height: 100%`).

## Yang TIDAK diubah
`app.py`, `analyzer.py`, `llm.py`, logika skor/heuristik, teks fakta. File untracked `api/`, `tests/test_vercel_wsgi.py`, `vercel.json` bukan dari ronde ini, tidak ikut commit.

## Verifikasi (angka sebenarnya)
- Unit test: 5/5 PASS (fungsi `test_*` di `tests/test_analyzer.py` dijalankan langsung; pytest tidak terinstal di VM ini).
- Live E2E `tests/live_e2e.py`: 4/4 PASS (WBNB GO 100, EOA HOLD 0, USDC CAUTION 75, alamat invalid ditolak).
- Punctuation: script resmi BERSIH (0 em dash/en dash/U+2011).
- Secret scan diff: bersih, tidak ada nilai key/token (hanya frasa "private key" di teks FAQ yang sudah ada).
- Live via HTTP: WBNB 100 GO (20,6 dtk), USDC 75 CAUTION (2 mnt 8 dtk, RPC eth lambat; 1 finding high -25 proxy upgrade 0x3659cfe6).

## Screenshot (full page, dark mode dipaksa, Chrome headless + CDP)
- `docs/screenshot-home.png` (1265x2303)
- `docs/screenshot-wbnb-go.png` (1265x2345+, GO 100/100 hero tampil)
- `docs/screenshot-usdc-caution.png` (1265x2391+, CAUTION 75/100 hero + owner-power box + finding tampil)

## Penilaian sendiri dari screenshot
- Sebelum: area bawah konten bidang gelap datar polos (keluhan user R1).
- Sesudah: tidak ada posisi scroll yang kosong/polos. Glow teal + grid samar terlihat di seluruh tinggi halaman (paling jelas di hero, tetap terasa sampai footer). Section baru mengisi halaman sampai footer. Dua cacat ketemu di review putaran 1 (bar palsu di biaya, kartu contoh tidak sama tinggi) sudah diperbaiki dan terverifikasi di screenshot putaran 2.
- Catatan: screenshot putaran 1 sempat jatuh ke light mode (default headless) dan audit sempat gagal tampil (RPC lambat: WBNB ~90 dtk, USDC ~2 mnt di VM ini; satu percobaan USDC sempat error timeout RPC eth). Putaran 2 memakai dark mode paksa + tunggu sampai verdict tampil.
