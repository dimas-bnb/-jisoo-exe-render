# JisooExe Render

Repo render video IT vertikal 60 detik (1080×1920, gaya JisooExe: panel
gelap, aksen hijau, hook besar, caption kelompok kata, watermark tengah
transparan 30%) di **GitHub Actions** — gratis untuk repo publik, tanpa
Remotion, cukup Python + Pillow + ffmpeg.

Fork repo ini, tulis satu file JSON + audio narasi per adegan, push,
lalu unduh MP4 dari artifact Actions. Selesai.

## Cara fork & pakai

1. **Fork** repo ini ke akun GitHub kamu (tombol *Fork* di kanan atas).
   Di fork kamu, buka tab **Actions** dan aktifkan workflow bila diminta
   ("I understand my workflows, go ahead and enable them").
2. **Siapkan audio narasi per adegan di luar Actions** (lihat batasan di
   bawah): satu file MP3 per adegan, taruh di `assets/<nama-job>/`,
   misalnya `assets/video-010/adegan-01.mp3`.
3. **Tulis job** `jobs/<nama-job>.json` (format di bawah; contoh nyata
   ada di `jobs/contoh.json`).
4. **Push** ke branch `main`. Workflow `Render JisooExe` jalan otomatis
   untuk job yang berubah. Atau jalankan manual: tab **Actions** →
   *Render JisooExe* → *Run workflow* → isi nama job (kosong = semua).
5. **Unduh hasil**: buka run yang sukses → bagian *Artifacts* →
   `jisooexe-render-<sha>` berisi MP4 di folder `out/`. Artifact
   disimpan **14 hari**.

Render sukses = run Actions hijau **dan** artifact MP4 ada + lolos
ffprobe 1080×1920 (workflow sudah memverifikasi ini; run hijau tanpa
artifact bukan sukses).

## Format job JSON

```json
{
  "judul": "Password Lu Mungkin Sudah Bocor",
  "hook": "Password lu bocor?",
  "watermark": "@JisooExe",
  "musik": true,
  "adegan": [
    {
      "narasi": "Kalimat persis yang dibacakan di adegan ini.",
      "caption": "Teks caption di layar (boleh lebih pendek dari narasi)",
      "audio": "assets/video-010/adegan-01.mp3",
      "visual": {
        "tipe": "panel",
        "judul": "Cek kebocoran (contoh)",
        "baris": ["email@contoh.id", "3 kebocoran ditemukan"]
      }
    }
  ]
}
```

| Field | Wajib | Keterangan |
|---|---|---|
| `judul` | ya | Judul video (untuk log; tidak tampil di layar) |
| `hook` | tidak | Teks besar di atas, ≤6 kata. Default: `judul` |
| `watermark` | tidak | Teks tengah frame opacity 30%. Default `@JisooExe`; `""` untuk mematikan |
| `musik` | tidak | Musik synth rendah di bawah narasi. Default `true` |
| `contoh` | tidak | `true` hanya untuk job tes tanpa audio |
| `adegan[].narasi` | ya | Kalimat yang dibacakan; caption default dari sini |
| `adegan[].caption` | tidak | Caption layar bila beda dari narasi |
| `adegan[].audio` | ya* | Path MP3 relatif root repo. *Wajib untuk job nyata |
| `adegan[].durasi_detik` | tidak | Hanya untuk adegan contoh tanpa audio |
| `adegan[].visual.tipe` | tidak | `panel` \| `kartu` \| `daftar` \| `terminal` |
| `adegan[].visual.judul` | tidak | Judul panel visual |
| `adegan[].visual.baris` | tidak | Baris teks visual (maks. 7 tampil) |

Durasi tiap adegan **diukur dari file audionya** (ffprobe), visual dan
caption mengikuti audio — bukan sebaliknya. Caption tampil per kelompok
±4 kata dengan durasi proporsional jumlah kata.

Patokan naskah: ±130 kata narasi ≈ 60 detik pada kecepatan TTS umum
(ukur kecepatan voice kamu sendiri; jangan menebak durasi).

## Batasan (penting)

- **TTS dibuat di luar Actions.** Renderer ini tidak memanggil layanan
  suara apa pun. Buat MP3 per adegan dengan alatmu sendiri (TTS lokal,
  layanan berbayar, rekaman sendiri), lalu commit MP3-nya sebagai aset.
  Satu adegan = satu file, supaya kalimat yang salah ucap bisa dibuat
  ulang sendiri tanpa mengulang semua.
- **Tidak ada secret di repo.** Jangan commit API key, token, password,
  atau file `.env`. Workflow hanya butuh `permissions: contents: read`
  dan tidak membaca secret apa pun. Repo publik = semua file terlihat
  publik, termasuk naskah dan audio yang kamu commit.
- **Data contoh saja di layar.** Email, IP, key, nama, dan angka yang
  tampil harus karangan berlabel contoh — jangan data asli siapa pun.
- Output: MP4 1080×1920, 30fps, H.264 yuv420p, AAC 48 kHz, loudness
  dinormalisasi ±−14 LUFS (true peak ≤ −1,5 dBTP). Musiknya synth
  bawaan renderer, bukan track berlisensi.

## Struktur folder

```
.
├── .github/workflows/render.yml   # workflow Actions (push jobs/** + manual)
├── renderer/render.py             # renderer Python+Pillow+ffmpeg
├── jobs/
│   └── contoh.json                # job tes 3 adegan ±6 detik, tanpa audio
├── assets/                        # MP3 narasi per adegan: assets/<job>/adegan-XX.mp3
├── skills/
│   └── github_actions_narrated_video/SKILL.md   # skill untuk agent AI
└── out/                           # hasil render lokal (tidak di-commit)
```

## Render lokal (tanpa GitHub)

Butuh Python 3.10+, Pillow, ffmpeg, font DejaVu:

```bash
pip install pillow
# Debian/Ubuntu: sudo apt install ffmpeg fonts-dejavu-core
python3 renderer/render.py jobs/contoh.json
# hasil: out/contoh.mp4
ffprobe out/contoh.mp4
```

## Skill untuk agent

`skills/github_actions_narrated_video/SKILL.md` adalah playbook untuk
agent AI yang memakai repo ini: urutan kerja naskah → voice terukur →
JSON job → push → verifikasi artifact → QA frame pembuka. Salin folder
skill itu ke tempat skill agent kamu, atau tunjuk agent membaca file
itu sebelum render.

## Lisensi

MIT — lihat `LICENSE`. Konten video yang kamu buat dengan repo ini
milik kamu; pastikan naskah, suara, dan asetmu sendiri berhak kamu pakai.
