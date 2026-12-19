from pykeepass import create_database
from pykeepass.pykeepass import PyKeePass

from ..domain.vault_entities import CreateVault, UnlockVault, Vault
from features.groups import GroupOperations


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
    def unlock_vault(vault: UnlockVault) -> Vault:
         kp = PyKeePass(filename=vault.path, password=vault.password)
         root_group = GroupOperations.get_root_group(kp);

         opened_vault = Vault(
             name = kp.database_name,
             path = kp.filename,
             encryption = kp.encryption_algorithm,
             root = root_group
         )

         return opened_vault;
