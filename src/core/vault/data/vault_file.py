import base64
import hashlib
from io import BytesIO
from typing import Any

from lxml.etree import fromstring, tostring
from pykeepass.kdbx_parsing import KDBX
from pykeepass.kdbx_parsing.common import rotate_seeds
from pykeepass.pykeepass import PyKeePass

from ..domain.vault_errors import DamagedVaultError, VaultSaveError
from .aes_key import use_fast_aes_kdf

use_fast_aes_kdf()

# With more than this, a vault would need minutes to open
MAX_ARGON2_MEMORY = 4 * 1024**3  # 4 GB
MAX_ARGON2_WORK = 64 * 1024**3  # its memory, once for each round
MAX_AES_ROUNDS = 200_000_000


class VaultFile:
    """The bytes of a .kdbx file: the checks that pykeepass doesn't do."""

    @classmethod
    def read(cls, data: bytes, password: str) -> PyKeePass:
        cls._check_key_settings(data)
        kp = PyKeePass(BytesIO(data), password=password)
        cls._check_header_hash(data, kp)
        return kp

    @staticmethod
    def attachments(kp: PyKeePass) -> list[Any]:
        """The attached files. KDBX 4 has them outside `kp.tree`; in older vaults it is empty."""
        return kp.payload.inner_header.binary if kp.version >= (4, 0) else []

    @classmethod
    def build(cls, kp: PyKeePass) -> bytes:
        """The bytes to save. Any problem is a `VaultSaveError`.

        An error that nobody expects would close the app, and its report shows passwords.
        """
        try:
            return cls._build(kp)
        except Exception as error:
            raise VaultSaveError("the vault could not be prepared") from error

    @classmethod
    def _build(cls, kp: PyKeePass) -> bytes:
        fromstring(tostring(kp.tree))  # fails if it could not be opened again

        header_hash = cls._header_hash_element(kp)
        if header_hash is None:
            file = BytesIO()
            kp.save(file)
            return file.getvalue()

        # Like `kp.save`, but the hash of the new header has to be written before
        rotate_seeds(kp.kdbx)
        header = KDBX.header.build({"value": kp.kdbx.header.value})  # pyright: ignore[reportOptionalMemberAccess]
        header_hash.text = cls._hash_of_header(header)
        return KDBX.build(
            kp.kdbx,
            password=kp.password,
            keyfile=kp.keyfile,
            transformed_key=None,
            decrypt=True,
        )

    @staticmethod
    def _check_key_settings(data: bytes) -> None:
        """A damaged file can ask for so many rounds that the app would never finish."""
        header = KDBX.header.parse(data).value
        settings = header.dynamic_header

        if header.major_version < 4:
            argon2_rounds, memory = 0, 0
            aes_rounds = settings.transform_rounds.data
        else:
            values = settings.kdf_parameters.data.dict
            argon2_rounds = values["I"].value if "I" in values else 0
            memory = values["M"].value if "M" in values else 0
            aes_rounds = values["R"].value if "R" in values else 0

        if (
            memory > MAX_ARGON2_MEMORY
            or argon2_rounds * memory > MAX_ARGON2_WORK
            or aes_rounds > MAX_AES_ROUNDS
        ):
            raise DamagedVaultError

    @classmethod
    def _check_header_hash(cls, data: bytes, kp: PyKeePass) -> None:
        """KDBX 3.1 only: if the header is damaged, the passwords would be wrong."""
        header_hash = cls._header_hash_element(kp)
        if header_hash is not None and header_hash.text != cls._hash_of_header(data):
            raise DamagedVaultError

    @staticmethod
    def _header_hash_element(kp: PyKeePass):
        """Where KDBX 3.1 keeps the hash of the header. KDBX 4 doesn't use it."""
        return kp.tree.find("Meta/HeaderHash") if kp.version < (4, 0) else None

    @staticmethod
    def _hash_of_header(data: bytes) -> str:
        header = KDBX.header.parse(data).data
        return base64.b64encode(hashlib.sha256(header).digest()).decode()
