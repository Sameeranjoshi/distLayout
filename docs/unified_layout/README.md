# Unified layout: index

This folder holds **experiments** that ask whether one decomposition-and-mapping vocabulary can describe data, computation and spatial layouts. It is navigation, not a design specification, and nothing here is library API.

| You want | Go to |
|---|---|
| What each experiment showed and how to rerun it | [`EXPERIMENTS.md`](EXPERIMENTS.md) |
| What the library implements | [`../FEATURES.md`](../FEATURES.md) |
| Commands and environment | [`../DEVELOPMENT.md`](../DEVELOPMENT.md) |
| Earlier design discussion (not active) | [`../archive/`](../archive/README.md), [`../NESTED_LAYOUTS.md`](../NESTED_LAYOUTS.md) |
| Audit of the documents and this preparation | [`../audit/`](../audit/REPOSITORY_PREPARATION.md) |
| The authoritative development workspace (design record, decisions, roadmap, status, milestone TODOs) | [`development/`](development/README.md) |

| File here | Status |
|---|---|
| `REPORT.md`, `THREE_MAPS.md`, `STENCIL_EXPERIMENT.md` | experimental evidence |
| `EXPLORER.md`, `explorer_src/`, `gen_artifacts.py` | infrastructure for the experimental explorer tabs |
| `*.py`, `test_*.py`, `mlir/` | the code and output behind the evidence |
| `explorer.html` | redirect to the explorer's spatial tab |
| `development/` | active development workspace (documentation only; no tests or code) |

`explorer_src/` is read by `examples/gallery.py`; moving it breaks page generation.
