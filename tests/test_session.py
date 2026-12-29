from unittest.mock import Mock
import pytest

from utils.session_analysis import input_key, sync_result, analyze_once


def test_repeat_call_reuses_result_and_changed_input_clears():
    state = {}
    key = input_key("a.pdf", b"content", "job")
    other = input_key("a.pdf", b"content", "other")
    run = Mock(return_value={"result": 1})
    assert analyze_once(state, key, True, run) == {"result": 1}
    assert analyze_once(state, key, True, run) == {"result": 1}
    run.assert_called_once()
    assert sync_result(state, other, True) is None
    assert not state


def test_consent_revocation_clears_and_blocks():
    state = {}
    key = input_key("a.pdf", b"data", "")
    run = Mock(return_value={"result": 1})
    analyze_once(state, key, True, run)
    assert sync_result(state, key, False) is None
    with pytest.raises(ValueError):
        analyze_once(state, key, False, run)
    assert not state
    run.assert_called_once()


def test_failure_not_cached():
    run = Mock(side_effect=[RuntimeError("fail"), {"ok": True}])
    state = {}
    key = input_key("a.pdf", b"data", "")
    with pytest.raises(RuntimeError):
        analyze_once(state, key, True, run)
    assert not state
    assert analyze_once(state, key, True, run) == {"ok": True}
