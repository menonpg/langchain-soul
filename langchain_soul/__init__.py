"""
langchain-soul: Markdown-native memory for LangChain.

Human-readable, git-versionable conversation memory powered by soul-agent.

Usage:
    from langchain_soul import SoulMemory
    from langchain.chains import ConversationChain
    from langchain_openai import ChatOpenAI
    
    memory = SoulMemory()
    chain = ConversationChain(llm=ChatOpenAI(), memory=memory)
    
    response = chain.predict(input="Hello!")
    # Conversation saved to MEMORY.md

Semantic search:
    # Find relevant past conversations
    results = memory.recall("What did we discuss about databases?")

Custom paths:
    memory = SoulMemory(
        soul_path="agents/assistant/SOUL.md",
        memory_path="agents/assistant/MEMORY.md",
    )

Part of the soul ecosystem:
- soul-agent: Core RAG + RLM library
- crewai-soul: CrewAI integration
- langchain-soul: LangChain integration (this package)
"""

from .memory import SoulMemory, SoulChatMessageHistory

__version__ = "0.1.0"

__all__ = ["SoulMemory", "SoulChatMessageHistory"]
