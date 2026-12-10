"""Longhaul section sound set: belt drive hum + idler rumble (loop), idler knocks (loop). Synthesised, 48 kHz mono 16-bit.

Writes content/longhaul/sound/longhaul_section.snd.lua and content/longhaul/sound/longhaul_section/*.wav.
Every loop is exactly LOOP seconds and built on that period (tones on a 1/LOOP Hz grid, noise shaped in the frequency
domain of the whole buffer), so it repeats without a click.
"""
import pathlib
import wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent / "content" / "longhaul" / "sound"
RATE, LOOP = 48000, 4.0
N = int(RATE * LOOP)
rng = np.random.default_rng(11)

SND = """-- Longhaul conveying section. Written by tools/make_sounds.py.
-- A belt runs at one speed, so both tracks fade in with the first few percent of speed and then stay level.
-- Short reference distance: a line holds hundreds of sections, the sound should only be heard close by.
local soundsetutil = require "::/scripts/soundsetutil.lua"

function data()

local data = soundsetutil.makeSoundSet()

soundsetutil.addTrackParam01(data, "longhaul_section/belt_drive.wav", 8.0,
		{ { 0.0, 0.0 }, { 0.15, 0.6 }, { 1.0, 0.6 } },
		{ { 0.0, 0.85 }, { 1.0, 1.1 } }, {"vehicle", "speed01"})

soundsetutil.addTrackParam01(data, "longhaul_section/idlers.wav", 8.0,
		{ { 0.0, 0.0 }, { 0.15, 0.45 }, { 1.0, 0.45 } },
		{ { 0.0, 0.8 }, { 1.0, 1.15 } }, {"vehicle", "speed01"})

return data

end
"""


def shaped_noise(lo, hi, tilt=0.0):
    """Periodic noise with energy between lo and hi Hz; tilt < 0 leans it towards the low end."""
    spec = np.fft.rfft(rng.standard_normal(N))
    f = np.fft.rfftfreq(N, 1 / RATE)
    band = ((f >= lo) & (f <= hi)).astype(float)
    band *= np.where(f > 0, (np.maximum(f, 1) / lo) ** tilt, 0)
    out = np.fft.irfft(spec * band, N)
    return out / np.max(np.abs(out))


def tone(freq, amp):
    freq = round(freq * LOOP) / LOOP              # on the loop's frequency grid
    return amp * np.sin(2 * np.pi * freq * np.arange(N) / RATE)


def write(path, x, peak_db=-6.0):
    x = x / np.max(np.abs(x)) * 10 ** (peak_db / 20)
    data = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data)


def belt_drive():
    """Electric drive hum (100 Hz mains harmonics), low belt rumble, faint belt hiss."""
    hum = tone(100, 0.5) + tone(200, 0.25) + tone(300, 0.12) + tone(600, 0.05)
    wobble = 1 + 0.15 * np.sin(2 * np.pi * (1 / LOOP) * 3 * np.arange(N) / RATE)
    rumble = shaped_noise(25, 220, -0.8)
    hiss = shaped_noise(1500, 6000, -0.5)
    return 0.35 * hum * wobble + 0.55 * rumble + 0.06 * hiss


def idlers():
    """Soft knocks of the idler rolls passing under each section (about 3.75 a second at 4.5 m/s, 1.2 m pitch)."""
    x = 0.25 * shaped_noise(60, 400, -0.6)
    t = np.arange(int(0.09 * RATE)) / RATE
    for k in range(15):                            # 15 knocks in 4 s, slightly irregular, inside the loop
        start = int((k / 15 + rng.uniform(-0.01, 0.01)) * N) % N
        f0 = rng.uniform(140, 190)
        knock = np.sin(2 * np.pi * f0 * t) * np.exp(-t * 45) * rng.uniform(0.7, 1.0)
        knock += 0.3 * np.sin(2 * np.pi * f0 * 2.7 * t) * np.exp(-t * 80)
        idx = (start + np.arange(len(t))) % N      # wraps round the loop end
        x[idx] += knock
    return x


def main():
    write(ROOT / "longhaul_section" / "belt_drive.wav", belt_drive())
    write(ROOT / "longhaul_section" / "idlers.wav", idlers())
    (ROOT / "longhaul_section.snd.lua").write_text(SND, encoding="utf8", newline="\n")
    print("sound set written:", sorted(p.name for p in ROOT.rglob("*") if p.is_file()))


if __name__ == "__main__":
    main()
