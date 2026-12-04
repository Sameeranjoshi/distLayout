"""Shared setup for the headless-browser tests (node + playwright, both optional).

``NODE_PATH`` locates the ``playwright`` npm package. ``CHROMIUM`` names a browser binary to use
instead of Playwright's own download. With neither node, playwright nor a browser the tests skip,
and the skip reason says which is missing. If ``CHROMIUM`` is set, a browser that fails to start is
a test failure, not a skip.
"""

import functools
import os
import shutil
import subprocess

LAUNCH = "chromium.launch({executablePath: process.env.CHROMIUM || undefined})"


@functools.lru_cache(maxsize=None)
def unavailable():
    """Why the browser tests cannot run here, or None if they can."""
    if not shutil.which("node"):
        return "needs node"
    if subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode:
        return "needs the playwright npm package (set NODE_PATH)"
    if os.environ.get("CHROMIUM"):
        return None
    probe = f"require('playwright').{LAUNCH}.then(b => b.close()).catch(() => process.exit(1))"
    if subprocess.run(["node", "-e", probe], capture_output=True, timeout=120).returncode:
        return "playwright has no browser to launch (set CHROMIUM to a Chromium or Chrome binary)"
    return None
