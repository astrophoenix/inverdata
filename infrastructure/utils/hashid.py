from hashids import Hashids

# Puedes usar un SALT seguro y guardarlo en tus settings
from django.conf import settings

hashids = Hashids(
    salt=getattr(settings, 'HASHID_SALT'),
    min_length=16  # Para que los hashes no sean muy cortos
)

def encode_id(id: int) -> str:
    return hashids.encode(id)

def decode_id(hashid: str) -> int:
    decoded = hashids.decode(hashid)
    return decoded[0] if decoded else None