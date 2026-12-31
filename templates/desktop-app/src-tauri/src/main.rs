//! Starts the window, and the commands it can call. The work is in other modules.

// Without this, Windows opens a terminal next to the app.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod scan;

use std::path::PathBuf;

/// `async` runs it outside the main thread, so the window doesn't freeze.
#[tauri::command(async)]
fn scan_folder(folder: PathBuf) -> Result<scan::Scan, String> {
    scan::scan(&folder).map_err(|error| format!("{error:#}"))
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .invoke_handler(tauri::generate_handler![scan_folder])
        .run(tauri::generate_context!())
        .expect("the app couldn't start");
}
