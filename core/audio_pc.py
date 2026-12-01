"""Micro du PC, pour développer et tester sans téléphone."""
import queue


def mic_chunks(max_seconds: int = 8, rate: int = 16000, block: int = 4000):
    import sounddevice as sd
    q: "queue.Queue[bytes]" = queue.Queue()

    def callback(indata, frames, time, status):
        q.put(bytes(indata))

    with sd.RawInputStream(samplerate=rate, blocksize=block, dtype="int16",
                           channels=1, callback=callback):
        for _ in range(int(max_seconds * rate / block)):
            yield q.get()
