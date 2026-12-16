"""Task s1-2's official tests. They run on your pull request."""

from catalogue import OPEN, clean_code, clean_model, clean_years, load_catalogue, merge


def test_every_way_of_writing_a_part_number():
    for text in ("bp-10101", "BP10101", " BP 10101 ", "bp/10101"):
        assert clean_code(text) == "BP-10101"


def test_every_way_of_writing_a_scooter():
    for text in ("Veltra Zumo 110", "VELTRA ZUMO-110", "Zumo110 Disc (Veltra)", "Zumo110 [Veltra]"):
        assert clean_model(text) == "Zumo 110"


def test_every_way_of_writing_the_months():
    assert clean_years("Mar 2016 to May 2019") == clean_years("03/2016-05/2019") == [201603, 201905]
    assert clean_years("2015-2021") == [201501, 202112]
    assert clean_years("2018-01 onwards") == [201801, OPEN]


def test_lists_that_disagree_keep_only_the_months_both_agree_on():
    def part(first, last):
        return {"code": "A", "years": [first, last], "price": 1}

    assert merge([part(201601, 201906), part(201603, 201905)])[0]["years"] == [201603, 201905]
    assert merge([part(201601, 201612), part(201801, 201812)])[0]["years"] == [0, 0]


def test_the_list_has_each_part_once_and_no_empty_rows():
    parts = load_catalogue()
    assert len(parts) == 24 and len({p["code"] for p in parts}) == 24
    by_code = {p["code"]: p for p in parts}
    assert by_code["BP-10101"]["years"] == [201603, 201905] and by_code["BP-10301"]["price"] == 395
