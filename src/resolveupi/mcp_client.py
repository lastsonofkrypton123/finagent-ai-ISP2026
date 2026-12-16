"""Project-level MCP client for the standalone product (ADR 0009).

This is the ONLY product module that imports fastmcp. It starts the ResolveUPI MCP server as a real
subprocess over stdio, discovers its tools, checks them, calls the three read-only tools, and hands
the raw answers to investigation.py. It never imports tools, lookup, decision or rules, so every fact
the product shows has travelled through the MCP protocol.

Read-only hints on a tool are advice from the server, not a security guarantee. The real controls are
the closed list of expected tool names, the pack validation in investigation.py, and the fact that the
server we launch is our own project code and has no tool that can move money.
"""
import asyncio
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from . import investigation

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EXPECTED_TOOLS = ("lookup_transaction", "build_evidence_timeline", "recommend_action")
_FORBIDDEN_NAME_PARTS = ("refund", "reverse", "credit", "debit", "transfer", "send", "close", "approve")
_SECRET = re.compile(r"(?i)\b[\w-]*(?:api[_-]?key|token|secret|password|passwd|authorization)[\w-]*\s*[=:]\s*\S+|\bsk-[A-Za-z0-9_-]{8,}")
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
DEFAULT_TIMEOUT = 20.0  # seconds for the whole investigation, including starting the server


class ServerRejected(Exception):
    """The server started but its tool list is not the expected read-only set."""


class ToolError(Exception):
    """A tool call came back as an error or without structured data."""


@dataclass
class ServerSpec:
    """How to start the MCP server subprocess. Paths are project-relative; Python is the current one."""
    command: str = field(default_factory=lambda: sys.executable)
    args: list = field(default_factory=lambda: ["-m", "resolveupi.mcp_server"])
    env: dict = field(default_factory=lambda: {"PYTHONPATH": str(PROJECT_ROOT / "src")})
    cwd: str = field(default_factory=lambda: str(PROJECT_ROOT))


def check_tools(tools):
    """Raise ServerRejected unless exactly the three expected read-only tools are offered."""
    names = sorted(t.name for t in tools)
    if names != sorted(EXPECTED_TOOLS):
        raise ServerRejected("unexpected tool list: " + ", ".join(names))
    for t in tools:
        ann = t.annotations
        if ann is None or ann.read_only_hint is not True or ann.destructive_hint is not False:
            raise ServerRejected(f"tool {t.name} is not declared read-only")
        if any(w in t.name for w in _FORBIDDEN_NAME_PARTS):
            raise ServerRejected(f"tool name {t.name} suggests a financial action")
        if list((t.input_schema or {}).get("properties", {})) != ["txn_ref"]:
            raise ServerRejected(f"tool {t.name} takes unexpected parameters")


def redact(text, max_lines=5, max_chars=200):
    """Last lines of server stderr, made safe to show: local paths, user name, secrets and control characters removed."""
    paths = sorted({str(PROJECT_ROOT), str(Path.home()), sys.prefix, sys.base_prefix}, key=len, reverse=True)
    out = []
    for line in text.splitlines()[-max_lines:]:
        for pth in paths:
            line = line.replace(pth, "<path>").replace(pth.replace("\\", "/"), "<path>")
        line = _SECRET.sub("<redacted>", line)
        line = _CONTROL.sub("?", line).strip()
        if line:
            out.append(line[:max_chars])
    return out


async def _run(txn_ref, spec, errlog):
    transport = StdioTransport(command=spec.command, args=list(spec.args), env=dict(spec.env),
                               cwd=spec.cwd, keep_alive=False, log_file=errlog)
    async with Client(transport) as client:
        check_tools(await client.list_tools())
        raw = {}
        for name in EXPECTED_TOOLS:
            res = await client.call_tool(name, {"txn_ref": txn_ref}, raise_on_error=False)
            if res.is_error or not isinstance(res.structured_content, dict):
                raise ToolError(f"tool {name} returned an error or no structured data")
            raw[name] = res.structured_content
        return raw


def investigate(txn_ref, spec=None, timeout=DEFAULT_TIMEOUT):
    """Run the three tools through MCP and return an Investigation (see investigation.py).

    Any failure to connect, discover, call or finish in time becomes a named state with no
    recommendation. Nothing is ever invented to fill the gap.
    """
    spec = spec or ServerSpec()
    # Server stderr (including its start-up banner) goes to a private temp file, never to the terminal. It is
    # read only when something fails, and then only a short redacted tail is shown.
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as errlog:
        def fail(state, message):
            errlog.flush()
            errlog.seek(0)
            return investigation.failure(state, txn_ref, message, redact(errlog.read()))
        try:
            raw = asyncio.run(asyncio.wait_for(_run(txn_ref, spec, errlog), timeout))
        except asyncio.TimeoutError:
            return fail("server_timeout", f"MCP server did not finish within {timeout:g} seconds.")
        except ServerRejected as exc:
            return fail("server_rejected", "MCP server refused: " + str(exc))
        except Exception as exc:  # cannot start, crashed, protocol error, tool error
            kind = "tool_error" if isinstance(exc, ToolError) else "server_unavailable"
            return fail(kind, f"MCP server could not be started or reached, or the call failed ({type(exc).__name__}). "
                              "No recommendation was produced.")
    return investigation.build(txn_ref, raw["lookup_transaction"], raw["build_evidence_timeline"],
                               raw["recommend_action"])
