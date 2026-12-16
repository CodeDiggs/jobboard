"""Rebuild the December 16 release rehearsal in a new detached worktree.

Run from a full Git checkout containing the revisions below. The worktree
must not already exist. No remote, service or other branch is changed.
"""
import hashlib
from pathlib import Path
import subprocess
import sys

MAIN = "fcf4693d809ae2b95cd099688971fb184d5e11eb"
# PR, common ancestor with MAIN, reviewed head. The final draft has no slot.
REVISIONS = (
    (251, "a96f3e54a6b63db07698c1a522cd82b373cfc936", "c960291f28a97d68aa060fd0e6a96fb25d608f0c"),
    (298, "fcf4693d809ae2b95cd099688971fb184d5e11eb", "79a46d8911f20e0853c7bdea0166e05f86216b4c"),
    (296, "65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d", "623613f4836057051e9607e01d9956976b5e2abc"),
    (300, "1140404c27ae20895600483e3bd4afebbf1837a0", "3aeb301895255c6b59d00c1053a8f919c473b597"),
    (302, "65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d", "45508b8fa012682437da53dc909e2df8654a9063"),
    (305, "fcf4693d809ae2b95cd099688971fb184d5e11eb", "dd256c0908963efd8192e4645b62c8b5bc6845a2"),
    (304, "fcf4693d809ae2b95cd099688971fb184d5e11eb", "a4b73ae368d1090de57c5d63477b6ee1b3bdd267"),
)
EXPECTED = "3c1bf27e69c97697d0b2dd636b4f3af7cf1e21b679688c97bfb06d26454d9d83"
PATHS = ("backend", "jobboard-frontend", "requirements.txt")


def git(*args, cwd=None, data=None):
    return subprocess.run(["git", *args], cwd=cwd, input=data, stdout=subprocess.PIPE, check=True).stdout


def verify(root):
    paths = git("ls-files", "-z", "--", *PATHS, cwd=root).split(b"\0")
    digest = hashlib.sha256()
    for name in sorted(p for p in paths if p):
        digest.update(name + b"\0" + hashlib.sha256((root / name.decode()).read_bytes()).digest())
    print("Application SHA-256", digest.hexdigest(), flush=True)
    if digest.hexdigest() != EXPECTED:
        raise ValueError("Rehearsal source differs from the verified local combination")


def assemble(target):
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    for number, base, head in REVISIONS:
        if git("merge-base", MAIN, head).decode().strip() != base:
            raise ValueError(f"PR #{number} has an unexpected common ancestor")
    git("worktree", "add", "--detach", str(target), MAIN)
    for number, base, head in REVISIONS:
        delta = git("diff", "--binary", "--full-index", "--no-ext-diff", base, head, "--", *PATHS)
        git("apply", "--3way", "--index", "-", cwd=target, data=delta)
        print(f"Applied PR #{number} at {head}", flush=True)
    verify(target)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply a new path for the disposable worktree")
    assemble(Path(sys.argv[1]).absolute())
