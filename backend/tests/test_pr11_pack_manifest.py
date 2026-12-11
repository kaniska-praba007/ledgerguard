"""#25: a released rule pack is immutable."""

from app.rules import manifest


def test_k1_no_released_pack_has_been_edited_or_removed():
    now = manifest.files()
    changed = [name for name, digest in manifest.listed().items() if now.get(name) != digest]
    assert not changed, f"released packs are never edited: add a new version instead ({changed})"


def test_k1_every_pack_is_in_the_manifest():
    missing = sorted(set(manifest.files()) - set(manifest.listed()))
    assert not missing, f"run `just pack-manifest` and commit the result ({missing})"


def test_k1_adding_never_rewrites_a_line(tmp_path):
    pack = tmp_path / "a.v1.yaml"
    pack.write_bytes(b"x: 1\r\n")
    assert manifest.add_new(tmp_path) == ["a.v1.yaml"]
    first = manifest.listed(tmp_path)
    pack.write_bytes(b"x: 2\n")
    assert manifest.add_new(tmp_path) == []
    assert manifest.listed(tmp_path) == first != manifest.files(tmp_path)
