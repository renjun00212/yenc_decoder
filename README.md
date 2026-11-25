# yenc_decoder

Decodes the yEnc binary-to-text encoding used on Usenet, handling the escape byte, line offsets, and optional per-part CRC checks.

```python
from yenc_decoder import decode, CRCMismatch

# The encoded body of a yEnc part, as bytes (headers stripped).
encoded = b"\x6a\x6b\x6c\x6d\x6e"
payload = decode(encoded)
print(payload)  # b'hello'

# With a CRC check:
import binascii
crc = binascii.crc32(payload) & 0xFFFFFFFF
decode(encoded, expected_crc=crc)
```

## Why this exists

yEnc is a simple encoding: every byte is shifted by 42, and the escape byte
`0x2E` (`.`) marks a byte that would otherwise collide with line endings or the
escape byte itself.  A decoder is small, but the details matter: escaped bytes
are shifted by 64 rather than 42, CR and LF are stripped, and the CRC covers the
decoded payload, not the encoded stream.

This library deliberately does not parse `=ybegin`, `=ypart`, or `=yend`
headers.  Those headers vary between encoders, and a decoder that guesses at
them is harder to test than one that does not.  The trade-off is that callers
must split the stream themselves and pass only the encoded body.  That keeps the
library focused on the part that is actually well-defined.

## The awkward edge

A trailing escape byte at the end of the input is an error, not a silent drop.
If you feed the decoder a truncated stream, it raises `DecodeError` rather than
returning a short payload.  The same applies to a CRC mismatch: it raises
`CRCMismatch`, which is a subclass of `DecodeError`.

## API

- `decode(data, expected_crc=None) -> bytes` — decode a yEnc body.  `data` may
  be `bytes` or `bytearray`.  If `expected_crc` is given it must be the CRC-32
  of the decoded payload; a mismatch raises `CRCMismatch`.
- `DecodeError` — raised for malformed input.
- `CRCMismatch` — raised when the CRC does not match.  It has `expected` and
  `actual` attributes.
