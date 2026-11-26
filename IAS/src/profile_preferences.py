"""Safe profile-widget state transitions for the IAS Streamlit pilot.

Streamlit does not allow setting a widget's keyed session state after the
widget has been instantiated during the same application run.
"""


def queue_profile_preferences(session_state, workspace: str, timezone: str) -> None:
    """Schedule widget-backed preferences to change on the next rerun."""
    if workspace not in ('Personal', 'Business'):
        raise ValueError('Unsupported workspace')
    if not timezone:
        raise ValueError('Time zone must not be empty')
    session_state['_next_profile'] = workspace
    session_state['_next_timezone'] = timezone


def apply_queued_profile_preferences(session_state) -> None:
    """Call before rendering sidebar widgets with keys profile/timezone."""
    if '_next_profile' in session_state:
        session_state['profile'] = session_state.pop('_next_profile')
    if '_next_timezone' in session_state:
        session_state['timezone'] = session_state.pop('_next_timezone')
