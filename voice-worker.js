// Runs the open Kokoro voice model on the reader's own device. Nothing they read is sent anywhere.
// The library comes from jsDelivr and the model (about 90 MB, kept by the browser) from Hugging Face.
const LIB = 'https://cdn.jsdelivr.net/npm/kokoro-js@1.2.1/dist/kokoro.web.js', MODEL = 'onnx-community/Kokoro-82M-v1.0-ONNX';
let voice = null, line = Promise.resolve();
async function load() {
  try {
    const { KokoroTTS } = await import(LIB); let shown = -1;
    voice = await KokoroTTS.from_pretrained(MODEL, { dtype: 'q8', device: 'wasm', progress_callback: p => {
      if (p.status !== 'progress' || !/\.onnx$/.test(p.file || '') || !Number.isFinite(p.progress)) return;
      const done = Math.floor(p.progress); if (done !== shown) { shown = done; postMessage({ type: 'progress', done }); } } });
    postMessage({ type: 'ready' });
  } catch (e) { postMessage({ type: 'failed', why: String(e?.message || e) }); }
}
async function say({ id, text, voice: name }) {
  try { const a = await voice.generate(text, { voice: name }), pcm = a.audio; postMessage({ type: 'clip', id, pcm, rate: a.sampling_rate }, [pcm.buffer]); }
  catch (e) { postMessage({ type: 'noclip', id, why: String(e?.message || e) }); }
}
onmessage = ({ data }) => { if (data.type === 'load') load(); else if (data.type === 'say') line = line.then(() => say(data)); };
