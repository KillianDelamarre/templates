# python-library

Describe what it does in a sentence or two.

```python
from python_library import slugify

slugify("Crème Brûlée: a guide!")  # 'creme-brulee-a-guide'
```

## Use it in another project

It doesn't have to be published. With [uv](https://docs.astral.sh/uv/), any of these work:

```sh
uv add --editable ../python-library                    # from a folder. Changes apply at once
uv add git+https://github.com/YOU/python-library       # from GitHub. Add @v0.1.0 for one version
uv add python-library                                  # from PyPI, once published
```

## Work on it

```sh
uv sync
./check.sh
```

Replace the example in `src/python_library/text.py`, and list what people can import in `__init__.py`.

## Publish a version

1. Add a `LICENSE` file, so others are allowed to use it.
2. Once: check that the name is free on https://pypi.org, then add a "pending publisher" at
   https://pypi.org/manage/account/publishing with your GitHub repository, the workflow `release.yml` and
   the environment `pypi`. No password or token is needed.
3. Raise the version with `uv version --bump patch` (or `minor`, `major`), then commit and push.
4. On GitHub, run the Release workflow from the Actions tab.

Anyone can download what's on PyPI, and a version can't be replaced once it's up.
