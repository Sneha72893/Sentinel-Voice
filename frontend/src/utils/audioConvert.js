/**
 * Decode an audio Blob/File to 16 kHz mono 16-bit PCM WAV.
 * Ensures the backend can always read browser MediaRecorder output (webm/ogg)
 * without requiring ffmpeg on the server.
 */
export async function toWavFile(input, { targetSampleRate = 16000 } = {}) {
  const arrayBuffer = await input.arrayBuffer();
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  const ctx = new AudioCtx();
  let decoded;
  try {
    decoded = await ctx.decodeAudioData(arrayBuffer.slice(0));
  } catch (err) {
    throw new Error(`Browser audio decode failed: ${err?.message || err}`);
  } finally {
    await ctx.close().catch(() => {});
  }

  if (!decoded) {
    throw new Error("Could not decode recorded audio.");
  }

  const offline = new OfflineAudioContext(
    1,
    Math.ceil(decoded.duration * targetSampleRate),
    targetSampleRate
  );
  const source = offline.createBufferSource();
  // Mixdown to mono
  const mono = offline.createBuffer(1, decoded.length, decoded.sampleRate);
  const ch0 = mono.getChannelData(0);
  const nCh = decoded.numberOfChannels;
  for (let i = 0; i < decoded.length; i++) {
    let sum = 0;
    for (let c = 0; c < nCh; c++) sum += decoded.getChannelData(c)[i];
    ch0[i] = sum / nCh;
  }
  source.buffer = mono;
  source.connect(offline.destination);
  source.start(0);
  const rendered = await offline.startRendering();
  const samples = rendered.getChannelData(0);
  const wavBuffer = encodeWav(samples, targetSampleRate);
  const base =
    (input.name && input.name.replace(/\.[^.]+$/, "")) || `recording-${Date.now()}`;
  return new File([wavBuffer], `${base}.wav`, { type: "audio/wav" });
}

function encodeWav(samples, sampleRate) {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);

  const writeStr = (offset, str) => {
    for (let i = 0; i < str.length; i++) view.setUint8(offset + i, str.charCodeAt(i));
  };

  writeStr(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, samples.length * 2, true);

  let offset = 44;
  for (let i = 0; i < samples.length; i++, offset += 2) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buffer;
}
