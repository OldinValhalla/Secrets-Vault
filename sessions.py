import secrets
import time
import threading

SESSION_LIFETIME = 60 * 60 # 1 hour in seconds.

_sessions = {}

_sessions_lock = threading.Lock()

#store the username only, not the role
#lock around every dict access


def create_session(username): #always makes brand new ID, even if one already exists for that user.
    session_id = secrets.token_urlsafe(32)
    expiration_time = time.time() + SESSION_LIFETIME
    with _sessions_lock:
        _sessions[session_id] = (username, expiration_time)
    return session_id

def get_session(session_id):
    if not isinstance(session_id, str):
        return None
    with _sessions_lock:
        session = _sessions.get(session_id)
        if session:
            username, expiration_time = session
            if time.time() < expiration_time:
                return username
            else:
                del _sessions[session_id]  # Session expired
    return None

def destroy_session(session_id):
    if not isinstance(session_id, str):
        return
    with _sessions_lock:
        if session_id in _sessions:
            del _sessions[session_id]   