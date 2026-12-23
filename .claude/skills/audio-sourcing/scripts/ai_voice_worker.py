"""Runs inside a text-to-speech model's own environment; ai_audio.py starts it with a job file.

The job is {"model": "kokoro" | "qwen3-tts", "lines": [{"text", "out", "voice": {...}}]}. Writes
one WAV per line at the model's own rate; ai_audio.py converts them.
"""

import json
import sys

import numpy
import soundfile

with open(sys.argv[1], encoding="utf-8") as handle:
    job = json.load(handle)

if job["model"] == "kokoro":
    from kokoro import KPipeline

    pipelines = {}
    for line in job["lines"]:
        voice = line["voice"]
        code = voice.get("lang", voice["preset"][0])  # a preset's first letter is its language
        if code not in pipelines:
            pipelines[code] = KPipeline(lang_code=code)
        chunks = [audio for _, _, audio in pipelines[code](
            line["text"], voice=voice["preset"], speed=voice.get("speed", 1))]
        soundfile.write(line["out"], numpy.concatenate(chunks), 24000)
else:
    import torch
    from qwen_tts import Qwen3TTSModel

    place = "cuda:0" if torch.cuda.is_available() else "cpu"
    kind = torch.bfloat16 if place != "cpu" else torch.float32

    def load(name):
        return Qwen3TTSModel.from_pretrained(f"Qwen/Qwen3-TTS-12Hz-1.7B-{name}",
                                             device_map=place, dtype=kind)

    # One reference per character from its description, then every line in that same voice.
    designer, references = load("VoiceDesign"), {}
    for line in job["lines"]:
        voice = line["voice"]
        key = (voice["describe"], voice["language"])
        if key not in references:
            wavs, rate = designer.generate_voice_design(
                text=line["text"], language=voice["language"], instruct=voice["describe"])
            references[key] = (wavs[0], rate, line["text"])
    del designer
    if place != "cpu":
        torch.cuda.empty_cache()
    speaker, prompts = load("Base"), {}
    for line in job["lines"]:
        voice = line["voice"]
        key = (voice["describe"], voice["language"])
        if key not in prompts:
            wav, rate, text = references[key]
            prompts[key] = speaker.create_voice_clone_prompt(ref_audio=(wav, rate), ref_text=text)
        wavs, rate = speaker.generate_voice_clone(
            text=line["text"], language=voice["language"], voice_clone_prompt=prompts[key])
        soundfile.write(line["out"], wavs[0], rate)
