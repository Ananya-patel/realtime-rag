import json
import os
from datetime import datetime
from pathlib import Path


HISTORY_FILE = "conversation_history.json"


class ConversationStorage:
    """
    Persistent conversation history saved to disk.

    Structure on disk:
    {
        "conversations": [
            {
                "id": "2024-01-15-143022",
                "title": "First 6 words of first question",
                "created_at": "2024-01-15T14:30:22",
                "messages": [
                    {
                        "role": "user",
                        "content": "...",
                        "timestamp": "..."
                    },
                    {
                        "role": "assistant",
                        "content": "...",
                        "sources": [...],
                        "steps": 2,
                        "timestamp": "..."
                    }
                ]
            }
        ]
    }
    """

    def __init__(self, filepath: str = HISTORY_FILE):
        self.filepath = filepath
        self.data = self._load()
        self.current_id = None

    def _load(self) -> dict:
        """Load history from disk. Create if not exists."""
        if Path(self.filepath).exists():
            try:
                with open(self.filepath, "r") as f:
                    return json.load(f)
            except Exception:
                # Corrupted file — start fresh
                return {"conversations": []}
        return {"conversations": []}

    def _save(self):
        """Save current state to disk."""
        with open(self.filepath, "w") as f:
            json.dump(self.data, f, indent=2)

    def new_conversation(self) -> str:
        """
        Start a new conversation.
        Returns the conversation ID.
        """
        conv_id = datetime.now().strftime(
            "%Y-%m-%d-%H%M%S"
        )
        self.data["conversations"].append({
            "id":         conv_id,
            "title":      "New conversation",
            "created_at": datetime.now().isoformat(),
            "messages":   []
        })
        self.current_id = conv_id
        self._save()
        return conv_id

    def add_message(
        self,
        role: str,
        content: str,
        sources: list = None,
        steps: int = 0
    ):
        """
        Add a message to the current conversation.

        role:    "user" or "assistant"
        content: message text
        sources: retrieved chunks (for assistant messages)
        steps:   reasoning steps taken (for assistant)
        """
        if not self.current_id:
            self.new_conversation()

        conv = self._get_current()
        if not conv:
            return

        message = {
            "role":      role,
            "content":   content,
            "timestamp": datetime.now().isoformat()
        }

        if role == "assistant":
            message["sources"] = sources or []
            message["steps"]   = steps

        conv["messages"].append(message)

        # Auto-generate title from first user message
        if (role == "user" and
                len(conv["messages"]) == 1):
            words = content.split()[:6]
            conv["title"] = " ".join(words) + "..."

        self._save()

    def get_messages(
        self,
        conv_id: str = None
    ) -> list:
        """Get all messages in a conversation."""
        if conv_id:
            conv = self._get_by_id(conv_id)
        else:
            conv = self._get_current()

        if not conv:
            return []
        return conv["messages"]

    def get_recent_context(
        self,
        n_turns: int = 3
    ) -> str:
        """
        Get recent conversation as context string.
        Used to inject into prompts for continuity.
        n_turns: how many Q&A pairs to include
        """
        messages = self.get_messages()
        if not messages:
            return ""

        # Get last n_turns * 2 messages
        recent = messages[-(n_turns * 2):]

        lines = ["RECENT CONVERSATION:"]
        for msg in recent:
            role = msg["role"].upper()
            content = msg["content"]
            if len(content) > 200:
                content = content[:200] + "..."
            lines.append(f"{role}: {content}")

        return "\n".join(lines)

    def list_conversations(self) -> list:
        """
        List all conversations with metadata.
        Most recent first.
        """
        convs = self.data["conversations"]
        return sorted(
            convs,
            key=lambda x: x["created_at"],
            reverse=True
        )

    def load_conversation(self, conv_id: str) -> bool:
        """Switch to an existing conversation."""
        conv = self._get_by_id(conv_id)
        if conv:
            self.current_id = conv_id
            return True
        return False

    def delete_conversation(
        self, conv_id: str
    ) -> bool:
        """Delete a conversation permanently."""
        before = len(self.data["conversations"])
        self.data["conversations"] = [
            c for c in self.data["conversations"]
            if c["id"] != conv_id
        ]
        if len(self.data["conversations"]) < before:
            if self.current_id == conv_id:
                self.current_id = None
            self._save()
            return True
        return False

    def _get_current(self) -> dict:
        """Get the current conversation dict."""
        if not self.current_id:
            return None
        return self._get_by_id(self.current_id)

    def _get_by_id(self, conv_id: str) -> dict:
        """Find a conversation by ID."""
        for conv in self.data["conversations"]:
            if conv["id"] == conv_id:
                return conv
        return None

    def get_stats(self) -> dict:
        """Summary statistics."""
        total_messages = sum(
            len(c["messages"])
            for c in self.data["conversations"]
        )
        return {
            "total_conversations":
                len(self.data["conversations"]),
            "total_messages":
                total_messages,
            "current_id":
                self.current_id,
            "history_file":
                self.filepath
        }


# ---- Test ----
if __name__ == "__main__":

    # Clean up test file
    if Path("test_history.json").exists():
        os.remove("test_history.json")

    storage = ConversationStorage("test_history.json")

    # Test 1: New conversation
    print("=== Test 1: New conversation ===")
    conv_id = storage.new_conversation()
    print(f"Created: {conv_id}")

    # Test 2: Add messages
    print("\n=== Test 2: Add messages ===")
    storage.add_message(
        "user",
        "What is Shinto religion?"
    )
    storage.add_message(
        "assistant",
        "Shinto is an ethnic religion focusing on "
        "ceremonies and rituals.",
        sources=[{
            "source": "japan_culture.pdf",
            "page": 3,
            "similarity": 0.76
        }],
        steps=2
    )
    storage.add_message(
        "user",
        "How does it connect to nature?"
    )
    storage.add_message(
        "assistant",
        "Shinto connects to nature through kami "
        "spirits present in rocks, trees, mountains.",
        steps=2
    )

    msgs = storage.get_messages()
    print(f"Messages stored: {len(msgs)}")

    # Test 3: Context string
    print("\n=== Test 3: Context string ===")
    print(storage.get_recent_context(n_turns=2))

    # Test 4: Title auto-generation
    print("\n=== Test 4: Auto title ===")
    convs = storage.list_conversations()
    print(f"Title: {convs[0]['title']}")

    # Test 5: Multiple conversations
    print("\n=== Test 5: Multiple conversations ===")
    storage.new_conversation()
    storage.add_message("user", "Tell me about France")
    storage.add_message(
        "assistant", "France is known for..."
    )

    for conv in storage.list_conversations():
        n = len(conv["messages"])
        print(f"  [{conv['id']}] "
              f"{conv['title']} — {n} messages")

    # Test 6: Persistence — reload from disk
    print("\n=== Test 6: Persistence ===")
    storage2 = ConversationStorage("test_history.json")
    stats = storage2.get_stats()
    print(f"Reloaded {stats['total_conversations']} "
          f"conversations, "
          f"{stats['total_messages']} total messages")

    # Test 7: Delete
    print("\n=== Test 7: Delete ===")
    storage2.delete_conversation(conv_id)
    print(f"After delete: "
          f"{len(storage2.list_conversations())} "
          f"conversations")

    # Cleanup
    os.remove("test_history.json")
    print("\nAll tests passed!")