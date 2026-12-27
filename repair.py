"""One-off: rebuilds the voice of finished videos from their script, keeping the picture."""
import json, subprocess, sys
import numpy as np, soundfile as sf
import make_video as m
# Where each line starts in the finished pictures, so the voice stays in step with the captions
STARTS = {"20261225-090802": [0, 8.3, 13.7, 19.6333, 26.4333, 34.2, 40.8667, 47.6667],
          "20261226-095929": [0, 7.1667, 13.0, 18.6333, 26.5, 31.6333, 39.9667, 47.3]}
for vid in sys.argv[1:]:
    v = json.loads((m.VIDEOS / f"{vid}.json").read_text())
    body = subprocess.run(["gh", "issue", "view", str(v["issue"]), "--json", "body", "--jq", ".body"], capture_output=True, text=True, check=True).stdout
    lines = [l[2:].strip() for l in body.splitlines() if l.startswith("> ")]
    old = f"{vid}.mp4"
    subprocess.run(["gh", "release", "download", "videos", "-p", old, "--clobber"], check=True)
    audio = []
    for n, line in enumerate(lines):
        wav, sr = m.speak(line)
        if vid in STARTS:
            room = STARTS[vid][n + 1] - STARTS[vid][n] - m.GAP
            sf.write("a.wav", wav, sr)
            tempo = len(wav) / sr / room
            print(vid, "line", n + 1, "tempo", round(tempo, 3))
            assert 0.94 < tempo < 1.06
            m.ff("-i", "a.wav", "-af", f"atempo={tempo:.5f},apad", "-t", f"{room:.4f}", "b.wav")
            wav, sr = sf.read("b.wav")
        audio += [np.asarray(wav, dtype=np.float32).reshape(-1), np.zeros(int(sr * m.GAP), np.float32)]
    audio = np.concatenate(audio); total = len(audio) / sr
    length = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", old],
                                  capture_output=True, text=True, check=True).stdout.strip().strip(","))
    print(vid, len(lines), "lines, voice", round(total, 2), "picture", round(length, 2))
    assert abs(total - length) < 0.1, "voice and picture lengths differ"
    sf.write("voice.wav", audio, sr)
    m.make_sound("voice.wav", total, "sound.m4a")
    m.ff("-i", old, "-an", *m.ENC, "-preset", "medium", "-crf", 18, "-maxrate", "10M", "-bufsize", "20M", "-g", 15, "-bf", 0, "-flags", "+cgop", "picture.mp4")
    m.join("picture.mp4", "sound.m4a", total, f"fixed-{vid}.mp4")
    subprocess.run(["gh", "release", "upload", "videos", f"fixed-{vid}.mp4", "--clobber"], check=True)
