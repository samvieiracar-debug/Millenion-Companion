"""Host-only configuration and account controls for the deck assistant."""

import json
from typing import Annotated, Literal

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StringConstraints
from starlette.concurrency import run_in_threadpool

from deck_ai_providers import ProviderError
from program_logs import log_event


PREFIX = "/api/deck-ai"
NO_STORE = {"Cache-Control": "no-store"}
Provider = Literal["none", "nvidia", "openai", "ollama", "chatgpt", "gemini", "anthropic"]
ModelName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=180)]
Credential = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4096)]
Account = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class ProviderPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    provider: Provider | None = None
    model: ModelName | None = None
    api_key: Credential | None = None
    remove_api_key: bool | None = None
    allow_paired: bool | None = None
    account_id: Account | None = None


class OAuthStart(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    account_id: Account | None = None
    new_account: bool = False


class ModelCatalogRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    provider: Provider
    api_key: Credential | None = None
    account_id: Account | None = None


def fail(status, code, message):
    raise HTTPException(status, detail={"code": code, "message": message}, headers=NO_STORE)


def _host(request, access):
    if not getattr(request.state, "is_local", False) or not access.same_origin(request):
        fail(403, "host_required", "Configure a IA no computador do Companion.")


async def _parse(request, schema, *, empty=False):
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > 12_288:
            fail(413, "settings_too_large", "As configurações excedem o tamanho permitido.")
        raw.extend(chunk)
    if empty and not raw:
        return schema()
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        fail(415, "json_required", "Envie as configurações como JSON.")
    # O retorno padrão do FastAPI inclui o valor recusado nos erros de validação.
    # Aqui as entradas podem conter uma credencial.
    try:
        return schema.model_validate(json.loads(raw))
    except (ValueError, RecursionError):
        fail(422, "invalid_settings", "Confira os campos das configurações do assistente.")


def _reply(payload):
    return JSONResponse(payload, headers=NO_STORE)


def _provider_error(error):
    code = error.code
    status = {
        "invalid_settings": 422,
        "invalid_model": 422,
        "invalid_provider": 422,
        "unknown_account": 404,
        "not_configured": 409,
        "provider_not_configured": 409,
        "account_missing": 409,
        "permission_required": 409,
        "sign_in_required": 409,
        "storage_busy": 503,
        "storage_unavailable": 503,
        "callback_unavailable": 503,
        "rate_limited": 429,
        "rate_limit": 429,
        "subscription_sharing_usage_limit_exceeded": 429,
        "timeout": 504,
    }.get(code, 502)
    fail(status, code, error.message)


def register_deck_ai_provider_routes(app, access, providers):
    @app.get(PREFIX + "/settings")
    def settings(request: Request):
        _host(request, access)
        try:
            return _reply(providers.settings())
        except ProviderError as error:
            _provider_error(error)

    @app.put(PREFIX + "/settings")
    async def configure(request: Request):
        _host(request, access)
        patch = await _parse(request, ProviderPatch)
        try:
            return _reply(await run_in_threadpool(providers.configure, patch.model_dump(exclude_none=True)))
        except ProviderError as error:
            _provider_error(error)

    @app.post(PREFIX + "/providers/test")
    async def test(request: Request):
        _host(request, access)
        patch = await _parse(request, ProviderPatch, empty=True)
        try:
            return _reply(await providers.test(patch.model_dump(exclude_none=True)))
        except ProviderError as error:
            log_event("warning", "deck_ai", "provider_test_failed", "Falha no teste de provedor do Toth.",
                      source=patch.provider, code=error.code, status=getattr(error, "status", None))
            _provider_error(error)

    @app.post(PREFIX + "/models")
    async def model_catalog(request: Request):
        _host(request, access)
        query = await _parse(request, ModelCatalogRequest)
        try:
            result = await run_in_threadpool(providers.model_catalog, query.provider, query.api_key, query.account_id)
            return _reply(result)
        except ProviderError as error:
            _provider_error(error)

    @app.post(PREFIX + "/auth/start")
    async def auth_start(request: Request):
        _host(request, access)
        action = await _parse(request, OAuthStart, empty=True)
        try:
            return _reply(await run_in_threadpool(providers.start_sign_in, action.account_id,
                                                   new_account=action.new_account))
        except ProviderError as error:
            _provider_error(error)

    @app.get(PREFIX + "/auth/status")
    def auth_status(request: Request):
        _host(request, access)
        try:
            return _reply(providers.sign_in_status())
        except ProviderError as error:
            _provider_error(error)

    @app.post(PREFIX + "/auth/logout")
    def auth_logout(request: Request):
        _host(request, access)
        try:
            return _reply(providers.sign_out())
        except ProviderError as error:
            _provider_error(error)
