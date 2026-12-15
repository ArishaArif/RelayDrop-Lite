import pytest

from transport.congestion import RttEstimator


def test_initial_timeout():
    estimator = RttEstimator()

    assert estimator.get_timeout() == 0.5


def test_first_rtt_sample():
    estimator = RttEstimator()

    timeout = estimator.update(0.2)

    assert estimator.est_rtt == pytest.approx(0.2)
    assert estimator.dev_rtt == pytest.approx(0.1)
    assert timeout == pytest.approx(0.6)


def test_second_rtt_sample():
    estimator = RttEstimator()

    estimator.update(0.2)
    timeout = estimator.update(0.3)

    assert estimator.est_rtt == pytest.approx(0.2125)
    assert estimator.dev_rtt == pytest.approx(0.1)
    assert timeout == pytest.approx(0.6125)


def test_invalid_rtt_sample():
    estimator = RttEstimator()

    original_timeout = estimator.get_timeout()

    assert estimator.update(0) == original_timeout
    assert estimator.update(-0.1) == original_timeout