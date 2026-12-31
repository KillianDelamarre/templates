# Recipes

Single files that do one common job. Copy one into your project and change it. Each explains itself at the top.

| Recipe | What it does | Tested |
|---|---|---|
| [`uploads.py`](uploads.py) | Accepts file uploads, with checks on size and type | Yes |
| [`webhooks.py`](webhooks.py) | Receives messages from other services, and checks who sent them | Yes |
| [`ask_model.py`](ask_model.py) | Asks a local AI model, and gets data back instead of loose text | With a stand-in, not a real model |
| [`search_documents.py`](search_documents.py) | Answers questions from your own documents, with a local model | With a stand-in, not a real model |
| [`pdf_to_text.py`](pdf_to_text.py) | Gets text and tables out of a PDF | No |

They also run as they are, with [uv](https://docs.astral.sh/uv/): `uv run recipes/uploads.py`. In a project, install what's listed under
`dependencies` at the top with `uv add`.

The AI ones need [Ollama](https://ollama.com). See [local-ai.md](../docs/local-ai.md).
