# systems-tool

Command-line program in Rust.

- `src/main.rs`: options and printing
- `src/scan.rs`: example of the work itself, meant to be replaced, with its unit tests
- `tests/cli.rs`: runs the finished program
- `Cargo.toml`: name, version and packages. `rust-toolchain.toml` sets the Rust version
- `.github/workflows/`: `ci.yml` runs every check on GitHub; `release.yml` publishes downloads, by hand

Rules:

- Results go to stdout, problems to stderr, and failures exit with 1.
- Return errors with `anyhow` and say what was being done: `.with_context(|| ...)`. Use `unwrap` only
  in tests.
- `unsafe` is forbidden. If something truly needs it, prefer a well-known package that wraps it.
- One unreadable file shouldn't stop the whole run. Report it and continue.
- Anything that deletes or replaces files shows what it will do, and needs a flag to do it.

Run `./check.sh` after changes.
