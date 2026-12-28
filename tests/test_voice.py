"""Checks the recorder's own checks, with made-up sound in place of the voice model. Needs numpy and ffmpeg."""
import json, pathlib, sys, tempfile, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import numpy as np, make_voice as m

def hum(text, voice, per=.065): t = np.arange(int(len(text) * per * m.RATE)) / m.RATE; return (.3 * np.sin(2 * np.pi * 180 * t)).astype(np.float32)
lines = ["A heading", "The first sentence of a card.", "The second sentence, a bit longer than that."]
pcm, at = m.join([hum(x, "") for x in lines]); assert m.faults(lines, pcm, at) == [] and at == sorted(at) and len(at) == 3 and np.abs(pcm).max() <= .9
assert m.faults(lines, pcm * 0, at) == ["silent"]; assert "clipped" in m.faults(lines, np.clip(pcm * 9, -1, 1), at)
q, qa = m.join([hum(lines[0], ""), hum(lines[1], "", .01), hum(lines[2], "")]); assert any("odd length" in x for x in m.faults(lines, q, qa))
g = pcm.copy(); g[m.RATE:3 * m.RATE] = 0; assert any("gap" in x for x in m.faults(lines, g, at))
assert m.words("Ten folds would make 1,024, or 3%.") == "ten folds would make one thousand twenty four or three percent".split()
assert m.missed("It\u2019s 136 people", "its one hundred and thirty six people") == 0 and m.missed("one two three four", "one two four") == .25
root = pathlib.Path(tempfile.mkdtemp()); (root / "voice").mkdir(); cards = json.loads((m.ROOT / "voice/lines.json").read_text()); (root / "voice/lines.json").write_text(json.dumps(dict(list(cards.items())[:3]))); (root / "voice/manifest.js").write_text("old"); m.ROOT = root
by = {f"{k}.mp3": " ".join(v) for k, v in cards.items()}
assert m.main(["all"], hum, lambda p: "something else entirely") == 1 and (root / "voice/manifest.js").read_text() == "old"
assert m.main(["all"], hum, lambda p: by[p.name]) == 0; made = json.loads((root / "voice/manifest.js").read_text().split("= ", 1)[1].rstrip(";\n")); assert len(made["cards"]) == 3 and all((root / "voice" / c["f"]).stat().st_size > 5000 for c in made["cards"].values())
shutil.rmtree(root); print("voice recorder checks passed")
