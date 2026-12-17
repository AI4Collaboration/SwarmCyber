"""Turnkey CLI entrypoint for SwarmCyber experiment suites (any OpenAI-compatible API)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from swarmcyber.battle.batch import main

if __name__ == "__main__":
    main()
