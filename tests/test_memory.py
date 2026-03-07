"""
Tests for langchain-soul memory module.

Run with: python -m pytest tests/ -v
Or standalone: python tests/test_memory.py
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add parent to path for standalone execution
sys.path.insert(0, str(Path(__file__).parent.parent))

from langchain_soul import SoulMemory


class TestSoulMemory:
    """Test suite for SoulMemory (SoulChatMessageHistory)."""
    
    def setup_method(self):
        """Create a temp directory for each test."""
        self.test_dir = tempfile.mkdtemp()
        self.soul_path = os.path.join(self.test_dir, "SOUL.md")
        self.memory_path = os.path.join(self.test_dir, "MEMORY.md")
    
    def teardown_method(self):
        """Clean up temp directory."""
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def test_init_creates_files(self):
        """Test that initialization creates SOUL.md and MEMORY.md."""
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        assert os.path.exists(self.soul_path)
        assert os.path.exists(self.memory_path)
    
    def test_messages_property(self):
        """Test that messages property returns list."""
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        assert isinstance(memory.messages, list)
        assert len(memory.messages) == 0
    
    def test_add_messages(self):
        """Test adding messages."""
        from langchain_core.messages import HumanMessage, AIMessage
        
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        memory.add_message(HumanMessage(content="Hello!"))
        memory.add_message(AIMessage(content="Hi there!"))
        
        assert len(memory.messages) == 2
        assert memory.messages[0].content == "Hello!"
        assert memory.messages[1].content == "Hi there!"
    
    def test_persistence_to_file(self):
        """Test that messages are persisted to MEMORY.md."""
        from langchain_core.messages import HumanMessage, AIMessage
        
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        memory.add_message(HumanMessage(content="What is Python?"))
        memory.add_message(AIMessage(content="Python is a programming language."))
        
        content = Path(self.memory_path).read_text(encoding="utf-8")
        assert "What is Python?" in content
        assert "Python is a programming language." in content
    
    def test_clear(self):
        """Test clearing messages."""
        from langchain_core.messages import HumanMessage, AIMessage
        
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        memory.add_message(HumanMessage(content="Test"))
        memory.add_message(AIMessage(content="Response"))
        assert len(memory.messages) == 2
        
        memory.clear()
        
        assert len(memory.messages) == 0
        content = Path(self.memory_path).read_text(encoding="utf-8")
        assert "Test" not in content
    
    def test_recall_keyword_matching(self):
        """Test semantic search with keyword fallback."""
        from langchain_core.messages import HumanMessage, AIMessage
        
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        memory.add_message(HumanMessage(content="What database should we use?"))
        memory.add_message(AIMessage(content="I recommend PostgreSQL."))
        memory.add_message(HumanMessage(content="What about frontend?"))
        memory.add_message(AIMessage(content="React is good."))
        
        results = memory.recall("database")
        
        assert len(results) >= 1
        assert "PostgreSQL" in results[0]["content"]
    
    def test_persistence_across_instances(self):
        """Test that messages persist across instances."""
        from langchain_core.messages import HumanMessage, AIMessage
        
        memory1 = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        memory1.add_message(HumanMessage(content="Remember this"))
        memory1.add_message(AIMessage(content="I will remember."))
        
        # Create new instance with same paths
        memory2 = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        assert len(memory2.messages) == 2
        assert memory2.messages[0].content == "Remember this"
    
    def test_unicode_content(self):
        """Test handling unicode content."""
        from langchain_core.messages import HumanMessage, AIMessage
        
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        memory.add_message(HumanMessage(content="こんにちは 🌸"))
        memory.add_message(AIMessage(content="Hello! 你好 مرحبا"))
        
        content = Path(self.memory_path).read_text(encoding="utf-8")
        assert "こんにちは 🌸" in content
        assert "你好" in content
    
    def test_add_messages_batch(self):
        """Test adding multiple messages at once."""
        from langchain_core.messages import HumanMessage, AIMessage
        
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        messages = [
            HumanMessage(content="First"),
            AIMessage(content="First response"),
            HumanMessage(content="Second"),
            AIMessage(content="Second response"),
        ]
        
        memory.add_messages(messages)
        
        assert len(memory.messages) == 4
    
    def test_nested_directory(self):
        """Test creating memory in nested directory."""
        nested_path = os.path.join(self.test_dir, "agents", "assistant", "MEMORY.md")
        nested_soul = os.path.join(self.test_dir, "agents", "assistant", "SOUL.md")
        
        memory = SoulMemory(
            soul_path=nested_soul,
            memory_path=nested_path,
            use_hybrid=False,
        )
        
        assert os.path.exists(nested_path)
        assert os.path.exists(nested_soul)
    
    def test_empty_recall(self):
        """Test recall on empty memory."""
        memory = SoulMemory(
            soul_path=self.soul_path,
            memory_path=self.memory_path,
            use_hybrid=False,
        )
        
        results = memory.recall("anything")
        assert results == []


def run_tests():
    """Run all tests and print results."""
    import traceback
    
    test_class = TestSoulMemory()
    test_methods = [m for m in dir(test_class) if m.startswith("test_")]
    
    passed = 0
    failed = 0
    
    print("=" * 60)
    print("langchain-soul test suite")
    print("=" * 60)
    print()
    
    for method_name in test_methods:
        test_class.setup_method()
        try:
            getattr(test_class, method_name)()
            print(f"✅ {method_name}")
            passed += 1
        except Exception as e:
            print(f"❌ {method_name}")
            print(f"   Error: {e}")
            traceback.print_exc()
            failed += 1
        finally:
            test_class.teardown_method()
    
    print()
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
