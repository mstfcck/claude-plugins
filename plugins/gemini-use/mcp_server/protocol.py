"""Spec-compliant MCP stdio JSON-RPC 2.0 protocol server (zero external SDK dependencies)."""

from __future__ import annotations

import asyncio
import contextlib
import inspect
import json
import sys
import threading
import traceback
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

SUPPORTED_PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
ToolHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any] | str]]


def log(msg: str) -> None:
    """Write diagnostic logs strictly to stderr (stdout is reserved for JSON-RPC)."""
    sys.stderr.write(f"[gemini-use-mcp] {msg}\n")
    sys.stderr.flush()


@dataclass
class ToolDef:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: ToolHandler
    # Whether a call works in the shared browser tab. Those calls wait for each other; all others run at once.
    shares_tab: Callable[[dict[str, Any]], bool] = lambda _args: True

    def to_mcp_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
        }


def validate_tool_args(schema: dict[str, Any], args: dict[str, Any]) -> list[str]:
    """Lightweight JSON-Schema subset validator for MCP tool parameters."""
    errors: list[str] = []
    if not isinstance(args, dict):
        return ["Tool arguments must be a JSON object."]

    for req in schema.get("required", []):
        if req not in args or args[req] is None:
            errors.append(f"Missing required parameter: '{req}'")

    props = schema.get("properties", {})
    type_map = {
        "string": str,
        "integer": int,
        "number": (int, float),
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    for key, value in args.items():
        if key not in props:
            if schema.get("additionalProperties") is False:
                errors.append(f"Unexpected parameter: '{key}'")
            continue
        if value is None:
            continue
        spec = props[key]
        expected_type = spec.get("type")
        if expected_type in ("integer", "number") and isinstance(value, bool):
            errors.append(f"Parameter '{key}' must be {expected_type}, got boolean.")
            continue
        if expected_type in type_map and not isinstance(value, type_map[expected_type]):
            errors.append(
                f"Parameter '{key}' expected type '{expected_type}', got '{type(value).__name__}'."
            )
            continue
        if "enum" in spec and value not in spec["enum"]:
            errors.append(f"Parameter '{key}' must be one of {spec['enum']}, got '{value}'.")
        if expected_type == "array" and "items" in spec:
            item_type = spec["items"].get("type")
            if item_type in type_map:
                for idx, item in enumerate(value):
                    if not isinstance(item, type_map[item_type]):
                        errors.append(
                            f"Parameter '{key}[{idx}]' expected '{item_type}', got '{type(item).__name__}'."
                        )
    return errors


class MCPServer:
    """Minimal, spec-compliant MCP JSON-RPC 2.0 server over stdio."""

    def __init__(self, name: str, version: str) -> None:
        self.name = name
        self.version = version
        self.tools: dict[str, ToolDef] = {}
        self._tab_lock = asyncio.Lock()
        self._shutdown_callbacks: list[Callable[[], Awaitable[None]]] = []

    def add_tool(
        self,
        name: str,
        description: str,
        input_schema: dict[str, Any],
        handler: ToolHandler,
        shares_tab: Callable[[dict[str, Any]], bool] = lambda _args: True,
    ) -> None:
        self.tools[name] = ToolDef(
            name=name,
            description=description,
            input_schema=input_schema,
            handler=handler,
            shares_tab=shares_tab,
        )

    def on_shutdown(self, cb: Callable[[], Awaitable[None]]) -> None:
        self._shutdown_callbacks.append(cb)

    async def handle_message(self, raw: dict[str, Any]) -> dict[str, Any] | None:
        msg_id = raw.get("id")
        method = raw.get("method")
        params = raw.get("params") or {}

        if msg_id is None:
            if method == "notifications/initialized":
                log("Client initialized.")
            return None

        if not isinstance(method, str):
            return self._error(msg_id, -32600, "Invalid Request: missing method")

        try:
            if method == "initialize":
                client_version = params.get("protocolVersion")
                negotiated = (
                    client_version
                    if client_version in SUPPORTED_PROTOCOL_VERSIONS
                    else SUPPORTED_PROTOCOL_VERSIONS[0]
                )
                return self._result(
                    msg_id,
                    {
                        "protocolVersion": negotiated,
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": {"name": self.name, "version": self.version},
                    },
                )
            if method == "ping":
                return self._result(msg_id, {})
            if method == "tools/list":
                return self._result(
                    msg_id, {"tools": [t.to_mcp_dict() for t in self.tools.values()]}
                )
            if method == "resources/list":
                return self._result(msg_id, {"resources": []})
            if method == "prompts/list":
                return self._result(msg_id, {"prompts": []})
            if method == "tools/call":
                return await self._handle_tool_call(msg_id, params)
            return self._error(msg_id, -32601, f"Method not found: {method}")
        except Exception as exc:
            log(f"Internal error handling '{method}': {exc}\n{traceback.format_exc()}")
            return self._error(msg_id, -32603, f"Internal server error: {exc}")

    async def _handle_tool_call(self, msg_id: Any, params: dict[str, Any]) -> dict[str, Any]:
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}

        if tool_name not in self.tools:
            return self._error(msg_id, -32602, f"Unknown tool: {tool_name}")

        tool = self.tools[tool_name]
        validation_errors = validate_tool_args(tool.input_schema, arguments)
        if validation_errors:
            return self._result(
                msg_id,
                {
                    "content": [
                        {
                            "type": "text",
                            "text": "Invalid arguments:\n- " + "\n- ".join(validation_errors),
                        }
                    ],
                    "isError": True,
                },
            )

        try:
            async with self._tab_lock if tool.shares_tab(arguments) else contextlib.nullcontext():
                result = tool.handler(arguments)
                if inspect.isawaitable(result):
                    result = await result
            text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
            return self._result(
                msg_id,
                {"content": [{"type": "text", "text": text}], "isError": False},
            )
        except Exception as exc:
            log(f"Tool '{tool_name}' error: {exc}\n{traceback.format_exc()}")
            return self._result(
                msg_id,
                {"content": [{"type": "text", "text": f"Error in {tool_name}: {exc}"}], "isError": True},
            )

    @staticmethod
    def _result(msg_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    @staticmethod
    def _error(msg_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}

    async def serve_stdio(self) -> None:
        """Read newline-delimited JSON-RPC frames from stdin and write responses to stdout.

        Every request runs in its own task, so a long tool call holds up neither the others nor a ping.
        """
        log(f"Starting {self.name} v{self.version} on stdio")
        lines: asyncio.Queue[str | None] = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def read() -> None:  # reading stdin blocks, so it has its own thread
            for raw_line in sys.stdin:
                loop.call_soon_threadsafe(lines.put_nowait, raw_line)
            loop.call_soon_threadsafe(lines.put_nowait, None)

        threading.Thread(target=read, daemon=True).start()
        running: dict[Any, asyncio.Task[None]] = {}
        try:
            while (raw_line := await lines.get()) is not None:
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    payload = json.loads(line)
                except json.JSONDecodeError as exc:
                    self._write(self._error(None, -32700, f"Parse error: {exc}"))
                    continue
                if payload.get("method") == "notifications/cancelled":
                    cancelled = running.get((payload.get("params") or {}).get("requestId"))
                    if cancelled is not None:
                        cancelled.cancel()
                    continue
                key = payload.get("id")
                key = object() if key is None else key
                running[key] = task = asyncio.create_task(self._respond(payload))
                task.add_done_callback(lambda _task, key=key: running.pop(key, None))
            if running:  # the client is gone; let short calls end
                await asyncio.wait(list(running.values()), timeout=5)
        finally:
            tasks = list(running.values())
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for cb in self._shutdown_callbacks:
                try:
                    await cb()
                except Exception as exc:
                    log(f"Shutdown callback error: {exc}")
            log("Server stopped.")

    async def _respond(self, payload: dict[str, Any]) -> None:
        response = await self.handle_message(payload)
        if response is not None:
            self._write(response)

    @staticmethod
    def _write(message: dict[str, Any]) -> None:
        sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
        sys.stdout.flush()
