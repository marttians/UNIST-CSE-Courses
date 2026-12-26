"""Render a synthetic narration preview to an H.264/AAC MP4 using local tools."""

import argparse
import ctypes
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

from analyze import ROOT
from slides import PRESENTATION, SLIDES, build


FPS = 4
RATE = 16_000


def english_voice():
    flite = ctypes.CDLL("libflite.so.1", mode=ctypes.RTLD_GLOBAL)
    voice_library = ctypes.CDLL("libflite_cmu_us_slt.so.1")
    flite.flite_init()
    voice_library.register_cmu_us_slt.argtypes = [ctypes.c_char_p]
    voice_library.register_cmu_us_slt.restype = ctypes.c_void_p
    voice = voice_library.register_cmu_us_slt(None)
    speak = flite.flite_text_to_speech
    speak.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_char_p]
    speak.restype = ctypes.c_float
    return speak, voice


def synthesize(chapters, scratch):
    speak, voice = english_voice()
    silence = b"\0\0"
    segment = scratch / "segment.wav"
    frame_counts = []
    with wave.open(str(scratch / "narration.wav"), "wb") as audio:
        audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        for chapter in chapters:
            samples = 0
            audio.writeframesraw(silence * (RATE // 4))
            samples += RATE // 4
            for paragraph in chapter["paragraphs"]:
                text = paragraph.replace("Uijeongbu", "Wee-jung-boo").replace("CCTV", "C C T V")
                if speak(text.encode(), voice, str(segment).encode()) <= 0:
                    raise RuntimeError(f"Speech synthesis failed for {chapter['title']}")
                with wave.open(str(segment), "rb") as source:
                    if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, RATE):
                        raise ValueError("Unexpected format from the English speech synthesizer.")
                    frames = source.getnframes()
                    audio.writeframesraw(source.readframes(frames))
                    samples += frames
                audio.writeframesraw(silence * (RATE // 3))
                samples += RATE // 3
            repetitions = math.ceil((samples + RATE * 0.45) / (RATE / FPS))
            audio.writeframesraw(silence * (repetitions * (RATE // FPS) - samples))
            frame_counts.append(repetitions)
    return frame_counts


def render(results, output, script):
    chapters = json.loads(script.read_text(encoding="utf-8"))
    if len(chapters) != len(SLIDES):
        raise ValueError("Provide one narration chapter for every slide in the full deck.")
    with TemporaryDirectory(prefix="uijeongbu-presentation-") as directory:
        scratch = Path(directory)
        stills = scratch / "stills"
        build(results, output, stills)
        repeats = synthesize(chapters, scratch)
        duration = sum(repeats) / FPS
        if duration > 15 * 60:
            raise ValueError(f"Presentation duration {duration:.1f} seconds exceeds the 15-minute limit.")
        frame = 0
        for page, total in enumerate(repeats, 1):
            source = stills / f"slide-{page:02d}.jpg"
            for number in range(frame, frame + total):
                (scratch / f"frame-{number:05d}.jpg").symlink_to(source)
            frame += total

        print(f"Encoding {duration / 60:.2f} minutes of slides and narration.", flush=True)
        subprocess.run(
            [
                "gst-launch-1.0", "-q", "webmmux", "name=mux", "!", "filesink", "location=intermediate.webm",
                "multifilesrc", "location=frame-%05d.jpg", f"caps=image/jpeg,framerate={FPS}/1",
                f"stop-index={frame - 1}", "!", "jpegdec", "!", "videoconvert", "!", "vp8enc",
                "deadline=1", "threads=4", "target-bitrate=700000", "!", "queue", "!", "mux.video_0",
                "filesrc", "location=narration.wav", "!", "wavparse", "!", "audioconvert",
                "!", "audioresample", "!", "opusenc", "bitrate=64000", "!", "queue", "!", "mux.audio_0",
            ],
            cwd=scratch, check=True, timeout=300,
        )
        subprocess.run(
            [
                "cvlc", "-I", "dummy", "--quiet", "--aout=dummy", "--vout=dummy",
                "--no-media-library", "--no-dbus", "--no-one-instance", "intermediate.webm",
                "--sout=#transcode{vcodec=h264,venc=x264{preset=fast,crf=20},acodec=mp4a,ab=96,"
                "channels=1,samplerate=48000}:std{access=file,mux=mp4,dst=video.mp4}",
                "vlc://quit",
            ],
            cwd=scratch, check=True, timeout=300,
        )
        video = scratch / "video.mp4"
        if video.stat().st_size < 100_000:
            raise RuntimeError("The video encoder produced an unexpectedly small MP4.")
        destination = output / "Synthetic Preview.mp4"
        destination.write_bytes(video.read_bytes())
        print(f"Wrote {destination}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--output", type=Path, default=PRESENTATION)
    parser.add_argument("--script", type=Path, default=PRESENTATION / "narration.json")
    args = parser.parse_args()
    render(args.results, args.output, args.script)
