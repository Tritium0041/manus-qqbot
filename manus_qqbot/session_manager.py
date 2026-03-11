"""Session manager to maintain conversation context."""

class SessionManager:
    """Manages user sessions to maintain conversation context."""

    def __init__(self):
        self.sessions = {}

    def get_session(self, user_id: str):
        """Gets the session for a given user."""
        return self.sessions.get(user_id)

    def update_session(self, user_id: str, task_id: str, response_id: str):
        """Updates the session for a given user."""
        self.sessions[user_id] = {
            "task_id": task_id,
            "response_id": response_id,
        }

    def clear_session(self, user_id: str):
        """Clears the session for a given user."""
        if user_id in self.sessions:
            del self.sessions[user_id]
