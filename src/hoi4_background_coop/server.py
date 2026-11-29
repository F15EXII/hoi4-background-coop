"""Small GUI-only tool surface using the official MCP SDK."""
import base64
import sys
from typing import Literal
from mcp.server import MCPServer
from mcp_types import CallToolResult, ImageContent
from . import __version__
from .config import load_config

_backend = None
_ocr = None


def backend():
    global _backend
    if sys.platform != "win32":
        raise RuntimeError("The live game adapter requires Windows")
    if _backend is None:
        from . import backend as native
        native.configure(load_config())
        _backend = native
    return _backend


server = MCPServer("HOI4 Background Co-op", version=__version__, instructions=(
    "Operate only the configured agent client on its private desktop. "
    "View coordinates refer to the scaled image (at most 1100x680). "
    "A submitted input is not proof of a game result. Reobserve important actions. "
    "This adapter does not provide console commands, hidden game state or tactical automation."
))


@server.tool()
def status() -> dict:
    """Read bound-client process/desktop status. Does not certify a multiplayer connection."""
    return backend().status()


@server.tool()
def launch() -> dict:
    """Launch the configured agent client on its private desktop. Refuse duplicates."""
    return backend().launch()


@server.tool()
def close() -> dict:
    """Request a normal close of the agent client. Save needed progress in-game first."""
    return backend().close()


@server.tool()
def view(format: Literal["text", "image"] = "text") -> CallToolResult:
    """Observe only the private game window. Prefer OCR; use image for ambiguous screens."""
    global _ocr
    from mcp_types import TextContent
    import json
    native = backend()
    with native.mutex("Input"):
        data = native.snapshot()
    if format == "image":
        return CallToolResult(content=[ImageContent(data=base64.b64encode(data).decode(), mimeType="image/jpeg")])
    if _ocr is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as exc:
            raise RuntimeError("Install the OCR extra: pip install 'hoi4-background-coop[ocr]'") from exc
        _ocr = RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)
    rows, _ = _ocr(data, use_cls=False)
    labels = [{"text": text, "x": round(sum(p[0] for p in box)/4),
               "y": round(sum(p[1] for p in box)/4)} for box, text, confidence in rows or []]
    return CallToolResult(content=[TextContent(type="text", text=json.dumps({"labels": labels}, ensure_ascii=False))])


@server.tool()
def click(x: int, y: int, button: Literal["left", "right", "middle"] = "left") -> dict:
    """Click coordinates from the most recent view, then reobserve to confirm."""
    native = backend()
    with native.mutex("Input"):
        return native.click(x, y, button=button)


@server.tool()
def drag(points: list[dict[str, int]], button: Literal["left", "right", "middle"] = "left") -> dict:
    """Drag through 2-12 current-view points: selection, battle-plan drawing or middle-button panning."""
    if not 2 <= len(points) <= 12 or any(set(p) != {"x", "y"} for p in points):
        raise ValueError("Supply 2-12 points with exactly x and y")
    native = backend()
    with native.mutex("Input"):
        return native.pointer([(p["x"], p["y"]) for p in points], button)


@server.tool()
def scroll(x: int, y: int, direction: Literal["up", "down"], steps: int = 1) -> dict:
    """Send 1-12 wheel steps to the private window at a current-view coordinate."""
    native = backend()
    with native.mutex("Input"):
        return native.scroll(x, y, direction, steps)


@server.tool()
def type_text(text: str, replace: bool = False) -> dict:
    """Type into an already focused game field. replace clears that field first; recheck the value."""
    native = backend()
    with native.mutex("Input"):
        return native.type_text(text, replace)


@server.tool()
def key(action: Literal["confirm", "back", "pause_resume"]) -> dict:
    """Send a named menu key. The game's multiplayer permissions determine pause behavior."""
    native = backend()
    with native.mutex("Input"):
        return native.menu_action(action)


@server.tool()
def sequence(steps: list[dict]) -> dict:
    """Batch 1-8 already observed, stable clicks/menu keys. Stop if the bound process changes."""
    if not 1 <= len(steps) <= 8:
        raise ValueError("Supply 1-8 steps")
    native = backend()
    for step in steps:
        if not isinstance(step, dict) or not (
            (set(step) == {"action"} and step["action"] in native.MENU_KEYS)
            or (set(step) in ({"x", "y"}, {"x", "y", "button"})
                and type(step["x"]) is int and type(step["y"]) is int
                and step.get("button", "left") in ("left", "right", "middle"))
        ):
            raise ValueError("Each step must be a named menu key or a current-view coordinate")
    with native.mutex("Input"):
        pid, results = native.instance_pid(), []
        for step in steps:
            try:
                if not pid or pid != native.instance_pid():
                    raise RuntimeError("The bound game process changed")
                results.append(native.menu_action(step["action"]) if "action" in step else
                               native.click(step["x"], step["y"], button=step.get("button", "left")))
            except Exception as exc:
                return {"submitted": results, "failed_step": len(results)+1, "reason": str(exc)}
    return {"submitted": results, "confirmed": False}


def main():
    server.run(transport="stdio")
