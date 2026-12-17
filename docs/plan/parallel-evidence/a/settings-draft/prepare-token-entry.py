"""Extract the reviewed ORIGINAL modal verbatim; no candidate code injection."""
import hashlib
from pathlib import Path

INDEX_PIN = "79219b4baee7283cef66db680196e0939135c525b4dfe47c7bc8050280831439"

def prepare(source, destination):
    source,destination=Path(source),Path(destination)
    raw=source.read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(raw).hexdigest()!=INDEX_PIN:
        raise ValueError("original index drift")
    if not destination.is_relative_to('/tmp') or destination.exists() or destination.is_symlink():
        raise ValueError("new private TMP output required")
    text=raw.decode()
    block=text[text.index('  let tokenEntry = null;'):text.index('  /* ---------- End script extension modal ---------- */')]
    destination.write_text(block+
        '\nglobalThis.originalEntry={open:openExtension,execute:extensionExecute,close:closeExtension,'
        'inputs:extensionInputs,get mounted(){return tokenEntry;},get schema(){return extensionSchema;}};\n')
    return dict(original_modal=hashlib.sha256(block.encode()).hexdigest(),
                mounted_modal=hashlib.sha256(destination.read_bytes()).hexdigest(),verbatim=True)
