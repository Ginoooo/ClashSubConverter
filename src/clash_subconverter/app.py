from __future__ import annotations

import logging
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import PlainTextResponse

from .config import load_config
from .service import SubscriptionService


def create_app() -> FastAPI:
    config = load_config()
    service = SubscriptionService(config)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    app = FastAPI(title="Clash SubConverter Lite", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, object]:
        return service.health()

    @app.get("/sub", response_class=PlainTextResponse)
    def sub(
        target: Annotated[str, Query(description="Only clash is supported")],
        url: Annotated[str | None, Query(description="Source subscription URL")] = None,
        list: Annotated[str | None, Query(alias="list")] = None,
        insert: Annotated[str | None, Query(alias="insert")] = None,
    ) -> PlainTextResponse:
        del list, insert

        if target.lower() != "clash":
            raise HTTPException(status_code=400, detail="Only target=clash is supported")

        source_url = url or config.subscription.default_url
        if not source_url:
            raise HTTPException(status_code=400, detail="Missing source url and default_url is not configured")

        try:
            result = service.convert(source_url)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"convert failed: {type(exc).__name__}: {exc}") from exc

        headers = {
            "X-Subconverter-Node-Count": str(result.nodes),
            "X-Subconverter-Source": result.source_url_masked,
            "X-Subconverter-Used-Fallback": str(result.used_fallback).lower(),
        }
        if result.warnings:
            headers["X-Subconverter-Warnings"] = " | ".join(result.warnings)[:1024]

        return PlainTextResponse(
            content=result.yaml_text,
            media_type="text/yaml; charset=utf-8",
            headers=headers,
        )

    return app


app = create_app()
