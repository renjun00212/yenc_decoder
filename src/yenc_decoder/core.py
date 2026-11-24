import binascii


class DecodeError(Exception):
    """Raised when the yEnc stream is malformed."""


class CRCMismatch(DecodeError):
    """Raised when the per-part CRC does not match the decoded data."""

    def __init__(self, expected, actual):
        super().__init__(
            "CRC mismatch: expected 0x%08x, got 0x%08x" % (expected, actual)
        )
        self.expected = expected
        self.actual = actual


# yEnc reserves 0x2E ('.') as the escape byte and 0x0A/0x0D as line endings.
# A byte is escaped by prefixing it with the escape byte and adding 64 modulo 256.
_ESCAPE = 0x2E
_CR = 0x0D
_LF = 0x0A


def decode(data, expected_crc=None):
    """Decode a yEnc-encoded byte string.

    ``data`` may be ``bytes`` or ``bytearray``.  The function returns the
    decoded binary payload as ``bytes``.

    The decoder walks the input one byte at a time.  It strips the escape
    prefix from escaped bytes, drops CR/LF line terminators, and applies the
    yEnc offset of 42 to every remaining byte.  When ``expected_crc`` is
    provided it is compared against the CRC-32 of the decoded payload; a
    mismatch raises :class:`CRCMismatch`.

    This implementation deliberately does not parse ``=ybegin`` / ``=ypart``
    headers or ``=yend`` trailers.  Callers that need part metadata should
    split the stream themselves and pass only the encoded body.  That keeps
    the decoder small and avoids guessing at the many header variants seen in
    the wild.
    """
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")

    out = bytearray()
    escape = False
    for byte in data:
        if escape:
            # The escaped byte is the original value plus 64, modulo 256.
            out.append((byte - 64) & 0xFF)
            escape = False
            continue
        if byte == _ESCAPE:
            escape = True
            continue
        if byte == _CR or byte == _LF:
            continue
        out.append((byte - 42) & 0xFF)

    if escape:
        raise DecodeError("trailing escape byte with no following byte")

    result = bytes(out)
    if expected_crc is not None:
        actual = binascii.crc32(result) & 0xFFFFFFFF
        if actual != expected_crc:
            raise CRCMismatch(expected_crc, actual)
    return result
