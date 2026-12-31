# Working with a local AI model

Everything here runs without AI. To have a model on your own computer write code in a project, you need two
free programs: one that runs the model, and one that lets it read and edit files. No company account is needed.

| Part | Options |
|---|---|
| Runs the model | [Ollama](https://ollama.com), [LM Studio](https://lmstudio.ai), [llama.cpp](https://github.com/ggml-org/llama.cpp) |
| Edits the code | [OpenCode](https://opencode.ai), [aider](https://aider.chat), [Zed](https://zed.dev) |

Any mix works. Each project has one short guide, `AGENTS.md`, in a format that most coding tools read.

## Example with Ollama

Install Ollama, and either OpenCode or aider, from the links above. If the Ollama app is open, set the context length in
its settings and skip the first command, which would say that the address is already in use.

```sh
OLLAMA_CONTEXT_LENGTH=64000 ollama serve      # leave this running
ollama pull MODEL                             # pick one marked "tools" on ollama.com/search?c=tools

# In a second terminal, inside your project, either:
ollama launch opencode
# or, for models that struggle with the above:
OLLAMA_API_BASE=http://127.0.0.1:11434 aider --model ollama_chat/MODEL --read AGENTS.md
```

**Set the context length.** It's how much text the model can see at once. Ollama's default can be as low as 4,000
tokens, about ten pages, and whatever doesn't fit is dropped without a warning. OpenCode needs 64,000 or more.
Aider works with less, because you choose which files it sees.

## Choosing a model

- The model and its context must both fit in graphics memory (on a Mac, the normal memory), or it gets very slow.
  `ollama ps` shows whether it fits.
- Pick the largest recent coding model that fits. New ones come out every month, so check then.
- Try it on a small task in a real project before trusting it with a big one.

## Getting good results

Local models are usually weaker than the big paid ones. These habits make up for much of that:

- Ask for one small change at a time, and name the files. Start a new chat for each task.
- Point at an example: "Add `invoices`, with the same shape as `app/items.py`". Every template has one.
- Have it run the project's check command after each change (it's at the end of `AGENTS.md`), and paste back the errors.
- Commit after each change that works, so a bad one is easy to undo.
- Read what it wrote, above all for passwords, payments and anything that deletes data.

## Keeping it private

- Some of these programs also offer online models. In Ollama, those have `cloud` in their name. To be sure that yours is
  local, turn off the internet and ask it something.
- To use a model on another computer, set `OLLAMA_HOST=0.0.0.0` there and use its address here. Only do that on a
  network you trust: Ollama has no password. The `home-server` template adds one, and a chat page for every device.
- Installing packages still needs the internet. After that, you can work offline.
