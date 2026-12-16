"""
SoulMemory: Markdown-native memory backend for LangChain.

Stores conversation history in human-readable markdown files
(SOUL.md + MEMORY.md) that you can edit and version-control with git.

Uses soul-agent's RAG + RLM hybrid retrieval under the hood.
"""

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from pydantic import Field


# Try to import soul-agent for advanced features
_SOUL_AGENT_AVAILABLE = False
_HybridAgent = None

try:
    from hybrid_agent import HybridAgent as _HybridAgent
    _SOUL_AGENT_AVAILABLE = True
except ImportError:
    try:
        from soul import Agent as _HybridAgent
        _SOUL_AGENT_AVAILABLE = True
    except ImportError:
        pass


class SoulChatMessageHistory(BaseChatMessageHistory):
    """
    Chat message history backed by markdown files.
    
    Stores conversation history in MEMORY.md with timestamps.
    Uses soul-agent for RAG + RLM hybrid retrieval when available.
    
    Usage:
        from langchain_soul import SoulChatMessageHistory
        from langchain_core.runnables.history import RunnableWithMessageHistory
        
        history = SoulChatMessageHistory()
        
        # Use with RunnableWithMessageHistory
        chain_with_history = RunnableWithMessageHistory(
            chain,
            lambda session_id: SoulChatMessageHistory(
                memory_path=f"memory/{session_id}.md"
            ),
        )
    """
    
    soul_path: str = Field(default="SOUL.md")
    memory_path: str = Field(default="MEMORY.md")
    use_hybrid: bool = Field(default=True)
    provider: str = Field(default="anthropic")
    mode: str = Field(default="auto")
    
    _messages: List[BaseMessage] = []
    _hybrid_agent: Any = None
    
    DEFAULT_SOUL: str = """# Soul

You are a helpful AI assistant with persistent memory.
You remember past conversations and build on previous context.
Be concise, accurate, and helpful.
"""
    
    def __init__(
        self,
        soul_path: str = "SOUL.md",
        memory_path: str = "MEMORY.md",
        use_hybrid: bool = True,
        provider: str = "anthropic",
        mode: str = "auto",
        **kwargs
    ):
        super().__init__(**kwargs)
        self.soul_path = soul_path
        self.memory_path = memory_path
        self.use_hybrid = use_hybrid
        self.provider = provider
        self.mode = mode
        self._messages = []
        self._hybrid_agent = None
        
        self._ensure_files()
        self._load_existing_messages()
        
        if self.use_hybrid and _SOUL_AGENT_AVAILABLE:
            self._init_hybrid_agent()
    
    def _ensure_files(self) -> None:
        """Create SOUL.md and MEMORY.md if they don't exist."""
        soul = Path(self.soul_path)
        memory = Path(self.memory_path)
        
        if not soul.exists():
            soul.parent.mkdir(parents=True, exist_ok=True)
            soul.write_text(self.DEFAULT_SOUL, encoding="utf-8")
        
        if not memory.exists():
            memory.parent.mkdir(parents=True, exist_ok=True)
            memory.write_text("# Conversation History\n\n", encoding="utf-8")
    
    def _init_hybrid_agent(self) -> None:
        """Initialize soul-agent's HybridAgent for semantic retrieval."""
        if not _SOUL_AGENT_AVAILABLE or not _HybridAgent:
            return
        
        try:
            self._hybrid_agent = _HybridAgent(
                soul_path=self.soul_path,
                memory_path=self.memory_path,
                provider=self.provider,
                mode=self.mode,
            )
        except TypeError:
            # Older soul-agent without mode= kwarg support
            self._hybrid_agent = _HybridAgent(
                soul_path=self.soul_path,
                memory_path=self.memory_path,
                provider=self.provider,
            )
        except Exception:
            self._hybrid_agent = None
    
    def _load_existing_messages(self) -> None:
        """Load existing messages from MEMORY.md."""
        memory_file = Path(self.memory_path)
        if not memory_file.exists():
            return
        
        content = memory_file.read_text(encoding="utf-8")
        
        # Parse message entries
        # Format: ## YYYY-MM-DD HH:MM:SS UTC\n**Human:** ...\n**AI:** ...
        pattern = r'## (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC)\n\*\*Human:\*\* (.*?)\n\*\*AI:\*\* (.*?)(?=\n## |\Z)'
        matches = re.findall(pattern, content, re.DOTALL)
        
        for timestamp, human_input, ai_output in matches:
            self._messages.append(HumanMessage(content=human_input.strip()))
            self._messages.append(AIMessage(content=ai_output.strip()))
    
    @property
    def messages(self) -> List[BaseMessage]:
        """Return all messages."""
        return self._messages
    
    def add_message(self, message: BaseMessage) -> None:
        """Add a message to the history."""
        self._messages.append(message)
        
        # Write to file when we have a complete exchange (human + AI)
        if len(self._messages) >= 2:
            last_two = self._messages[-2:]
            if isinstance(last_two[0], HumanMessage) and isinstance(last_two[1], AIMessage):
                self._write_exchange(last_two[0].content, last_two[1].content)
    
    def add_messages(self, messages: Sequence[BaseMessage]) -> None:
        """Add multiple messages to the history."""
        for message in messages:
            self.add_message(message)
    
    def _write_exchange(self, human_input: str, ai_output: str) -> None:
        """Write a conversation exchange to MEMORY.md."""
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        entry = f"\n## {timestamp}\n**Human:** {human_input}\n**AI:** {ai_output}\n"
        
        with open(self.memory_path, "a", encoding="utf-8") as f:
            f.write(entry)
        
        # Update hybrid agent if available
        if self._hybrid_agent and hasattr(self._hybrid_agent, 'remember'):
            try:
                self._hybrid_agent.remember(f"User said: {human_input}\nAssistant replied: {ai_output}")
            except Exception:
                pass
    
    def clear(self) -> None:
        """Clear all messages."""
        self._messages = []
        Path(self.memory_path).write_text("# Conversation History\n\n", encoding="utf-8")
    
    def recall(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        Semantic search over conversation history.
        
        Args:
            query: Search query
            limit: Maximum results to return
            
        Returns:
            List of relevant conversation snippets with scores
        """
        if self._hybrid_agent:
            try:
                result = self._hybrid_agent.ask(query, remember=False)
                context = result.get("rag_context", "")
                if context:
                    return [{"content": context, "score": 1.0}]
            except Exception:
                pass
        
        # Fallback: keyword matching
        query_words = set(query.lower().split())
        scored = []
        
        for i in range(0, len(self._messages) - 1, 2):
            if i + 1 >= len(self._messages):
                break
            human_msg = self._messages[i]
            ai_msg = self._messages[i + 1]
            
            text = f"{human_msg.content} {ai_msg.content}".lower()
            text_words = set(text.split())
            overlap = len(query_words & text_words)
            
            if overlap > 0:
                score = overlap / len(query_words)
                scored.append({
                    "content": f"Human: {human_msg.content}\nAI: {ai_msg.content}",
                    "score": score,
                })
        
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:limit]


# Convenience alias
SoulMemory = SoulChatMessageHistory


__all__ = ["SoulMemory", "SoulChatMessageHistory"]
