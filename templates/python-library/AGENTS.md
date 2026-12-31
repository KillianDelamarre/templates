# python-library

Python package for use in other projects.

- `src/python_library/__init__.py`: everything people can import
- `src/python_library/text.py`: example, meant to be replaced
- `src/python_library/py.typed`: tells other projects that the types can be trusted
- `tests/`: tests. Examples in docstrings also run as tests
- `.github/workflows/`: `ci.yml` checks the oldest and newest supported Python; `release.yml` publishes to
  PyPI, by hand

Rules:

- Changing or removing something listed in `__init__.py` breaks other people's code. Raise the major
  version for that (the minor one while it's below 1.0).
- Keep dependencies few and their versions loose (`>=`): every user has to install them too.
- Raise errors for bad input. Don't print, configure logging, or read files and settings on import.
- Public functions have types, and a docstring with an example.

Run `./check.sh` after changes.
