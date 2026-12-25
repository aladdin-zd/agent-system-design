import hashlib
import sqlite3
import sqlite3 as _sqlite

import pytest

from conftest import listing_source, load_listing


@pytest.fixture(scope="module")
def fi():
    return load_listing("ch14/fact_invalidation.py")


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(listing_source("ch14/fact_schema.sql"))
    yield conn
    conn.close()


def add_fact(db, path, sha):
    cur = db.execute(
        "INSERT INTO fact (category,key,value_json,source_path,source_sha256,"
        "byte_offset_start,byte_offset_end,locator,taint) VALUES (?,?,?,?,?,?,?,?,?)",
        ("tolerance", "TOL", '{"val": "0.0001"}', str(path), sha, 0, 4, "line 1", "untrusted_document"),
    )
    return cur.lastrowid


def valid_flag(db, fid):
    return db.execute("SELECT valid FROM fact WHERE fact_id=?", (fid,)).fetchone()[0]


def test_schema_defaults(db):
    fid = add_fact(db, "p", "s")
    assert valid_flag(db, fid) == 1
    assert db.execute("SELECT verified_by, created_at FROM fact").fetchone()[0] is None
    names = {r[1] for r in db.execute("PRAGMA index_list(fact)")}
    assert {"idx_fact_key", "idx_fact_source"} <= names


def test_schema_requires_provenance(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO fact (category,key,value_json) VALUES ('a','b','{}')")


def test_hash_file_matches_hashlib_across_chunk_boundary(fi, tmp_path):
    p = tmp_path / "f.bin"
    data = b"x" * (65536 * 2 + 17)
    p.write_bytes(data)
    assert fi.hash_file(str(p)) == hashlib.sha256(data).hexdigest()
    empty = tmp_path / "e"
    empty.write_bytes(b"")
    assert fi.hash_file(str(empty)) == hashlib.sha256(b"").hexdigest()


def test_unchanged_file_keeps_fact_valid(fi, db, tmp_path):
    p = tmp_path / "src.py"
    p.write_text("TOL = 1")
    sha = fi.hash_file(str(p))
    fid = add_fact(db, p, sha)
    assert fi.is_fact_valid(db, fid, str(p), sha) is True
    assert valid_flag(db, fid) == 1


def test_modified_file_invalidates_fact(fi, db, tmp_path):
    p = tmp_path / "src.py"
    p.write_text("TOL = 1")
    sha = fi.hash_file(str(p))
    fid = add_fact(db, p, sha)
    p.write_text("TOL = 2")
    assert fi.is_fact_valid(db, fid, str(p), sha) is False
    assert valid_flag(db, fid) == 0


def test_missing_file_invalidates_only_that_fact(fi, db, tmp_path):
    p = tmp_path / "gone.py"
    other = add_fact(db, tmp_path / "other.py", "abc")
    fid = add_fact(db, p, "abc")
    assert fi.is_fact_valid(db, fid, str(p), "abc") is False
    assert valid_flag(db, fid) == 0
    assert valid_flag(db, other) == 1
