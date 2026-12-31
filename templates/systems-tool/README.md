# My App

A fast command-line program written in Rust. It builds to a single file that needs nothing else
installed. You need [Rust](https://rustup.rs).

```sh
cargo run -- --help
cargo run -- ~/Downloads        # shows what takes up the most space there
cargo install --path .          # lets you run systems-tool from any folder
```

Replace the example in `src/scan.rs` with your own work, and the options in `src/main.rs`.

`./check.sh` runs every check.

## Release

On GitHub, set the version in `Cargo.toml`, push, then run the Release workflow from the Actions tab. It
publishes downloads for Linux and Mac, on both Intel and ARM.

Mac users who download the file with a browser must allow it once: `xattr -d com.apple.quarantine <file>`.
