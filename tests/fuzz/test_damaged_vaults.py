"""Fuzzing: a damaged file gives one of our clear errors and is never changed."""

import subprocess
import sys
from pathlib import Path

import argon2
import pytest
from helpers import kdbx3_header, open_vault
from hypothesis import HealthCheck, given, seed, settings
from hypothesis import strategies as st

from core.vault import DamagedVaultError, WrongPasswordError

PROJECT = Path(__file__).parents[2]
CLEAR_ERRORS = (DamagedVaultError, WrongPasswordError)

fuzz = settings(
    max_examples=80,
    deadline=None,
    database=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)


def header_size(data: bytes) -> int:
    return data.index(b"\r\n\r\n") + 4


def flip(data: bytes, position: int, bit: int = 0) -> bytes:
    return data[:position] + bytes([data[position] ^ 1 << bit]) + data[position + 1 :]


def assert_clear_error(path, data: bytes) -> None:
    path.write_bytes(data)
    with pytest.raises(CLEAR_ERRORS):
        open_vault(path)
    assert path.read_bytes() == data


@pytest.fixture
def no_slow_keys(monkeypatch):
    """Skips the damages that make the key slow. They have their own test."""
    real_hash = argon2.low_level.hash_secret_raw

    def quick_hash(**options):
        if max(options["time_cost"], options["memory_cost"] // 1024) > 100:
            raise DamagedVaultError
        return real_hash(**options)

    monkeypatch.setattr(argon2.low_level, "hash_secret_raw", quick_hash)


@seed(1)
@fuzz
@given(data=st.data())
def test_changed_bit_in_the_header_gives_a_clear_error(vault_path, no_slow_keys, data):
    good = vault_path.read_bytes()
    position = data.draw(st.integers(0, header_size(good) - 1))
    damaged = flip(good, position, data.draw(st.integers(0, 7)))

    assert_clear_error(vault_path.with_name("damaged.kdbx"), damaged)


@seed(1)
@fuzz
@given(data=st.data())
def test_changed_bit_in_the_content_gives_a_clear_error(vault_path, data):
    good = vault_path.read_bytes()
    position = data.draw(st.integers(header_size(good), len(good) - 1))
    damaged = flip(good, position, data.draw(st.integers(0, 7)))

    assert_clear_error(vault_path.with_name("damaged.kdbx"), damaged)


@seed(1)
@fuzz
@given(data=st.data())
def test_cut_vault_gives_a_clear_error(vault_path, data):
    good = vault_path.read_bytes()
    size = data.draw(st.integers(0, len(good) - 1))

    assert_clear_error(vault_path.with_name("damaged.kdbx"), good[:size])


@seed(1)
@fuzz
@given(data=st.data())
def test_missing_or_extra_bytes_in_the_content_give_a_clear_error(vault_path, data):
    good = vault_path.read_bytes()
    start = data.draw(st.integers(header_size(good), len(good) - 40))
    removed = data.draw(st.integers(0, 20))
    added = data.draw(st.binary(min_size=1 if removed == 0 else 0, max_size=20))
    damaged = good[:start] + added + good[start + removed :]
    if damaged == good:
        return

    assert_clear_error(vault_path.with_name("damaged.kdbx"), damaged)


@seed(1)
@fuzz
@given(data=st.binary(max_size=2000))
def test_random_file_gives_a_clear_error(tmp_path, data):
    assert_clear_error(tmp_path / "random.kdbx", data)


def test_extra_bytes_at_the_end_do_not_change_the_data(vault_path):
    good = open_vault(vault_path).opened_vault.root
    vault_path.write_bytes(vault_path.read_bytes() + b"extra")

    assert open_vault(vault_path).opened_vault.root == good


def test_damaged_key_settings_do_not_block_the_app(vault_path):
    """One changed byte asks for 16 million rounds instead of 1."""
    data = vault_path.read_bytes()
    rounds = data.index(b"I" + (8).to_bytes(4, "little")) + 5
    vault_path.write_bytes(flip(data, rounds + 3))
    folders = [str(PROJECT / "src"), str(PROJECT / "tests")]
    code = (
        f"import sys; sys.path[:0] = {folders}; "
        f"from helpers import open_vault; open_vault({str(vault_path)!r})"
    )

    try:
        result = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, check=False, timeout=10
        )
    except subprocess.TimeoutExpired:
        pytest.fail("Opening the damaged vault blocks the app")
    assert b"DamagedVaultError" in result.stderr


def test_damaged_kdbx3_header_never_shows_wrong_passwords(kdbx3_path):
    good = kdbx3_path.read_bytes()
    position = kdbx3_header(good).index(b"p" * 32)

    assert_clear_error(kdbx3_path, flip(good, position))
