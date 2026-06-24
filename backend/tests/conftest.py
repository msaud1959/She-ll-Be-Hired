"""Test configuration.

Force offline, deterministic providers so the suite runs with no network and no
API keys (the FakeEmbeddings provider + the LLM client's offline stub path).
"""

import os

os.environ.setdefault("EMBEDDINGS_PROVIDER", "fake")
os.environ.setdefault("CLAUDE_API_KEY", "")  # ai_offline → agents use stubs
os.environ.setdefault("STORAGE_PROVIDER", "local")
