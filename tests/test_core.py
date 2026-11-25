import unittest

from yenc_decoder import decode, DecodeError, CRCMismatch


class DecodeTests(unittest.TestCase):
    def test_plain_bytes(self):
        # 'hello' encodes to each byte + 42.
        encoded = bytes((ord(c) + 42) & 0xFF for c in "hello")
        self.assertEqual(decode(encoded), b"hello")

    def test_escape_byte(self):
        # A literal '.' (0x2E) in the payload must be escaped.  The escaped
        # form is 0x2E followed by (0x2E + 64) & 0xFF == 0x6E.
        payload = b"."
        encoded = bytes([0x2E, (0x2E + 64) & 0xFF])
        self.assertEqual(decode(encoded), payload)

    def test_escape_byte_round_trip(self):
        # Build a payload that contains the escape byte, CR, LF, and a byte
        # that would otherwise be interpreted as a line ending.
        payload = b"a.b\r\n"
        encoded = bytearray()
        for b in payload:
            value = (b + 42) & 0xFF
            if value in (0x2E, 0x0D, 0x0A):
                encoded.append(0x2E)
                encoded.append((value + 64) & 0xFF)
            else:
                encoded.append(value)
        self.assertEqual(decode(bytes(encoded)), payload)

    def test_line_endings_stripped(self):
        # The encoded bytes for 'hi' are 0x92 0x93; CRLF between them is
        # stripped, then 'jk' encodes to 0x94 0x95.
        encoded = b"\x92\x93\x0d\x0a\x94\x95"
        self.assertEqual(decode(encoded), b"hi" + b"jk")

    def test_crc_match(self):
        import binascii

        payload = b"some binary \x00\x01\x02 data"
        encoded = bytes((b + 42) & 0xFF for b in payload)
        crc = binascii.crc32(payload) & 0xFFFFFFFF
        self.assertEqual(decode(encoded, expected_crc=crc), payload)

    def test_crc_mismatch(self):
        payload = b"data"
        encoded = bytes((b + 42) & 0xFF for b in payload)
        with self.assertRaises(CRCMismatch) as ctx:
            decode(encoded, expected_crc=0)
        self.assertEqual(ctx.exception.expected, 0)
        self.assertNotEqual(ctx.exception.actual, 0)

    def test_trailing_escape(self):
        with self.assertRaises(DecodeError):
            decode(b"\x2e")

    def test_type_error(self):
        with self.assertRaises(TypeError):
            decode("not bytes")

    def test_empty_input(self):
        self.assertEqual(decode(b""), b"")

    def test_bytearray_input(self):
        # 'hi' encodes to 0x92 0x93.
        self.assertEqual(decode(bytearray(b"\x92\x93")), b"hi")


if __name__ == "__main__":
    unittest.main()
