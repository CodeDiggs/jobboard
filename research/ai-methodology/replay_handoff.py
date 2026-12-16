"""Repeat the December 16 handoff checks offline (IJB-METHOD-0075 and 0076).

Run with Python 3.10+ and Git. Supply a directory with unmodified Git blobs in
<commit>/<path> for SOURCES and HOSTS, and UTF-8 GitHub comment body strings
in comments/<numeric-id>.txt for PATCHES. The report identifies each thread.
No network, deployment, application code import or repository write. The only
writes are in a temporary patch directory and an in-memory SQLite test.
"""
import argparse
import ast
import hashlib
import itertools
import json
import re
import sqlite3
import subprocess
import tempfile
from pathlib import Path


TRANSLATION = "623613f4836057051e9607e01d9956976b5e2abc"
VISA = "3aeb301895255c6b59d00c1053a8f919c473b597"
SOURCES = {
    "backend/utils/translation_decoding.py": (TRANSLATION, "4fd06eefcd6c6168b44461c2c4ad132d005cb131"),
    "backend/utils/translation_text.py": (TRANSLATION, "9ded2a5d03b9f3e5db2f4a47742a98df91a5562e"),
    "backend/tests/test_neural_translation_constraints.py": (TRANSLATION, "1f35770b05c9261ff0523253202f6c47738ec29e"),
    "backend/data/reviewed_eeas_traineeships.json": (TRANSLATION, "13484b22ca9f15a44fa88eca2d7c0f177f5ff9d8"),
    "backend/tests/test_occupation_wording.py": (TRANSLATION, "f01418d520254e9995d140e34ce87ed90e51e074"),
    "jobboard-frontend/tests/reading_language.py": (TRANSLATION, "784ba7c90af8ea2888f91fa07748f71fe0383eaa"),
    "jobboard-frontend/tests/live_multilingual_audit.py": (TRANSLATION, "3c79742f8e4fdec88ba0faff3a88b15a334ae211"),
    "jobboard-frontend/tests/live_six_occupations.py": (TRANSLATION, "0f5587f5f3ac21b472a2416963bbacb8cd922058"),
    "backend/utils/visa_monitor.py": (VISA, "bd28f08ba33b9e1bb6528b7ebbd93ace06378b56"),
    "backend/tests/test_visa_directory.py": (VISA, "14ddc208f34fc63bf064b5b414f5ddc2f41346d2"),
    "backend/utils/translation_constraints.py": (TRANSLATION, "8b6c6e8be968aabf1e310650bd83ba6311cbe13d"),
    "backend/utils/listing_translation.py": (TRANSLATION, "33f9e8ba8d93e2c88bcdaf953b9c902ea80ea190"),
}
# Local numbers 142–155 are Translation IDs. 130 is Visa.
# Hash the contents of the diff fence with LF and one terminal line break.
PATCHES = {
    142: (7721096014, "a6db0d7b4e243a983ec1234400fa43f948400ef200b99f6c64990cced7d289b1"),
    149: (7753918171, "a8fd971e996b3be3211b3a761cfb3b5ef07308727a72bc89601d331d19e00925"),
    151: (7754242838, "c59dc03acd8b5b139f1701a7ad68fb8b60e160a2f37454b2d9ce775ae2c777cb"),
    152: (7754919946, "52668ce92db42e33602e10fdab52b1b8e9d1f22cc67b7697509b9c784049a2ff"),
    155: (7755253890, "a2a91ae0a9a0b436c1024f23ed8d0d9c37e2b5aebfee00275d03ce7295d8347c"),
    130: (7754165463, "de2491d87e488a9937d580667efe0eb97604e3e6a25ca609f9b46f1b31b17ffd"),
}
HOSTS = [
    ("34ca6c8a0311ba63d96121ec7ff7d111ae8dd83c", "176cdf9c4b10dba4a220f98ba27faa80ef8ca962"),
    ("1c4abe05e5ecc7c5e785443265a55898b69e8486", "4f1cce06f6de6c4836cccd99847cbcd039cad249"),
    ("0280002d4a4efe51629f98d6f7753970413627a1", "baf5212c4c4603f3036684ee066d246c69f3d2af"),
    ("74aa03e5155602616bdfca9b39c91356cad50ab4", "922aaeeee3b33be211944f6cab900bb6117ffd2f"),
    ("a4b73ae368d1090de57c5d63477b6ee1b3bdd267", "0dc3cd4aca459c9a4bd8baee477c8cc5ec5b1b9f"),
]
DECODER = "backend/utils/translation_decoding.py"
FIXTURE = "backend/tests/test_render_hosting.py"
METHOD = "test_large_country_pages_match_existing_cards_and_skip_filtered_searches"
OLD_PROPOSAL = "55b2e6c39de513c2b5577b7ac7a9ec5bec3ed5a5"
EXPECTED_SET = "93fe3288bc32fe2063cd0e39d92ef29f397859f6a3aac8a4a1696d1594a317a0"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def read(root, rev, path, expected):
    data = (root / rev / path).read_bytes()
    require(blob(data) == expected, f"Unexpected source {rev}/{path}")
    return data


def extract(root):
    patches = {}
    for key, (number, digest) in PATCHES.items():
        body = (root / "comments" / f"{number}.txt").read_text(encoding="utf-8")
        parts = re.findall(r"^\x60{3}diff\n([\s\S]*?\n)\x60{3}", body, re.M)
        require(len(parts) == 1, f"Ambiguous diff in {number}")
        data = parts[0].encode()
        require(hashlib.sha256(data).hexdigest() == digest, f"Changed diff in {number}")
        patches[key] = data
    return patches


def reconstruct(raw, annotated):
    # The earlier comment uses labels instead of unified-diff line numbers.
    first, insert, second, third = re.split(r"^@@ [^\n]* @@\n", annotated.decode(), flags=re.M)
    src = raw.decode()
    for change in (first, second, third):
        old, new = change.splitlines(keepends=True)
        require(old.startswith("-") and new.startswith("+") and src.count(old[1:]) == 1, "Edit mismatch")
        src = src.replace(old[1:], new[1:])
    key = "def retry_spellings("
    require(src.count(key) == 1 and all(s.startswith("+") for s in insert.splitlines()), "Anchor mismatch")
    src = src.replace(key, "".join(s[1:] for s in insert.splitlines(keepends=True)) + key)
    require(blob(src.encode()) == OLD_PROPOSAL, "Unexpected predecessor blob")
    return src.encode()


def trial(inputs, patches, order, expect_failure_at=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for path, data in inputs.items():
            file = root / path
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_bytes(data)
        for step, key in enumerate(order):
            args = ["git", "apply", "--whitespace=error-all"]
            result = subprocess.run(args + ["--check", "-"], cwd=root, input=patches[key], capture_output=True)
            if step == expect_failure_at:
                require(result.returncode == 1 and b"patch does not apply" in result.stderr,
                        f"Expected an inapplicable patch at step {step} of {order}")
                return
            result.check_returncode()
            subprocess.run(args + ["-"], cwd=root, input=patches[key], check=True)
        changed = {}
        for path in sorted(inputs):
            candidate = (root / path).read_bytes()
            if candidate != inputs[path]:
                changed[path] = blob(candidate)
        require(changed, f"No change in {order}")
        manifest = "".join(f"{path},{value}\n" for path, value in changed.items())
        return hashlib.sha256(manifest.encode()).hexdigest()


def proposals(root):
    sources = {p: read(root, rev, p, digest) for p, (rev, digest) in SOURCES.items()}
    patches = extract(root)
    precursor = reconstruct(sources[DECODER], patches[142])
    individual = {k: trial(sources, patches, [k]) for k in patches if k != 142}
    trial({**sources, DECODER: precursor}, patches, [149], expect_failure_at=0)
    trial(sources, patches, [149, 149], expect_failure_at=1)
    results = [trial(sources, patches, order) for order in itertools.permutations((149, 151, 152, 155))]
    require(results == [EXPECTED_SET] * 24, "Order-dependent composition or changed output")
    return dict(predecessor=blob(precursor), individual=individual, matching_orders=len(results),
                combined=results[0], rejected=["142 then 149", "149 twice"])


def placements(sql, default=False):
    # Only the required attempt field is constrained in this reduced schema.
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE placement(id,owner_id,job_id,plan,amount,days,status,title,"
                   "company,description,created_at,attempt INTEGER NOT NULL" + (" DEFAULT 1)" if default else ")"))
        try:
            db.execute(sql)
        except sqlite3.IntegrityError as e:
            require(str(e) == "NOT NULL constraint failed: placement.attempt", str(e))
            return str(e)
        return [x[0] for x in db.execute("SELECT attempt FROM placement ORDER BY id")]
    finally:
        db.close()


def hosting(root):
    model = read(root, HOSTS[0][0], "backend/models.py", "9f021af1cc70aa73fa28643de252d9ef93e14ce2")
    require(b"attempt = db.Column(db.Integer, nullable=False, default=1)" in model, "Model mismatch")
    inserts, methods, texts = [], [], []
    for rev, digest in HOSTS:
        src = read(root, rev, FIXTURE, digest).decode()
        funcs = {x.name: x for x in ast.walk(ast.parse(src))
                 if isinstance(x, ast.FunctionDef) and x.name.startswith("test_")}
        test = ast.get_source_segment(src, funcs[METHOD])
        sql, = re.findall(r"INSERT INTO placement\(.+?;", test, flags=re.S)
        texts.append(src)
        inserts.append(sql)
        methods.append(set(funcs))
    require(texts[0].replace(inserts[0], inserts[1]) == texts[1], "Additional fixture edits")
    require(len(set(inserts[1:])) == 1, "Later insert changed")
    require(methods[3] - methods[4] == {"test_draft_route_measurement"} and
            not methods[4] - methods[3], "Different final test set")
    observed = [placements(sql) for sql in inserts]
    require(observed == ["NOT NULL constraint failed: placement.attempt"] + [[1, 1]] * 4, "Unexpected fixture")
    require(all(placements(sql, True) == [1, 1] for sql in inserts), "Default control failed")
    return dict(sqlite=sqlite3.sqlite_version, attempts=observed, methods=[len(m) for m in methods],
                with_sql_default="two rows at all five revisions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    archive = parser.parse_args().archive
    print(json.dumps(dict(proposals=proposals(archive), hosting=hosting(archive)), sort_keys=True))
