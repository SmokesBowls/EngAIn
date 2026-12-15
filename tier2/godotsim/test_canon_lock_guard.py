"""Canon-lock guard in SceneManager.load_scene, the one point every scene write passes."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tier1.engainos.authority import canon_locks
from tier2.godotsim import runtime_core
from tier2.godotsim.scene_manager import CanonLockRefusal
from tier2.godotsim.signed_activation_test_support import activate
from tier2.godotsim.test_scene_activation_protection import _doc, _Runtime


def _runtime():
    with mock.patch.object(runtime_core.EngAInRuntime, "_simulation_loop", lambda self: None):
        rt = runtime_core.EngAInRuntime()
    rt.running = False
    return rt


class CanonLockGuard(unittest.TestCase):
    def test_ordinary_scene_still_loads(self):
        rt = _runtime()
        self.assertEqual(rt.scene_manager.load_scene(_doc("scene.901_plain")), "accepted_new")

    def test_missing_or_invalid_lock_file_refuses_every_write(self):
        with tempfile.TemporaryDirectory() as d:
            for content in (None, "{}"):
                path = Path(d) / "locks.json"
                if content is not None:
                    path.write_text(content, encoding="utf-8")
                with self.subTest(content=content), mock.patch.object(canon_locks, "LOCKS_PATH", path):
                    rt = _runtime()
                    for activate in (False, True):  # registration alone is not a bypass
                        with self.assertRaises(CanonLockRefusal) as ctx:
                            rt.scene_manager.load_scene(_doc("scene.902_any"), activate=activate)
                        self.assertEqual(ctx.exception.reason, "canon_locks_unavailable")
                    self.assertNotIn("scene.902_any", rt.scene_manager.scenes)

    def test_scene_cannot_declare_itself_canon(self):
        rt = _runtime()
        claims = [{"reality_mode": "FINALIZED"}, {"mode": "finalized"}, {"canon": True},
                  {"metadata": {"canonical": True}}]
        for extra in claims:
            with self.subTest(extra=extra), self.assertRaises(CanonLockRefusal) as ctx:
                rt.scene_manager.load_scene({**_doc("scene.903_claim"), **extra})
            self.assertEqual(ctx.exception.reason, "canon_claim_without_lock")
        self.assertNotIn("scene.903_claim", rt.scene_manager.scenes)

    def test_queued_load_from_file_is_guarded(self):
        rt = _runtime()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "scene.json"
            p.write_text('{"scene_id": "scene.904_q", "segments": [], "canon": true}', encoding="utf-8")
            rt._execute_command({"action": "load_scene_from_file", "path": str(p)})
        self.assertNotIn("scene.904_q", rt.scene_manager.scenes)

    def test_http_activation_returns_409_for_a_canon_claim(self):
        server = _Runtime()
        try:
            status, body = activate(server.base, {**_doc("scene.905_http"), "canon": True}, None)
        finally:
            server.close()
        self.assertEqual(status, 409)
        self.assertEqual(body["reason"], "canon_claim_without_lock")


if __name__ == "__main__":
    unittest.main()
