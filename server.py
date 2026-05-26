"""
MCP server — full PC control for Claude.
Mouse/keyboard automation, browser tabs, notes/ideas, window management.
"""

import webbrowser
import subprocess
import base64
import io
import time
from datetime import datetime
from pathlib import Path

import pyautogui
import pygetwindow as gw
from PIL import Image
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("pc-control")

NOTES_DIR = Path(__file__).parent / "notes"
NOTES_DIR.mkdir(exist_ok=True)

# Safety: pyautogui pause between actions (seconds)
pyautogui.PAUSE = 0.3
# Allow moving to corners (disable failsafe if you want full control)
pyautogui.FAILSAFE = True


# ── Mouse ────────────────────────────────────────────────────────────

@mcp.tool()
def mouse_move(x: int, y: int) -> str:
    """Move the mouse cursor to (x, y) screen coordinates."""
    pyautogui.moveTo(x, y)
    return f"Mouse moved to ({x}, {y})"


@mcp.tool()
def mouse_click(x: int | None = None, y: int | None = None, button: str = "left", clicks: int = 1) -> str:
    """Click at (x, y). Defaults to current position if coords omitted. button: 'left', 'right', 'middle'."""
    pyautogui.click(x=x, y=y, button=button, clicks=clicks)
    pos = f"({x}, {y})" if x is not None else "current position"
    return f"Clicked {button} x{clicks} at {pos}"


@mcp.tool()
def mouse_drag(start_x: int, start_y: int, end_x: int, end_y: int, duration: float = 0.5) -> str:
    """Drag the mouse from (start_x, start_y) to (end_x, end_y)."""
    pyautogui.moveTo(start_x, start_y)
    pyautogui.drag(end_x - start_x, end_y - start_y, duration=duration)
    return f"Dragged from ({start_x}, {start_y}) to ({end_x}, {end_y})"


@mcp.tool()
def mouse_scroll(clicks: int, x: int | None = None, y: int | None = None) -> str:
    """Scroll the mouse wheel. Positive = up, negative = down."""
    pyautogui.scroll(clicks, x=x, y=y)
    direction = "up" if clicks > 0 else "down"
    return f"Scrolled {direction} by {abs(clicks)}"


@mcp.tool()
def get_mouse_position() -> str:
    """Get current mouse cursor position."""
    pos = pyautogui.position()
    return f"({pos.x}, {pos.y})"


# ── Keyboard ─────────────────────────────────────────────────────────

@mcp.tool()
def type_text(text: str, interval: float = 0.02) -> str:
    """Type text using the keyboard. Works in whatever window is focused."""
    pyautogui.typewrite(text, interval=interval) if text.isascii() else pyautogui.write(text)
    return f"Typed {len(text)} characters"


@mcp.tool()
def press_key(key: str) -> str:
    """Press a single key. Examples: 'enter', 'tab', 'escape', 'f5', 'space', 'backspace', 'delete'."""
    pyautogui.press(key)
    return f"Pressed {key}"


@mcp.tool()
def hotkey(keys: str) -> str:
    """Press a keyboard shortcut. Pass keys as a comma-separated string.
    Example: hotkey(keys='ctrl, shift, t') for Ctrl+Shift+T.
    Example: hotkey(keys='alt, f4') for Alt+F4."""
    key_list = [k.strip() for k in keys.split(",") if k.strip()]
    pyautogui.hotkey(*key_list)
    return f"Pressed {'+'.join(key_list)}"


# ── Screenshot (so Claude can "see" the screen) ─────────────────────

@mcp.tool()
def screenshot(region: list[int] | None = None, max_width: int = 1280, quality: int = 60) -> str:
    """Take a screenshot. Returns base64-encoded JPEG (compressed).
    Optional region: [x, y, width, height].
    max_width: maximum width in pixels — image is scaled down proportionally if wider (default 1280).
    quality: JPEG quality 1-95 (default 60, lower = smaller file)."""
    if region and len(region) == 4:
        img = pyautogui.screenshot(region=tuple(region))
    else:
        img = pyautogui.screenshot()

    # Resize if wider than max_width (maintain aspect ratio)
    if img.width > max_width:
        ratio = max_width / img.width
        new_height = int(img.height * ratio)
        img = img.resize((max_width, new_height), Image.LANCZOS)

    # Convert to RGB (JPEG doesn't support alpha) and compress
    if img.mode == "RGBA":
        img = img.convert("RGB")

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=quality, optimize=True)
    b64 = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/jpeg;base64,{b64}"


@mcp.tool()
def get_screen_size() -> str:
    """Get screen resolution."""
    w, h = pyautogui.size()
    return f"{w}x{h}"


# ── Window Management ────────────────────────────────────────────────

@mcp.tool()
def list_windows() -> str:
    """List all visible windows with their titles."""
    windows = gw.getAllWindows()
    visible = [w for w in windows if w.title.strip() and w.visible]
    lines = []
    for w in visible:
        lines.append(f"'{w.title}' — pos:({w.left},{w.top}) size:{w.width}x{w.height}")
    return "\n".join(lines) if lines else "No visible windows"


@mcp.tool()
def focus_window(title: str) -> str:
    """Bring a window to the foreground by (partial) title match."""
    windows = gw.getWindowsWithTitle(title)
    if not windows:
        return f"No window matching '{title}'"
    win = windows[0]
    try:
        if win.isMinimized:
            win.restore()
        win.activate()
        return f"Focused: '{win.title}'"
    except Exception as e:
        return f"Found '{win.title}' but couldn't focus: {e}"


@mcp.tool()
def minimize_window(title: str) -> str:
    """Minimize a window by title."""
    windows = gw.getWindowsWithTitle(title)
    if not windows:
        return f"No window matching '{title}'"
    windows[0].minimize()
    return f"Minimized '{windows[0].title}'"


@mcp.tool()
def maximize_window(title: str) -> str:
    """Maximize a window by title."""
    windows = gw.getWindowsWithTitle(title)
    if not windows:
        return f"No window matching '{title}'"
    windows[0].maximize()
    return f"Maximized '{windows[0].title}'"


@mcp.tool()
def resize_window(title: str, width: int, height: int) -> str:
    """Resize a window by title."""
    windows = gw.getWindowsWithTitle(title)
    if not windows:
        return f"No window matching '{title}'"
    windows[0].resizeTo(width, height)
    return f"Resized '{windows[0].title}' to {width}x{height}"


@mcp.tool()
def move_window(title: str, x: int, y: int) -> str:
    """Move a window to (x, y) position."""
    windows = gw.getWindowsWithTitle(title)
    if not windows:
        return f"No window matching '{title}'"
    windows[0].moveTo(x, y)
    return f"Moved '{windows[0].title}' to ({x}, {y})"


# ── Browser ──────────────────────────────────────────────────────────

@mcp.tool()
def open_url(url: str) -> str:
    """Open a URL in the default browser."""
    webbrowser.open(url)
    return f"Opened {url}"


@mcp.tool()
def open_urls(urls: list[str]) -> str:
    """Open multiple URLs as tabs in the default browser."""
    for url in urls:
        webbrowser.open(url)
    return f"Opened {len(urls)} tabs"


# ── Applications ─────────────────────────────────────────────────────

@mcp.tool()
def open_app(app_name: str) -> str:
    """Launch an application by name or path. Examples: 'notepad', 'code', 'discord'."""
    try:
        subprocess.Popen(app_name, shell=True)
        return f"Launched {app_name}"
    except Exception as e:
        return f"Failed to launch {app_name}: {e}"


# ── Notes & Ideas ────────────────────────────────────────────────────

@mcp.tool()
def take_note(title: str, content: str, tags: list[str] | None = None) -> str:
    """Save a note or idea to disk as markdown."""
    timestamp = datetime.now().isoformat()
    slug = title.lower().replace(" ", "-")
    slug = "".join(c for c in slug if c not in '<>:"/\\|?*')

    note = f"# {title}\n\n"
    note += f"**Created:** {timestamp}\n"
    if tags:
        note += f"**Tags:** {', '.join(tags)}\n"
    note += f"\n{content}\n"

    path = NOTES_DIR / f"{slug}.md"
    path.write_text(note, encoding="utf-8")
    return f"Saved note: {path}"


@mcp.tool()
def list_notes() -> str:
    """List all saved notes."""
    files = sorted(NOTES_DIR.glob("*.md"))
    if not files:
        return "No notes yet."
    return "\n".join(f"- {f.stem}" for f in files)


@mcp.tool()
def read_note(title: str) -> str:
    """Read a note by title (or partial match)."""
    slug = title.lower().replace(" ", "-")
    exact = NOTES_DIR / f"{slug}.md"
    if exact.exists():
        return exact.read_text(encoding="utf-8")
    for f in NOTES_DIR.glob("*.md"):
        if slug in f.stem:
            return f.read_text(encoding="utf-8")
    return f"No note matching '{title}'"


@mcp.tool()
def search_notes(query: str) -> str:
    """Search through all notes for a keyword."""
    results = []
    for f in NOTES_DIR.glob("*.md"):
        content = f.read_text(encoding="utf-8")
        if query.lower() in content.lower():
            for line in content.splitlines():
                if query.lower() in line.lower():
                    results.append(f"**{f.stem}**: {line.strip()}")
                    break
    return "\n".join(results) if results else f"No notes contain '{query}'"


@mcp.tool()
def delete_note(title: str) -> str:
    """Delete a note by title."""
    slug = title.lower().replace(" ", "-")
    path = NOTES_DIR / f"{slug}.md"
    if path.exists():
        path.unlink()
        return f"Deleted {title}"
    return f"No note named '{title}'"


# ── Clipboard ────────────────────────────────────────────────────────

@mcp.tool()
def get_clipboard() -> str:
    """Get current clipboard contents."""
    result = subprocess.run(
        ["powershell", "-Command", "Get-Clipboard"],
        capture_output=True, text=True
    )
    return result.stdout.strip() or "(clipboard is empty)"


@mcp.tool()
def set_clipboard(text: str) -> str:
    """Copy text to the clipboard."""
    # Use stdin pipe to avoid shell injection
    subprocess.run(
        ["powershell", "-Command", "$input | Set-Clipboard"],
        input=text, capture_output=True, text=True
    )
    return "Copied to clipboard"


# ── System ───────────────────────────────────────────────────────────

@mcp.tool()
def run_command(command: str) -> str:
    """Run a shell command and return its output."""
    try:
        result = subprocess.run(
            command, shell=True,
            capture_output=True, text=True, timeout=30
        )
        output = result.stdout.strip()
        if result.returncode != 0:
            output += f"\n[stderr]: {result.stderr.strip()}"
        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return "Command timed out (30s limit)"


@mcp.tool()
def wait(seconds: float) -> str:
    """Wait for a specified number of seconds. Useful between UI actions."""
    time.sleep(seconds)
    return f"Waited {seconds}s"


# ── Composite Actions (high-level helpers) ───────────────────────────

@mcp.tool()
def open_notepad_and_write(title: str, content: str) -> str:
    """Open Notepad, type a title and content. A quick way to jot down an idea visually."""
    subprocess.Popen("notepad.exe")
    time.sleep(1)
    pyautogui.typewrite(title + "\n\n", interval=0.02) if title.isascii() else None
    pyautogui.typewrite(content, interval=0.01) if content.isascii() else None
    return f"Opened Notepad and typed note: {title}"


@mcp.tool()
def find_and_click_image(image_path: str, confidence: float = 0.8) -> str:
    """Find an image on screen and click it. Useful for clicking buttons/icons by appearance."""
    try:
        location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
        if location:
            pyautogui.click(location)
            return f"Clicked image at ({location.x}, {location.y})"
        return "Image not found on screen"
    except Exception as e:
        return f"Error: {e}"


# ── Playwright Browser (multi-session support) ──────────────────────

_playwright = None
_browser = None
_sessions: dict = {}  # name -> Page


async def _ensure_playwright():
    """Lazily start Playwright browser engine."""
    global _playwright, _browser
    if _browser is not None:
        return
    from playwright.async_api import async_playwright
    _playwright = await async_playwright().start()
    _browser = await _playwright.chromium.launch(headless=False)


async def _get_session(session: str = "default"):
    """Get or create a named browser session (separate tab/context)."""
    await _ensure_playwright()
    if session not in _sessions:
        _sessions[session] = await _browser.new_page(viewport={"width": 1280, "height": 720})
    return _sessions[session]


@mcp.tool()
async def browser_goto(url: str, session: str = "default") -> str:
    """Navigate the headless browser to a URL. Returns the page title.
    Use session parameter to operate on a named browser session (for parallel testing)."""
    page = await _get_session(session)
    await page.goto(url, wait_until="networkidle", timeout=30000)
    title = await page.title()
    return f"[{session}] Navigated to {url} — title: {title}"


@mcp.tool()
async def browser_screenshot(path: str = "screenshot.png", full_page: bool = False, session: str = "default") -> str:
    """Take a screenshot of the headless browser page. Saves to the given path
    (relative paths resolve against the current working directory).
    Use full_page=True to capture the entire scrollable page."""
    page = await _get_session(session)
    await page.screenshot(path=path, full_page=full_page)
    return f"Screenshot saved to {path}"


@mcp.tool()
async def browser_click(selector: str, session: str = "default") -> str:
    """Click an element in the headless browser by CSS selector.
    Examples: 'button:has-text(\"Templates\")', '#my-id', '.my-class'"""
    page = await _get_session(session)
    await page.click(selector, timeout=5000)
    return f"[{session}] Clicked: {selector}"


@mcp.tool()
async def browser_fill(selector: str, value: str, session: str = "default") -> str:
    """Fill a text input in the headless browser.
    Example: browser_fill(selector='input[name=\"email\"]', value='test@example.com')"""
    page = await _get_session(session)
    await page.fill(selector, value, timeout=5000)
    return f"[{session}] Filled {selector} with '{value}'"


@mcp.tool()
async def browser_text(selector: str = "body", session: str = "default") -> str:
    """Get the text content of an element. Defaults to entire page body.
    Useful to check what's rendered without a screenshot."""
    page = await _get_session(session)
    el = await page.query_selector(selector)
    if el:
        text = await el.inner_text()
        if len(text) > 3000:
            text = text[:3000] + "\n... (truncated)"
        return text
    return f"Element not found: {selector}"


@mcp.tool()
async def browser_eval(expression: str, session: str = "default") -> str:
    """Evaluate a JavaScript expression in the headless browser page.
    Example: browser_eval(expression='document.title')"""
    page = await _get_session(session)
    result = await page.evaluate(expression)
    return str(result)


@mcp.tool()
async def browser_close(session: str = "default") -> str:
    """Close a browser session. Pass 'all' to close everything."""
    global _playwright, _browser
    if session == "all":
        for name, page in list(_sessions.items()):
            await page.close()
        _sessions.clear()
        if _browser:
            await _browser.close()
            _browser = None
        if _playwright:
            await _playwright.stop()
            _playwright = None
        return "All browser sessions closed"
    if session in _sessions:
        await _sessions[session].close()
        del _sessions[session]
        return f"Session '{session}' closed"
    return f"No session named '{session}'"


@mcp.tool()
async def browser_list_sessions() -> str:
    """List all active browser sessions."""
    if not _sessions:
        return "No active sessions"
    lines = []
    for name, page in _sessions.items():
        url = page.url
        lines.append(f"- {name}: {url}")
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
