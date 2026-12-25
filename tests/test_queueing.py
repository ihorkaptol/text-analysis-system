import pytest

from textsys.queueing import characteristics, in_system, load, p0, queue_length, time_in_system, waiting_time


def test_one_processor():
    assert load(1.0, 2.0, 1) == pytest.approx(0.5)
    assert p0(1.0, 2.0, 1) == pytest.approx(0.5)
    assert queue_length(1.0, 2.0, 1) == pytest.approx(0.5)
    assert waiting_time(1.0, 2.0, 1) == pytest.approx(0.5)
    assert time_in_system(1.0, 2.0, 1) == pytest.approx(1.0)


def test_two_processors():
    assert p0(1.0, 1.0, 2) == pytest.approx(1 / 3)
    assert queue_length(1.0, 1.0, 2) == pytest.approx(1 / 3)
    assert time_in_system(1.0, 1.0, 2) == pytest.approx(4 / 3)


@pytest.mark.parametrize("lam, mu, n", [(1.0, 2.0, 1), (3.5, 4.43, 2), (20.0, 2.0, 12)])
def test_little_law(lam, mu, n):
    assert in_system(lam, mu, n) == pytest.approx(lam * time_in_system(lam, mu, n))


def test_characteristics_keys():
    r = characteristics(3.5, 4.43, 4)
    assert list(r) == ["N", "rho", "P0", "L", "w", "U", "m"]


def test_overload_is_rejected():
    with pytest.raises(ValueError):
        p0(10.0, 2.0, 4)
