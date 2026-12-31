import { invoke } from '@tauri-apps/api/core'
import { open } from '@tauri-apps/plugin-dialog'

/** Calls to the Rust side. Each matches a command in src-tauri/src/main.rs. */

export type Entry = { name: string; bytes: number }
export type Scan = { entries: Entry[]; problems: string[] }

/** Opens the system's folder picker. Gives null if it's closed without choosing. */
export const chooseFolder = () => open({ directory: true })

export const scanFolder = (folder: string) => invoke<Scan>('scan_folder', { folder })
