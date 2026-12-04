"""Local Deck Studio model settings, provider transports and ChatGPT sign-in."""

from __future__ import annotations

import asyncio
import base64
import ctypes
import hashlib
import hmac
import http.client
import json
import os
import re
import secrets
import struct
import tempfile
import threading
import time
import uuid
from contextlib import contextmanager
from ctypes import wintypes
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from program_logs import log_event


AUTH_ORIGIN = "https://auth.openai.com"
OPENAI_API = "https://api.openai.com/v1"
DISCOVERY_URL = f"{AUTH_ORIGIN}/.well-known/openid-configuration"
AUTHORIZE_URL = f"{AUTH_ORIGIN}/api/accounts/authorize"
TOKEN_URL = f"{AUTH_ORIGIN}/api/accounts/oauth/token"
CALLBACK_PATH = "/auth/callback"
DYNAMIC_CLIENT = "dynamic_agent_client"
PLAN_SCOPE = "chatgpt.tokens.use.direct"
SCOPES = f"openid profile email offline_access resource.invoke {PLAN_SCOPE}"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9./_:@+~-]{0,179}")
CLIENT_ID = re.compile(r"[A-Za-z0-9_-]{1,200}")

PROVIDERS = {
    "none": ("Desativado", "", "none"),
    "nvidia": ("NVIDIA Build", "nvidia/nemotron-3.5-lightning-30b-a3b", "api_key"),
    "openai": ("OpenAI Platform", "gpt-6.1-terra", "api_key"),
    "chatgpt": ("ChatGPT", "", "oauth"),
    "ollama": ("Ollama local", "qwen3:4b", "local"),
    "gemini": ("Google Gemini", "gemini-4-hydrogen", "api_key"),
    "anthropic": ("Anthropic Claude", "claude-haiku-5-5", "api_key"),
}
CHAT_COMPLETIONS_URLS = {
    "nvidia": "https://integrate.api.nvidia.com/v1/chat/completions",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
}
BILLING_URLS = {
    "nvidia": "https://docs.api.nvidia.com/nim/docs/product",
    "openai": "https://developers.openai.com/api/docs/pricing",
    "chatgpt": "https://developers.openai.com/siwc/token-sharing-open-source",
    "gemini": "https://ai.google.dev/gemini-api/docs/pricing",
    "anthropic": "https://platform.claude.com/docs/en/about-claude/pricing",
}
# The Gemini model endpoint does not report free-tier eligibility.
# These exact IDs are identified in Google's public pricing catalog.
GEMINI_BILLING = {
    "gemini-4-argon": "paid",
    "gemini-4-carbon": "paid",
    "gemini-4-neon": "paid",
    "gemini-4-hydrogen": "tiered",
    "gemini-3.5-flash-lite": "tiered",
}
NON_CHAT_MODEL = re.compile(
    r"(?:^|[-_/])(?:embed(?:qa|dings?)?|rerank(?:er)?|moderation|asr|tts|transcribe|realtime|"
    r"diffusion|whisper|image|guard(?:rails)?|nemoguard|safety|instruct-legacy|"
    r"pii|detector|calibration|nvclip|riva-translate)(?:[-_/]|$)"
)
PLAN_ERRORS = {
    "subscription_sharing_usage_limit_exceeded": "O limite de uso do plano ChatGPT foi atingido.",
    "subscription_sharing_usage_unavailable": "O uso pelo plano ChatGPT está indisponível para esta conta.",
    "subscription_sharing_unsupported_capability": "O plano ChatGPT não oferece este recurso para o modelo selecionado.",
    "subscription_sharing_user_not_eligible": "A conta ou o espaço de trabalho não pode usar este plano pelo aplicativo.",
    "subscription_sharing_invalid_user": "O ChatGPT não aceitou a sessão desta conta.",
    "subscription_sharing_user_unavailable": "As informações da conta ChatGPT estão temporariamente indisponíveis.",
    "subscription_sharing_route_not_supported": "O ChatGPT não disponibilizou a rota de inferência para esta conexão.",
    "chatpass_v2_scope_not_authorized": "Autorize o uso do plano ChatGPT para esta conexão.",
    "chatpass_v2_invalid_authorization_context": "O ChatGPT não aceitou a autorização desta conexão.",
}


class ProviderError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class _HTTPFailure(ProviderError):
    def __init__(self, status: int, upstream_code: str | None, parameter: str | None = None):
        self.status = status
        self.upstream_code = upstream_code
        self.format_rejected = status in (400, 422) and _output_format_rejected(upstream_code, parameter)
        self.tools_rejected = status in (400, 422, 501) and _tool_format_rejected(upstream_code, parameter)
        if upstream_code in PLAN_ERRORS:
            code, message = upstream_code, PLAN_ERRORS[upstream_code]
        elif status == 401:
            code, message = "unauthorized", "A credencial foi recusada. Revise a chave ou reconecte a conta."
        elif status == 403:
            code, message = "forbidden", "A conta não tem acesso ao provedor ou modelo selecionado."
        elif status == 404:
            code, message = "model_not_found", "O modelo não está disponível. Confira o identificador configurado."
        elif status == 429:
            code, message = "rate_limit", "O provedor atingiu o limite de uso. Tente novamente mais tarde."
        elif status >= 500:
            code, message = "provider_unavailable", "O provedor está temporariamente indisponível."
        else:
            code, message = "provider_rejected", f"O provedor recusou a solicitação (HTTP {status})."
        super().__init__(code, message)


def _bad_result():
    return ProviderError("invalid_response", "O provedor retornou uma resposta inválida ou vazia.")


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise _bad_result()
    return value


def _json_completion(value):
    value = _text(value).strip()
    fence = re.fullmatch(r"```(?:json)?\s*({.*})\s*```", value, re.IGNORECASE | re.DOTALL)
    return fence[1] if fence else value


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _error_fields(payload: dict) -> tuple[str | None, str | None]:
    error = payload.get("error")
    if isinstance(error, str):
        return error, None
    fields = error if isinstance(error, dict) else payload
    code, parameter = fields.get("code"), fields.get("param")
    details = payload.get("detail")
    if not parameter and isinstance(details, list):
        for item in details:
            location = item.get("loc") if isinstance(item, dict) else None
            if isinstance(location, list) and "response_format" in location:
                return "unsupported_parameter", "response_format"
    return code if isinstance(code, str) else None, parameter if isinstance(parameter, str) else None


def _output_format_rejected(code: str | None, parameter: str | None) -> bool:
    if code in ("invalid_json_schema", "unsupported_response_format"):
        return True
    if code not in (None, "invalid_request_error", "invalid_value", "unknown_parameter",
                    "unsupported_value", "unsupported_parameter", "subscription_sharing_unsupported_capability"):
        return False
    return bool(parameter and (parameter == "text" or parameter == "text.format" or parameter.startswith("text.format.")
                               or parameter == "response_format" or parameter.startswith("response_format.")))


def _tool_format_rejected(code, parameter):
    return bool(
        parameter and parameter.split(".", 1)[0] in ("tools", "tool_choice", "parallel_tool_calls")
        or code and any(word in code.casefold() for word in ("unsupported_tool", "does not support tools",
                                                            "tool calling is not supported"))
    )


class _StreamFormatRejected(ProviderError):
    def __init__(self):
        super().__init__("provider_rejected", "O ChatGPT recusou o formato estruturado da resposta.")


def _json_object(data: bytes | str) -> dict:
    try:
        result = json.loads(data)
    except (ValueError, UnicodeError):
        raise _bad_result() from None
    if not isinstance(result, dict):
        raise _bad_result()
    return result


def _output_text(response):
    parts = [part for item in response.get("output", []) if item.get("type") == "message"
             for part in item.get("content", [])]
    if any(part.get("type") == "refusal" for part in parts):
        raise ProviderError("provider_refused", "O modelo não aceitou o pedido. Reformule e envie novamente.")
    return "".join(part["text"] for part in parts if part.get("type") == "output_text")


def _response_failure(response, service):
    code, _ = _error_fields(response)
    if code in PLAN_ERRORS:
        return ProviderError(code, PLAN_ERRORS[code])
    if code == "rate_limit_exceeded":
        return ProviderError("rate_limit", "O provedor atingiu o limite de uso. Tente novamente mais tarde.")
    details = response.get("incomplete_details")
    if isinstance(details, dict):
        if details.get("reason") == "max_output_tokens":
            return ProviderError("provider_output_limit", "A resposta atingiu o limite de saída. Tente um pedido mais específico.")
        if details.get("reason") == "content_filter":
            return ProviderError("provider_refused", "O modelo não aceitou o pedido. Reformule e envie novamente.")
    return ProviderError("incomplete_response", f"{service} não concluiu a resposta.")


def _read_sse(response, deadline: float, *, native=False):
    chunks = {}
    finalized = {}
    data = []
    remaining = MAX_RESPONSE_BYTES
    while time.monotonic() < deadline:
        line = response.readline(remaining + 1)
        if not line:
            break
        remaining -= len(line)
        if remaining < 0:
            raise _bad_result()
        if line.startswith(b"data:"):
            data.append(line[5:].lstrip(b" ").rstrip(b"\r\n"))
            continue
        if line.strip() or not data:
            continue
        event_data = b"\n".join(data)
        data.clear()
        if event_data == b"[DONE]":
            break
        event = _json_object(event_data)
        kind = event.get("type")
        if kind in ("response.output_text.delta", "response.output_text.done"):
            index = (event.get("output_index", 0), event.get("content_index", 0))
            if any(type(value) is not int for value in index):
                raise _bad_result()
            if kind == "response.output_text.delta" and isinstance(event.get("delta"), str):
                chunks.setdefault(index, []).append(event["delta"])
            elif kind == "response.output_text.done" and isinstance(event.get("text"), str):
                finalized[index] = event["text"]
        elif kind == "response.completed":
            completed = event.get("response")
            if isinstance(completed, dict):
                if completed.get("status", "completed") != "completed":
                    raise _response_failure(completed, "O ChatGPT")
                if native:
                    return completed
                if result := _output_text(completed):
                    return _text(result)
            return _text("".join(finalized.get(index, "".join(chunks.get(index, [])))
                                 for index in sorted(chunks.keys() | finalized.keys())))
        elif kind == "response.refusal.done":
            raise ProviderError("provider_refused", "O modelo não aceitou o pedido. Reformule e envie novamente.")
        elif kind in ("response.failed", "response.incomplete", "error"):
            details = event.get("response")
            result = details if isinstance(details, dict) else event
            code, parameter = _error_fields(result)
            if native and kind in ("response.failed", "error") and _tool_format_rejected(code, parameter):
                raise ProviderError("native_tools_unsupported", "O modelo não aceita chamadas nativas de ferramentas.")
            if kind in ("response.failed", "error") and not (chunks or finalized) and _output_format_rejected(code, parameter):
                raise _StreamFormatRejected()
            raise _response_failure(result, "O ChatGPT")
    if time.monotonic() >= deadline:
        raise ProviderError("timeout", "O provedor demorou a responder. Tente novamente.")
    raise ProviderError("incomplete_response", "A conexão encerrou antes de o ChatGPT concluir a resposta.")


def _request(url, *, body=None, form=None, headers=None, mode="json", timeout=20):
    headers = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json"
    if form is not None:
        data = urlencode(form).encode("ascii")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    headers["Accept"] = "text/event-stream" if mode in ("sse", "tools_sse") else "application/json"
    handlers = [_NoRedirect()]
    if urlsplit(url).hostname == "127.0.0.1":
        handlers.append(ProxyHandler({}))
    opener = build_opener(*handlers)
    try:
        with opener.open(Request(url, data=data, headers=headers), timeout=timeout) as response:
            if mode == "empty":
                return None
            if mode in ("sse", "tools_sse"):
                return _read_sse(response, time.monotonic() + timeout, native=mode == "tools_sse")
            result = response.read(MAX_RESPONSE_BYTES + 1)
            if len(result) > MAX_RESPONSE_BYTES:
                raise _bad_result()
            return _json_object(result)
    except HTTPError as error:
        with error:
            try:
                code, parameter = _error_fields(_json_object(error.read(16384)))
            except (ProviderError, OSError, http.client.HTTPException):
                code, parameter = None, None
        raise _HTTPFailure(error.code, code, parameter) from None
    except (URLError, OSError, http.client.HTTPException, ValueError) as error:
        if isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError):
            raise ProviderError("timeout", "O provedor demorou a responder. Tente novamente.") from None
        raise ProviderError("connection_failed", "Não foi possível conectar ao provedor. Confira a conexão e tente novamente.") from None


class _DataBlob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def _dpapi(data: bytes, protect: bool) -> bytes:
    if os.name != "nt":
        raise ProviderError("storage_unavailable", "O armazenamento protegido de IA requer o Windows.")
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32")
    operation = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    blob_ref = ctypes.POINTER(_DataBlob)
    operation.argtypes = [blob_ref, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                          ctypes.c_void_p, wintypes.DWORD, blob_ref]
    operation.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    buffer = ctypes.create_string_buffer(data)
    source = _DataBlob(len(data), ctypes.cast(buffer, ctypes.c_void_p))
    result = _DataBlob()
    # CRYPTPROTECT_UI_FORBIDDEN. Without LOCAL_MACHINE, DPAPI binds to the current user.
    if not operation(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise ProviderError("storage_unavailable", "O Windows não conseguiu acessar as configurações protegidas de IA.")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        kernel32.LocalFree(result.data)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(data: str) -> bytes:
    return base64.b64decode(data + "=" * (-len(data) % 4), altchars=b"-_", validate=True)


def _verify_rs256(jwk: dict, message: bytes, signature: bytes) -> bool:
    if os.name != "nt":
        return False
    exponent = _unb64(jwk["e"])
    modulus = _unb64(jwk["n"])
    if len(exponent) not in range(1, 9) or not 256 <= len(modulus) <= 1024 or len(signature) != len(modulus):
        return False
    # BCRYPT_RSAPUBLIC_BLOB header followed by big-endian exponent and modulus.
    blob = struct.pack("<6I", 0x31415352, len(modulus) * 8, len(exponent), len(modulus), 0, 0) + exponent + modulus
    bcrypt = ctypes.WinDLL("bcrypt")
    handle = ctypes.c_void_p
    handle_ref = ctypes.POINTER(handle)
    bcrypt.BCryptOpenAlgorithmProvider.argtypes = [handle_ref, ctypes.c_wchar_p, ctypes.c_wchar_p, wintypes.ULONG]
    bcrypt.BCryptImportKeyPair.argtypes = [
        handle, handle, ctypes.c_wchar_p, handle_ref, ctypes.c_char_p, wintypes.ULONG, wintypes.ULONG,
    ]
    bcrypt.BCryptVerifySignature.argtypes = [
        handle, ctypes.c_void_p, ctypes.c_char_p, wintypes.ULONG,
        ctypes.c_char_p, wintypes.ULONG, wintypes.ULONG,
    ]
    bcrypt.BCryptDestroyKey.argtypes = [handle]
    bcrypt.BCryptCloseAlgorithmProvider.argtypes = [handle, wintypes.ULONG]
    algorithm, key = handle(), handle()
    if bcrypt.BCryptOpenAlgorithmProvider(ctypes.byref(algorithm), "RSA", None, 0) != 0:
        return False
    try:
        parameters = ctypes.c_wchar_p("SHA256")
        digest = hashlib.sha256(message).digest()
        if bcrypt.BCryptImportKeyPair(algorithm, None, "RSAPUBLICBLOB", ctypes.byref(key), blob, len(blob), 0) != 0:
            return False
        return bcrypt.BCryptVerifySignature(
            key, ctypes.byref(parameters), digest, len(digest), signature, len(signature), 2,
        ) == 0  # BCRYPT_PAD_PKCS1
    finally:
        if key:
            bcrypt.BCryptDestroyKey(key)
        bcrypt.BCryptCloseAlgorithmProvider(algorithm, 0)


def _openai_endpoint(discovery: dict, name: str) -> str:
    endpoint = discovery.get(name)
    if isinstance(endpoint, str) and endpoint.startswith(f"{AUTH_ORIGIN}/") and discovery.get("issuer") == AUTH_ORIGIN:
        return endpoint
    raise ProviderError("invalid_identity", "A configuração de segurança do ChatGPT não pôde ser verificada.")


def _verify_identity(id_token: str, client_id: str, nonce: str) -> dict:
    invalid = ProviderError("invalid_identity", "A identidade do ChatGPT não pôde ser verificada. Inicie uma nova conexão.")
    if not isinstance(id_token, str) or len(id_token) > 32768:
        raise invalid
    try:
        encoded_header, encoded_payload, encoded_signature = id_token.split(".")
        header = _json_object(_unb64(encoded_header))
        kid = header.get("kid")
        if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
            raise invalid
        discovery = _request(DISCOVERY_URL)
        jwks = _request(_openai_endpoint(discovery, "jwks_uri")).get("keys")
        keys = [key for key in jwks if isinstance(key, dict) and key.get("kid") == kid and key.get("kty") == "RSA"
                and key.get("use", "sig") == "sig" and key.get("alg", "RS256") == "RS256"]
        signed = f"{encoded_header}.{encoded_payload}".encode("ascii")
        if len(keys) != 1 or not _verify_rs256(keys[0], signed, _unb64(encoded_signature)):
            raise invalid
        claims = _json_object(_unb64(encoded_payload))
        now = time.time()
        for claim, boundary in (("exp", lambda value: value > now - 5),
                                ("iat", lambda value: value <= now + 5)):
            value = claims.get(claim)
            if type(value) is not int or not boundary(value):
                raise invalid
        audience = claims.get("aud")
        if isinstance(audience, str):
            audience = [audience]
        if (claims.get("iss") != AUTH_ORIGIN or not isinstance(audience, list) or client_id not in audience
                or (len(audience) > 1 and claims.get("azp") != client_id)
                or ("azp" in claims and claims["azp"] != client_id)):
            raise invalid
        actual_nonce = claims.get("nonce")
        if not isinstance(actual_nonce, str) or not hmac.compare_digest(actual_nonce.encode(), nonce.encode()):
            raise invalid
        if not isinstance(claims.get("sub"), str) or not claims["sub"].strip():
            raise invalid
        return claims
    except (KeyError, TypeError, ValueError, UnicodeError, OSError):
        raise invalid from None

def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _instructions(messages: list[dict]) -> tuple[str, list[dict]]:
    instructions = "\n\n".join(message["content"] for message in messages if message["role"] in ("system", "developer"))
    history = [message for message in messages if message["role"] not in ("system", "developer")]
    return instructions, history


def _json_instructions(instructions: str, schema: dict) -> str:
    format_request = "Return only a JSON object matching this schema, without Markdown: " + json.dumps(schema)
    return f"{instructions}\n\n{format_request}" if instructions else format_request


def _portable_schema(schema: dict) -> dict:
    # The deck planner still validates the original constraints locally. Keep
    # bounds as instructions so each provider can compile the structural schema.
    limits = {
        "minLength": "Minimum characters",
        "maxLength": "Maximum characters",
        "minItems": "Minimum items",
        "maxItems": "Maximum items",
        "minimum": "Minimum value (inclusive)",
        "maximum": "Maximum value (inclusive)",
        "exclusiveMinimum": "Minimum value (exclusive)",
        "exclusiveMaximum": "Maximum value (exclusive)",
    }
    native = {key: value for key, value in schema.items() if key not in limits and key != "default"}
    guidance = [f"{label}: {schema[key]}." for key, label in limits.items() if key in schema]
    if guidance:
        native["description"] = " ".join(filter(None, [native.get("description"), *guidance]))
    for group in ("properties", "$defs"):
        if group in native:
            native[group] = {name: _portable_schema(value) for name, value in native[group].items()}
    if native.get("additionalProperties") is False and "properties" in native:
        native["required"] = list(native["properties"])
    if isinstance(native.get("items"), dict):
        native["items"] = _portable_schema(native["items"])
    for alternatives in ("anyOf", "oneOf"):
        if alternatives in native:
            native[alternatives] = [_portable_schema(value) for value in native[alternatives]]
    return native


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str | dict


@dataclass
class ToolReply:
    text: str
    calls: list[ToolCall]
    replay: list[dict]


@dataclass
class NativeTools:
    definitions: list[dict]
    rounds: list[tuple[ToolReply, list[str]]]


def _native_messages(provider, messages, rounds):
    result = list(messages)
    for reply, outputs in rounds:
        result.extend(reply.replay)
        pairs = zip(reply.calls, outputs, strict=True)
        if provider in ("openai", "chatgpt"):
            result.extend({"type": "function_call_output", "call_id": call.id, "output": output}
                          for call, output in pairs)
        elif provider == "anthropic":
            result.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": call.id, "content": output} for call, output in pairs
            ]})
        else:
            for call, output in pairs:
                key = "tool_name" if provider == "ollama" else "tool_call_id"
                result.append({"role": "tool", key: call.name if provider == "ollama" else call.id, "content": output})
    return result


def _tool_call(call_id, name, arguments):
    if not isinstance(call_id, str) or not call_id or not isinstance(name, str) or not name:
        raise _bad_result()
    if not isinstance(arguments, (str, dict)):
        raise _bad_result()
    return ToolCall(call_id, name, arguments)


def _chat_tool_reply(message, *, ollama=False):
    calls = []
    for index, entry in enumerate(message.get("tool_calls") or []):
        function = entry["function"]
        call_id = str(index) if ollama else entry["id"]
        calls.append(_tool_call(call_id, function["name"], function["arguments"]))
    if not calls:
        return _text(message["content"])
    replay = {key: message[key] for key in ("content", "tool_calls", "reasoning_content", "thinking") if key in message}
    return ToolReply(message.get("content") or "", calls, [{"role": "assistant", **replay}])


def _responses(token, model, messages, schema, *, stream, native=None):
    instructions, history = _instructions(messages)
    if native is not None:
        history = _native_messages("chatgpt" if stream else "openai", history, native.rounds)
    payload = {
        "model": model, "input": history, "store": False, "stream": stream,
    }
    if native is not None and native.definitions:
        payload["tools"] = [{"type": "function", "strict": False, **definition} for definition in native.definitions]
    if native is not None and not stream:
        payload["include"] = ["reasoning.encrypted_content"]
    if schema is not None:
        payload["text"] = {"format": {"type": "json_schema", "name": "deck_studio", "strict": True, "schema": schema}}
    if instructions:
        payload["instructions"] = instructions
    if not stream:
        if schema is not None:
            payload["max_output_tokens"] = 8192
        if model == PROVIDERS["openai"][1]:
            payload["reasoning"] = {"effort": "low"}
    url = f"{OPENAI_API}/responses"
    headers = _bearer(token)
    try:
        mode = ("tools_sse" if native is not None else "sse") if stream else "json"
        result = _request(url, body=payload, headers=headers, mode=mode, timeout=90)
    except (_HTTPFailure, _StreamFormatRejected) as error:
        if schema is None or not stream or isinstance(error, _HTTPFailure) and not error.format_rejected:
            raise
        log_event("info", "deck_ai", "provider_format_fallback", "O Toth tentou o formato JSON por instrução.",
                  source="chatgpt", code=error.code, status=getattr(error, "status", None))
        fallback = {key: value for key, value in payload.items() if key != "text"}
        fallback["instructions"] = _json_instructions(instructions, schema)
        return _request(url, body=fallback, headers=headers, mode="sse", timeout=90)
    if stream and native is None:
        return result
    if result.get("status", "completed" if stream else None) != "completed":
        raise _response_failure(result, "A OpenAI")
    text = _output_text(result)
    if native is not None:
        output = result.get("output", [])
        calls = [_tool_call(item["call_id"], item["name"], item["arguments"])
                 for item in output if item.get("type") == "function_call"]
        if calls:
            return ToolReply(text, calls, output)
    return _text(text)


def _complete_other(provider, token, model, messages, schema, native=None):
    if provider == "openai":
        return _responses(token, model, messages, schema, stream=False, native=native)
    if provider == "ollama":
        return _ollama(model, messages, schema, native=native)
    if provider == "anthropic":
        instructions, history = _instructions(messages)
        payload = {
            "model": model, "messages": history, "max_tokens": 8192,
        }
        if native is not None:
            payload["messages"] = _native_messages(provider, history, native.rounds)
            if native.definitions:
                payload["tools"] = [{"name": item["name"], "description": item["description"],
                                     "input_schema": item["parameters"]} for item in native.definitions]
        if schema is not None:
            payload["output_config"] = {"format": {"type": "json_schema", "schema": schema}}
        if instructions:
            payload["system"] = instructions
        result = _request("https://api.anthropic.com/v1/messages", body=payload, timeout=90,
                          headers={"x-api-key": token, "anthropic-version": "2023-06-01"})
        content = result.get("content", [])
        text = "".join(block["text"] for block in content if block.get("type") == "text")
        if native is not None and result.get("stop_reason") == "tool_use":
            calls = [_tool_call(block["id"], block["name"], block["input"])
                     for block in content if block.get("type") == "tool_use"]
            if calls:
                return ToolReply(text, calls, [{"role": "assistant", "content": content}])
        if result.get("stop_reason") != "end_turn":
            raise ProviderError("incomplete_response", "O Claude não concluiu a resposta.")
        return _text(text)
    payload = {"model": model, "messages": messages, "stream": False}
    if native is not None:
        payload["messages"] = _native_messages(provider, messages, native.rounds)
        if native.definitions:
            payload["tools"] = [{"type": "function", "function": item} for item in native.definitions]
    if provider == "gemini" and schema is not None:
        payload["response_format"] = {
            "type": "json_schema", "json_schema": {"name": "deck_studio", "strict": True, "schema": schema},
        }
    if provider == "nvidia":
        if schema is not None:
            instructions, history = _instructions(messages)
            payload["messages"] = [{"role": "system", "content": _json_instructions(instructions, schema)}, *history]
            payload["response_format"] = {"type": "json_object"}
            payload["max_tokens"] = 8192
        if model == PROVIDERS["nvidia"][1]:
            payload["temperature"] = 0
            payload["chat_template_kwargs"] = {"enable_thinking": False}
    url, headers = CHAT_COMPLETIONS_URLS[provider], _bearer(token)
    try:
        result = _request(url, body=payload, headers=headers, timeout=90)
    except _HTTPFailure as error:
        if schema is None or provider != "nvidia" or not error.format_rejected:
            raise
        log_event("info", "deck_ai", "provider_format_fallback", "O Toth usou as instruções JSON do modelo.",
                  source="nvidia", code=error.code, status=error.status)
        payload = {name: value for name, value in payload.items() if name != "response_format"}
        result = _request(url, body=payload, headers=headers, timeout=90)
    choice = result["choices"][0]
    if native is not None and choice.get("finish_reason") in ("stop", "tool_calls", None):
        return _chat_tool_reply(choice["message"])
    if choice.get("finish_reason") != "stop":
        raise ProviderError("incomplete_response", "O modelo não concluiu a resposta.")
    return _text(choice["message"]["content"])


def _ollama(model, messages, schema, *, native=None):
    origin = "http://127.0.0.1:11434"
    local_model_required = ProviderError("ollama_local_model_required", "Selecione um modelo instalado localmente no Ollama.")
    if model.lower().endswith((":cloud", "-cloud")):
        raise local_model_required
    payload = {"model": model, "messages": messages, "stream": False}
    if native is not None:
        payload["messages"] = _native_messages("ollama", messages, native.rounds)
        if native.definitions:
            payload["tools"] = [{"type": "function", "function": item} for item in native.definitions]
    if schema is not None:
        payload["format"] = schema
    if model == PROVIDERS["ollama"][1]:
        payload["options"] = {"num_ctx": 32768}
        if schema is not None:
            payload["options"]["num_predict"] = 8192
        payload["think"] = False
    try:
        info = _request(f"{origin}/api/show", body={"model": model})
        if info.get("remote_model") or info.get("remote_host"):
            raise local_model_required
        result = _request(f"{origin}/api/chat", body=payload, timeout=120)
    except ProviderError as error:
        if error.code == "connection_failed":
            raise ProviderError(error.code, "Não foi possível conectar ao Ollama local na porta 11434.") from None
        raise
    if result.get("done", True) is not True or result.get("done_reason", "stop") != "stop":
        raise ProviderError("incomplete_response", "O Ollama não concluiu a resposta.")
    if native is not None:
        return _chat_tool_reply(result["message"], ollama=True)
    return _text(result["message"]["content"])


def _catalog_pages(url, headers, *, rows_key, page_size, cursor_key, next_cursor):
    parameters = dict(page_size)
    seen = set()
    deadline = time.monotonic() + 30
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ProviderError("timeout", "O catálogo demorou para responder. Tente novamente.")
        result = _request(f"{url}?{urlencode(parameters)}", headers=headers, timeout=min(12, remaining))
        rows = result.get(rows_key)
        if not isinstance(rows, list):
            raise _bad_result()
        yield from rows
        cursor = next_cursor(result)
        if cursor is None:
            return
        if not isinstance(cursor, str) or not cursor or cursor in seen or len(seen) >= 24:
            raise _bad_result()
        seen.add(cursor)
        parameters[cursor_key] = cursor


def _available_models(provider, key):
    if provider == "gemini":
        rows = _catalog_pages("https://generativelanguage.googleapis.com/v1beta/models", {"x-goog-api-key": key},
                              rows_key="models", page_size={"pageSize": 100}, cursor_key="pageToken",
                              next_cursor=lambda page: page.get("nextPageToken") or None)
        for item in rows:
            methods = item.get("supportedGenerationMethods") if isinstance(item, dict) else None
            if not isinstance(methods, list) or "generateContent" not in methods:
                continue
            name = item.get("name")
            if isinstance(name, str) and name.startswith("models/"):
                model = name.removeprefix("models/")
                yield model, item.get("displayName"), GEMINI_BILLING.get(model, "unknown")
    elif provider == "anthropic":
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        rows = _catalog_pages("https://api.anthropic.com/v1/models", headers, rows_key="data",
                              page_size={"limit": 100}, cursor_key="after_id",
                              next_cursor=lambda page: (page.get("last_id") or "") if page.get("has_more") else None)
        for item in rows:
            if isinstance(item, dict):
                yield item.get("id"), item.get("display_name"), "paid"
    elif provider == "ollama":
        result = _request("http://127.0.0.1:11434/api/tags", timeout=6)
        rows = result.get("models")
        if not isinstance(rows, list):
            raise _bad_result()
        for item in rows:
            if isinstance(item, dict) and not item.get("remote_model") and not item.get("remote_host"):
                model = item.get("model") or item.get("name")
                if isinstance(model, str) and not model.lower().endswith((":cloud", "-cloud")):
                    yield model, item.get("name"), "local"
    else:
        url = f"{OPENAI_API}/models" if provider == "openai" else "https://integrate.api.nvidia.com/v1/models"
        rows = _request(url, headers=_bearer(key) if key else {}, timeout=12).get("data")
        if not isinstance(rows, list):
            raise _bad_result()
        for item in rows:
            if not isinstance(item, dict):
                continue
            model = item.get("id")
            if provider == "openai" and (not isinstance(model, str) or
                    not re.match(r"^(?:gpt-|chatgpt-|o[1-9](?:-|$))", model)):
                continue
            yield model, item.get("display_name"), "paid" if provider == "openai" else "tiered"


def _model_rows(entries):
    models = {}
    for model, label, billing in entries:
        if not isinstance(model, str) or not MODEL_ID.fullmatch(model) or NON_CHAT_MODEL.search(model.casefold()):
            continue
        name = label.strip()[:140] if isinstance(label, str) else ""
        models[model] = {"id": model, "label": name or model, "billing": billing}
    return sorted(models.values(), key=lambda item: (item["label"].casefold(), item["id"]))


@dataclass
class _SignInAttempt:
    account_id: str
    client_id: str
    state: str
    nonce: str
    verifier: str
    redirect_uri: str
    expires: float


class _CallbackServer(HTTPServer):
    timeout = 0.25

    def handle_error(self, request, client_address):
        # Browser disconnects and malformed requests must never log callback URLs.
        pass


class DeckAIProviders:
    def __init__(self, directory: Path):
        self._directory = Path(directory)
        self._path = self._directory / "deck-ai.dpapi"
        self._lock = threading.RLock()
        self._attempt: _SignInAttempt | None = None
        self._listener: threading.Thread | None = None
        self._sign_in_error: ProviderError | None = None
        self._sign_in_notice: ProviderError | None = None

    def _read(self) -> dict:
        try:
            secured = self._path.read_bytes()
        except FileNotFoundError:
            return {"provider": "none", "allow_paired": False, "keys": {}, "models": {}, "accounts": {}}
        except OSError:
            raise ProviderError("storage_unavailable", "As configurações de IA estão indisponíveis.") from None
        try:
            return _json_object(_dpapi(secured, False))
        except ProviderError:
            raise ProviderError("storage_unavailable", "As configurações protegidas de IA estão indisponíveis.") from None

    @contextmanager
    def _transaction(self):
        # A file lock serializes refresh-token rotation across app processes.
        with self._lock:
            try:
                self._directory.mkdir(parents=True, exist_ok=True)
                lock_file = (self._directory / "deck-ai.lock").open("a+b")
            except OSError:
                raise ProviderError("storage_unavailable", "As configurações de IA estão indisponíveis.") from None
            with lock_file:
                if os.name == "nt":
                    import msvcrt

                    try:
                        msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
                    except OSError:
                        raise ProviderError("storage_busy", "As configurações de IA estão em uso. Tente novamente.") from None
                yield self._read()

    def _write(self, state: dict):
        sealed = _dpapi(json.dumps(state, ensure_ascii=False).encode(), True)
        filename = None
        try:
            with tempfile.NamedTemporaryFile(dir=self._directory, prefix=".deck-ai-", delete=False) as output:
                filename = Path(output.name)
                output.write(sealed)
                output.flush()
                os.fsync(output.fileno())
            filename.replace(self._path)
        except OSError:
            raise ProviderError("storage_unavailable", "Não foi possível salvar as configurações protegidas de IA.") from None
        finally:
            if filename is not None:
                try:
                    filename.unlink(missing_ok=True)
                except OSError:
                    pass

    @staticmethod
    def _active(state: dict) -> dict:
        return state["accounts"].get(state.get("active_account"), {})

    @staticmethod
    def _sharing(account: dict) -> bool:
        return bool(PLAN_SCOPE in account.get("scopes", ()) and account.get("access_token")
                    and (account.get("expires_at", 0) > time.time() or account.get("refresh_token")))

    @staticmethod
    def _model(state: dict, provider: str) -> str:
        model = state["models"].get(provider, PROVIDERS[provider][1])
        if provider == "chatgpt" and not model:
            models = DeckAIProviders._active(state).get("models", [])
            return models[0]["id"] if models else ""
        return model

    def _oauth_view(self, state: dict) -> dict:
        active = self._active(state)
        connected = self._sharing(active)
        status = "signed_out"
        if connected:
            status = "connected"
        elif active.get("id_token") and PLAN_SCOPE not in active.get("scopes", ()):
            status = "permission_required"
        if self._attempt is not None:
            status = "pending"
        elif self._sign_in_error is not None:
            status = "error"
        notice = self._sign_in_error or self._sign_in_notice
        return {
            "status": status,
            "connected": connected,
            "models": active.get("models", []) if connected else [],
            "active_account": state.get("active_account"),
            "accounts": [
                {"id": account_id, "label": account["label"], "connected": self._sharing(account)}
                for account_id, account in state["accounts"].items() if account.get("subject")
            ],
            "message": notice.message if notice else None,
            "code": notice.code if notice else None,
        }

    def _settings(self, state: dict) -> dict:
        provider = state["provider"]
        model = self._model(state, provider)
        oauth = self._oauth_view(state)
        configured = bool(
            model and (provider == "ollama" or state["keys"].get(provider)
                       or provider == "chatgpt" and oauth["connected"]
                       and any(option["id"] == model for option in oauth["models"]))
        )
        return {
            "provider": provider, "model": model, "configured": configured,
            "has_api_key": bool(state["keys"].get(provider)),
            "allow_paired": state["allow_paired"], "oauth": oauth,
            "choices": [
                {"id": identifier, "label": label, "default_model": default_model, "auth": authentication}
                for identifier, (label, default_model, authentication) in PROVIDERS.items()
            ],
        }

    def settings(self) -> dict:
        with self._lock:
            return self._settings(self._read())

    def model_catalog(self, provider: str, api_key: str | None = None, account_id: str | None = None) -> dict:
        patch = {"provider": provider}
        if api_key is not None:
            patch["api_key"] = api_key
        if account_id is not None:
            if provider != "chatgpt":
                raise ProviderError("invalid_settings", "Escolha a conta ao consultar os modelos do ChatGPT.")
            patch["account_id"] = account_id
        with self._lock:
            state = self._read()
            self._apply(state, patch)
            key = state["keys"].get(provider)
            selected_account = state.get("active_account")
        if provider == "none":
            models = []
        elif provider == "chatgpt":
            _, options = self._chatgpt_token(selected_account)
            models = _model_rows((option["id"], option.get("label"), "plan") for option in options)
        else:
            if provider in ("openai", "gemini", "anthropic") and not key:
                raise ProviderError("provider_not_configured", "Informe a chave do provedor para listar os modelos.")
            try:
                models = _model_rows(_available_models(provider, key))
            except ProviderError as error:
                if provider == "ollama" and error.code in ("connection_failed", "timeout"):
                    raise ProviderError(error.code, "Abra o Ollama no computador para listar os modelos locais.") from None
                raise
        return {"models": models, "source": provider, "billing_url": BILLING_URLS.get(provider)}

    def _apply(self, state: dict, patch: dict):
        invalid_settings = ProviderError("invalid_settings", "Confira o provedor, o modelo e a chave informados.")
        if not isinstance(patch, dict):
            raise invalid_settings
        provider = patch.get("provider", state["provider"])
        if not isinstance(provider, str) or provider not in PROVIDERS:
            raise invalid_settings
        state["provider"] = provider
        if "allow_paired" in patch:
            if not isinstance(patch["allow_paired"], bool):
                raise invalid_settings
            state["allow_paired"] = patch["allow_paired"]
        if "account_id" in patch:
            account_id = patch["account_id"]
            if not isinstance(account_id, str) or not state["accounts"].get(account_id, {}).get("subject"):
                raise ProviderError("unknown_account", "A conexão com o ChatGPT não foi localizada.")
            if account_id != state.get("active_account"):
                state["models"].pop("chatgpt", None)
            state["active_account"] = account_id
        if "model" in patch:
            model = patch["model"]
            if not isinstance(model, str):
                raise invalid_settings
            model = model.strip()
            if model and not MODEL_ID.fullmatch(model):
                raise invalid_settings
            if model:
                state["models"][provider] = model
            else:
                state["models"].pop(provider, None)
        key = patch.get("api_key", "")
        remove = patch.get("remove_api_key", False)
        if not isinstance(key, str) or not isinstance(remove, bool):
            raise invalid_settings
        key = key.strip()
        if key or remove:
            if (PROVIDERS[provider][2] != "api_key" or len(key) > 4096
                    or any(not 33 <= ord(character) <= 126 for character in key) or key and remove):
                raise invalid_settings
            if remove:
                state["keys"].pop(provider, None)
            else:
                state["keys"][provider] = key

    def configure(self, patch: dict) -> dict:
        with self._transaction() as state:
            before = state.get("active_account")
            self._apply(state, patch)
            selected = state.get("active_account")
            switched = selected != before
            self._write(state)
            if not switched:
                return self._settings(state)
            self._attempt = None
            self._sign_in_error = None
            self._sign_in_notice = None
            refresh_catalog = self._sharing(self._active(state))
        if refresh_catalog:
            try:
                self._chatgpt_token(selected, refresh_catalog=True)
            except ProviderError as error:
                with self._lock:
                    if self._read().get("active_account") == selected:
                        self._sign_in_error = error
        return self.settings()

    async def complete(self, messages: list[dict], response_schema: dict | None = None) -> str:
        result, _, _ = await asyncio.to_thread(self._complete, messages, response_schema)
        return result

    async def complete_with_tools(self, messages, definitions, rounds):
        try:
            result, _, _ = await asyncio.to_thread(self._complete, messages, None,
                                                    native=NativeTools(definitions, rounds))
        except _HTTPFailure as error:
            if not error.tools_rejected:
                raise
            raise ProviderError("native_tools_unsupported", "O modelo não aceita chamadas nativas de ferramentas.") from None
        return result

    def _complete(self, messages: list[dict], schema: dict | None, patch: dict | None = None, *, native=None):
        with self._lock:
            state = self._read()
            if patch is not None:
                self._apply(state, patch)
            provider = state["provider"]
            model = self._model(state, provider)
            account_id = state.get("active_account")
            key = state["keys"].get(provider)
        if schema is not None and provider in ("chatgpt", "openai", "ollama", "anthropic", "gemini"):
            schema = _portable_schema(schema)
        try:
            if provider == "chatgpt":
                token, models = self._chatgpt_token(account_id)
                if not model and models:
                    model = models[0]["id"]
                if not model or not any(option["id"] == model for option in models):
                    raise ProviderError("model_not_found", "Selecione um modelo disponível para esta conta ChatGPT.")
                try:
                    result = _responses(token, model, messages, schema, stream=True, native=native)
                except _HTTPFailure as error:
                    if error.status != 401:
                        raise
                    token, _ = self._chatgpt_token(account_id, rejected_token=token)
                    result = _responses(token, model, messages, schema, stream=True, native=native)
            else:
                if not model or PROVIDERS[provider][2] == "api_key" and not key:
                    raise ProviderError("provider_not_configured", "Configure um provedor e um modelo para usar a IA.")
                result = _complete_other(provider, key, model, messages, schema, native=native)
        except (IndexError, KeyError, TypeError, AttributeError):
            raise _bad_result() from None
        if isinstance(result, ToolReply):
            return result, provider, model
        return (_json_completion(result) if schema is not None else _text(result)), provider, model

    async def test(self, patch: dict | None = None) -> dict:
        schema = {
            "type": "object", "properties": {"ok": {"type": "boolean"}},
            "required": ["ok"], "additionalProperties": False,
        }
        messages = [{"role": "user", "content": "Return the JSON object {\"ok\": true}."}]
        result, provider, model = await asyncio.to_thread(self._complete, messages, schema, patch)
        if _json_object(result).get("ok") is not True:
            raise _bad_result()
        return {"ok": True, "provider": provider, "model": model}

    def sign_in_status(self) -> dict:
        with self._lock:
            return self._oauth_view(self._read())

    def start_sign_in(self, account_id: str | None = None, *, new_account: bool = False) -> dict:
        with self._transaction() as state:
            if not new_account and account_id is None:
                account_id = state.get("retry_account") or state.get("active_account")
            if not new_account and account_id is not None and account_id not in state["accounts"]:
                raise ProviderError("unknown_account", "A conexão com o ChatGPT não foi localizada.")
            if new_account or account_id is None:
                account_id = str(uuid.uuid4())
            host_id = state.get("host_id")
            if not host_id:
                host_id = state["host_id"] = f"urn:uuid:{uuid.uuid4()}"
                self._write(state)
            client_id = state["accounts"].get(account_id, {}).get("client_id", DYNAMIC_CLIENT)

            providers = self

            class CallbackHandler(BaseHTTPRequestHandler):
                def setup(self):
                    self.request.settimeout(3)
                    super().setup()

                def log_message(self, format, *args):
                    pass

                def do_GET(self):
                    query = urlsplit(self.path)
                    if query.path != CALLBACK_PATH or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                        self.send_error(404)
                        return
                    try:
                        values = parse_qs(query.query, max_num_fields=12)
                    except ValueError:
                        self.send_error(400)
                        return
                    if not providers._process_callback(attempt, values):
                        self.send_error(400)
                        return
                    page = (
                        "<!doctype html><html lang='pt-BR'><meta charset='utf-8'>"
                        "<title>Millennium Companion</title><h1>Resposta do ChatGPT recebida</h1>"
                        "<p>Você pode fechar esta página e voltar ao Millennium Companion para ver o resultado.</p></html>"
                    ).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(page)))
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Referrer-Policy", "no-referrer")
                    self.end_headers()
                    self.wfile.write(page)

            try:
                server = _CallbackServer(("127.0.0.1", 0), CallbackHandler)
            except OSError:
                raise ProviderError("callback_unavailable", "O aplicativo não conseguiu abrir o retorno local do ChatGPT.") from None
            attempt = _SignInAttempt(
                account_id, client_id, secrets.token_urlsafe(32), secrets.token_urlsafe(32),
                secrets.token_urlsafe(64), f"http://127.0.0.1:{server.server_port}{CALLBACK_PATH}",
                time.monotonic() + 300,
            )
            parameters = {
                "client_id": client_id, "response_type": "code", "ext_agent_host_id": host_id,
                "redirect_uri": attempt.redirect_uri, "scope": SCOPES, "resource": OPENAI_API,
                "state": attempt.state, "nonce": attempt.nonce,
                "code_challenge_method": "S256",
                "code_challenge": _b64(hashlib.sha256(attempt.verifier.encode("ascii")).digest()),
            }
            if client_id == DYNAMIC_CLIENT:
                parameters["agent_name_hint"] = "Millennium Companion"
            elif state["accounts"][account_id].get("id_token") and not self._sharing(state["accounts"][account_id]):
                parameters["prompt"] = "consent"
            self._attempt = attempt
            self._sign_in_error = None
            self._sign_in_notice = None
            self._listener = threading.Thread(
                target=self._listen, args=(server, attempt), name="deck-ai-oauth", daemon=True,
            )
            try:
                self._listener.start()
            except RuntimeError:
                server.server_close()
                self._listener = None
                self._attempt = None
                raise ProviderError("callback_unavailable", "Não foi possível iniciar o retorno local do ChatGPT.") from None
            return {**self._oauth_view(state), "url": f"{AUTHORIZE_URL}?{urlencode(parameters)}"}

    def _listen(self, server: _CallbackServer, attempt: _SignInAttempt):
        with server:
            while self._attempt is attempt and time.monotonic() < attempt.expires:
                server.handle_request()
        with self._lock:
            if self._attempt is attempt:
                self._attempt = None
                self._sign_in_error = ProviderError("sign_in_expired", "O tempo para conectar ao ChatGPT terminou.")

    def _process_callback(self, attempt: _SignInAttempt, query: dict) -> bool:
        states = query.get("state", [])
        if (len(states) != 1 or not hmac.compare_digest(states[0].encode(), attempt.state.encode())
                or self._attempt is not attempt or time.monotonic() >= attempt.expires):
            return False
        failure = None
        try:
            if "error" in query:
                raise ProviderError("consent_declined", "A conexão com o ChatGPT não foi autorizada.")
            codes = query.get("code", [])
            client_ids = query.get("client_id", [attempt.client_id])
            if len(codes) != 1 or not codes[0] or len(codes[0]) > 4096 or len(client_ids) != 1:
                raise ProviderError("invalid_callback", "A resposta de autorização do ChatGPT estava incompleta.")
            client_id = client_ids[0]
            if (not CLIENT_ID.fullmatch(client_id) or client_id == DYNAMIC_CLIENT
                    or attempt.client_id != DYNAMIC_CLIENT and client_id != attempt.client_id):
                raise ProviderError("invalid_callback", "O registro devolvido pelo ChatGPT não corresponde à conexão.")
            if attempt.client_id == DYNAMIC_CLIENT:
                # Keep a valid issued client ID even if the one-time code expires.
                with self._transaction() as state:
                    if self._attempt is not attempt:
                        return True
                    state["accounts"][attempt.account_id] = {"client_id": client_id}
                    state["retry_account"] = attempt.account_id
                    self._write(state)
            token_data = _request(TOKEN_URL, form={
                "grant_type": "authorization_code", "client_id": client_id, "code": codes[0],
                "code_verifier": attempt.verifier, "redirect_uri": attempt.redirect_uri, "resource": OPENAI_API,
            })
            identity = _verify_identity(token_data.get("id_token"), client_id, attempt.nonce)
            tokens = self._tokens(token_data)
            models = []
            if self._sharing(tokens):
                try:
                    models = self._catalog(tokens["access_token"])
                except ProviderError as error:
                    failure = error
            with self._transaction() as state:
                if self._attempt is not attempt:
                    return True
                account = state["accounts"].get(attempt.account_id, {})
                if account.get("subject") and account["subject"] != identity["sub"]:
                    raise ProviderError("invalid_identity", "A conta devolvida pelo ChatGPT não corresponde à conexão.")
                email = identity.get("email")
                label = email[:120] if isinstance(email, str) and email else "Conta ChatGPT"
                state["accounts"][attempt.account_id] = {
                    **tokens, "client_id": client_id, "subject": identity["sub"],
                    "label": account.get("label") or f"{label} ({len(state['accounts'])})",
                    "id_token": token_data["id_token"], "models": models,
                    "catalog_at": time.time() if models else 0,
                }
                if state.get("active_account") != attempt.account_id:
                    state["models"].pop("chatgpt", None)
                state["active_account"] = attempt.account_id
                state.pop("retry_account", None)
                self._write(state)
        except ProviderError as error:
            failure = error
            if isinstance(error, _HTTPFailure) and error.upstream_code == "invalid_grant":
                failure = ProviderError("authorization_expired", "O código de autorização expirou. Inicie uma nova conexão.")
        finally:
            with self._lock:
                if self._attempt is attempt:
                    self._attempt = None
                    self._sign_in_error = failure
        return True

    @staticmethod
    def _tokens(data: dict, previous: dict | None = None) -> dict:
        previous = previous or {}
        scope = data.get("scope")
        scopes = scope.split() if isinstance(scope, str) else previous.get("scopes", [])
        access = data.get("access_token")
        refresh = data.get("refresh_token")
        duration = data.get("expires_in")
        if access is not None and (
            not isinstance(access, str) or not access or not access.isascii() or any(char.isspace() for char in access)
            or type(duration) is not int or not 0 < duration <= 86400
            or str(data.get("token_type", "Bearer")).lower() != "bearer"
        ):
            raise _bad_result()
        if PLAN_SCOPE in scopes and not access:
            raise _bad_result()
        if refresh is not None and (not isinstance(refresh, str) or not refresh):
            raise _bad_result()
        if previous and not refresh:
            raise _bad_result()
        return {"access_token": access, "refresh_token": refresh,
                "expires_at": time.time() + duration if access else 0, "scopes": scopes}

    @staticmethod
    def _catalog(token: str) -> list[dict]:
        models = _request(f"{OPENAI_API}/models", headers=_bearer(token)).get("models")
        if not isinstance(models, list):
            raise _bad_result()
        return [
            {"id": model["slug"], "label": model.get("display_name") or model["slug"]}
            for model in models if isinstance(model, dict) and model.get("visibility") == "list"
            and isinstance(model.get("slug"), str) and MODEL_ID.fullmatch(model["slug"])
        ]

    def _chatgpt_token(
        self, account_id: str | None, *, rejected_token: str | None = None, refresh_catalog: bool = False,
    ):
        with self._transaction() as state:
            account = state["accounts"].get(account_id, {})
            if not self._sharing(account):
                if account.get("id_token") and PLAN_SCOPE not in account.get("scopes", ()):
                    raise ProviderError("permission_required", "Autorize o uso do plano ChatGPT para esta conexão.")
                raise ProviderError("provider_not_configured", "Conecte uma conta ChatGPT nas configurações de IA.")
            renew = account["expires_at"] <= time.time() + 60 or rejected_token == account["access_token"]
            if renew and account.get("refresh_token"):
                try:
                    result = _request(TOKEN_URL, form={
                        "grant_type": "refresh_token", "client_id": account["client_id"],
                        "refresh_token": account["refresh_token"], "resource": OPENAI_API,
                    })
                except _HTTPFailure as error:
                    unusable = {
                        "invalid_grant", "invalid_refresh_token", "token_expired", "refresh_token_expired",
                        "refresh_token_invalidated", "refresh_token_reused", "invalid_client",
                    }
                    if error.upstream_code not in unusable and error.status != 401:
                        raise
                    self._clear_session(account)
                    self._write(state)
                    raise ProviderError("sign_in_required", "A sessão do ChatGPT expirou. Reconecte a conta.") from None
                account.update(self._tokens(result, previous=account))
                self._write(state)
                if not self._sharing(account):
                    raise ProviderError("permission_required", "Autorize novamente o uso do plano ChatGPT.")
            if rejected_token is not None and rejected_token == account["access_token"]:
                raise ProviderError("sign_in_required", "A sessão do ChatGPT foi recusada. Reconecte a conta.")
            if refresh_catalog or not account.get("models") or time.time() - account.get("catalog_at", 0) > 3600:
                try:
                    account["models"] = self._catalog(account["access_token"])
                except ProviderError:
                    if not account.get("models"):
                        raise
                else:
                    account["catalog_at"] = time.time()
                    self._write(state)
            return account["access_token"], account["models"]

    @staticmethod
    def _clear_session(account: dict):
        for field in ("access_token", "refresh_token", "id_token", "expires_at", "scopes", "models", "catalog_at"):
            account.pop(field, None)

    def sign_out(self) -> dict:
        with self._transaction() as state:
            self._attempt = None
            self._sign_in_error = None
            self._sign_in_notice = None
            account = self._active(state)
            token = account.get("refresh_token")
            revoked = None
            if token:
                revoked = False
                for delay in (0, 0.3):
                    if delay:
                        time.sleep(delay)
                    try:
                        endpoint = _openai_endpoint(_request(DISCOVERY_URL, timeout=5), "revocation_endpoint")
                        _request(endpoint, form={
                            "token": token, "token_type_hint": "refresh_token", "client_id": account["client_id"],
                        }, mode="empty", timeout=5)
                        revoked = True
                        break
                    except _HTTPFailure as error:
                        if error.status < 500:
                            break
                    except ProviderError:
                        continue
            self._clear_session(account)
            self._write(state)
            if revoked is False:
                self._sign_in_notice = ProviderError(
                    "revocation_unconfirmed",
                    "Sessão encerrada neste dispositivo. Desconecte o aplicativo nas configurações do ChatGPT para revogar a sessão.",
                )
            return {**self._oauth_view(state), "remote_revoked": revoked}

    def close(self):
        with self._lock:
            self._attempt = None
            listener, self._listener = self._listener, None
        if listener is not None:
            listener.join(timeout=1)
