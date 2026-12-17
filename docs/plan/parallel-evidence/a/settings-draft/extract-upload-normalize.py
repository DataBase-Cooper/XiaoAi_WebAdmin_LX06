"""Pin and extract the original upload CR stripping function, without edits."""
import hashlib
from pathlib import Path
import re

WEB_SHA = "be37851e14a786aad9fec28bf68b33b421c751a49f8cd0d269bd468a5b5b8a0c"


def extract(source, destination):
    raw = Path(source).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != WEB_SHA:
        raise ValueError("review webd drift before normalization extraction")
    destination = Path(destination)
    if not str(destination.resolve()).startswith("/tmp/") or destination.exists():
        raise ValueError("new private TMP output required")
    text = raw.decode()
    start = text.index("static unsigned char *app_upload_crstrip(")
    end = re.search(r"(?m)^}", text[start:])
    if end is None:
        raise ValueError("normalization boundary missing")
    function = text[start:start + end.end()]
    destination.write_text(
        '#ifndef LX06_REV11_UPLOAD_FIXTURE\n#error "upload normalization is fixture-only"\n#endif\n'
        + function + "\n", encoding="utf-8")
    return hashlib.sha256(function.encode()).hexdigest()
