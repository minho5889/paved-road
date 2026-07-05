# Contributing

Everything happens inside the paved road ([ENGINEERING-STANDARD.md](ENGINEERING-STANDARD.md));
agents additionally follow [CLAUDE.md](CLAUDE.md). Short version: trunk-based branches
(`type/short-slug`), Conventional Commit PR titles (linted), `make check` green before push,
new logic lands with tests in its service's `tests/`, deviations need a decision record.

Dev loop: `make service NAME=x` → edit `src/logic.py` → `make check` → PR.
