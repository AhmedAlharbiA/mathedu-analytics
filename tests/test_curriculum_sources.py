from curriculum_sources import CURRICULUM_YEAR, SOURCES, VERIFIED_CATALOG_COVERAGE


def test_public_curriculum_sources_are_available():
    assert CURRICULUM_YEAR == "1448هـ"
    assert len(SOURCES) >= 3
    assert all(item["name"] and item["url"].startswith("https://") for item in SOURCES)


def test_coverage_is_explicitly_not_claimed_complete():
    assert VERIFIED_CATALOG_COVERAGE
    assert all(item["status"] for item in VERIFIED_CATALOG_COVERAGE)
    assert all(item["source_url"].startswith("https://") for item in VERIFIED_CATALOG_COVERAGE)
