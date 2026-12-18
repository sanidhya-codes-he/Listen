# test for the question to Windows; opening a real microphone is checked by hand (mic-check)
from concurrent.futures import ThreadPoolExecutor

import pytest
from comtypes import COMError

from listen_agent.voice.microphone import default_microphone, microphone_muted


def test_windows_names_its_default_microphone_to_a_worker_thread():
    with ThreadPoolExecutor(max_workers=1) as thread:  # a new thread, where COM is still off
        try:
            found_id, name = thread.submit(default_microphone).result()
            muted = thread.submit(microphone_muted).result()
        except COMError as error:
            if error.hresult == -2147023728:  # 0x80070490 "Element not found"
                pytest.skip("no microphone here (CI has none)")
            raise
    assert found_id and name
    assert muted in (True, False)
