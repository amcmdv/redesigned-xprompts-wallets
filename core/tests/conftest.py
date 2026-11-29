from __future__ import annotations

import re
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from emulator import Device, build

_TAG = re.compile(r"^(REQ|FEAT)-[A-Z0-9]+$")


def pytest_bdd_apply_tag(tag: str, function: Callable[..., object]) -> bool | None:
    """Map Gherkin tags onto declared markers. @xfail marks an executable specification
    of a requirement that is not built yet; xfail_strict makes it fail loudly once it passes."""
    if _TAG.match(tag):
        marker = pytest.mark.req if tag.startswith("REQ") else pytest.mark.feat
        marker(tag)(function)
        return True
    if tag == "xfail":
        pytest.mark.xfail(reason="requirement not built yet; see docs/KNOWN_LIMITATIONS.md")(function)
        return True
    return None


def pytest_configure(config: pytest.Config) -> None:
    if shutil.which("arm-none-eabi-as") is None:
        raise pytest.UsageError("arm-none-eabi binutils not found: apt-get install binutils-arm-none-eabi")


@pytest.fixture(scope="session")
def elf(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The demonstrator image, built once per session from src/firmware."""
    return build(tmp_path_factory.mktemp("fw"))


@pytest.fixture
def device(elf: Path) -> Device:
    """A freshly reset device sitting at Main_Loop."""
    dev = Device(elf)
    dev.reset()
    return dev


@pytest.fixture
def cold(elf: Path) -> Device:
    """A device with the image loaded but Reset_Handler not yet run (.bss is not zeroed)."""
    return Device(elf)
