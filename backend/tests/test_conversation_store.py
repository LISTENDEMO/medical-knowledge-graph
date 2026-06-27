import tempfile
import unittest
from pathlib import Path

from backend.app.conversation_store import ConversationStore


class ConversationStoreTest(unittest.TestCase):
    def test_creates_session_and_persists_messages(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = ConversationStore(Path(tmpdir) / "chat.sqlite")
            session_id = store.create_session("百日咳问答")

            store.add_message(session_id, "user", "百日咳有什么症状？")
            store.add_message(session_id, "assistant", "百日咳常见症状包括痉挛性咳嗽。")

            messages = store.get_messages(session_id)

        self.assertEqual("user", messages[0]["role"])
        self.assertEqual("百日咳有什么症状？", messages[0]["content"])
        self.assertEqual("assistant", messages[1]["role"])

    def test_updates_short_term_memory_from_recent_turns(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = ConversationStore(Path(tmpdir) / "chat.sqlite")
            session_id = store.create_session("百日咳问答")
            store.add_message(session_id, "user", "百日咳有什么症状？")
            store.add_message(session_id, "assistant", "提到了百日咳、症状。")

            memory = store.update_memory(session_id)

        self.assertIn("百日咳有什么症状", memory)
        self.assertIn("提到了百日咳", memory)

    def test_lists_sessions_newest_first(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = ConversationStore(Path(tmpdir) / "chat.sqlite")
            first = store.create_session("第一轮")
            second = store.create_session("第二轮")
            store.add_message(first, "user", "旧问题")
            store.add_message(second, "user", "新问题")

            sessions = store.list_sessions()

        self.assertEqual(second, sessions[0]["id"])
        self.assertEqual("新问题", sessions[0]["last_message"])


if __name__ == "__main__":
    unittest.main()
