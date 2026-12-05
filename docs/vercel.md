# SlayGuard di Vercel (Hobby, gratis)

Routing native Vercel, tanpa rewrite berbasis `__path` (restruktur
5 Des 2026, detail: `docs/vercel-restructure.md`). Logika audit tidak
berubah: `analyzer.py` dan `llm.py` tidak disentuh.

## Batas Hobby (docs resmi Vercel, dibaca 5 Des 2026)

Sumber: `vercel.com/docs/functions/limitations` (update 24 Agu 2026) dan
`vercel.com/docs/functions/runtimes/python` (update 12 Agu 2026).

- Durasi maksimum function, Hobby: **300 detik**, default dan maksimum
  (Fluid Compute). Angka lama 60 detik sudah tidak berlaku.
  Pro/Enterprise: 300 detik default, 800 detik maksimum, 1800 detik beta.
  Lewat batas, Vercel mengembalikan 504 `FUNCTION_INVOCATION_TIMEOUT`.
- Memori Hobby: 2 GB, 1 vCPU, tidak bisa diubah.
- Ukuran bundle Python: 500 MB uncompressed (repo ini jauh di bawah itu,
  hanya stdlib + `requests`).
- Runtime Python: Python 3.12 default, 3.13/3.14 tersedia. File di `api/`
  jadi function per-route (lihat bawah).
- Serverless: tidak ada proses yang selalu nyala, tidak ada kerja latar
  setelah respons kembali. Setiap request adalah satu invokasi function.

## Keputusan soal LLM: TIDAK DIPISAH

Alasan, dengan angka ukur lokal di VM (5 Des 2026, tanpa key LLM,
mode penjelasan heuristic):

- Audit WBNB (BSC): 66,65 detik. Audit USDC (ETH): 157,70 detik.
- `llm.py` memakai timeout 60 detik. Jadi skenario terburuk yang terukur
  adalah audit USDC + LLM, sekitar 218 detik, masih di bawah batas
  Hobby 300 detik (sisa sekitar 82 detik).
- Waktu di atas didominasi latensi RPC publik dari egress VM, bukan
  komputasi. Egress Vercel (region default `iad1`) diperkirakan lebih
  cepat, tapi itu belum terukur dari VM dan tidak diklaim di sini.

Syarat mati keputusan ini: satu audit live di Vercel yang timeout 504
atau yang totalnya melewati 270 detik. Kalau itu terjadi, pisahkan LLM
ke endpoint sendiri yang dipanggil frontend setelah audit kembali.

`vercel.json` memasang `maxDuration: 300` eksplisit di `api/audit.py`
(sama dengan maksimum Hobby) plus `excludeFiles` untuk `tests/` dan
`docs/` supaya bundle tetap kecil.

## Cara kerja routing (native, 5 Des 2026)

Pola dari docs resmi (`/docs/functions/runtimes/python/api-directory`,
update 12 Agu 2026): "Without a detected Python framework preset, each
`.py` file inside `/api` becomes a separate Vercel Function. Vercel
serves each function at its file path. For example, `api/index.py`
serves `/api`, and `api/users.py` serves `/api/users`." Tiap file
mendefinisikan `handler` (subclass `BaseHTTPRequestHandler`).

- `/` dan `/index.html`: `public/index.html`, disajikan langsung Vercel
  dari `public/` (preset Other: output directory adalah `public` kalau
  ada). Tanpa function.
- `POST /api/audit`: `api/audit.py`, memanggil `analyze()` + `explain()`
  yang sudah ada. Respons JSON identik dengan `app.py`, termasuk
  konversi integer besar di `meta` ke string dan mode penjelasan
  `heuristic` tanpa key. Selain POST: 405.
- `/health`: satu rewrite polos di `vercel.json`
  (`/health` ke `/api/health`, ganti path saja, tanpa query parameter),
  dilayani `api/health.py` yang mengembalikan `{"ok": true}`.
  Rewrite ini diperlukan karena menurut pemetaan file di atas,
  `api/health.py` secara native melayani `/api/health`, bukan `/health`.
  Bukan mekanisme `__path` yang gagal dua ronde: tidak ada parameter
  query, tidak ada parsing environ.
- Tanpa key, aplikasi tetap jalan penuh (fallback template). Tidak ada
  API key di repo atau di file env mana pun.

## Verifikasi lokal di VM (5 Des 2026)

Perintah: `python3 tests/test_vercel_native.py` (handler dipanggil
langsung lewat HTTP lokal, seperti Vercel memanggilnya).

- `GET /api/health` -> 200 `{"ok": true}`.
- `public/index.html` -> 18.906 byte, md5 R2
  `e2e674bcee64c8aff129489a0a963f73`, fetch POST `/api/audit`.
- `POST /api/audit` WBNB (BSC) -> GO, skor 100, 0 temuan.
- `POST /api/audit` USDC (ETH) -> CAUTION, skor 75, 1 temuan
  ("Proxy can be upgraded, logic can be fully replaced", selector
  `0x3659cfe6`). Bukan temuan pause/mint.
- `GET /api/audit` -> 405, alamat invalid -> 400.
- `app.py` lokal: `GET /` 18.906 byte, `GET /health` 200.
- Hasil: SEMUA PASS.

Test yang sudah ada, tetap lolos:

- Unit `tests/test_analyzer.py`: 5/5 PASS (dijalankan tanpa pytest,
  pytest tidak terpasang di VM, lewat shim `/tmp/run_unit_slay.py`).
- Live E2E `tests/live_e2e.py`: 4/4 PASS (WBNB GO 100, EOA HOLD 0,
  USDC CAUTION 75, alamat invalid ditolak).

Pemeriksaan lain: secret scan bersih (tidak ada key di file baru),
tanda baca bersih (tidak ada em dash/en dash), `vercel.json` valid,
`api/audit.py` dan `api/health.py` lolos `py_compile`.

## Deploy (tangan user, bukan agen)

1. Di dashboard Vercel, buat project Hobby baru dari repo
   `belski21-growl/slayguard`, branch `main`, tanpa build command.
   Preset harus Python generik / Other, bukan FastAPI / Flask / Django
   (preset framework mengambil alih semua request dan file `api/`
   tidak lagi jadi function terpisah, menurut docs di atas).
2. Deploy. Buka URL project, cek `/health` lalu audit WBNB dan USDC
   dari UI dan catat waktunya.
3. Opsional, kalau mau penjelasan LLM: isi env `SLAY_LLM_BASE_URL`,
   `SLAY_LLM_API_KEY`, `SLAY_LLM_MODEL` di project settings Vercel.
   Tanpa ketiganya, penjelasan heuristic tetap tampil.
4. Jangan pernah commit key ke repo.
