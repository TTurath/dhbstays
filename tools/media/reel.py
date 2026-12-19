#!/usr/bin/env python3
"""Cut clips into a finished social video (Reels / TikTok / Shorts / feed / YouTube) with FFmpeg.

  python tools/media/reel.py CLIP[@START-END] [CLIP ...] -o output/motion/x/reel.mp4
      [--size 9:16|4:5|1:1|16:9] [--fit blur|crop|pad]
      [--captions subs.srt | --auto-captions [--lang ar] [--model small]]
      [--music song.mp3 [--music-volume 0.25] [--no-duck]] [--logo logo.png] [--mute-clips]
      [--fade 0.4] [--max-seconds 90]

What it does: trims each clip (CLIP@3-8.5 keeps seconds 3 to 8.5), fits it to the size (blur = full
frame over a blurred copy, crop = fill the frame, pad = bars), joins the clips with short fades, burns in
Arabic/English captions (Noto Sans Arabic Bold, bottom safe area), adds music that ducks under speech, a corner
logo, loudness at -14 LUFS, and exports H.264/AAC 30 fps with +faststart plus a JPG poster.
--auto-captions transcribes the speech with faster-whisper on the CPU (no upload) and writes an .srt next
to the video; review it before posting. Run --selftest to check FFmpeg and the pipeline.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
SIZES = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
FPS = 30


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"ffmpeg failed: {' '.join(cmd[:6])} …")


def probe(path: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    return {"duration": float(d["format"]["duration"]),
            "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def parse_clip(spec: str) -> tuple[Path, float | None, float | None]:
    path, _, rng = spec.partition("@")
    if not rng:
        return Path(path), None, None
    a, _, b = rng.partition("-")
    return Path(path), float(a) if a else None, float(b) if b else None


def fit_filter(w: int, h: int, fit: str) -> str:
    if fit == "crop":
        return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    if fit == "pad":
        return f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black"
    return (f"split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=40:2,"
            f"eq=brightness=-0.08[bg];[b]scale={w}:{h}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2")


def normalize_clip(src: Path, start, end, dst: Path, w: int, h: int, fit: str, fade: float, mute: bool) -> float:
    info = probe(src)
    s = start or 0.0
    e = min(end or info["duration"], info["duration"])
    dur = e - s
    vf = f"{fit_filter(w, h, fit)},fps={FPS},format=yuv420p,setsar=1"
    if fade:
        vf += f",fade=t=in:st=0:d={fade},fade=t=out:st={max(dur - fade, 0):.3f}:d={fade}"
    cmd = ["ffmpeg", "-y", "-ss", f"{s}", "-t", f"{dur}", "-i", str(src)]
    if mute or not info["audio"]:
        cmd += ["-f", "lavfi", "-t", f"{dur}", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a"]
    else:
        cmd += ["-map", "0:v", "-map", "0:a"]
    af = "aresample=48000,aformat=channel_layouts=stereo"
    if fade and not mute and info["audio"]:
        af += f",afade=t=in:st=0:d={fade},afade=t=out:st={max(dur - fade, 0):.3f}:d={fade}"
    cmd += ["-vf", vf, "-af", af, "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst)]
    run(cmd)
    return dur


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def auto_captions(video: Path, srt: Path, lang: str, model: str, max_words: int = 6) -> None:
    from faster_whisper import WhisperModel  # heavy import only when asked

    import soundfile as sf

    # Decode with FFmpeg ourselves (16 kHz mono) so faster-whisper does not depend on PyAV's API.
    wav = srt.with_suffix(".16k.wav")
    run(["ffmpeg", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    audio, _ = sf.read(str(wav), dtype="float32")
    wav.unlink(missing_ok=True)
    m = WhisperModel(model, device="cpu", compute_type="int8")
    segments, _ = m.transcribe(audio, language=lang, word_timestamps=True, vad_filter=True)
    cues, n = [], 1
    for seg in segments:
        words = list(seg.words or [])
        for i in range(0, len(words), max_words):
            chunk = words[i:i + max_words]
            text = "".join(wd.word for wd in chunk).strip()
            if text:
                cues.append(f"{n}\n{srt_time(chunk[0].start)} --> {srt_time(chunk[-1].end)}\n{text}\n")
                n += 1
    srt.write_text("\n".join(cues), encoding="utf-8")


def ff_escape(p: Path) -> str:
    # path inside a filter argument: forward slashes, escape the drive colon and quotes
    return str(p).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def build(a) -> Path:
    if not shutil.which("ffmpeg"):
        raise SystemExit("FFmpeg is not installed (see docs/TOOLKIT.md)")
    w, h = SIZES[a.size]
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="reel-"))
    parts, total = [], 0.0
    for i, spec in enumerate(a.clips):
        src, s, e = parse_clip(spec)
        if not src.exists():
            raise SystemExit(f"missing clip: {src}")
        p = tmp / f"part{i:03}.mp4"
        total += normalize_clip(src, s, e, p, w, h, a.fit, a.fade, a.mute_clips)
        parts.append(p)
        if total >= a.max_seconds:
            break
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    joined = tmp / "joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-t", f"{a.max_seconds}", str(joined)])

    srt = Path(a.captions) if a.captions else None
    if a.auto_captions:
        srt = out.with_suffix(".srt")
        auto_captions(joined, srt, a.lang, a.model)

    inputs = ["-i", str(joined)]
    vchain = "[0:v]"
    graph = []
    if a.logo:
        inputs += ["-i", a.logo]
        lw = int(w * 0.16)
        graph.append(f"[1:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa=0.9[lg];"
                     f"{vchain}[lg]overlay=W-w-{int(w * 0.05)}:{int(h * 0.05)}[v1]")
        vchain = "[v1]"
    if srt and srt.exists() and srt.read_text(encoding="utf-8").strip():
        size = 15 if h > w else 20  # ASS units relative to PlayResY 288
        margin = 70 if h > w else 22  # above the Reels/TikTok caption area
        style = (f"FontName=Noto Sans Arabic,Bold=1,FontSize={size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00792F28,"
                 f"BorderStyle=1,Outline=1.6,Shadow=0,Alignment=2,MarginV={margin},MarginL=20,MarginR=20")
        graph.append(f"{vchain}subtitles='{ff_escape(srt)}':charenc=UTF-8:fontsdir='{ff_escape(FONTS)}':"
                     f"force_style='{style}'[v2]")
        vchain = "[v2]"
    if vchain == "[0:v]":
        graph.append("[0:v]null[v2]")
        vchain = "[v2]"

    achain = "[0:a]"
    if a.music:
        mi = len(inputs) // 2
        inputs += ["-stream_loop", "-1", "-i", a.music]
        graph.append(f"[{mi}:a]aresample=48000,volume={a.music_volume}[mus]")
        if a.no_duck or a.mute_clips:
            graph.append("[0:a][mus]amix=inputs=2:duration=first:normalize=0[amx]")
        else:
            graph.append("[0:a]asplit[voice][key];[mus][key]sidechaincompress=threshold=0.03:ratio=8:"
                         "attack=20:release=400[duck];[voice][duck]amix=inputs=2:duration=first:normalize=0[amx]")
        achain = "[amx]"
    graph.append(f"{achain}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")

    run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(graph), "-map", vchain, "-map", "[aout]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-profile:v", "high", "-pix_fmt", "yuv420p",
         "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(out)])
    run(["ffmpeg", "-y", "-ss", "1", "-i", str(out), "-frames:v", "1", "-q:v", "2", str(out.with_suffix(".jpg"))])
    shutil.rmtree(tmp, ignore_errors=True)
    info = probe(out)
    print(f"{out} ({w}x{h}, {info['duration']:.1f}s, {out.stat().st_size / 1e6:.1f} MB) + poster {out.with_suffix('.jpg').name}")
    return out


def selftest() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="reel-test-"))
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=25:d=4", "-f", "lavfi", "-i",
         "sine=frequency=440:d=4", "-shortest", "-c:v", "libx264", "-c:a", "aac", str(tmp / "a.mp4")])
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=s=1280x720:r=30:d=3", "-c:v", "libx264", str(tmp / "b.mp4")])
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=220:d=2", str(tmp / "m.mp3")])
    (tmp / "s.srt").write_text("1\n00:00:00,200 --> 00:00:02,500\nأهلاً بيكم في القاهرة\n\n"
                               "2\n00:00:02,600 --> 00:00:05,000\nWelcome to Cairo\n", encoding="utf-8")
    ns = argparse.Namespace(clips=[f"{tmp / 'a.mp4'}@0.5-3.5", str(tmp / "b.mp4")], output=str(tmp / "out/reel.mp4"),
                            size="9:16", fit="blur", captions=str(tmp / "s.srt"), auto_captions=False, lang="ar",
                            model="small", music=str(tmp / "m.mp3"), music_volume=0.25, no_duck=False, logo=None,
                            mute_clips=False, fade=0.3, max_seconds=90)
    out = build(ns)
    info = probe(out)
    size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                           "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip()
    assert size == "1080,1920", size
    assert 5.5 < info["duration"] < 6.5 and info["audio"], info
    assert out.with_suffix(".jpg").exists()
    print("selftest OK")
    shutil.rmtree(tmp, ignore_errors=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="*")
    ap.add_argument("-o", "--output", default="output/motion/reel/reel.mp4")
    ap.add_argument("--size", choices=SIZES, default="9:16")
    ap.add_argument("--fit", choices=["blur", "crop", "pad"], default="blur")
    ap.add_argument("--captions")
    ap.add_argument("--auto-captions", action="store_true")
    ap.add_argument("--lang", default="ar")
    ap.add_argument("--model", default="small")
    ap.add_argument("--music")
    ap.add_argument("--music-volume", type=float, default=0.25)
    ap.add_argument("--no-duck", action="store_true")
    ap.add_argument("--logo")
    ap.add_argument("--mute-clips", action="store_true")
    ap.add_argument("--fade", type=float, default=0.4)
    ap.add_argument("--max-seconds", type=float, default=90)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.clips:
        ap.error("give at least one clip")
    build(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
