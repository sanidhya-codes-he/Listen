# the real microphone: Windows names it, PortAudio opens it. capture.py takes both functions as
# parameters, so tests use fakes
from collections.abc import Callable
from functools import cache

import sounddevice as sd
from pycaw.pycaw import AudioUtilities

from listen_agent.core.com import com_thread
from listen_agent.voice.vad import SAMPLE_RATE

CHUNK_SAMPLES = 480  # 30 ms


def default_microphone() -> tuple[str, str]:
    """Windows' default microphone as (id, name), in about 1 ms and without touching PortAudio.

    Raises comtypes.COMError if there is none.
    """
    with com_thread():
        microphone_id = AudioUtilities.GetMicrophone().GetId()
        return microphone_id, _name(microphone_id)


@cache  # pycaw reads all 87 properties to find the name: 25 ms, too much for every 2 s
def _name(microphone_id: str) -> str:
    microphone = AudioUtilities.GetDeviceEnumerator().GetDevice(microphone_id)
    return AudioUtilities.CreateDevice(microphone).FriendlyName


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
