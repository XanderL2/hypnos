import hashlib

from Cryptodome.Cipher import AES
from pykeepass.kdbx_parsing import kdbx3, kdbx4

ZEROS = bytes(16 * 4096)


def aes_kdf(key: bytes, rounds: int, password_key: bytes) -> bytes:
    """The same as the one of pykeepass, 6 times faster: old vaults ask for millions of rounds.

    CBC mode encrypts the last result again for each block, so there is no loop in Python.
    """
    result = b""
    for block in (password_key[:16], password_key[16:]):
        cipher = AES.new(key, AES.MODE_CBC, iv=block)
        for start in range(0, rounds, 4096):
            block = cipher.encrypt(ZEROS[: 16 * (rounds - start)])[-16:]
        result += block
    return hashlib.sha256(result).digest()


def use_fast_aes_kdf() -> None:
    kdbx3.aes_kdf = kdbx4.aes_kdf = aes_kdf
