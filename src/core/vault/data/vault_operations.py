import hashlib
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from typing import Any

from pykeepass import create_database
from pykeepass.exceptions import CredentialsError
from pykeepass.pykeepass import PyKeePass

from features.groups import CreateGroup, GroupOperations
from shared.utils import save_file

from ..domain.vault_entities import (
    DEFAULT_GROUPS,
    CreateVault,
    Encryption,
    UnlockVault,
    Vault,
)
from ..domain.vault_errors import (
    DamagedVaultError,
    VaultChangedError,
    VaultPermissionError,
    WrongPasswordError,
)
from .vault_file import VaultFile
from .vault_session import VaultSession


class VaultOperations:
    """Creates, opens, saves and deletes vaults (.kdbx files). It works with the data only, no UI."""

    @classmethod
    def create_vault(cls, vault: CreateVault) -> None:
        if vault.encryption is Encryption.TWOFISH:
            raise ValueError("Twofish vaults can be opened, but not created")

        if vault.path.exists():
            raise FileExistsError("Vault already exists")

        # In memory: nothing is written until the vault is complete
        kp = create_database(filename=BytesIO(), password=vault.password)
        kp.database_name = vault.name
        headers = kp.kdbx.header.value.dynamic_header  # pyright: ignore[reportOptionalMemberAccess]
        headers.cipher_id.data = vault.encryption.value

        if vault.create_default_groups:
            cls.create_default_groups(kp)

        data = VaultFile.build(kp)
        try:
            vault.path.parent.mkdir(parents=True, exist_ok=True)
        except (
            FileExistsError
        ) as error:  # a file, or a link to a folder that is not there
            raise NotADirectoryError("the folder can't be used") from error

        if vault.path.exists():  # again: preparing the vault is slow
            raise FileExistsError("Vault already exists")
        save_file(vault.path, data)

    @classmethod
    def unlock_vault(cls, vault: UnlockVault) -> VaultSession:
        try:
            data = Path(vault.path).read_bytes()
            kp = VaultFile.read(data, vault.password)
            opened_vault = Vault(
                name=kp.tree.findtext("Meta/DatabaseName") or "",
                path=Path(vault.path).absolute(),
                encryption=Encryption(kp.encryption_algorithm),
                root=GroupOperations.get_root_group(kp),
            )
        except CredentialsError as error:
            raise WrongPasswordError from error
        except PermissionError as error:
            raise VaultPermissionError from error
        except Exception as error:
            raise DamagedVaultError from error

        return VaultSession(opened_vault, kp, file_hash=cls._hash(data))

    @classmethod
    def save(cls, session: VaultSession) -> None:
        """Write the changes of `kp` in the file. Always use this, never `kp.save()`."""
        path = session.opened_vault.path
        data = VaultFile.build(session.kp)

        # Compare after `build`, which is slow: another program can save in the meantime
        if path.exists() and cls._hash(path.read_bytes()) != session.file_hash:
            raise VaultChangedError

        save_file(path, data)
        session.file_hash = cls._hash(data)

    @staticmethod
    def copy_vault(kp: PyKeePass) -> Any:
        """A copy of everything in `kp`, to use it later in `restore_vault`."""
        return deepcopy(kp.tree), list(VaultFile.attachments(kp))

    @staticmethod
    def restore_vault(old_copy: Any, kp: PyKeePass) -> None:
        """Leave `kp` as it was in the copy, for example because it could not be saved."""
        tree, attachments = old_copy
        kp.payload.xml = tree
        VaultFile.attachments(kp)[:] = attachments

    @staticmethod
    def _hash(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    @classmethod
    def refresh_session(cls, session: VaultSession) -> VaultSession:
        """The same session, with the groups and entries read again from `kp`."""
        root_group = GroupOperations.get_root_group(session.kp)
        opened_vault = replace(session.opened_vault, root=root_group)

        return replace(session, opened_vault=opened_vault)

    @classmethod
    def create_default_groups(cls, kp: PyKeePass) -> None:
        root_group = GroupOperations.get_root_group(kp)

        for group_name in DEFAULT_GROUPS:
            new_group_data = CreateGroup(name=group_name, parent_group=root_group)

            GroupOperations.create_new_group(new_group_data, kp)
