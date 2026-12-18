# -*- coding: utf-8 -*-
"""轻快零依赖交互音效引擎：首次启动自动合成柔和 Q 弹 WAV 音效，异步播放不卡顿。"""
import math
import os
import struct
import wave

try:
    import winsound
except ImportError:
    winsound = None


def _write_wav(path, samples, sample_rate=22050):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            val = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(val * 32767)))
        wf.writeframes(bytes(frames))


def _tone_sweep(f0, f1, dur, vol=0.22, sr=22050, harmonic=0.18):
    n = int(sr * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        freq = f0 + (f1 - f0) * t
        phase += 2.0 * math.pi * freq / sr
        env = math.sin(math.pi * min(1.0, t / 0.12)) if t < 0.12 else math.pow(1.0 - t, 1.45)
        sig = math.sin(phase) + harmonic * math.sin(phase * 2.0)
        out.append(sig * env * vol)
    return out


def _arpeggio(freqs, note_dur=0.065, vol=0.20, sr=22050):
    total_dur = note_dur * len(freqs) + 0.18
    total_n = int(sr * total_dur)
    buf = [0.0] * total_n
    for idx, f in enumerate(freqs):
        start = int(idx * note_dur * sr)
        n = int(0.20 * sr)
        for i in range(n):
            pos = start + i
            if pos >= total_n:
                break
            t = i / n
            env = (t / 0.06) if t < 0.06 else math.exp(-5.5 * (t - 0.06))
            val = (math.sin(2.0 * math.pi * f * i / sr)
                   + 0.25 * math.sin(4.0 * math.pi * f * i / sr)) * env * vol
            buf[pos] += val
    return buf


class SoundFX:
    """轻量桌面宠物交互音效管理器。"""

    def __init__(self, cache_dir, enabled=True):
        self.cache_dir = cache_dir
        self.enabled = enabled
        self.files = {}
        self._ensure_assets()

    def _ensure_assets(self):
        specs = {
            # 摸头软萌上扬啵啵声
            "pat": lambda: _tone_sweep(520, 880, 0.11, vol=0.18),
            # 戳脸/Q弹泡泡声
            "pop": lambda: _tone_sweep(420, 980, 0.085, vol=0.17, harmonic=0.08),
            # 拎起惊讶滑音
            "grab": lambda: _tone_sweep(460, 1080, 0.13, vol=0.18),
            # 捏尾巴惊跳双音
            "tail": lambda: _arpeggio([680, 1040], note_dur=0.045, vol=0.18),
            # 落地/撞墙果冻弹跳
            "bounce": lambda: _tone_sweep(340, 175, 0.11, vol=0.20, harmonic=0.12),
            # 干饭/投喂欢快两连音
            "eat": lambda: _arpeggio([523.25, 659.25, 783.99], note_dur=0.055, vol=0.17),
            # 庆祝/AI完成清脆叮咚和弦
            "celebrate": lambda: _arpeggio([523.25, 659.25, 783.99, 1046.5], note_dur=0.055, vol=0.19),
            # 星星闪耀/气泡轻响
            "sparkle": lambda: _arpeggio([880.0, 1174.66, 1318.5], note_dur=0.04, vol=0.14),
            # 睡着轻柔下行音
            "sleep": lambda: _tone_sweep(540, 330, 0.20, vol=0.13, harmonic=0.05),
        }
        for name, fn in specs.items():
            path = os.path.join(self.cache_dir, f"{name}.wav")
            if not os.path.exists(path):
                try:
                    _write_wav(path, fn())
                except OSError:
                    continue
            self.files[name] = path

    def play(self, name):
        if not self.enabled or winsound is None:
            return
        path = self.files.get(name)
        if path and os.path.exists(path):
            try:
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except RuntimeError:
                pass
