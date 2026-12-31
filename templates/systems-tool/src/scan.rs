//! Adds up file sizes.

use std::fs;
use std::path::{Path, PathBuf};

use anyhow::{Context, Result};

pub struct Entry {
    pub name: String,
    pub bytes: u64,
}

pub struct Scan {
    /// The files and folders directly inside the one scanned, largest first.
    pub entries: Vec<Entry>,
    /// What couldn't be read, and why.
    pub problems: Vec<String>,
}

pub fn scan(folder: &Path) -> Result<Scan> {
    let mut problems = Vec::new();
    let mut entries = Vec::new();
    let found = fs::read_dir(folder).with_context(|| format!("can't read {}", folder.display()))?;
    for item in found {
        let item = item.with_context(|| format!("can't read {}", folder.display()))?;
        entries.push(Entry {
            name: item.file_name().to_string_lossy().into_owned(),
            bytes: size(item.path(), &mut problems),
        });
    }
    entries.sort_by(|a, b| b.bytes.cmp(&a.bytes).then_with(|| a.name.cmp(&b.name)));
    Ok(Scan { entries, problems })
}

/// The size of a file, or of everything in a folder. Links aren't followed, so they can't loop.
fn size(path: PathBuf, problems: &mut Vec<String>) -> u64 {
    let mut total = 0;
    // A list instead of recursion, so very deep folders can't overflow the stack.
    let mut waiting = vec![path];
    while let Some(path) = waiting.pop() {
        let step = fs::symlink_metadata(&path).and_then(|info| {
            if info.is_dir() {
                for item in fs::read_dir(&path)? {
                    waiting.push(item?.path());
                }
            } else {
                total += info.len();
            }
            Ok(())
        });
        if let Err(error) = step {
            problems.push(format!("{}: {error}", path.display()));
        }
    }
    total
}

pub fn readable(bytes: u64) -> String {
    let mut value = bytes as f64;
    for unit in ["B", "KB", "MB", "GB"] {
        // 999.95 would be shown as 1000.0, so move on to the next unit before that.
        if value < 999.95 {
            return if unit == "B" { format!("{bytes} B") } else { format!("{value:.1} {unit}") };
        }
        value /= 1000.0;
    }
    format!("{value:.1} TB")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sizes_are_readable() {
        for (bytes, expected) in [
            (0, "0 B"),
            (999, "999 B"),
            (1500, "1.5 KB"),
            (999_999, "1.0 MB"),
            (2_000_000_000_000, "2.0 TB"),
        ] {
            assert_eq!(readable(bytes), expected);
        }
    }
}
