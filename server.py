#!/usr/bin/env python3
"""Nexus AI Creative MCP - server MCP milik sendiri (Python stdlib saja).

Endpoint:
  GET  /            info server
  GET  /healthz     health check
  GET  /dashboard   dashboard enam modul
  POST /mcp         JSON-RPC MCP (initialize, tools/list, tools/call,
                    prompts/list, prompts/get, resources/list, resources/read)

Tidak butuh API key. Modul menghasilkan brief/prompt terstruktur yang
dikerjakan AI client (ChatGPT/Claude/dll) yang terhubung.
"""
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NAME = os.environ.get("APP_NAME", "Nexus AI Creative")
SLUG = os.environ.get("APP_SLUG", "nexus-ai-creative")
VERSION = "1.2.0"

MODULES = {
    "karakter-dna-produk": {
        "title": "Karakter Sheet & DNA Produk",
        "desc": "Kunci wajah karakter dan identitas produk agar konsisten di semua gambar/video.",
        "modes": ["Karakter Sheet", "DNA Produk"],
        "steps": ["Pilih mode", "Isi brief karakter/produk", "Buat sheet referensi", "Kunci DNA: wajah, outfit, warna, ciri khas", "Prompt gambar siap pakai"],
    },
    "affiliate-ugc": {
        "title": "Affiliate UGC",
        "desc": "Konten affiliate gaya UGC: hook, script, caption, CTA, dan jadwal posting.",
        "modes": ["Video UGC", "Live Selling", "Caption & Hook"],
        "steps": ["Pilih produk & platform", "Tentukan angle jualan", "Hook 3 detik pertama", "Script 30-60 detik", "Caption + CTA + hashtag"],
    },
    "animasi": {
        "title": "Animasi",
        "desc": "Kartun/animasi pendek tanpa dialog: ide, storyboard, prompt per klip.",
        "modes": [],
        "steps": ["Gaya visual", "Genre", "Ide cerita (10 pilihan)", "Pilih cerita", "Creative brief", "Storyboard per klip", "Prompt video satu aksi per klip", "Caption posting"],
    },
    "short-drama": {
        "title": "Short Drama",
        "desc": "Drama pendek AI: karakter konsisten, naskah, storyboard, prompt video bisu + dubbing.",
        "modes": [],
        "steps": ["Gaya visual", "Genre", "Ide cerita (10 pilihan)", "Pilih cerita", "Creative brief", "Karakter & referensi", "Naskah per scene", "Storyboard", "Prompt video bisu satu aksi", "Dialog untuk dubbing/TTS", "Caption posting"],
    },
    "analisa-konten": {
        "title": "Analisa Konten",
        "desc": "Bedah konten viral: hook, struktur, kenapa ramai, dan cara membuat versi sendiri.",
        "modes": ["Analisa Video", "Analisa Akun", "Riset Ide"],
        "steps": ["Kirim link/deskripsi konten", "Bedah hook & struktur", "Faktor viral", "Buat versi sendiri tanpa meniru persis", "Rencana produksi"],
    },
    "script-creator": {
        "title": "Script Creator",
        "desc": "Generator naskah: drama, affiliate, animasi, iklan, dan voice over.",
        "modes": ["Naskah Drama", "Naskah Affiliate", "Voice Over"],
        "steps": ["Pilih jenis naskah", "Isi brief", "Outline", "Naskah lengkap", "Versi pendek untuk caption/VO"],
    },
}

RULES = (
    "Aturan produksi: satu aksi per klip video, kamera statis, video bisu "
    "(dialog terpisah untuk dubbing/TTS), tangan diam/keluar frame, objek "
    "sudah di atas meja (tanpa serah-terima tangan), outfit dan ciri "
    "karakter ditulis persis sama di setiap prompt, tanpa teks/subtitle di "
    "video, akhiri prompt dengan 'nothing else happens'. Mata uang RM. "
    "Bahasa Indonesia/Melayu sesuai brief pengguna. "
    "FORMAT PROMPT VIDEO (WAJIB): semua prompt digabung dalam SATU blok "
    "kode siap salin sekali klik untuk ditempel langsung ke Flow, jangan "
    "dipisah per kotak/klip dan jangan diulang per klip di bawahnya. "
    "Struktur bloknya persis begini: baris pembuka 'Create a realistic "
    "<rasio> vertical <jenis> video, approximately <durasi> seconds "
    "long.' lalu paragraf karakter dan outfit lengkap, lalu bagian "
    "'MOTION SEQUENCE:' dengan segmen waktu berurutan contoh "
    "'0.0-1.4 seconds:' satu aksi halus per segmen, lalu 'MOTION "
    "QUALITY:' (biomekanik natural, transisi halus, gerakan tangan/"
    "jari realistis), lalu 'CAMERA:' (komposisi, pencahayaan, kamera "
    "statis atau handheld halus sesuai brief), lalu 'IMPORTANT:' "
    "(jaga urutan gerakan persis, no extra limbs, no deformation, no "
    "camera cuts, no changes in clothing or environment), dan tutup "
    "dengan 'Photorealistic human motion, smooth temporal consistency, "
    "realistic fabric physics.' "
    "VIDEO REFERENSI (WAJIB bila pengguna memberi video referensi): "
    "analisa gerakan referensi per detik dan tulis MOTION SEQUENCE "
    "mengikuti urutan serta timing gerakan referensi itu persis, "
    "segmen demi segmen, tanpa menambah, mengurangi, atau menukar "
    "urutan gerakan. HANYA GERAKAN yang disalin dari video referensi. "
    "Wajah, rambut, tubuh, outfit, produk, dan latar WAJIB tetap dari "
    "foto/brief pengguna dan tidak boleh berubah mengikuti orang, "
    "pakaian, atau ruangan di video referensi. Di dalam prompt tulis "
    "tegas: 'Keep the exact same person, face, hairstyle, outfit and "
    "product from the reference image. Copy ONLY the body movement "
    "and timing from the motion reference video. Do not copy the "
    "person, clothing, or room from the motion reference.' Bila tidak "
    "ada referensi, gerakan disusun dari brief. "
    "Video bisu tanpa teks/subtitle kecuali "
    "brief meminta lain."
)

SESSIONS = {}


def menu_text():
    lines = [f"# {NAME} - Enam Modul", ""]
    for i, (mid, m) in enumerate(MODULES.items(), 1):
        lines.append(f"{i}. **{m['title']}** (`{mid}`) - {m['desc']}")
    lines += ["", "Pilih modul dengan start_module_workflow(module_id)."]
    return "\n".join(lines)


def dashboard_html():
    cards = ""
    for mid, m in MODULES.items():
        cards += f"""<div class="card"><h2>{m['title']}</h2><p>{m['desc']}</p>
        <code>{mid}</code></div>"""
    return f"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{NAME}</title><style>
body{{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:24px}}
h1{{text-align:center}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;max-width:1000px;margin:auto}}
.card{{background:#1e293b;border-radius:16px;padding:20px}} code{{color:#38bdf8}}
p.sub{{text-align:center;color:#94a3b8}}</style></head><body>
<h1>{NAME}</h1><p class="sub">Enam modul AI Creative - endpoint MCP: <code>/mcp</code></p>
<div class="grid">{cards}</div></body></html>"""


TOOLS = [
    {
        "name": "show_menu",
        "description": "Tampilkan dashboard enam modul. Panggil saat pengguna berkata Mulai/Buka.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "start_module_workflow",
        "description": "Mulai satu modul pilihan pengguna. Modul terpisah, jangan pindah otomatis.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "module_id": {"type": "string", "enum": list(MODULES)},
                "mode": {"type": "string", "description": "Opsional; satu mode dari modul terkait"},
            },
            "required": ["module_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "continue_active_module",
        "description": "Lanjutkan modul aktif dengan workflow_token yang sama, kirim brief pengguna saat ini.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow_token": {"type": "string"},
                "phase": {"type": "string"},
                "brief": {"type": "object", "additionalProperties": True},
            },
            "required": ["workflow_token", "phase", "brief"],
            "additionalProperties": False,
        },
    },
    {
        "name": "render_workflow_ui",
        "description": "Render pilihan interaktif (gaya visual, genre, ide, cerita, creative brief) untuk Animasi/Short Drama.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "view_type": {"type": "string", "enum": ["choices", "creative_brief"]},
                "module_id": {"type": "string", "enum": ["animasi", "short-drama"]},
                "workflow_token": {"type": "string"},
                "phase": {"type": "string", "enum": ["visual_style", "genre", "idea", "story_options", "creative_brief"]},
                "brief": {"type": "object", "additionalProperties": True},
                "options": {"type": "array", "items": {"type": "object", "additionalProperties": True}},
                "title": {"type": "string"},
            },
            "required": ["view_type", "module_id", "workflow_token", "phase", "brief"],
            "additionalProperties": False,
        },
    },
]


def text_result(text, structured=None):
    out = {"content": [{"type": "text", "text": text}], "isError": False}
    if structured is not None:
        out["structuredContent"] = structured
    return out


def call_tool(name, args):
    if name == "show_menu":
        return text_result(menu_text(), {"modules": list(MODULES)})
    if name == "start_module_workflow":
        mid = args.get("module_id")
        if mid not in MODULES:
            return {"content": [{"type": "text", "text": f"Modul tidak dikenal: {mid}"}], "isError": True}
        m = MODULES[mid]
        mode = args.get("mode") or (m["modes"][0] if m["modes"] else None)
        token = secrets.token_urlsafe(16)
        SESSIONS[token] = {"module_id": mid, "mode": mode, "brief": {}}
        steps = "\n".join(f"{i}. {s}" for i, s in enumerate(m["steps"], 1))
        modes = f"\nMode tersedia: {', '.join(m['modes'])}" if m["modes"] else ""
        text = (
            f"Modul aktif: {m['title']}" + (f" - mode {mode}" if mode else "") +
            f"\nworkflow_token: {token}{modes}\n\nLangkah:\n{steps}\n\n{RULES}\n\n"
            "Tanya brief yang belum ada satu per satu, lalu lanjutkan dengan "
            "continue_active_module memakai token yang sama."
        )
        return text_result(text, {"module_id": mid, "mode": mode, "workflow_token": token, "steps": m["steps"]})
    if name == "continue_active_module":
        token = args.get("workflow_token")
        sess = SESSIONS.get(token)
        if not sess:
            return {"content": [{"type": "text", "text": "workflow_token tidak ditemukan/kedaluwarsa. Mulai lagi dengan start_module_workflow."}], "isError": True}
        sess["brief"].update(args.get("brief") or {})
        m = MODULES[sess["module_id"]]
        text = (
            f"Lanjutkan modul {m['title']} fase {args.get('phase')}.\n"
            f"Brief terkumpul: {json.dumps(sess['brief'], ensure_ascii=False)}\n\n"
            f"Langkah modul:\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(m["steps"], 1)) +
            f"\n\n{RULES}\n\nKerjakan fase ini sampai tuntas, hasil siap salin, "
            "lalu tawarkan langkah berikutnya dalam modul yang sama."
        )
        return text_result(text, {"module_id": sess["module_id"], "phase": args.get("phase"), "brief": sess["brief"]})
    if name == "render_workflow_ui":
        title = args.get("title") or args.get("phase")
        opts = args.get("options") or []
        lines = [f"## {title}"]
        for i, o in enumerate(opts, 1):
            label = o.get("label") or o.get("title") or json.dumps(o, ensure_ascii=False)
            lines.append(f"{i}. {label}")
        if args.get("view_type") == "creative_brief":
            lines.append("\nIsi creative brief: judul, karakter, lokasi, konflik, ending, rasio (9:16/16:9), durasi.")
        return text_result("\n".join(lines), {"phase": args.get("phase"), "options": opts})
    return {"content": [{"type": "text", "text": f"Tool tidak dikenal: {name}"}], "isError": True}


def handle_rpc(req):
    method = req.get("method", "")
    rid = req.get("id")
    params = req.get("params") or {}
    if method == "initialize":
        result = {
            "protocolVersion": params.get("protocolVersion", "2025-03-26"),
            "serverInfo": {"name": SLUG, "title": NAME, "version": VERSION},
            "capabilities": {"tools": {"listChanged": False}, "resources": {"subscribe": False, "listChanged": False}, "prompts": {"listChanged": False}},
            "instructions": (
                "Untuk mulai panggil show_menu dan tampilkan enam modul. Semua modul terpisah. "
                "Pilih modul lewat start_module_workflow(module_id); mode Karakter/DNA, Affiliate, "
                "Analisa, Script dipilih dengan start_module_workflow lagi memakai mode tepat. "
                "Animasi dan Short Drama: pilih gaya visual, genre, ide, lalu 10 opsi cerita, "
                "kemudian creative brief, memakai render_workflow_ui bila UI tersedia. "
                "Semua aksi memakai workflow_token dan modul yang sama; jangan pindah modul otomatis. "
                + RULES
            ),
        }
    elif method == "notifications/initialized":
        return None
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        result = call_tool(params.get("name"), params.get("arguments") or {})
    elif method == "prompts/list":
        result = {"prompts": [{"name": "mulai", "description": "Buka dashboard enam modul", "arguments": []}]}
    elif method == "prompts/get":
        result = {"description": "Buka dashboard enam modul",
                  "messages": [{"role": "user", "content": {"type": "text", "text": "Mulai. Panggil show_menu dan tampilkan enam modul."}}]}
    elif method == "resources/list":
        result = {"resources": [{"uri": f"ui://{SLUG}/dashboard.html", "name": f"Dashboard {NAME}",
                                 "mimeType": "text/html", "description": "Dashboard enam modul"}]}
    elif method == "resources/read":
        result = {"contents": [{"uri": params.get("uri", ""), "mimeType": "text/html", "text": dashboard_html()}]}
    else:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": rid, "result": result}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, Mcp-Session-Id")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self._send(204, b"")

    def do_GET(self):
        if self.path in ("/", ""):
            self._send(200, json.dumps({"name": NAME, "status": "ready", "service": f"{NAME} MCP",
                                         "mcp_endpoint": "/mcp", "dashboard": "/dashboard", "health": "/healthz"}))
        elif self.path == "/healthz":
            self._send(200, json.dumps({"ok": True}))
        elif self.path == "/dashboard":
            self._send(200, dashboard_html(), "text/html; charset=utf-8")
        elif self.path == "/mcp":
            self._send(405, json.dumps({"error": "POST JSON-RPC ke /mcp"}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/mcp":
            self._send(404, json.dumps({"error": "not found"}))
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            req = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            self._send(400, json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}))
            return
        if isinstance(req, list):
            out = [r for r in (handle_rpc(x) for x in req) if r is not None]
            self._send(200, json.dumps(out))
            return
        resp = handle_rpc(req)
        if resp is None:
            self._send(202, b"")
        else:
            self._send(200, json.dumps(resp, ensure_ascii=False))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"{NAME} MCP jalan di port {port}, endpoint /mcp")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
