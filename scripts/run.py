"""Turnkey CLI entrypoint for all SwarmCyber v2.0.0 experiment suites (any OpenAI-compatible API)."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from swarmcyber.battle.batch import main

if __name__ == "__main__":
    main()
