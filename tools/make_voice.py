"""Records the starter cards with the open Kokoro-82M voice model (Apache 2.0) and checks every recording.

  python tools/make_voice.py samples            one card in three voices, into voice/samples/
  python tools/make_voice.py all --voice NAME   all 48 cards, into voice/NAME/, and rewrites voice/manifest.js

Each card is checked for length, clipping, silence and, by a speech recogniser, for saying the right words.
Nothing is written to the manifest unless every card passes. Whether it sounds good is for a person to judge.
"""
import argparse, json, pathlib, re, subprocess, sys, tempfile, zlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
VOICES = {"af_heart": "Heart, American", "am_michael": "Michael, American", "bf_emma": "Emma, British"}
RATE, SAMPLE_CARD = 24000, "s-goods-6"
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()


def spell(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + spell(n % 100))
    return spell(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + spell(n % 1000))


def words(text):
    text = re.sub(r"(\d),(\d)", r"\1\2", text.lower().replace("\u2019", "'")).replace("%", " percent ")
    text = re.sub(r"\d+", lambda m: " " + spell(int(m[0])) + " " if int(m[0]) < 1_000_000 else m[0], text)
    return [w for w in re.sub(r"[^a-z' ]", " ", text).replace("'", "").split() if w != "and"]


def aloud(text):
    """Numbers with a comma, such as 1,024, written out, because the voice model misreads them."""
    return re.sub(r"\b\d{1,3}(?:,\d{3})+\b", lambda m: spell(int(m[0].replace(",", ""))) if len(m[0]) < 8 else m[0], text)


def missed(want, got):
    """Share of words that were wrong, left out or added."""
    a, b = words(want), words(got)
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1] / max(1, len(a))


def trim(pcm, floor=0.004):
    loud = np.flatnonzero(np.abs(pcm) > floor)
    return pcm[max(0, loud[0] - 480): loud[-1] + 1200] if len(loud) else pcm[:0]


def join(clips):
    """One track with a pause after the heading, and the second at which each line starts."""
    parts, at, n = [np.zeros(int(.12 * RATE), np.float32)], [], int(.12 * RATE)
    for i, clip in enumerate(clips):
        if i:
            gap = np.zeros(int((.55 if i == 1 else .28) * RATE), np.float32); parts.append(gap); n += len(gap)
        at.append(round(n / RATE, 2)); parts.append(clip); n += len(clip)
    pcm = np.concatenate(parts + [np.zeros(int(.3 * RATE), np.float32)])
    level = np.sqrt(np.mean(pcm[np.abs(pcm) > .01] ** 2)) if np.any(np.abs(pcm) > .01) else 0
    return pcm * min(.11 / level, .89 / np.abs(pcm).max()) if level else pcm, at


def faults(lines, pcm, at):
    """Reasons to refuse a recording, judged from the sound itself."""
    out, ends = [], at[1:] + [len(pcm) / RATE]
    if not len(pcm) or np.abs(pcm).max() < .05: return ["silent"]
    if np.abs(pcm).max() > .99: out.append("clipped")
    for text, a, b in zip(lines, at, ends):
        per = (b - a) / max(1, len(text))
        if not .035 < per < .16: out.append(f"odd length for {text[:30]!r}: {b - a:.1f}s")
    quiet = np.convolve(np.abs(pcm) > .004, np.ones(RATE // 50), "same") < 1
    run = longest = 0
    for q in quiet[::48]:
        run = run + 48 if q else 0; longest = max(longest, run)
    if longest > 1.4 * RATE: out.append(f"a gap of {longest / RATE:.1f}s")
    return out


def save(pcm, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "48k", str(path)], input=pcm.astype("<f4").tobytes(), check=True)


class Kokoro:
    def __init__(self): self.pipes = {}
    def __call__(self, text, voice):
        from kokoro import KPipeline
        code = voice[0]
        self.pipes.setdefault(code, KPipeline(lang_code=code, repo_id="hexgrad/Kokoro-82M")) if code not in self.pipes else None
        return trim(np.concatenate([np.asarray(r.audio, np.float32) for r in self.pipes[code](text, voice=voice)]))


class Listener:
    def __init__(self):
        from faster_whisper import WhisperModel
        self.model = WhisperModel("base.en", device="cpu", compute_type="int8")
    def __call__(self, path, again=False):  # ffmpeg reads the saved file, so what is checked is what people will hear
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ar", "16000", "-ac", "1", "-"], capture_output=True, check=True).stdout
        # the second listen skips silence, where this kind of model sometimes makes up sentences nobody said
        more = {"vad_filter": True, "condition_on_previous_text": False} if again else {}
        return " ".join(s.text for s in self.model.transcribe(np.frombuffer(raw, "<f4"), language="en", beam_size=5, **more)[0])


def record(card, lines, voice, path, say, hear):
    pcm, at = join([say(aloud(x), voice) for x in lines])
    bad = faults(lines, pcm, at); save(pcm, path)
    heard = hear(path); miss = missed(" ".join(lines), heard)
    if miss > .12 and isinstance(hear, Listener):
        print(f"     first listen: {heard}"); heard = hear(path, again=True); miss = missed(" ".join(lines), heard)
    if miss > .12: bad.append(f"{miss:.0%} of words differ")
    print(f"{'ok  ' if not bad else 'FAIL'} {card} {voice} {len(pcm) / RATE:.1f}s, words differing {miss:.0%}", *bad, *([f"\n     heard: {heard}"] if miss else []), flush=True)
    return {"f": str(path.relative_to(ROOT / "voice")), "at": at, "d": round(len(pcm) / RATE, 2), "crc": zlib.crc32("\n".join(lines).encode())}, bad


def main(argv=None, say=None, hear=None):
    p = argparse.ArgumentParser(); p.add_argument("what", choices=["samples", "all"]); p.add_argument("--voice", choices=list(VOICES), default="af_heart")
    a = p.parse_args(argv); cards = json.loads((ROOT / "voice/lines.json").read_text()); say, hear, failed = say or Kokoro(), hear or Listener(), []
    if a.what == "samples":
        for v in VOICES: failed += record(SAMPLE_CARD, cards[SAMPLE_CARD], v, ROOT / f"voice/samples/{v}.mp3", say, hear)[1]
        return 1 if failed else 0
    made = {}
    for card, lines in cards.items():
        made[card], bad = record(card, lines, a.voice, ROOT / f"voice/{a.voice}/{card}.mp3", say, hear); failed += bad
    if failed: print("Not every card passed, so the app's list of recordings is unchanged."); return 1
    (ROOT / "voice/manifest.js").write_text("// Written by tools/make_voice.py.\nwindow.TINFUL_VOICE = " + json.dumps({"voice": a.voice, "by": "Kokoro-82M", "cards": made}, indent=1) + ";\n")
    print(len(made), "cards recorded"); return 0


if __name__ == "__main__": sys.exit(main())
