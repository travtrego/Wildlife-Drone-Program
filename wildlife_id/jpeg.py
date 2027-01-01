"""Remove metadata from JPEG files without decoding them (standard library only).

Every APPn segment (EXIF, XMP, ICC, JFIF thumbnails) and comment is dropped, as is
anything after the end-of-image marker. The Adobe APP14 segment is kept because it
affects how colours decode. Pixels are not re-encoded, so a photo that relies on an
EXIF orientation tag would come out rotated; such photos are rejected instead.
"""


class JpegError(ValueError):
    """The bytes are not a complete JPEG that can be stripped safely."""


def _exif_orientation(payload: bytes) -> int:
    tiff = payload[6:]
    order = {b"II": "little", b"MM": "big"}.get(tiff[:2])
    if order is None:
        raise JpegError("unreadable EXIF header")
    start = int.from_bytes(tiff[4:8], order)
    count = int.from_bytes(tiff[start : start + 2], order)
    for index in range(count):
        entry = tiff[start + 2 + 12 * index : start + 14 + 12 * index]
        if len(entry) < 12:
            raise JpegError("truncated EXIF")
        if int.from_bytes(entry[:2], order) == 0x0112:
            return int.from_bytes(entry[8:10], order)
    return 1


def strip_metadata(data: bytes) -> bytes:
    """Return `data` without metadata, or raise JpegError."""
    if data[:2] != b"\xff\xd8":
        raise JpegError("not a JPEG")
    out = bytearray(data[:2])
    position = 2
    has_scan = False
    while position + 1 < len(data):
        if data[position] != 0xFF:
            raise JpegError("expected a marker")
        marker = data[position + 1]
        if marker == 0xFF:  # fill byte
            position += 1
            continue
        if marker == 0xD9:
            if not has_scan:
                raise JpegError("no image data")
            return bytes(out + b"\xff\xd9")
        length = int.from_bytes(data[position + 2 : position + 4], "big")
        end = position + 2 + length
        if length < 2 or end > len(data):
            raise JpegError("truncated segment")
        payload = data[position + 4 : end]
        if marker == 0xE1 and payload.startswith(b"Exif\x00\x00"):
            if _exif_orientation(payload) not in (0, 1):
                raise JpegError("rotated by EXIF orientation")
        adobe = marker == 0xEE and payload.startswith(b"Adobe") and len(payload) == 12
        if adobe or not (0xE0 <= marker <= 0xEF or marker == 0xFE):
            out += data[position:end]
        position = end
        if marker == 0xDA:  # entropy-coded data runs until the next real marker
            has_scan = True
            while True:
                position = data.find(b"\xff", position)
                if position < 0 or position + 1 >= len(data):
                    raise JpegError("truncated image data")
                following = data[position + 1]
                if following != 0x00 and not 0xD0 <= following <= 0xD7:
                    break
                position += 2
            out += data[end:position]
    raise JpegError("no end-of-image marker")
