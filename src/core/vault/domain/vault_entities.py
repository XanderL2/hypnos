from enum import Enum
from pathlib import Path

class ENCRYPTION(Enum):
        CHA_CHA_20 = "chacha20"
        AES_256 = "aes256"

class Vault:

    def __init__(
        self, 
        path: Path, 
        name: str, 
        password: str,
        encryption: ENCRYPTION 
    ) -> None:

        self.path = path
        self.name= name 
        self.password = password  
        self.encryption = encryption  


