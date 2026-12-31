# My App

An app for Mac, Windows and Linux. The window is made with React, and the work behind it is done in Rust. The
example shows what takes up space in a folder.

You need Node 24 and [Rust](https://rustup.rs). On a Mac, also run `xcode-select --install`. On Linux and Windows,
install [what Tauri lists](https://tauri.app/start/prerequisites/).

```sh
npm install
npm run dev      # opens the app, and updates it as you edit
npm run check    # every check
npm run build    # makes the installer, in src-tauri/target/release/bundle
```

The first run takes a few minutes, and `src-tauri/target` grows to a few GB. It's safe to delete.

- **The window:** start in `src/app.tsx`.
- **The work:** start in `src-tauri/src/scan.rs`.
- **Name and icon:** set `productName`, `title` and your own `identifier` in `src-tauri/tauri.conf.json`. For the icon,
  run `npm run tauri icon picture.png`. Choose the identifier before others install the app: it decides where
  their data is kept.

## Release

Raise the version in `package.json`, push, then run the Release workflow from the Actions tab on GitHub. It makes
installers for all three systems.

They aren't signed, so Mac and Windows warn people who download them. Signing needs a paid Apple account and a
Windows certificate: https://tauri.app/distribute/sign/macos/
