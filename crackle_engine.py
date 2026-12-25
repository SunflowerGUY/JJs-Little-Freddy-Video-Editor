"""
Crackle Cleaner's sound engine (no GUI). Shared by JJ's Crackle Cleaner and Little Freddy.
Freddy's additions: any sound track (info["track"]), and render_track(), which writes the
cleaned track as a FLAC for Freddy's own save to use.

1. Click repair: each short block is modelled from its own sound (auto-regression);
   samples that don't fit the model are treated as crackle and rebuilt from their
   neighbours.
2. Hiss: FFmpeg's afftdn noise reduction.
3. Bass: FFmpeg low shelf, with a rumble filter; Voice body: a broad lift near 230 Hz; a limiter so neither can clip.
"""

import json
import os
import shutil
import struct
import subprocess
import sys
from collections import deque
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import signal
from scipy.linalg import LinAlgError, solve_toeplitz, solveh_banded

P = 60              # model order
N = 2048            # block length
HOP = N // 2
PAD = 3 * HOP       # context around each chunk, on the same block grid
CHUNK = 1400 * HOP  # about 30 seconds at 48 kHz

NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
WORKERS = max(1, int((os.cpu_count() or 2) * 0.6))  # leave the PC usable


class Aborted(Exception):
    pass


def find_tool(name):
    exe = name + (".exe" if sys.platform == "win32" else "")
    base = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    beside = os.path.join(base, exe)
    if os.path.isfile(beside):
        return beside
    return shutil.which(name)


FFMPEG = find_tool("ffmpeg")
FFPROBE = find_tool("ffprobe")


# ---------------------------------------------------------------- settings
def threshold(crackle):
    """Slider 0-10 to detection threshold. 5 = the setting Adrian picked."""
    return float(np.interp(crackle, [1, 5, 10], [6.0, 3.5, 2.0]))


def hiss_filter(hiss, rate):
    """afftdn delays the sound by 1/40 s; pad and trim so lip sync is unchanged."""
    if hiss <= 0:
        return None
    delay = rate // 40
    return (f"apad=pad_len={delay},afftdn=nr={2.4 * hiss:.2f}:nf=-40:tn=1,"
            f"atrim=start_sample={delay},asetpts=PTS-STARTPTS")


def tone_filter(bass, body=0):
    """Bass: a gentle low shelf (full below ~100 Hz, half at 180 Hz) with a rumble filter.
    Voice body: a broad lift centred on 230 Hz (about 120-450 Hz) that fills out thin voices.
    A limiter follows, so neither can clip."""
    parts = []
    if bass > 0:
        parts += ["highpass=f=35", f"bass=g={bass:.1f}:f=180:width_type=q:w=0.6"]
    if body > 0:
        parts.append(f"equalizer=f=230:width_type=q:w=0.7:g={body:.1f}")
    if not parts:
        return None
    return ",".join(parts + ["alimiter=limit=0.97:level=0:latency=1"])


bass_filter = tone_filter  # the old name


# ---------------------------------------------------------------- click repair
def repair(x, thr, passes=2):
    """Repair one channel (float64). Returns a repaired copy."""
    x = np.concatenate([x, np.zeros(N + P)])
    for _ in range(passes):
        for s in range(0, len(x) - N - P, HOP):
            _repair_block(x[s:s + N + P], thr)
    return x[:-(N + P)]


def _repair_block(seg, thr):
    """Repair the middle HOP samples of one block, in place."""
    spec = np.fft.rfft(seg, 4096)
    r = np.fft.irfft(spec.real ** 2 + spec.imag ** 2)[:P + 1]
    if r[0] < 1e-9:
        return
    r[0] *= 1.0001
    try:
        a = np.concatenate([[1.0], -solve_toeplitz(r[:P], r[1:P + 1])])
    except LinAlgError:
        return
    err = signal.lfilter(a, [1.0], seg)
    sigma = np.median(np.abs(err[P:])) / 0.6745 + 1e-9
    bad = np.abs(err) > thr * sigma
    bad[:P] = False
    bad[-P:] = False
    bad = np.convolve(bad, np.ones(5), "same") > 0
    bad[:P + HOP // 2] = False
    bad[P + HOP // 2 + HOP:] = False
    idx = np.flatnonzero(bad)
    m = len(idx)
    if not m or m > N // 4:
        return

    # Least-squares interpolation of the bad samples. The system is banded, so it
    # solves quickly.
    holed = seg.copy()
    holed[idx] = 0.0
    e0 = signal.lfilter(a, [1.0], holed)
    e0[:P] = 0.0
    rhs = -signal.lfilter(a[::-1], [1.0], np.concatenate([e0, np.zeros(P)]))[P:][idx]
    ra = np.correlate(a, a, "full")[P:]
    u = min(P, m - 1)
    ab = np.zeros((u + 1, m))
    ab[u] = ra[0] + 1e-9
    for k in range(1, u + 1):
        d = idx[k:] - idx[:-k]
        ab[u - k, k:] = np.where(d <= P, ra[np.minimum(d, P)], 0.0)
    try:
        seg[idx] = solveh_banded(ab, rhs, check_finite=False)
    except LinAlgError:
        pass


# ---------------------------------------------------------------- FFmpeg plumbing
def _run(args, data=None):
    proc = subprocess.run(args, input=data, capture_output=True, creationflags=NO_WINDOW)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf-8", "replace").strip()[-800:] or "FFmpeg failed")
    return proc.stdout


def _num(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _rate(text):
    """'30000/1001' -> 29.97; anything odd -> 25."""
    top, _, bottom = str(text).partition("/")
    value = _num(top) / (_num(bottom, 1.0) or 1.0)
    return value if 1.0 <= value <= 120.0 else 25.0


def sync_filter(shift, rate):
    """Move the sound by `shift` seconds: negative = earlier (its start is cut), positive = later."""
    n = int(round(abs(shift) * rate))
    if not n:
        return None
    if shift < 0:
        return f"atrim=start_sample={n},asetpts=PTS-STARTPTS"
    return f"adelay={n}S:all=1"


def probe(path, track=0):
    out = json.loads(_run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
    streams = out.get("streams", [])
    sounds = [s for s in streams if s.get("codec_type") == "audio"]
    audio = sounds[track] if track < len(sounds) else None
    if not audio:
        raise RuntimeError("This file has no sound track.")
    picture = next((s for s in streams if s.get("codec_type") == "video"
                    and not s.get("disposition", {}).get("attached_pic")), None)
    fmt = out.get("format", {})
    native = int(audio["channels"])
    a_start = _num(audio.get("start_time"))
    v_start = _num(picture.get("start_time")) if picture else a_start
    f_start = min(_num(fmt.get("start_time"), a_start), a_start, v_start)
    return {
        "track": track,               # which sound track (0:a:N) is cleaned
        "rate": int(audio["sample_rate"]),
        "channels": min(native, 2),   # surround is mixed down to stereo
        "native": native,
        "duration": float(fmt.get("duration", 0) or 0),
        "fps": _rate(picture.get("r_frame_rate")) if picture else 0.0,
        "video": picture is not None,
        "mov_text": any(s.get("codec_name") == "mov_text" for s in streams),
        "a_start": a_start,           # where the sound begins on the file's clock
        "v_start": v_start,
        "a_off": max(0.0, a_start - f_start),
        "use": None,                  # 0 or 1: play this side on both sides (the other is silent)
        "silent": None,
    }


def _decode_args(path, start=None, length=None, rate=None, channels=None, use=None, track=0):
    args = [FFMPEG, "-v", "error", "-nostdin"]
    if start is not None:
        args += ["-ss", f"{start:.3f}"]
    args += ["-i", path, "-map", f"0:a:{track}"]
    if length is not None:
        args += ["-t", f"{length:.3f}"]
    chain = []
    if use is not None:       # one side is silent: use the other on both sides
        chain.append(f"pan=stereo|c0=c{use}|c1=c{use}")
    if start is None:
        chain.append("aresample=async=1")
    if chain:
        args += ["-af", ",".join(chain)]
    if rate:
        args += ["-ar", str(rate)]
    if channels:
        args += ["-ac", str(channels)]
    return args + ["-f", "f32le", "-acodec", "pcm_f32le", "-"]


def _info_decode(info):
    """How the whole sound track is read: surround mixed to stereo, a silent side replaced."""
    return {"channels": info["channels"] if info["native"] > 2 else None, "use": info["use"],
            "track": info.get("track", 0)}


def _raw_input(info, offset=None):
    if offset is not None:
        # A film: the sound arrives as a streaming WAV (FFmpeg honours -itsoffset for that, but not
        # for bare raw samples), placed where the old sound began on the file's clock.
        return ["-f", "wav", "-itsoffset", f"{offset:.6f}", "-i", "pipe:0"]
    return ["-f", "f32le", "-ar", str(info["rate"]), "-ac", str(info["channels"]), "-i", "pipe:0"]


def _wav_header(info):
    """Header of a WAV of unknown length (32-bit float samples) to go before the samples."""
    rate, ch = info["rate"], info["channels"]
    return (b"RIFF" + struct.pack("<I", 0xFFFFFFFF) + b"WAVEfmt " +
            struct.pack("<IHHIIHH", 16, 3, ch, rate, rate * ch * 4, ch * 4, 32) +
            b"data" + struct.pack("<I", 0xFFFFFFFF))


def apply_filter(samples, info, flt):
    """Run float32 (frames, channels) audio through an FFmpeg filter."""
    if not flt:
        return samples
    out = _run([FFMPEG, "-v", "error", *_raw_input(info), "-af", flt,
                "-f", "f32le", "-acodec", "pcm_f32le", "-"], samples.astype(np.float32).tobytes())
    out = np.frombuffer(out, np.float32).reshape(-1, info["channels"])
    fixed = np.zeros_like(samples, dtype=np.float32)
    n = min(len(out), len(fixed))
    fixed[:n] = out[:n]
    return fixed


def decode(path, info, start, length):
    """`start` counts from the first moment of sound (the waveform's zero)."""
    raw = _run(_decode_args(path, start=start + info["a_off"], length=length, **_info_decode(info)))
    return np.frombuffer(raw, np.float32).reshape(-1, info["channels"])


def repair_clip(samples, crackle, pool):
    """Click repair for a short (frames, channels) clip."""
    if crackle <= 0:
        return samples.copy()
    thr = threshold(crackle)
    jobs = [pool.submit(repair, samples[:, c].astype(np.float64), thr) for c in range(samples.shape[1])]
    return np.stack([j.result() for j in jobs], axis=1).astype(np.float32)


def warm():
    """Run in each helper process once, so it has loaded numpy and scipy before it is needed."""
    return 1


def make_pool():
    return ProcessPoolExecutor(max_workers=WORKERS)


def levels(path, rate=8000, step=0.01):
    """Loudness in dB of every `step` seconds, for the overview strip."""
    raw = _run(_decode_args(path, rate=rate, channels=1))
    x = np.frombuffer(raw, np.float32)
    w = int(rate * step)
    x = x[:len(x) // w * w].reshape(-1, w)
    return 20 * np.log10(np.sqrt(np.mean(np.square(x, dtype=np.float64), axis=1)) + 1e-9)


def silent_side(path, info, rate=4000, floor=-65.0, other=-55.0):
    """0 or 1 when only one side of a stereo file has sound (the other is silent), else None."""
    if info["native"] != 2:
        return None
    dec = subprocess.Popen([FFMPEG, "-v", "error", "-nostdin", "-i", path, "-map", f"0:a:{info.get('track', 0)}", "-ar", str(rate),
                            "-f", "f32le", "-acodec", "pcm_f32le", "-"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
    power, frames = np.zeros(2), 0
    try:
        while True:
            raw = dec.stdout.read(rate * 8 * 20)
            if not raw:
                break
            x = np.frombuffer(raw[:len(raw) // 8 * 8], np.float32).reshape(-1, 2).astype(np.float64)
            power += np.sum(x * x, axis=0)
            frames += len(x)
    finally:
        dec.stdout.close()
        dec.wait()
    if not frames:
        return None
    db = 10 * np.log10(power / frames + 1e-12)
    for side in (0, 1):
        if db[side] < floor and db[1 - side] > other:
            return side
    return None


def coarser(db, factor=10):
    """Average dB values over `factor` steps (by power)."""
    d = db[:len(db) // factor * factor].reshape(-1, factor).astype(np.float64)
    return 10 * np.log10(np.mean(10 ** (d / 10), axis=1) + 1e-18)


def quiet_gaps(db, step=0.1, apart=20.0):
    """Times (seconds) of short quiet spots that have speech or music close by."""
    if len(db) < 50:
        return []
    width = 7
    view = np.lib.stride_tricks.sliding_window_view(db, width)
    top = view.max(axis=1)
    audible = db[db > -70]
    if not len(audible):
        return []
    limit = np.percentile(audible, 30)
    near = int(5 / step)
    found = []
    for i in np.argsort(top):
        if top[i] > limit:
            break
        if top[i] < -70:          # digital silence: nothing to judge
            continue
        t = (i + width / 2) * step
        if any(abs(t - other) < apart for other in found):
            continue
        if db[max(0, i - near):i + width + near].max() < top[i] + 12:
            continue
        found.append(t)
    return sorted(found)


# ---------------------------------------------------------------- whole track
def save_args(source, target, info, flt):
    """FFmpeg arguments for writing the result. A film keeps its picture (copied, not
    re-encoded), chapters, subtitles and any other sound tracks; only the first
    sound track is replaced by the cleaned one."""
    ext = os.path.splitext(target)[1].lower()
    if info["video"]:
        if ext not in (".mkv", ".mp4"):
            raise RuntimeError("A film has to be saved as .mkv or .mp4")
        # -copyts keeps every track's own clock, so the new sound sits exactly where the old one did;
        # the shift at the end only moves the earliest track back to zero.
        first = min(info["a_start"], info["v_start"])
        args = [FFMPEG, "-v", "error", "-y", *_raw_input(info, info["a_start"]),
                "-copyts", "-fflags", "+genpts", "-i", source,
                 "-map", "1:V", "-map", "0:a", "-map", "1:a", "-map", "-1:a:0", "-map", "1:s?",
                 "-map_metadata", "1", "-map_metadata:s:a:0", "1:s:a:0", "-map_chapters", "1",
                 "-c", "copy", "-disposition:a:0", "default"]
        if ext == ".mp4":
            args += ["-c:a:0", "aac", "-b:a:0", f"{min(640, 128 * info['channels'])}k", "-c:s", "mov_text"]
        else:
            args += ["-c:a:0", "flac"]
            if info["mov_text"]:
                args += ["-c:s", "srt"]
    elif ext == ".flac":
        args = [FFMPEG, "-v", "error", "-y", *_raw_input(info)]
        args += ["-c:a", "flac"]
    elif ext == ".wav":
        args = [FFMPEG, "-v", "error", "-y", *_raw_input(info)]
        args += ["-c:a", "pcm_s16le", "-rf64", "auto"]
    else:
        raise RuntimeError("Save as .wav or .flac")
    if flt:
        if info["video"]:  # the filters restart the clock at zero: put the sound back where it began
            flt += f",asetpts=PTS-STARTPTS+{info['a_start']:.6f}/TB"
        args += ["-filter:a:0", flt]
    if info["video"]:
        args += ["-output_ts_offset", f"{-first:.6f}"]
        # The cleaned sound arrives a few seconds after the picture (the first block takes time to clean).
        # Without this FFmpeg gives up waiting after 10 s of picture and stores the first seconds of sound
        # far behind it; VLC then drops that sound. 0 = wait for the sound, so both stay stored together.
        args += ["-max_interleave_delta", "0"]
    return args


def clean_file(source, target, info, crackle, hiss, bass, body, progress, abort, shift=0.0):
    """Clean the whole sound track of `source` into `target`."""
    moved = sync_filter(shift, info["rate"]) if info["video"] else None
    flt = ",".join(f for f in (hiss_filter(hiss, info["rate"]), tone_filter(bass, body), moved) if f) or None
    stem, ext = os.path.splitext(target)
    part = f"{stem}.part{ext}"
    args = save_args(source, part, info, flt) + [part]
    _pump(source, target, part, args, info, crackle, progress, abort, wav_header=info["video"])


def render_track(source, target, info, crackle, hiss, bass, body, progress, abort):
    """Little Freddy: clean one sound track of `source` into `target`, an audio-only FLAC that
    starts where the original track started (so it can stand in for that track in a save)."""
    flt = [f for f in (hiss_filter(hiss, info["rate"]), tone_filter(bass, body)) if f]
    if info["a_off"] > 0.001:
        flt.append(f"adelay={int(round(info['a_off'] * 1000))}:all=1")
    stem, ext = os.path.splitext(target)
    part = f"{stem}.part{ext}"
    args = [FFMPEG, "-v", "error", "-y", *_raw_input(info)]
    if flt:
        args += ["-af", ",".join(flt)]
    args += ["-c:a", "flac", "-f", "flac", part]
    _pump(source, target, part, args, info, crackle, progress, abort, wav_header=False)


def _pump(source, target, part, args, info, crackle, progress, abort, wav_header):
    """Stream the sound of `source` through the click repair into the FFmpeg `args`."""
    ch = info["channels"]
    thr = threshold(crackle) if crackle > 0 else None
    log_path = part + ".log"
    total = max(1.0, info["duration"] * info["rate"])

    log = open(log_path, "wb")
    dec = subprocess.Popen(_decode_args(source, **_info_decode(info)), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           creationflags=NO_WINDOW)
    enc = subprocess.Popen(args, stdin=subprocess.PIPE, stderr=log, creationflags=NO_WINDOW)
    if wav_header:
        enc.stdin.write(_wav_header(info))
    pool = make_pool()
    ok = False
    try:
        pending = deque()  # (futures or array, skip, keep)
        done = 0

        def write_oldest():
            nonlocal done
            parts, skip, keep = pending.popleft()
            cols = []
            for p in parts:
                if hasattr(p, "result"):
                    while True:
                        if abort.is_set():
                            raise Aborted
                        try:
                            p = p.result(timeout=0.2)
                            break
                        except TimeoutError:
                            pass
                cols.append(p[skip:skip + keep])
            enc.stdin.write(np.stack(cols, axis=1).astype(np.float32).tobytes())
            done += keep
            progress(min(0.99, done / total))

        def read(frames):
            raw = dec.stdout.read(frames * ch * 4)
            return np.frombuffer(raw[:len(raw) // (ch * 4) * ch * 4], np.float32).reshape(-1, ch)

        previous = np.zeros((0, ch), np.float32)
        current = read(CHUNK)
        if not len(current):
            raise RuntimeError("No sound could be read from this file.")
        while len(current):
            if abort.is_set():
                raise Aborted
            following = read(CHUNK)
            block = np.concatenate([previous, current, following[:PAD]])
            skip, keep = len(previous), len(current)
            cols = [block[:, c].astype(np.float64) for c in range(ch)]
            if thr is not None:
                cols = [pool.submit(repair, c, thr) for c in cols]
            pending.append((cols, skip, keep))
            while len(pending) > max(2, WORKERS // ch + 1):
                write_oldest()
            previous, current = current[-PAD:], following
        while pending:
            write_oldest()
        enc.stdin.close()
        while enc.poll() is None:
            if abort.is_set():
                raise Aborted
            try:
                enc.wait(0.2)
            except subprocess.TimeoutExpired:
                pass
        if enc.returncode or dec.wait():
            raise RuntimeError("FFmpeg could not finish the file.")
        os.replace(part, target)
        ok = True
        progress(1.0)
    except OSError as exc:
        log.flush()
        with open(log_path, "rb") as f:
            detail = f.read().decode("utf-8", "replace").strip()[-800:]
        raise RuntimeError(detail or str(exc)) from exc
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
        for proc in (dec, enc):
            if proc.poll() is None:
                proc.kill()
            proc.wait()
        log.close()
        for leftover in (log_path,) if ok else (log_path, part):
            try:
                os.remove(leftover)
            except OSError:
                pass
