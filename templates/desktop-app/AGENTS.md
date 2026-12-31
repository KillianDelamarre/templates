# desktop-app

Tauri app: a React window (`src/`) that calls Rust (`src-tauri/`).

- `src/app.tsx`: the window. An example, meant to be replaced
- `src/lib/backend.ts`: every call from the window to Rust, with its types
- `src-tauri/src/main.rs`: the commands the window can call
- `src-tauri/src/scan.rs`: example of the work itself, meant to be replaced, with its tests
- `src-tauri/tauri.conf.json`: name, identifier, window and installer settings
- `src-tauri/capabilities/default.json`: what the window may do on the computer
- `.github/workflows/`: `ci.yml` runs every check on GitHub; `release.yml` makes the installers, by hand

To add a command:

1. Write the function in its own Rust module, with a test.
2. Add a `#[tauri::command(async)]` function in `main.rs`, and list it in `generate_handler!`.
3. Add it to `src/lib/backend.ts`. Rust's `folder_name` is `folderName` there.

Rules:

- Files, processes and passwords are handled in Rust. The window only shows things.
- A command checks what it receives, and returns `Result<_, String>` with a message people understand.
- Slow commands need `async`, or the window freezes.
- Add the narrowest permission that works to `capabilities/`. Never load code or pages from the internet.

Run `npm run check` after changes.
