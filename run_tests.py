import os
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values


if __name__ == "__main__":
    if not os.getenv("TEST_DATABASE_URL"):
        env_path = Path(__file__).resolve().with_name(".env")
        url = dotenv_values(env_path, interpolate=False).get("TEST_DATABASE_URL")
        if url:
            os.environ["TEST_DATABASE_URL"] = url

    raise SystemExit(pytest.main(sys.argv[1:]))
