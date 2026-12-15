"""Local speech-to-text with faster-whisper (CTranslate2). Nothing leaves the PC.

    stt = "whisper:large-v3-turbo"     GPU if CUDA works, else CPU (int8)
    stt = "whisper:small"              lighter, for CPU-only machines

Install with `pip install -e ".[local-voice]"`. On an NVIDIA GPU, CTranslate2
also needs the CUDA 12 cuBLAS and cuDNN 9 DLLs; `pip install nvidia-cublas-cu12
nvidia-cudnn-cu12` provides them. Without them the model loads on the CPU.

The model loads once, on first use, on a worker thread; each transcription
also runs on that thread so the event loop keeps streaming audio and frames.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import os
import time

from .sources import resample


def _add_nvidia_dll_dirs() -> None:
    """Let CTranslate2 find pip-installed CUDA DLLs (nvidia-*-cu12 wheels) on Windows."""
    if os.name != "nt":
        return
    try:
        import nvidia  # namespace package from the nvidia-*-cu12 wheels
    except ImportError:
        return
    for base in getattr(nvidia, "__path__", []):
        for sub in ("cublas", "cudnn", "cuda_runtime"):
            path = os.path.join(base, sub, "bin")
            if os.path.isdir(path):
                try:
                    os.add_dll_directory(path)
                except OSError:
                    pass
                os.environ["PATH"] = path + os.pathsep + os.environ.get("PATH", "")


class WhisperSTT:
    def __init__(self, model: str = "large-v3-turbo", *, device: str = "auto", compute_type: str = "auto",
                 language: str | None = None, beam_size: int = 1):
        self.model_name = model or "large-v3-turbo"
        self.name = f"whisper:{self.model_name}"
        self.device = device
        self.compute_type = compute_type
        self.language = language or None
        self.beam_size = beam_size
        self.last_ms = 0.0
        self.loaded_on: str | None = None
        self._model = None
        self._pool = concurrent.futures.ThreadPoolExecutor(1, thread_name_prefix="openskydive-whisper")

    def _load(self):
        if self._model is not None:
            return self._model
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError('local speech-to-text needs faster-whisper: pip install -e ".[local-voice]"') from exc
        _add_nvidia_dll_dirs()
        attempts = []
        if self.device in ("auto", "cuda"):
            attempts.append(("cuda", "float16" if self.compute_type == "auto" else self.compute_type))
        if self.device in ("auto", "cpu"):
            attempts.append(("cpu", "int8" if self.compute_type == "auto" else self.compute_type))
        errors = []
        for device, compute in attempts:
            try:
                model = WhisperModel(self.model_name, device=device, compute_type=compute)
                # A tiny decode proves the CUDA libraries load, not just the weights.
                import numpy as np

                list(model.transcribe(np.zeros(1600, dtype=np.float32), beam_size=1, language="en")[0])
                self._model, self.loaded_on = model, f"{device}/{compute}"
                return model
            except Exception as exc:
                errors.append(f"{device}: {type(exc).__name__}: {str(exc)[:160]}")
        raise RuntimeError("could not load faster-whisper: " + "; ".join(errors))

    def _transcribe(self, pcm: bytes, rate: int) -> str:
        import numpy as np

        model = self._load()
        if rate != 16000:
            pcm = resample(pcm, rate, 16000)
        audio = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        segments, _info = model.transcribe(
            audio, language=self.language, beam_size=self.beam_size, vad_filter=False,
            condition_on_previous_text=False, without_timestamps=True,
        )
        return " ".join(s.text.strip() for s in segments).strip()

    async def warmup(self) -> str:
        await asyncio.get_running_loop().run_in_executor(self._pool, self._load)
        return self.loaded_on or "?"

    async def transcribe(self, pcm: bytes, rate: int) -> str:
        t0 = time.perf_counter()
        text = await asyncio.get_running_loop().run_in_executor(self._pool, self._transcribe, pcm, rate)
        self.last_ms = (time.perf_counter() - t0) * 1000
        return text
