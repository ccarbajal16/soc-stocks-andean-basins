"""Command line entry point: python -m socs {prepare,ml}."""
import sys

from .modeling import main as ml
from .prepare import main as prepare

if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    args = sys.argv[2:]
    if command == "prepare":
        raise SystemExit(prepare(args))
    if command == "ml":
        raise SystemExit(ml(args))
    print("usage: python -m socs {prepare,ml} [options]; use subcommand --help", file=sys.stderr)
    raise SystemExit(2)
