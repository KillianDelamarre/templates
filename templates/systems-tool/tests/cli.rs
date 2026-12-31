//! Runs the finished program the way a person would.

use std::fs;

use assert_cmd::Command;
use tempfile::tempdir;

fn tool() -> Command {
    Command::cargo_bin(env!("CARGO_PKG_NAME")).unwrap()
}

#[test]
fn lists_the_largest_first() {
    let folder = tempdir().unwrap();
    fs::create_dir_all(folder.path().join("big/deep")).unwrap();
    fs::write(folder.path().join("big/deep/data"), vec![0; 3000]).unwrap();
    fs::write(folder.path().join("small"), vec![0; 20]).unwrap();

    let all = "   3.0 KB  big\n     20 B  small\n   3.0 KB  total\n";
    tool().arg(folder.path()).assert().success().stdout(all);
    let first = "   3.0 KB  big\n   3.0 KB  total\n";
    tool().arg(folder.path()).args(["-n", "1"]).assert().success().stdout(first);
}

#[cfg(unix)]
#[test]
fn links_are_not_followed() {
    let folder = tempdir().unwrap();
    std::os::unix::fs::symlink(folder.path(), folder.path().join("loop")).unwrap();
    tool().arg(folder.path()).assert().success();
}

#[test]
fn a_missing_folder_is_explained() {
    let output = tool().arg("no-such-folder").assert().failure().code(1);
    let message = String::from_utf8_lossy(&output.get_output().stderr).into_owned();
    assert!(message.contains("can't read no-such-folder"), "{message}");
}
