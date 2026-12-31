//! Adds up file sizes. An example to replace.

use std::fs;
use std::path::{Path, PathBuf};

use anyhow::{Context, Result};
use serde::Serialize;

#[derive(Serialize)]
pub struct Entry {
    pub name: String,
    pub bytes: u64,
}

#[derive(Serialize)]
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn lists_the_largest_first() {
        let folder = tempfile::tempdir().unwrap();
        fs::create_dir_all(folder.path().join("big/deep")).unwrap();
        fs::write(folder.path().join("big/deep/data"), vec![0; 3000]).unwrap();
        fs::write(folder.path().join("small"), vec![0; 20]).unwrap();

        let found = scan(folder.path()).unwrap();
        let sizes: Vec<_> = found.entries.iter().map(|e| (e.name.as_str(), e.bytes)).collect();
        assert_eq!(sizes, [("big", 3000), ("small", 20)]);
        assert!(found.problems.is_empty());
    }

    #[test]
    fn a_missing_folder_is_explained() {
        let error = scan(Path::new("no-such-folder")).err().unwrap();
        assert!(error.to_string().contains("can't read no-such-folder"));
    }
}
