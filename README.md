# Nexus AI Creative MCP

Server MCP milik sendiri: enam modul (Karakter Sheet & DNA Produk,
Affiliate UGC, Animasi, Short Drama, Analisa Konten, Script Creator)
yang dipanggil AI client lewat endpoint `/mcp`.
Python stdlib saja, tidak butuh API key, tidak ada dependency.

## Deploy ke Render (gratis) — langkah dari HP

Penting: di repo GitHub, tiga file ini harus berada di halaman depan
repo (root), BUKAN di dalam folder:
`server.py`, `render.yaml`, `README.md`

1. Buat akun GitHub (github.com/signup), lalu akun Render
   (render.com) dengan tombol GitHub.
2. Di GitHub tekan **+** lalu **New repository**.
   Nama repo: `nexus-ai-creative-mcp`. Pilih **Public**.
   Jangan centang README/gitignore. Tekan **Create repository**.
3. Di halaman repo kosong, tekan link **uploading an existing file**.
4. Ekstrak zip ini di HP, lalu pilih 3 file di atas
   (`server.py`, `render.yaml`, `README.md`) — bukan foldernya,
   bukan file zip-nya. Tekan **Commit changes**.
5. Buka render.com, tekan **New** lalu **Blueprint**,
   pilih repo `nexus-ai-creative-mcp`, tekan **Apply/Deploy**.
   File `render.yaml` terbaca otomatis.
6. Tunggu status **Live**. Link kamu jadi seperti:
   `https://nexus-ai-creative-mcp.onrender.com/mcp`
   (nama persisnya tampil di dashboard Render; kalau nama itu sudah
   dipakai orang, Render menambah akhiran acak — pakai link yang
   tampil di dashboard kamu.)
7. Pasang link `/mcp` itu di ChatGPT: chatgpt.com/plugins,
   **+** lalu **Add custom MCP server**, nama `Nexus AI Creative`,
   Server URL = link `/mcp` kamu, Authentication = No Authentication,
   **Create**, lalu **Install**.

Catatan: paket gratis Render tidur kalau lama tidak dipakai,
panggilan pertama bisa lambat 30-60 detik. Itu normal, bukan error.

## Jalan lokal

```sh
python3 server.py
# dashboard: http://localhost:8000/dashboard
# endpoint MCP: http://localhost:8000/mcp
```

## Tools MCP

- `show_menu` - dashboard enam modul
- `start_module_workflow(module_id, mode?)` - mulai modul, dapat workflow_token
- `continue_active_module(workflow_token, phase, brief)` - lanjutkan modul
- `render_workflow_ui(...)` - pilihan gaya/genre/ide/cerita/creative brief
