"""Checks on what a reporter's browser sends. The Worker accepts nothing else."""

import io
import re
import struct
import zipfile

EMAIL_RE = re.compile(r"[^\s@<>,;:\"'()\[\]\\]{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
PASSWORD_RE = re.compile(r"[0-9a-f]{48}")
# Entry names are readable without the password, so the browser numbers the screenshots.
ENTRY_RE = re.compile(r"screenshots/[0-9]{1,3}\.(png|jpg|gif|webp|avif|bmp|heic)")

_AES_METHOD = 99
_AES_EXTRA = 0x9901
_AES_256 = 3
_ENCRYPTED = 0x1
_LOCAL_HEADER = struct.Struct("<4s5H3I2H")
_DESCRIPTOR_SIZES = (0, 12, 16, 20, 24)


def valid_email(value) -> bool:
    return isinstance(value, str) and len(value) <= 254 and bool(EMAIL_RE.fullmatch(value))


def valid_password(value) -> bool:
    """True for a password made by the submit page: 24 random bytes in hex."""
    return isinstance(value, str) and bool(PASSWORD_RE.fullmatch(value))


def recipient_allowed(email: str, allowlist: str) -> bool:
    """``allowlist`` holds comma-separated addresses and ``@domain`` entries; empty allows everyone."""
    allowed = {item.strip().lower() for item in allowlist.split(",") if item.strip()}
    email = email.lower()
    return not allowed or email in allowed or "@" + email.rsplit("@", 1)[1] in allowed


def _aes_strength(extra: bytes):
    while len(extra) >= 4:
        kind, size = struct.unpack_from("<2H", extra)
        if kind == _AES_EXTRA and size >= 7:
            return extra[8]
        extra = extra[4 + size:]
    return None


def zip_problem(data: bytes, max_screenshots: int):
    """Why ``data`` is not an encrypted report archive from the submit page, or ``None``."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
        entries = sorted(archive.infolist(), key=lambda entry: entry.header_offset)
        if archive.comment:
            return "the archive must not have a comment"
        names = [entry.filename for entry in entries]
        if "report.json" not in names or len(set(names)) != len(names):
            return "the archive must hold one report.json"
        if len(names) - 1 > max_screenshots:
            return f"too many screenshots (at most {max_screenshots})"

        position = 0
        for entry in entries:
            if entry.filename != "report.json" and not ENTRY_RE.fullmatch(entry.filename):
                return "the archive holds an unexpected file"
            if entry.comment or not entry.flag_bits & _ENCRYPTED or entry.compress_type != _AES_METHOD:
                return "every file in the archive must be encrypted with AES-256"
            if _aes_strength(entry.extra) != _AES_256:
                return "every file in the archive must be encrypted with AES-256"
            # The local header must agree, and nothing may sit between the files.
            header = _LOCAL_HEADER.unpack_from(data, entry.header_offset)
            name_start = entry.header_offset + _LOCAL_HEADER.size
            name = data[name_start:name_start + header[9]]
            if (
                entry.header_offset - position not in _DESCRIPTOR_SIZES
                or (position == 0 and entry.header_offset != 0)
                or header[0] != b"PK\x03\x04"
                or not header[2] & _ENCRYPTED
                or header[3] != _AES_METHOD
                or name != entry.filename.encode()
            ):
                return "the archive is malformed"
            position = name_start + header[9] + header[10] + entry.compress_size
        if archive.start_dir - position not in _DESCRIPTOR_SIZES:
            return "the archive is malformed"
    except (zipfile.BadZipFile, struct.error, ValueError, IndexError, NotImplementedError, UnicodeError):
        return "the attachment is not a valid ZIP archive"
    return None
