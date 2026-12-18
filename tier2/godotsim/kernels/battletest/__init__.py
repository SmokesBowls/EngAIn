"""Battletest kernels, vendored unchanged (see PROVENANCE.json).

The originals import each other by bare module name (`from chain_mr_sketch import ...`), so the vendored files
are registered under those names here instead of being edited or put on sys.path.
"""
import sys

from . import chain_mr_sketch

sys.modules.setdefault("chain_mr_sketch", chain_mr_sketch)
from . import party_cycle_sketch, propagation_mr_sketch  # noqa: E402

sys.modules.setdefault("party_cycle_sketch", party_cycle_sketch)
sys.modules.setdefault("propagation_mr_sketch", propagation_mr_sketch)
