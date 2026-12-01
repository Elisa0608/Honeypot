import pytest

from scripts import simulate_attacks


def test_check_target_allows_loopback():
    simulate_attacks.check_target("127.0.0.1")


def test_check_target_refuses_public_ip():
    with pytest.raises(SystemExit):
        simulate_attacks.check_target("8.8.8.8")
