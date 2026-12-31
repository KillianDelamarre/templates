//! The command line: reads arguments and prints results. The work is in other modules.

mod scan;

use std::io::{self, ErrorKind, Write};
use std::path::PathBuf;

use clap::Parser;

/// Shows what takes up the most space in a folder. An example to replace.
#[derive(Parser)]
#[command(version)]
struct Args {
    /// The folder to look in
    #[arg(default_value = ".")]
    folder: PathBuf,

    /// How many entries to show
    #[arg(short = 'n', long, default_value_t = 10)]
    count: usize,
}

fn main() -> anyhow::Result<()> {
    let args = Args::parse();
    let result = scan::scan(&args.folder)?;
    for problem in &result.problems {
        eprintln!("Skipped {problem}");
    }
    match print(&result, args.count) {
        // The reader stopped early, as in `systems-tool | head -1`. That's not an error.
        Err(error) if error.kind() == ErrorKind::BrokenPipe => Ok(()),
        other => Ok(other?),
    }
}

fn print(result: &scan::Scan, count: usize) -> io::Result<()> {
    let mut out = io::stdout().lock();
    for entry in result.entries.iter().take(count) {
        writeln!(out, "{:>9}  {}", scan::readable(entry.bytes), entry.name)?;
    }
    let total = result.entries.iter().map(|entry| entry.bytes).sum();
    writeln!(out, "{:>9}  total", scan::readable(total))
}
