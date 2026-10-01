import uuid
from typing import Optional, Set
import streamlit as st
import streamlit.components.v1 as components
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from backend import config
from frontend import api_client

# Session token valid for 30 days
SESSION_MAX_AGE = 30 * 24 * 3600

serializer = URLSafeTimedSerializer(config.SECRET_KEY, salt="tttn-session-salt-2026")

# In-memory revocation set for logged-out tokens to guarantee sessions cannot be reused
_REVOKED_TOKENS: Set[str] = set()


def revoke_session_token(token: str):
    """Revokes a session token and its unique tid so it can never be verified or restored."""
    if not token:
        return
    token_str = token.strip()
    _REVOKED_TOKENS.add(token_str)
    try:
        data = serializer.loads(token_str, max_age=SESSION_MAX_AGE)
        tid = data.get("tid")
        if tid:
            _REVOKED_TOKENS.add(tid)
    except Exception:
        pass


def is_session_token_revoked(token: str) -> bool:
    """Checks whether a session token has been revoked."""
    if not token:
        return True
    return token.strip() in _REVOKED_TOKENS


def create_session_token(user_id: str) -> str:
    """Generates a secure, unique signed session token containing user_id and fresh tid."""
    return serializer.dumps({"user_id": str(user_id), "tid": uuid.uuid4().hex})


def verify_session_token(token: str) -> Optional[str]:
    """Validates the session token and returns the user_id if valid, else None."""
    if not token or is_session_token_revoked(token):
        return None
    try:
        data = serializer.loads(token, max_age=SESSION_MAX_AGE)
        tid = data.get("tid")
        if tid and is_session_token_revoked(tid):
            return None
        return data.get("user_id")
    except (SignatureExpired, BadSignature, Exception):
        return None


def set_login_session(user: dict):
    """
    Saves user into session_state and query_params.
    Clears any prior logout markers.
    """
    st.session_state.pop("_logged_out", None)
    st.session_state.user = user
    st.session_state.role = user.get("role")
    user_id = user.get("id") or user.get("username")
    token = create_session_token(str(user_id))
    st.query_params.clear()
    st.query_params["session"] = token
    st.session_state["_session_synced_token"] = token
    sync_token_to_local_storage(token)


def clear_login_session():
    """
    Clears user session completely:
    1. Blacklists current session token so it cannot be revived.
    2. Resets all session states.
    3. Clears URL query params.
    4. Purges browser localStorage across frames.
    """
    # 1. Revoke existing tokens
    current_token = st.query_params.get("session") or st.session_state.get("_session_synced_token")
    if current_token:
        revoke_session_token(current_token)

    # 2. Reset session states
    st.session_state.user = None
    st.session_state.role = None
    st.session_state.chat_history = []
    st.session_state.pop("_session_synced_token", None)
    st.session_state["_logged_out"] = True

    # 3. Clear query parameters
    st.query_params.clear()
    st.query_params["logout"] = "1"

    # 4. Clear browser localStorage
    clear_local_storage()


def sync_token_to_local_storage(token: str):
    """Inlines a JS snippet to store the session token in browser localStorage across parent/top windows."""
    components.html(
        f"""
        <script>
        (function() {{
            try {{
                if (window.parent && window.parent.localStorage) {{
                    window.parent.localStorage.setItem("tttn_session", "{token}");
                }}
            }} catch (e) {{}}
            try {{
                if (window.top && window.top.localStorage) {{
                    window.top.localStorage.setItem("tttn_session", "{token}");
                }}
            }} catch (e) {{}}
            try {{
                window.localStorage.setItem("tttn_session", "{token}");
            }} catch (e) {{}}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


def clear_local_storage():
    """Inlines a JS snippet to thoroughly remove session token and clean URL parameters."""
    components.html(
        """
        <script>
        (function() {
            // Remove from all reachable localStorage instances
            try { window.localStorage.removeItem("tttn_session"); } catch (e) {}
            try { if (window.parent && window.parent.localStorage) window.parent.localStorage.removeItem("tttn_session"); } catch (e) {}
            try { if (window.top && window.top.localStorage) window.top.localStorage.removeItem("tttn_session"); } catch (e) {}

            // Clean parent / top window URL search params without page reload
            try {
                var pWin = window.parent || window.top || window;
                if (pWin && pWin.location && pWin.history) {
                    var u = new URL(pWin.location.href);
                    if (u.searchParams.has("session") || u.searchParams.has("logout")) {
                        u.searchParams.delete("session");
                        u.searchParams.delete("logout");
                        var newSearch = u.searchParams.toString();
                        pWin.history.replaceState({}, "", u.pathname + (newSearch ? "?" + newSearch : ""));
                    }
                }
            } catch (e) {}
        })();
        </script>
        """,
        height=0,
        width=0,
    )


def sync_current_session():
    """
    Ensures that an active logged-in user maintains their session token
    in query_params and browser localStorage without redundant writes.
    """
    if st.session_state.get("_logged_out"):
        return

    user = st.session_state.get("user")
    if not user:
        return

    user_id = user.get("id") or user.get("username")
    if not user_id:
        return

    current_token = st.query_params.get("session")
    if not current_token or is_session_token_revoked(current_token):
        current_token = create_session_token(str(user_id))
        st.query_params["session"] = current_token

    if st.session_state.get("_session_synced_token") != current_token:
        sync_token_to_local_storage(current_token)
        st.session_state["_session_synced_token"] = current_token


def try_restore_session() -> bool:
    """
    Attempts to restore user session if st.session_state.user is not yet populated:
    1. Checks if explicit logout occurred in state or URL params.
    2. First checks st.query_params['session'].
    3. If valid and not revoked, fetches user and populates session_state.
    Returns True if session is active/restored, False otherwise.
    """
    if st.session_state.get("_logged_out") or st.query_params.get("logout") == "1":
        st.session_state.user = None
        st.session_state.role = None
        return False

    if st.session_state.get("user"):
        sync_current_session()
        return True

    token = st.query_params.get("session")
    if not token or is_session_token_revoked(token):
        if token:
            st.query_params.clear()
            clear_local_storage()
        return False

    user_id = verify_session_token(token)
    if not user_id:
        st.query_params.clear()
        clear_local_storage()
        return False

    ok, user_data = api_client.get_user(user_id)
    if ok and isinstance(user_data, dict) and (user_data.get("id") or user_data.get("username")):
        st.session_state.user = user_data
        st.session_state.role = user_data.get("role")
        st.session_state["_session_synced_token"] = token
        sync_token_to_local_storage(token)
        return True
    else:
        st.query_params.clear()
        clear_local_storage()
        return False


def render_auto_login_from_storage():
    """
    When user is on the home page without session in memory or query params:
    - If user recently logged out, ensures localStorage is purged and DOES NOT auto-login.
    - Otherwise, checks if a token exists in localStorage and auto-redirects to dashboard.
    """
    if st.session_state.get("_logged_out") or st.query_params.get("logout") == "1":
        clear_local_storage()
        return

    components.html(
        """
        <script>
        (function() {
            try {
                var storage = null;
                var parentDoc = null;
                var parentWin = null;
                try {
                    storage = window.parent.localStorage;
                    parentDoc = window.parent.document;
                    parentWin = window.parent;
                } catch(e) {
                    storage = window.localStorage;
                    parentDoc = document;
                    parentWin = window;
                }
                if (!storage || !parentWin) return;

                // Handle explicit logout
                var urlParams = new URLSearchParams(parentWin.location.search);
                if (urlParams.get("logout")) {
                    storage.removeItem("tttn_session");
                    urlParams.delete("logout");
                    urlParams.delete("session");
                    try {
                        var cleanSearch = urlParams.toString();
                        parentWin.history.replaceState({}, "", parentWin.location.pathname + (cleanSearch ? "?" + cleanSearch : ""));
                    } catch(e) {}
                    return;
                }

                // If token exists in localStorage, auto-redirect to dashboard
                var token = storage.getItem("tttn_session");
                if (token && token.length > 10) {
                    if (!urlParams.get("session")) {
                        var targetUrl = "/?session=" + encodeURIComponent(token);
                        try {
                            if (parentDoc && parentDoc.body) {
                                var s = parentDoc.createElement("script");
                                s.textContent = "window.location.replace('" + targetUrl + "');";
                                parentDoc.body.appendChild(s);
                            } else {
                                parentWin.location.replace(targetUrl);
                            }
                        } catch(e) {
                            try {
                                parentWin.location.href = targetUrl;
                            } catch(e2) {}
                        }
                    }
                }
            } catch (e) {}
        })();
        </script>
        """,
        height=0,
        width=0,
    )
