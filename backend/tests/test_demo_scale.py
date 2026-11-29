from app.modules.demo.scale import resolve_demo_scale


def test_enterprise_profile_wires_operational_volumes() -> None:
    scale = resolve_demo_scale("enterprise")
    assert scale.students >= 2000
    assert scale.faculty >= 500
    assert scale.non_faculty_staff >= 500
    assert scale.library_catalog_titles >= 5000
    assert scale.hostel_rooms >= 500
    assert scale.parent_accounts >= 1500
    assert scale.copies_per_title >= 3
    assert scale.generator_version.startswith("3.")


def test_unknown_profile_rejected() -> None:
    try:
        resolve_demo_scale("tiny")
    except ValueError as exc:
        assert "tiny" in str(exc)
    else:
        raise AssertionError("expected ValueError")
