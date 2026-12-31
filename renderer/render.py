#!/usr/bin/env python3
"""Renderer video IT vertikal 1080x1920 gaya JisooExe.

Python + Pillow + ffmpeg saja (tanpa Remotion), supaya ringan dan jalan
di GitHub Actions maupun lokal.

Pemakaian:
    python3 renderer/render.py jobs/contoh.json
    python3 renderer/render.py jobs/video-010.json -o out/video-010.mp4

Format job JSON: lihat README.md dan jobs/contoh.json.
Audio narasi dibuat DI LUAR renderer ini (TTS apa pun), per adegan,
lalu path-nya ditulis di JSON. Adegan tanpa audio hanya boleh untuk
job contoh ("contoh": true) dan memakai "durasi_detik" tetap.
"""

import argparse
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import textwrap
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30

# Palet JisooExe: panel gelap, aksen hijau.
BG_TOP = (10, 15, 14)
BG_BOTTOM = (16, 26, 22)
PANEL = (18, 28, 25)
PANEL_EDGE = (38, 64, 55)
GREEN = (52, 224, 150)
GREEN_DIM = (32, 140, 96)
WHITE = (240, 246, 243)
GREY = (168, 184, 177)
YELLOW = (250, 204, 21)

FONT_CANDIDATES = {
    "bold": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ],
    "regular": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
    ],
    "mono": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
    ],
    "mono_bold": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
    ],
}


def font(kind, size):
    env = os.environ.get("FONT_" + kind.upper())
    paths = ([env] if env else []) + FONT_CANDIDATES[kind]
    for p in paths:
        if p and Path(p).exists():
            return ImageFont.truetype(p, size)
    raise SystemExit(
        f"Font {kind} tidak ditemukan. Install fonts-dejavu-core "
        f"atau set env FONT_{kind.upper()} ke path .ttf."
    )


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        sys.stderr.write(r.stdout[-3000:] + "\n" + r.stderr[-3000:] + "\n")
        raise SystemExit(f"Perintah gagal ({r.returncode}): {cmd[0]}")
    return r


def probe_duration(path):
    r = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ])
    return float(r.stdout.strip())


def wrap(draw, text, fnt, max_width):
    """Bungkus teks per kata agar muat max_width piksel."""
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_centered(draw, lines, fnt, cx, y, fill, leading=1.18, stroke=0):
    for line in lines:
        w = draw.textlength(line, font=fnt)
        draw.text((cx - w / 2, y), line, font=fnt, fill=fill,
                  stroke_width=stroke, stroke_fill=(0, 0, 0))
        y += int(fnt.size * leading)
    return y


def background():
    img = Image.new("RGB", (W, H), BG_TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(
            int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3)))
    # Garis aksen hijau tipis di kiri.
    d.rectangle([0, 0, 10, H], fill=GREEN_DIM)
    return img


def draw_visual(draw, visual):
    """Panel visual tengah: tipe panel | kartu | daftar | terminal."""
    tipe = visual.get("tipe", "panel")
    judul = visual.get("judul", "")
    baris = [str(b) for b in visual.get("baris", [])][:7]
    x0, x1, y0, y1 = 70, W - 70, 430, 1210
    draw.rounded_rectangle([x0, y0, x1, y1], radius=36,
                           fill=PANEL, outline=PANEL_EDGE, width=3)
    # Titik-titik jendela ala terminal.
    for i, c in enumerate([(248, 113, 113), YELLOW, GREEN]):
        cx = x0 + 48 + i * 44
        draw.ellipse([cx - 13, y0 + 32, cx + 13, y0 + 58], fill=c)
    y = y0 + 96
    if judul:
        size = 64 if tipe == "kartu" else 52
        fnt = font("bold", size)
        lines = wrap(draw, judul, fnt, x1 - x0 - 110)
        y = draw_centered(draw, lines, fnt, W // 2, y, GREEN) + 26
        draw.line([x0 + 70, y, x1 - 70, y], fill=PANEL_EDGE, width=3)
        y += 40
    if tipe == "terminal":
        fnt = font("mono", 40)
        for line in baris:
            for sub in wrap(draw, line, fnt, x1 - x0 - 120) or [""]:
                draw.text((x0 + 60, y), sub, font=fnt, fill=GREEN)
                y += 56
    elif tipe == "daftar":
        fnt = font("regular", 46)
        for line in baris:
            subs = wrap(draw, line, fnt, x1 - x0 - 190)
            draw.text((x0 + 62, y), "✓", font=font("bold", 46), fill=GREEN)
            for sub in subs:
                draw.text((x0 + 128, y), sub, font=fnt, fill=WHITE)
                y += 62
            y += 16
    else:  # panel / kartu
        fnt = font("regular", 48 if tipe == "kartu" else 46)
        for line in baris:
            subs = wrap(draw, line, fnt, x1 - x0 - 130)
            y = draw_centered(draw, subs, fnt, W // 2, y, WHITE) + 18


def render_frame(job, scene, caption_text):
    img = background()
    d = ImageDraw.Draw(img, "RGBA")

    # Hook di atas, besar.
    hook = job.get("hook") or job.get("judul", "")
    fnt_hook = font("bold", 76)
    lines = wrap(d, hook.upper(), fnt_hook, W - 150)
    y = draw_centered(d, lines, fnt_hook, W // 2, 105, WHITE, stroke=2)
    d.rectangle([W // 2 - 90, y + 14, W // 2 + 90, y + 24], fill=GREEN)

    draw_visual(d, scene.get("visual", {}))

    # Caption kelompok kata di bawah, kontras tinggi.
    if caption_text:
        fnt_cap = font("bold", 58)
        lines = wrap(d, caption_text, fnt_cap, W - 190)
        box_h = len(lines) * 72 + 44
        by0 = 1420
        d.rounded_rectangle([60, by0, W - 60, by0 + box_h], radius=28,
                            fill=(0, 0, 0, 185))
        draw_centered(d, lines, fnt_cap, W // 2, by0 + 22, WHITE, leading=1.24)

    # Watermark tengah frame, opacity 30%.
    wm = job.get("watermark", "@JisooExe")
    if wm:
        fnt_wm = font("bold", 54)
        tw = d.textlength(wm, font=fnt_wm)
        d.text(((W - tw) / 2, H // 2 - 27), wm, font=fnt_wm,
               fill=(255, 255, 255, 76))  # 76/255 ≈ 30%
    return img


def caption_groups(text, per_group=4):
    words = text.split()
    if not words:
        return [""]
    return [" ".join(words[i:i + per_group])
            for i in range(0, len(words), per_group)]


def resolve_audio(job_path, rel):
    for base in (Path.cwd(), job_path.parent, job_path.parent.parent):
        cand = base / rel
        if cand.exists():
            return cand
    return None


def synth_music(path, duration):
    """Pad synth lembut (bukan track lisensi), volume rendah."""
    sr = 48000
    freqs = [110.0, 164.81, 220.0, 261.63]  # A2 E3 A3 C4
    frames = int(duration * sr)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        chunk = []
        for n in range(frames):
            t = n / sr
            trem = 0.75 + 0.25 * math.sin(2 * math.pi * 0.08 * t)
            fade = min(1.0, t / 0.8, max(0.0, (duration - t) / 1.2))
            v = sum(math.sin(2 * math.pi * f * t) for f in freqs) / len(freqs)
            s = int(32767 * 0.16 * trem * fade * v)
            chunk.append(struct.pack("<hh", s, s))
            if len(chunk) >= sr:
                wf.writeframes(b"".join(chunk))
                chunk = []
        if chunk:
            wf.writeframes(b"".join(chunk))


def build(job_path, out_path):
    job = json.loads(job_path.read_text(encoding="utf-8"))
    scenes = job.get("adegan") or []
    if not job.get("judul") or not scenes:
        raise SystemExit("Job wajib punya 'judul' dan minimal 1 'adegan'.")
    contoh = bool(job.get("contoh"))

    # 1) Ukur durasi tiap adegan dari audio aslinya.
    plan = []  # (scene, durasi, audio_path|None)
    for i, scene in enumerate(scenes, 1):
        rel = scene.get("audio")
        if rel:
            audio = resolve_audio(job_path, rel)
            if audio is None:
                raise SystemExit(f"Adegan {i}: file audio tidak ada: {rel}")
            plan.append((scene, probe_duration(audio), audio))
        elif contoh:
            plan.append((scene, float(scene.get("durasi_detik", 2.0)), None))
        else:
            raise SystemExit(
                f"Adegan {i} tanpa audio. Job nyata wajib audio per adegan; "
                "mode tanpa audio hanya untuk job contoh.")
    total = sum(d for _, d, _ in plan)
    print(f"Job: {job['judul']} | {len(plan)} adegan | {total:.2f} detik")

    with tempfile.TemporaryDirectory(prefix="jisooexe-render-") as td:
        td = Path(td)

        # 2) Frame per kelompok caption (durasi proporsional jumlah kata).
        concat_lines, idx = [], 0
        for scene, dur, _ in plan:
            groups = caption_groups(scene.get("caption") or scene.get("narasi", ""))
            weights = [max(1, len(g.split())) for g in groups]
            for group, wgt in zip(groups, weights):
                frame = td / f"frame-{idx:04d}.png"
                render_frame(job, scene, group).save(frame)
                seg = dur * wgt / sum(weights)
                concat_lines.append(f"file '{frame}'\nduration {seg:.3f}")
                idx += 1
        # concat demuxer butuh file terakhir diulang tanpa duration.
        last = concat_lines[-1].split("\n")[0]
        (td / "frames.txt").write_text(
            "\n".join(concat_lines + [last]) + "\n", encoding="utf-8")

        # 3) Audio narasi: gabung per adegan (hening untuk adegan contoh).
        parts = []
        for i, (_, dur, audio) in enumerate(plan):
            part = td / f"audio-{i:02d}.wav"
            if audio:
                run(["ffmpeg", "-y", "-v", "error", "-i", str(audio),
                     "-ar", "48000", "-ac", "2", str(part)])
            else:
                run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                     "-i", "anullsrc=r=48000:cl=stereo",
                     "-t", f"{dur:.3f}", str(part)])
            parts.append(part)
        (td / "audio.txt").write_text(
            "".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
        narration = td / "narasi.wav"
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", str(td / "audio.txt"), "-c", "copy", str(narration)])

        # 4) Campur musik synth rendah bila diminta.
        mixed = narration
        if job.get("musik", True):
            music = td / "musik.wav"
            synth_music(music, total)
            mixed = td / "campuran.wav"
            run(["ffmpeg", "-y", "-v", "error", "-i", str(narration),
                 "-i", str(music), "-filter_complex",
                 "[0:a][1:a]amix=inputs=2:duration=first:weights=1 0.35[a]",
                 "-map", "[a]", "-ar", "48000", "-ac", "2", str(mixed)])

        # 5) Loudnorm dua pass ke -14 LUFS, true peak <= -1.5 dBTP.
        r = run(["ffmpeg", "-i", str(mixed), "-af",
                 "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                 "-f", "null", "-"])
        start = r.stderr.rindex("{", 0, r.stderr.index('"input_i"'))
        stats, _ = json.JSONDecoder().raw_decode(r.stderr[start:])
        if not math.isfinite(float(stats["input_i"])) or not any(
                a for _, _, a in plan):
            loud = "anull"  # tanpa narasi (mode contoh): lewati loudnorm
        else:
            loud = (
            "loudnorm=I=-14:TP=-1.5:LRA=11"
            f":measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
            f":measured_LRA={stats['input_lra']}"
            f":measured_thresh={stats['input_thresh']}"
            f":offset={stats['target_offset']}:linear=true"
        )
        final_audio = td / "final.wav"
        run(["ffmpeg", "-y", "-v", "error", "-i", str(mixed),
             "-af", loud, "-ar", "48000", "-ac", "2", str(final_audio)])

        # 6) Encode video final.
        out_path.parent.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-y", "-v", "error",
             "-f", "concat", "-safe", "0", "-i", str(td / "frames.txt"),
             "-i", str(final_audio),
             "-vf", f"fps={FPS},format=yuv420p",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20",
             "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
             "-shortest", "-movflags", "+faststart", str(out_path)])

    print(f"Selesai: {out_path} ({probe_duration(out_path):.2f} detik)")
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("job", help="Path file job JSON, mis. jobs/contoh.json")
    ap.add_argument("-o", "--output", help="Path MP4 keluaran (default out/<nama-job>.mp4)")
    args = ap.parse_args()
    job_path = Path(args.job)
    if not job_path.exists():
        raise SystemExit(f"File job tidak ada: {job_path}")
    out = Path(args.output) if args.output else Path("out") / (job_path.stem + ".mp4")
    build(job_path, out)


if __name__ == "__main__":
    main()
