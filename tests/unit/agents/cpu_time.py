"""A time limit for tests that hold code to a running time, such as a scan that has to stay linear."""

import gc
import time
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def cpu_seconds_under(limit: float) -> Iterator[None]:
    """Fail when the block takes `limit` seconds or more of this thread's CPU time, with the garbage collector paused.

    Never the wall clock: a busy CI runner once stalled a worker for 1.2 s of it (#12456). Nor the CPU time of the
    process: it counts the worker's other threads, and one full collection of the heap that the whole suite fills takes
    up to a second and lands in any test, whatever the code under test does. Code that is slow by itself burns the CPU
    time of its own thread, collector or not. Work that the block hands to another thread is not counted.
    """
    collecting = gc.isenabled()
    gc.disable()
    try:
        started = time.thread_time()
        yield
        spent = time.thread_time() - started
    finally:
        if collecting:
            gc.enable()
    assert spent < limit, f"{spent:.2f} s of CPU time, the limit is {limit} s"
