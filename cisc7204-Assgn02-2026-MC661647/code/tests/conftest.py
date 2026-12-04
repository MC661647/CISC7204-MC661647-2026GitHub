"""Shared pytest fixtures running offline against synthetic sample datasets."""

from __future__ import annotations

import os
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "dashboard"))

os.environ["PAIR14_MODE"] = "sample"

from pair14 import config, io, synth  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def ensure_sample_files():
    os.environ["PAIR14_MODE"] = "sample"
    synth.write_sample_files(seed=42)


@pytest.fixture(scope="session")
def panel():
    return io.load_panel()


@pytest.fixture(scope="session")
def icb():
    return io.load_icb()


@pytest.fixture(scope="session")
def laqn():
    return io.load_laqn()
