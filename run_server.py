from __future__ import annotations

import uvicorn

from src.clash_subconverter.config import load_config


if __name__ == "__main__":
    cfg = load_config()
    uvicorn.run(
        "src.clash_subconverter.app:app",
        host=cfg.server.host,
        port=cfg.server.port,
        reload=False,
    )
