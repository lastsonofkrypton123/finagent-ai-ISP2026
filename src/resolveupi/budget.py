"""One time budget for a whole web request, shared by the model calls, the bank lookups and the database save.

The host stops a function at 60 seconds (vercel.json). The web server opens a budget of 55 seconds for each request; a model
call may use only what is left after the time reserved for the later steps. Without a budget (evaluation, tools, most tests)
nothing is limited. The budget also remembers which model providers already failed in this case.
"""
import time
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Optional

REQUEST_SECONDS = 55.0   # 5 s under the host's limit for start-up and sending the answer
PERSIST = 10.0           # validation, database save and audit rows
BANK = 4.0               # three parallel lookups (3 s each)
# What must stay free for the steps AFTER the one that is calling a model.
LATER = {"intake": BANK + 8.0 + 5.0, "decision": 5.0, "reply": 0.0}


class Budget:
    def __init__(self, seconds: Optional[float], clock=time.monotonic):
        self._clock = clock
        self.end = None if seconds is None else clock() + seconds
        self.down: dict = {}                  # provider role -> why it is skipped for the rest of this case
        self.synthetic = False                # True only for a development case (failover.complaint)

    def left(self) -> Optional[float]:
        return None if self.end is None else self.end - self._clock()

    def for_model(self, agent: Optional[str]) -> Optional[float]:
        left = self.left()
        return None if left is None else left - PERSIST - LATER.get(agent, 0.0)


_current: ContextVar[Optional[Budget]] = ContextVar("budget", default=None)


def current() -> Optional[Budget]:
    return _current.get()


@contextmanager
def start(seconds: Optional[float] = REQUEST_SECONDS, clock=time.monotonic):
    token = _current.set(Budget(seconds, clock))
    try:
        yield _current.get()
    finally:
        _current.reset(token)


@contextmanager
def ensure():
    """The request's budget, or an unlimited one for this case when there is none."""
    if _current.get() is not None:
        yield _current.get()
    else:
        with start(None) as made:
            yield made


def clamp(timeout: float, floor: float) -> float:
    """`timeout`, shortened to the time the request has left (never below `floor`)."""
    budget = current()
    left = budget.left() if budget else None
    return timeout if left is None else max(floor, min(timeout, left))
