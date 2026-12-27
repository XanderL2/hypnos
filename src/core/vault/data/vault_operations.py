from dataclasses import replace
from pathlib import Path

from construct import ConstructError
from pykeepass import create_database
from pykeepass.exceptions import (
    CredentialsError,
    HeaderChecksumError,
    PayloadChecksumError,
)
from pykeepass.pykeepass import PyKeePass

from features.groups import CreateGroup, GroupOperations

from ..domain.vault_entities import (
    DEFAULT_GROUPS,
    ENCRYPTION,
    CreateVault,
    UnlockVault,
    Vault,
)
from ..domain.vault_errors import (
    DamagedVaultError,
    VaultPermissionError,
    WrongPasswordError,
)
from .vault_session import VaultSession


class VaultOperations:
    """Creates, opens, saves and deletes vaults (.kdbx files). It works with the data only, no UI."""

    @classmethod
    def create_vault(cls, vault: CreateVault) -> None:
        if vault.encryption is ENCRYPTION.TWOFISH:
            raise ValueError("Twofish vaults can be opened, but not created")

        if vault.path.exists():
            raise FileExistsError("Vault already exists")

        vault.path.parent.mkdir(parents=True, exist_ok=True)

        kp = create_database(
            filename=str(vault.path.absolute()),
            password=vault.password,
        )
        kp.database_name = vault.name
        headers = kp.kdbx.header.value.dynamic_header  # pyright: ignore[reportOptionalMemberAccess]
        headers.cipher_id.data = vault.encryption.value

        if vault.create_default_groups:
            cls.create_default_groups(kp)

        kp.save()

    @classmethod
    def unlock_vault(cls, vault: UnlockVault) -> VaultSession:
        try:
            kp = PyKeePass(filename=vault.path, password=vault.password)
        except CredentialsError as error:
            raise WrongPasswordError from error
        except PermissionError as error:
            raise VaultPermissionError from error
        except (
            HeaderChecksumError,
            PayloadChecksumError,
            ConstructError,
            OSError,
        ) as error:
            raise DamagedVaultError from error

        root_group = GroupOperations.get_root_group(kp)

        opened_vault = Vault(
            name=kp.database_name,
            path=Path(vault.path),
            encryption=ENCRYPTION(kp.encryption_algorithm),
            root=root_group,
        )

        return VaultSession(opened_vault, kp)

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
