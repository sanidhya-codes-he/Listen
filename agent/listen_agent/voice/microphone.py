# the real microphone, through PortAudio; capture.py takes it as a parameter, so tests use a fake
from collections.abc import Callable

import sounddevice as sd

from listen_agent.voice.vad import SAMPLE_RATE

CHUNK_SAMPLES = 480  # 30 ms


def open_microphone(on_sound: Callable[..., None]) -> sd.RawInputStream:
    """Opens the Windows default microphone; on_sound then gets every 30 ms of sound.

    Raises sounddevice.PortAudioError if there is no microphone, or if it does not open.
    """
    # PortAudio lists the microphones only when it starts, so restart it to find one plugged in
    # later. sounddevice has no public way. This closes all open streams; Listen has only this one
    if sd._initialized:  # 0 if PortAudio did not start the last time
        sd._terminate()
    sd._initialize()
    stream = sd.RawInputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16",
                               blocksize=CHUNK_SAMPLES, callback=on_sound)
    stream.start()
    return stream
