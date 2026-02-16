from pydantic import BaseModel


class Response_structure(BaseModel):
    additive_checksum: int  # The additive checksum result (sum mod 256)
    xor_checksum: int  # The XOR checksum result
    fletcher_a: int  # The 'a' component of Fletcher checksum
    fletcher_b: int  # The 'b' component of Fletcher checksum
