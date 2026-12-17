"""Run the account and Edge decoder failure path without contacting any service."""
import subprocess as sp
import tempfile
from pathlib import Path

core = Path(__file__).resolve().parents[1]


def test_silent_edge():
    with tempfile.TemporaryDirectory() as tmp:
        run_case(Path(tmp))


def run_case(tmp):
    binary=Path(tmp)/'reactor'
    sp.run(["gcc", "-std=c11", "-Wall", "-Wno-unused-function", "-O1", "-g",
            "-fsanitize=address,undefined", "-no-pie", "-fno-sanitize-recover=all",
            "-ffunction-sections", "-fdata-sections", "tests/test_edge_silent.c",
            "session.c", "control.c", "account.c", "io/player.c", "media.c", "protocol.c",
            "../doubao/src/text_match.c", "../doubao/src/json.c",
            "-Wl,--gc-sections", "-pthread", "-lm", "-o", binary], cwd=core, check=True)
    model=Path(tmp)/'model.sh'
    model.write_text("""#!/bin/sh
cat >/dev/null
echo x >>calls
printf '%s\\n' '{"delta":"好的，控制指令已受理。第二句话。第三句话。"}' '{"done":true}'
""")
    dec=Path(tmp)/'dec'
    dec.write_text('#!/bin/sh\ncat >/dev/null\nsleep 0.05\nexit 35\n')
    dec.chmod(0o700)
    sp.run([binary,model,dec],cwd=tmp,check=True)
    assert (Path(tmp)/'calls').read_text()=='x\nx\n'


if __name__ == "__main__":
    test_silent_edge()
