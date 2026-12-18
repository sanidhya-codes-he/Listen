# "listen mic-check": the real capture worker and speech detection, printed in the terminal, so the
# owner can check them by hand: speak, pause, switch off the microphone and back
import queue
import threading
import time
from collections.abc import Callable

from listen_agent.core.bus import EventBus
from listen_agent.core.events import MicrophoneChanged, MicrophoneMuted
from listen_agent.voice.capture import AudioCapture
from listen_agent.voice.vad import Vad

CHUNK_SECONDS = 0.03
IGNORED_CHUNKS = 6  # a new detector calls the first 6 it sees speech, even in a quiet room
QUIET_CHUNKS = 23  # 0.7 s of quiet ends speech, as the listener will decide (spec §4.2)


def mic_check(
    seconds: float, out: Callable[[str], None] = print, capture: AudioCapture | None = None
) -> int:
    capture = capture or AudioCapture(EventBus())
    changes: queue.Queue = queue.Queue()
    capture.bus.subscribe(MicrophoneChanged, changes)
    capture.bus.subscribe(MicrophoneMuted, changes)
    vad, stop = Vad(), threading.Event()
    thread = threading.Thread(target=capture.run, args=(stop,), name=capture.name)
    out(f"{seconds:g} s: speak, pause, switch the microphone off and on. Ctrl+C stops")
    started, cpu_before = time.monotonic(), time.process_time()
    thread.start()
    chunks = quiet = 0  # times are sound time: the number of chunks heard, times 0.03 s
    speaking = False
    try:
        while time.monotonic() - started < seconds:
            while not changes.empty():
                out(f"{chunks * CHUNK_SECONDS:6.2f} s  {_said(changes.get())}")
            if not capture.sound:
                time.sleep(CHUNK_SECONDS)
                continue
            chunk = capture.sound.popleft()
            chunks += 1
            if vad.is_speech(chunk) and chunks > IGNORED_CHUNKS:
                if not speaking:
                    out(f"{(chunks - 1) * CHUNK_SECONDS:6.2f} s  speech starts")
                speaking, quiet = True, 0
            else:
                quiet += 1
                if speaking and quiet == QUIET_CHUNKS:
                    out(f"{(chunks - quiet) * CHUNK_SECONDS:6.2f} s  speech stops")
                    speaking = False
    except KeyboardInterrupt:
        pass  # Ctrl+C: stop early, and still print the CPU use
    finally:
        # measured before the worker stops: that can take its 2 s wait
        used, took = time.process_time() - cpu_before, time.monotonic() - started
        stop.set()
        thread.join()
    out(f"CPU: {100 * used / took:.1f} % of one core over {took:.0f} s (capture, speech detection)")
    return 0


def _said(change: MicrophoneChanged | MicrophoneMuted) -> str:
    if isinstance(change, MicrophoneMuted) and change.muted:
        return "microphone muted: Listen hears only silence"
    if isinstance(change, MicrophoneMuted):
        return "microphone unmuted"
    return f"microphone: {change.name or 'none'}"
