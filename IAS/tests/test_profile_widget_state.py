"""Regression tests for the profile save widget-state error."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from profile_preferences import queue_profile_preferences, apply_queued_profile_preferences


def test_widget_values_are_not_changed_until_next_run():
    state = {'profile': 'Personal', 'timezone': 'America/Chicago'}
    queue_profile_preferences(state, 'Business', 'America/Jamaica')
    # Simulates the still-active Streamlit run, after widgets were created.
    assert state['profile'] == 'Personal'
    assert state['timezone'] == 'America/Chicago'
    assert state['_next_profile'] == 'Business'
    assert state['_next_timezone'] == 'America/Jamaica'
    # Call before widget creation during the next run.
    apply_queued_profile_preferences(state)
    assert state['profile'] == 'Business'
    assert state['timezone'] == 'America/Jamaica'
    assert '_next_profile' not in state
    assert '_next_timezone' not in state


def test_no_pending_settings_preserves_existing_values():
    state = {'profile': 'Business', 'timezone': 'UTC'}
    apply_queued_profile_preferences(state)
    assert state == {'profile': 'Business', 'timezone': 'UTC'}


def test_invalid_workspace_does_not_queue_changes():
    state = {'profile': 'Personal', 'timezone': 'UTC'}
    try:
        queue_profile_preferences(state, 'Unknown', 'UTC')
    except ValueError:
        pass
    else:
        raise AssertionError('Expected a ValueError for invalid workspace')
    assert '_next_profile' not in state
