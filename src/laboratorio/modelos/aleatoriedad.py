"""Aislamiento de las semillas de los modelos de PyTorch en CPU."""

from collections.abc import Iterator
from contextlib import contextmanager
import random
from threading import Lock

import numpy as np


_bloqueo = Lock()


@contextmanager
def usar_semilla(semilla: int) -> Iterator[None]:
    """Restaura los generadores compartidos al finalizar la operación."""
    import torch

    with _bloqueo, torch.random.fork_rng(devices=[]):
        estado_numpy = np.random.get_state()
        estado_python = random.getstate()
        try:
            torch.random.default_generator.manual_seed(semilla)
            np.random.seed(semilla)
            random.seed(semilla)
            yield
        finally:
            np.random.set_state(estado_numpy)
            random.setstate(estado_python)
