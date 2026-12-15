"""Test-only signed POST /scene/activate client for isolated 8080 handlers.

Unsigned POST /scene/load was retired (D18, 2026-12-14); tests load scenes the way real clients do.
The binding below exists only in memory for tests; it is never written to a policy file.
"""

from __future__ import annotations

import contextlib
import json
import os
import urllib.error
import urllib.request
from unittest import mock

from tier1.engainos.authority.local_signed_transport import SignedRequestVerifier, signed_headers
from tier2.godotsim import scene_activation_intake as sai
from tier2.godotsim.http_handlers import RuntimeHTTPHandler

CLIENT = "test-scene-activator"
SECRET = b"\x07" * 32


@contextlib.contextmanager
def signed_activation():
    """Turn the route on with one in-memory test activator; restore the handler afterwards."""
    saved = RuntimeHTTPHandler.activation_intake
    RuntimeHTTPHandler.activation_intake = sai.SceneActivationIntake(
        SignedRequestVerifier({CLIENT: SECRET}), frozenset({CLIENT}))
    try:
        with mock.patch.dict(os.environ, {sai.FLAG_ENV: "1"}):
            yield
    finally:
        RuntimeHTTPHandler.activation_intake = saved


def activate(base: str, scene: dict, expected) -> tuple[int, dict]:
    """Signed activation of `scene`; `expected` is the stamp last observed, or None for an empty runtime."""
    raw = json.dumps({"scene": scene, "expected_scene_activation": expected}).encode()
    headers = {"Content-Type": "application/json",
               **signed_headers(CLIENT, SECRET, "POST", sai.ACTIVATION_PATH, raw)}
    req = urllib.request.Request(base + sai.ACTIVATION_PATH, data=raw, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as err:
        with err:
            return err.code, json.loads(err.read() or b"{}")
