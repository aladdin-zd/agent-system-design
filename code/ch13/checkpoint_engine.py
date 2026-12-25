# Reference: agent_core/checkpoint_engine.py
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

MAX_FILE = 20 * 1024 * 1024      # cap single files at 20 MB to prevent repository bloat
SKIP_DIRS = {".git", "node_modules", "target"}


class ShadowCheckpointEngine:
    def __init__(self, workspace_root: Path, store_dir: Path):
        # store_dir: private app data directory keyed by workspace ID, outside the workspace
        self.root = workspace_root.resolve()
        self.store_dir = store_dir
        self.repo_dir = self.store_dir / "repo.git"
        self.covered: set[str] = set()    # files in the last checkpoint
        self.unreadable: list[str] = []   # files it wanted but could not read
        self._init_shadow_repo()

    def _init_shadow_repo(self):
        """Initializes bare shadow repository if absent."""
        if not self.repo_dir.exists():
            self.repo_dir.mkdir(parents=True, exist_ok=True)
            self._git(["init", "--bare"])

    def _git(self, args: list[str], input_bytes: bytes = b"") -> bytes:
        """Executes Git plumbing with clean, isolated environment."""
        # Drop every inherited GIT_* variable, then set only ours
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env["GIT_DIR"] = str(self.repo_dir)
        # Strip all user/global interference
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        env["GIT_CONFIG_GLOBAL"] = os.devnull
        env["LC_ALL"] = "C"
        res = subprocess.run(
            ["git", "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
             "-c", "fastimport.unpackLimit=1", "--bare"] + args,
            cwd=str(self.root), input=input_bytes,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, env=env,
        )
        return res.stdout

    def _scan(self) -> dict[str, list[int]]:
        """Relative path -> (mtime, size) of every kept file. Links and junctions are not followed."""
        found, stack, prefix = {}, [str(self.root)], len(str(self.root)) + 1
        while stack:
            for entry in os.scandir(folder := stack.pop()):
                name = entry.name.lower()
                if entry.is_symlink() or entry.is_junction():
                    continue
                if entry.is_dir():
                    if name not in SKIP_DIRS and not (name == ".agent" and folder == str(self.root)):
                        stack.append(entry.path)
                    continue
                if name == ".git":
                    continue
                info = entry.stat()   # from the folder listing: about ten times faster than os.stat on Windows
                if info.st_size <= MAX_FILE:
                    rel = entry.path[prefix:].replace(os.sep, "/")
                    found[rel] = [info.st_mtime_ns, info.st_size]
        return found

    def create_checkpoint(self, tag: str, message: str = "") -> str:
        """Creates an immutable snapshot with one Git process. Only new and changed files are read."""
        cache_file = self.store_dir / "stat-cache.json"
        cache = json.loads(cache_file.read_text("utf-8")) if cache_file.exists() else {"tree": None, "files": {}}
        old, started = cache["files"], time.time_ns()

        # 1. Scan. 2. Compare: a file with the same time and size as last time is not read again
        found = self._scan()
        changed = [p for p, stat in found.items() if old.get(p) != stat]

        # 3. Stream: raw bytes in, no filters, no hooks, no index
        self.unreadable, blobs = [], []
        for path in changed:
            try:
                blobs.append((path, (self.root / path).read_bytes()))
            except OSError:
                self.unreadable.append(path)
        for path in self.unreadable:
            del found[path]
        text = (message or tag).encode()
        stream = [b"blob\nmark :%d\ndata %d\n%b\n" % (n, len(data), data) for n, (_, data) in enumerate(blobs, 2)]

        # 4. Seal: last tree, minus deleted files, plus changed files, as a commit under its own ref
        stream.append(b"commit refs/checkpoints/%b\nmark :1\ncommitter shadow-checkpoint <shadow@localhost> %d +0000\n"
                      b"data %d\n%b\n" % (tag.encode(), started // 10**9, len(text), text))
        if cache["tree"]:
            stream.append(b'M 040000 %b ""\n' % cache["tree"].encode())
        stream += [b"D %b\n" % path.encode() for path in old if path not in found]
        stream += [b"M 100644 :%d %b\n" % (n, path.encode()) for n, (path, _) in enumerate(blobs, 2)]
        stream.append(b'\nget-mark :1\nls :1 ""\ndone\n')
        out = self._git(["fast-import", "--quiet", "--done", "--force"], b"".join(stream)).decode().split()
        commit, tree = out[0], (out[3] if out[1] != "missing" else None)

        # A file written in the last 2 seconds could change again without a new time: read it again next time
        settled = started - 2_000_000_000
        files = {p: (stat if stat[0] < settled else [0, 0]) for p, stat in found.items()}
        cache_file.write_text(json.dumps({"tree": tree, "files": files}), "utf-8")
        self.covered = set(found)
        return commit

    def _read(self, tag: str, paths: list[str]) -> dict[str, bytes]:
        """Contents of the given files in one checkpoint. Files it does not hold are left out."""
        self._git(["rev-parse", "--verify", f"refs/checkpoints/{tag}"])   # fail here, not half-way
        names = "".join(f"refs/checkpoints/{tag}:{p}\n" for p in paths)
        out, pos, held = self._git(["cat-file", "--batch"], names.encode()), 0, {}
        for path in paths:
            end = out.index(b"\n", pos)
            header = out[pos:end]
            pos = end + 1
            if not header.endswith(b" missing"):
                size = int(header.split()[-1])
                held[path] = out[pos:pos + size]
                pos += size + 1
        return held

    def _inside(self, rel: str) -> Path:
        path = self.root / rel
        if not path.resolve().is_relative_to(self.root) or path.resolve() == self.root:
            raise ValueError(f"path leaves the workspace: {rel}")
        return path

    def restore_checkpoint(self, tag: str, changed: list[str], created: list[str]) -> dict:
        """Puts back the files the broker's journal lists as changed; removes those it lists as created."""
        paths = {rel: self._inside(rel) for rel in [*changed, *created]}   # refuse before touching anything
        target = self._read(tag, [*changed, *created])

        # Mandatory first step: snapshot the live disk, so that this undo can be undone
        safety_tag = f"auto/pre-revert-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%f}"
        self.create_checkpoint(safety_tag)

        report = {"safety_tag": safety_tag, "restored": [], "recreated": [], "deleted": [], "not_covered": []}
        for rel in changed:
            path, exists = paths[rel], paths[rel].exists()
            if rel not in target or (exists and rel not in self.covered):
                report["not_covered"].append(rel)   # no copy to restore, or no copy of what we would overwrite
            elif not exists or path.read_bytes() != target[rel]:
                path.parent.mkdir(parents=True, exist_ok=True)
                temp = path.with_name(path.name + ".restore-tmp")
                temp.write_bytes(target[rel])
                os.replace(temp, path)
                report["restored" if exists else "recreated"].append(rel)
        for rel in created:
            path = paths[rel]
            if not path.exists():
                continue
            if rel in target or rel not in self.covered:
                report["not_covered"].append(rel)
                continue
            path.unlink()
            report["deleted"].append(rel)
            for parent in path.parents:   # prune folders that are now empty
                if parent == self.root or any(parent.iterdir()):
                    break
                parent.rmdir()
        return report
