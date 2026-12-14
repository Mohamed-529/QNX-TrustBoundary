# Contributing to QNX-TrustBoundary

1. Never commit compiled binaries (`build/`, `*.bin`, `*.o`), QNX SDK headers/libraries, `.qcow2`/`.raw` VM images, SSH keys, or QNX license files.
2. Edit the canonical codelab Markdown at `codelab/markdown/qnx-invisible-trust-boundary/qnx-invisible-trust-boundary.md` and regenerate `docs/` via `python3 scripts/build_site.py`.
3. Run `python3 -m unittest discover -s tests -p "test_host_*.py" -v` before committing.
