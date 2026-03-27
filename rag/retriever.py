from pathlib import Path


def load_knowledge_base() -> str:
    file_path = Path("knowledge/tampa_docs.txt")
    if not file_path.exists():
        return ""

    return file_path.read_text(encoding="utf-8")


def retrieve_relevant_text(question: str) -> str:
    knowledge = load_knowledge_base()
    q = question.lower()

    lines = knowledge.splitlines()
    matched_lines = []

    keywords = q.split()

    for line in lines:
        line_lower = line.lower()
        if any(word in line_lower for word in keywords if len(word) > 3):
            matched_lines.append(line)

    if matched_lines:
        return "\n".join(matched_lines)

    return "No matching Tampa knowledge found."