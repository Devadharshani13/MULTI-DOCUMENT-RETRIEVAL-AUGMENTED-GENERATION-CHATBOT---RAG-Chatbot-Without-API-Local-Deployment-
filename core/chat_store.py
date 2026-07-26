"""
core/chat_store.py — Persistent chat history manager (OOP version).
Each conversation is saved as a JSON file in the chat_history/ directory.
Supports creating, loading, saving, listing, deleting, and renaming sessions.
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional


class ChatSession:
    """Represents a single chat session container."""

    def __init__(
        self,
        session_id: str,
        title: str = "New Chat",
        created_at: Optional[str] = None,
        updated_at: Optional[str] = None,
        messages: Optional[List[Dict[str, Any]]] = None,
    ):
        self.session_id = session_id
        self.title = title
        self.created_at = created_at or datetime.now().isoformat()
        self.updated_at = updated_at or datetime.now().isoformat()
        self.messages = messages if messages is not None else []

    def to_dict(self) -> Dict[str, Any]:
        """Convert session to a dictionary suitable for JSON serialization."""
        return {
            "session_id": self.session_id,
            "title": self.title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "messages": self.messages,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChatSession":
        """Reconstruct a ChatSession instance from a dictionary."""
        return cls(
            session_id=data["session_id"],
            title=data.get("title", "Untitled"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            messages=data.get("messages", []),
        )


class ChatStore:
    """Manages chat session lifecycle and file system storage operations."""

    def __init__(self, chat_dir: str):
        self.chat_dir = chat_dir
        self._ensure_dir()

    def _ensure_dir(self) -> None:
        """Ensure the chat history directory exists."""
        os.makedirs(self.chat_dir, exist_ok=True)

    def _session_path(self, session_id: str) -> str:
        """Return the absolute file path for a session ID."""
        return os.path.join(self.chat_dir, f"{session_id}.json")

    def create_session(self, title: str = "") -> ChatSession:
        """
        Create a new chat session.
        Does NOT write to disk until save_session or append_message is called.
        """
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        return ChatSession(session_id=session_id, title=title or "New Chat")

    def load_session(self, session_id: str) -> Optional[ChatSession]:
        """Load a chat session by ID. Returns None if it does not exist."""
        path = self._session_path(session_id)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
                return ChatSession.from_dict(data)
            except json.JSONDecodeError:
                return None

    def save_session(self, session: ChatSession) -> bool:
        """Save/overwrite a ChatSession on disk."""
        self._ensure_dir()
        session.updated_at = datetime.now().isoformat()
        path = self._session_path(session.session_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(session.to_dict(), f, indent=2, ensure_ascii=False)
        return True

    def append_message(self, session_id: str, message: Dict[str, Any]) -> bool:
        """
        Append a single message to a session and save to disk immediately.
        Lazy-creates the session file if it doesn't exist.
        Auto-updates the session title using the first user message.
        """
        session = self.load_session(session_id)
        if session is None:
            # Lazy initialization
            session = ChatSession(session_id=session_id, title="New Chat")

        session.messages.append(message)
        session.updated_at = datetime.now().isoformat()

        # Auto-title: use the first user message (truncated to 50 chars)
        if session.title in ("New Chat", "") and message.get("role") == "user":
            raw = message.get("content", "")
            session.title = (raw[:47] + "...") if len(raw) > 50 else raw

        return self.save_session(session)

    def rename_session(self, session_id: str, new_title: str) -> bool:
        """Rename an existing session's title."""
        session = self.load_session(session_id)
        if session is None:
            return False
        session.title = new_title.strip() or "Untitled"
        return self.save_session(session)

    def delete_session(self, session_id: str) -> bool:
        """Delete a session's file from disk."""
        path = self._session_path(session_id)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False

    def list_sessions(self) -> List[Dict[str, Any]]:
        """
        Return metadata for all sessions sorted by updated_at (most recent first).
        Automatically cleans up and deletes empty sessions (0 messages) from disk.
        """
        self._ensure_dir()
        sessions = []
        for fname in os.listdir(self.chat_dir):
            if not fname.endswith(".json"):
                continue
            session_id = fname[:-5]
            session = self.load_session(session_id)
            if session is None:
                continue

            # Auto-delete empty session files from disk
            if not session.messages:
                try:
                    os.remove(os.path.join(self.chat_dir, fname))
                except Exception:
                    pass
                continue

            sessions.append({
                "session_id": session.session_id,
                "title": session.title,
                "created_at": session.created_at,
                "updated_at": session.updated_at,
                "message_count": len(session.messages),
            })

        sessions.sort(key=lambda x: x["updated_at"], reverse=True)
        return sessions

    def export_session_json(self, session_id: str) -> str:
        """Export session details in a formatted JSON string."""
        session = self.load_session(session_id)
        if session is None:
            return "{}"
        return json.dumps(session.to_dict(), indent=2, ensure_ascii=False)

    def export_session_text(self, session_id: str) -> str:
        """Export session history as readable plain text."""
        session = self.load_session(session_id)
        if session is None:
            return ""
        lines = [
            f"Chat: {session.title}",
            f"Created: {session.created_at}",
            "=" * 60,
            "",
        ]
        for msg in session.messages:
            role = msg.get("role", "").upper()
            content = msg.get("content", "")
            ts = msg.get("timestamp", "")
            lines.append(f"[{ts}] {role}:")
            lines.append(content)
            sources = msg.get("sources", [])
            if sources:
                src_list = ", ".join(
                    f"{s.get('filename','?')} (p.{s.get('page_number','?')})"
                    for s in sources
                )
                lines.append(f"Sources: {src_list}")
            lines.append("")
        return "\n".join(lines)

    def get_chat_stats(self) -> Dict[str, Any]:
        """Return aggregate statistics across all sessions."""
        sessions = self.list_sessions()
        total_messages = sum(s["message_count"] for s in sessions)
        return {
            "total_sessions": len(sessions),
            "total_messages": total_messages,
            "latest_session": sessions[0] if sessions else None,
        }
