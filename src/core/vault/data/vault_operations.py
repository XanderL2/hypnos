from pykeepass import create_database
from pykeepass.pykeepass import PyKeePass

from ..domain.vault_entities import CreateVault, UnlockVault


class VaultOperations:
    """Creates, opens, saves and deletes vaults (.kdbx files). It works with the data only, no UI."""

    @staticmethod
    def create_vault(vault: CreateVault) -> None:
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

        kp.save()

    @staticmethod
    def unlock_vault(vault: UnlockVault) -> PyKeePass:
         kp = PyKeePass(filename=vault.path, password=vault.password)
         return kp
