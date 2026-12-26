import errno
import re


class ConversionError(Exception):
    """O problemă pe care interfața știe să o explice, în limba aleasă.

    `code` este cheia textului din frontend/src/i18n.ts, iar `params` valorile din el.
    """

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params

    def as_dict(self) -> dict:
        return {"code": self.code, "params": self.params}


class Cancelled(Exception):
    """Utilizatorul a oprit conversia."""


_DISK_FULL = re.compile(r"No space left|not enough space|os error (28|112)\b", re.IGNORECASE)
_DISK_FULL_CODES = {errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)}
_READ_ONLY = re.compile(r"Read-only file system|Permission denied|os error (5|13|19|30)\b", re.IGNORECASE)


def storage_problem(error: Exception | str) -> ConversionError | None:
    """Recunoaște un disc plin sau blocat la scriere, oricum ar fi anunțat."""
    number = getattr(error, "errno", None)
    if number in _DISK_FULL_CODES or _DISK_FULL.search(str(error)):
        return ConversionError("disk_full")
    if number in (errno.EACCES, errno.EPERM, errno.EROFS) or _READ_ONLY.search(str(error)):
        return ConversionError("permission")
    return None
