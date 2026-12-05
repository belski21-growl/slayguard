# SlayGuard di Vercel (Hobby, gratis)

Konversi minimal dari server Python stdlib (`app.py`) ke Vercel Function.
Logika audit tidak berubah: `analyzer.py`, `llm.py`, dan `static/` tidak
disentuh. File baru: `api/index.py`, `vercel.json`, `tests/test_vercel_wsgi.py`,
dan file ini.

## Batas Hobby (docs resmi Vercel, dibaca 5 Des 2026)

Sumber: `vercel.com/docs/functions/limitations` (update 24 Agu 2026) dan
`vercel.com/docs/functions/serverless-functions/runtimes/python`
(update 12 Agu 2026).

- Durasi maksimum function, Hobby: **300 detik**, default dan maksimum
  (Fluid Compute). Angka lama 60 detik sudah tidak berlaku.
  Pro/Enterprise: 300 detik default, 800 detik maksimum, 1800 detik beta.
  Lewat batas, Vercel mengembalikan 504 `FUNCTION_INVOCATION_TIMEOUT`.
- Memori Hobby: 2 GB, 1 vCPU, tidak bisa diubah.
- Ukuran bundle Python: 500 MB uncompressed (repo ini jauh di bawah itu,
  hanya stdlib + `requests`).
- Runtime Python: WSGI/ASGI, entrypoint `app` atau `application`;
  Python 3.12 default, 3.13/3.14 tersedia. File di `api/` jadi function.
- Serverless: tidak ada proses yang selalu nyala, tidak ada kerja latar
  setelah respons kembali. Setiap request adalah satu invokasi function.

## Keputusan soal LLM: TIDAK DIPISAH

Alasan, dengan angka ukur lokal di VM (5 Des 2026, tanpa key LLM,
mode penjelasan heuristic):

- Audit WBNB (BSC): 66,65 detik. Audit USDC (ETH): 157,70 detik.
  Audit ulang WBNB lewat bentuk rewrite: 50,93 detik.
- `llm.py` memakai timeout 60 detik. Jadi skenario terburuk yang terukur
  adalah audit USDC + LLM, sekitar 218 detik, masih di bawah batas
  Hobby 300 detik (sisa sekitar 82 detik).
- Waktu di atas didominasi latensi RPC publik dari egress VM, bukan
  komputasi. Egress Vercel (region default `iad1`) diperkirakan lebih
  cepat, tapi itu belum terukur dari VM dan tidak diklaim di sini.
- Memisah LLM ke endpoint terpisah butuh ubahan frontend
  (`static/index.html`), dan `static/` sedang dikerjakan koordinator lain
  (UI polish ronde 2). Jadi pemisahan ditunda sampai ada bukti nyata
  audit + LLM melewati 300 detik di Vercel.

Syarat mati keputusan ini: satu audit live di Vercel yang timeout 504
atau yang totalnya melewati 270 detik. Kalau itu terjadi, pisahkan LLM
ke endpoint sendiri yang dipanggil frontend setelah audit kembali.

`vercel.json` memasang `maxDuration: 300` eksplisit di `api/index.py`
(sama dengan maksimum Hobby) plus `excludeFiles` untuk `tests/` dan
`docs/` supaya bundle tetap kecil.

## Cara kerja routing

- `vercel.json` me-rewrite semua request ke `api/index.py` dan
  menyelipkan path asli sebagai parameter query `__path`. Alasannya:
  setelah rewrite, function bisa menerima `PATH_INFO` berupa path asli
  atau berupa path file function itu sendiri, tergantung runtime.
  `api/index.py` memakai `PATH_INFO` kalau itu path asli, dan memakai
  `__path` kalau `PATH_INFO` berakhiran `.py`.
- `api/index.py` melayani `/` dan `/index.html` dari `static/index.html`,
  `/health`, `POST /api/audit`, dan file statis lain di bawah `static/`.
  Respons `/api/audit` identik dengan `app.py`, termasuk konversi integer
  besar di `meta` ke string dan mode penjelasan `heuristic` tanpa key.
- Tanpa key, aplikasi tetap jalan penuh (fallback template). Tidak ada
  API key di repo atau di file env mana pun.

## Verifikasi lokal di VM (5 Des 2026)

Perintah: `python3 tests/test_vercel_wsgi.py` (wsgiref, port 8791).

- `GET /health` -> 200 `{"ok": true}`.
- `GET /` -> 200, `text/html`, 18906 byte, berisi SlayGuard.
- Bentuk rewrite (`/api/index.py?__path=/health`) -> 200 `{"ok": true}`.
- `POST /api/audit` WBNB (BSC) -> GO, skor 100, 0 temuan, 66,65 detik.
- `POST /api/audit` USDC (ETH) -> CAUTION, skor 75, 1 temuan
  ("Proxy can be upgraded, logic can be fully replaced", selector
  `0x3659cfe6`), 157,70 detik. Bukan temuan pause/mint.
- `POST` bentuk rewrite untuk WBNB -> GO, skor 100, 50,93 detik.
- Hasil: SEMUA PASS.

Test yang sudah ada, tetap lolos:

- Unit `tests/test_analyzer.py`: 5/5 PASS (dijalankan tanpa pytest,
  pytest tidak terpasang di VM, lewat shim `/tmp/run_unit_slay.py`).
- Live E2E `tests/live_e2e.py`: 4/4 PASS (WBNB GO 100, EOA HOLD 0,
  USDC CAUTION 75, alamat invalid ditolak).

Pemeriksaan lain: secret scan bersih (tidak ada key di file baru),
tanda baca bersih (tidak ada em dash/en dash), `vercel.json` valid,
`api/index.py` lolos `py_compile`.

## Deploy (tangan user, bukan agen)

1. Di dashboard Vercel, buat project Hobby baru dari repo
   `belski21-growl/slayguard`, branch `main`, tanpa build command.
2. Deploy. Buka URL project, cek `/health` lalu audit WBNB dan USDC
   dari UI dan catat waktunya.
3. Opsional, kalau mau penjelasan LLM: isi env `SLAY_LLM_BASE_URL`,
   `SLAY_LLM_API_KEY`, `SLAY_LLM_MODEL` di project settings Vercel.
   Tanpa ketiganya, penjelasan heuristic tetap tampil.
4. Jangan pernah commit key ke repo.
