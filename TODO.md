# TODO

## Quality control - 2027-01-01

- [x] Ruff and Vulture pass locally; no blocking dead-code, import, or complexity issue was detected.
- [x] Keep the parameters reported by Vulture in `protocols.py`; they define the public contract and implementation signatures.
- [ ] When evolving the package, ensure protocols remain in `protocols.py` and models remain in `models.py`.
