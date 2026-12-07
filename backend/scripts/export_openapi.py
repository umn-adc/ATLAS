"""Write the API's OpenAPI spec to frontend/openapi.json.

Run from backend/ whenever a route or schema changes:

    uv run python -m scripts.export_openapi

Then regenerate the frontend types with `bun run gen:api` from frontend/.
"""

import json
from pathlib import Path

from app.main import app

OUTPUT = Path(__file__).resolve().parents[2] / "frontend" / "openapi.json"


def main() -> None:
    OUTPUT.write_text(json.dumps(app.openapi(), indent=2) + "\n")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
