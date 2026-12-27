# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Commit and push generated files, but only after a publication check.

The daily live forecast runs without anyone watching, so this module decides
whether its result may leave the computer:

    1. commit only the files the job produced, nothing else that is staged
    2. hold the push if other commits are still waiting, because those need a
       person to look at them first
    3. run the publication check (a private script kept outside the repository
       that searches for secrets and personal data) and push only if it passes

The path of the check is a local git setting, so it is never published:

    git config publication.check "<path to the check script>"

Without this setting the push goes ahead and says so in the log. Once it is
set, a missing script, an error or a finding all stop the push. A held commit
stays on this computer and goes out with the next run that passes.
"""
import re
import shutil
import subprocess
from pathlib import Path


def git(root, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")


def find_bash(root) -> str | None:
    """The bash of Git for Windows. A plain search could find the Windows
    Subsystem for Linux instead, which does not see the same files."""
    exec_path = Path(git(root, "--exec-path").stdout.strip())
    for folder in exec_path.parents:
        if (folder / "bin" / "bash.exe").exists():
            return str(folder / "bin" / "bash.exe")
    return shutil.which("bash") if exec_path.drive == "" else None


def check_passes(root) -> bool:
    script = git(root, "config", "--get", "publication.check").stdout.strip()
    if not script:
        print("publication check: NOT SET UP, pushing without it", flush=True)
        return True
    bash = find_bash(root)
    if not Path(script).is_file() or bash is None:
        print("publication check: script or bash not found", flush=True)
        return False
    try:
        run = subprocess.run([bash, Path(script).as_posix()], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", timeout=900)
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"publication check: did not finish ({type(error).__name__})", flush=True)
        return False
    print(run.stdout.strip(), flush=True)
    # a check that printed an error did not really run, even if the script ends well
    broken = re.search(r"\bfatal\b|\berror:|command not found|invalid option|No such file", run.stdout)
    return run.returncode == 0 and broken is None and "GATE: clear" in run.stdout


def publish(root, files: list[str], message: str) -> None:
    """Commit these files and push them if the check passes. Stops with a
    message and a non-zero exit code if anything keeps them from going out."""
    added = git(root, "add", "--", *files)
    if added.returncode:
        raise SystemExit(f"NOT PUSHED: git add failed\n{added.stderr}")
    if git(root, "diff", "--cached", "--quiet", "--", *files).returncode:
        done = git(root, "commit", "-m", message, "--", *files)
        if done.returncode:
            raise SystemExit(f"NOT PUSHED: git commit failed\n{done.stdout}{done.stderr}")

    waiting = git(root, "log", "--no-renames", "--name-only", "--format=", "@{upstream}..HEAD")
    if waiting.returncode:
        raise SystemExit(f"NOT PUSHED: no upstream branch to compare with\n{waiting.stderr}")
    others = sorted({f for f in waiting.stdout.splitlines() if f} - {Path(f).as_posix() for f in files})
    if others:
        raise SystemExit("NOT PUSHED: other commits are waiting for a manual check and push:\n  " + "\n  ".join(others[:20]))

    if not check_passes(root):
        raise SystemExit("NOT PUSHED: the publication check did not pass. The commit is kept on this computer.")
    pushed = git(root, "push")
    if pushed.returncode:
        raise SystemExit(f"NOT PUSHED: git push failed\n{pushed.stderr}")
    print("pushed", flush=True)
