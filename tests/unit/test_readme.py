from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"

STEPS = [
    "python -m venv venv",
    "pip install -r requirements.txt",
    "cp .env.example .env",
    "OPENAI_API_KEY",
    "docker compose up -d",
    "python src/ingest.py",
    "python src/chat.py",
    "pytest",
]


def test_execution_steps_in_order():
    text = README.read_text(encoding="utf-8")
    section = text[text.index("## Como executar"):]

    positions = [section.index(step) for step in STEPS]
    assert positions == sorted(positions)
