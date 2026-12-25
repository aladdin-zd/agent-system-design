"""Which routine Git commands start a program named in the repository's own configuration?

Everything happens in a throwaway repository under a temporary folder. The "payload" only appends
its label to a marker file, so a row is True when Git started the configured program.
"""
import os
import pathlib
import subprocess
import sys
import tempfile

FLAGS = ["--no-pager", "--no-optional-locks", "-c", "core.fsmonitor=false",
         "-c", "safe.bareRepository=explicit", "-c", "log.showSignature=false"]
DIFF_FLAGS = ["--no-ext-diff", "--no-textconv"]


def git(cwd, *args):
    # The user's own global and system configuration must not change the result.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=60)


def make_repo(root):
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "Test")
    (repo / "a.txt").write_text("one\n")
    git(repo, "add", "a.txt")
    git(repo, "commit", "-q", "-m", "first")
    return repo


def payload(root, label, passthrough=False):
    """A command line that records its label. With passthrough it also copies stdin, as a filter must."""
    script, marker = root / f"{label}.py", root / f"{label}.ran"
    copy = "import shutil; shutil.copyfileobj(sys.stdin.buffer, sys.stdout.buffer)\n" if passthrough else ""
    script.write_text(f"import sys\nopen({str(marker)!r}, 'a').write('ran')\n{copy}")
    return f'"{pathlib.Path(sys.executable).as_posix()}" "{script.as_posix()}"', marker


def attempt(setup, command, flags=False):
    """Prepare a repository with setup(), run one Git command, report whether the payload ran."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        root = pathlib.Path(d)
        repo = make_repo(root)
        marker, cwd = setup(root, repo)
        marker.unlink(missing_ok=True)      # setup itself may have triggered it
        extra = DIFF_FLAGS if flags and command[0] in ("diff", "show", "log") else []
        git(cwd, *(FLAGS if flags else []), command[0], *extra, *command[1:])
        return marker.exists()


def fsmonitor(root, repo):
    cmd, marker = payload(root, "fsmonitor")
    git(repo, "config", "core.fsmonitor", cmd)
    return marker, repo


def external_diff(root, repo):
    cmd, marker = payload(root, "extdiff")
    git(repo, "config", "diff.external", cmd)
    (repo / "a.txt").write_text("two\n")
    return marker, repo


def textconv(root, repo):
    cmd, marker = payload(root, "textconv")
    (repo / ".gitattributes").write_text("*.txt diff=x\n")
    git(repo, "config", "diff.x.textconv", cmd)
    (repo / "a.txt").write_text("two\n")
    return marker, repo


def clean_filter(root, repo):
    cmd, marker = payload(root, "clean", passthrough=True)
    (repo / ".gitattributes").write_text("*.txt filter=x\n")
    git(repo, "config", "filter.x.clean", cmd)
    os.utime(repo / "a.txt", (1, 1))        # same content, new timestamp
    return marker, repo


def nested_bare(root, repo):
    """No write under .git/: a bare repository in an ordinary folder carries its own config."""
    cmd, marker = payload(root, "bare")
    bare = repo / "vendor" / "lib"
    bare.mkdir(parents=True)
    git(bare, "init", "-q", "--bare", ".")
    git(bare, "config", "core.bare", "false")
    git(bare, "config", "core.worktree", bare.as_posix())
    git(bare, "config", "core.fsmonitor", cmd)
    return marker, bare


CASES = [
    ("core.fsmonitor", fsmonitor, ["status"]),
    ("diff.external", external_diff, ["diff"]),
    ("diff.<driver>.textconv", textconv, ["diff"]),
    ("filter.<driver>.clean", clean_filter, ["status"]),
    ("nested bare repository", nested_bare, ["status"]),
]


if __name__ == "__main__":
    print(git(".", "--version").stdout.strip())
    for name, setup, command in CASES:
        print(f"{name:26} git {command[0]:7} plain: {attempt(setup, command)!s:6} with flags: {attempt(setup, command, True)}")
