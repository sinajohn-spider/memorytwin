import os

# Root project folder (CHANGE THIS if needed)
ROOT = "memorytwin-backend"

structure = {
    "app": {
        "main.py": "",
        "core": {
            "config.py": "",
            "logging.py": "",
            "security.py": "",
            "dependencies.py": "",
        },
        "api": {
            "chat.py": "",
            "memory.py": "",
            "upload.py": "",
            "twin.py": "",
            "auth.py": "",
        },
        "models": {
            "user.py": "",
            "twin.py": "",
            "memory.py": "",
            "message.py": "",
        },
        "services": {
            "memory_service.py": "",
            "chat_service.py": "",
            "upload_service.py": "",
            "twin_service.py": "",
        },
        "memory": {
            "vector_store.py": "",
            "embeddings.py": "",
            "retriever.py": "",
            "chunker.py": "",
            "memory_builder.py": "",
        },
        "ai": {
            "llm.py": "",
            "prompts.py": "",
            "persona_engine.py": "",
            "response_builder.py": "",
        },
        "db": {
            "session.py": "",
            "base.py": "",
            "migrations": {},
        },
        "utils": {
            "audio.py": "",
            "image.py": "",
            "text.py": "",
            "time.py": "",
        },
        "config": {
            "prompts.py": "",
            "constants.py": "",
            "persona_profiles.py": "",
        },
    },
    "data": {
        "uploads": {},
        "audio": {},
        "images": {},
        "temp": {},
    },
    "scripts": {
        "seed_data.py": "",
        "embed_existing_memories.py": "",
        "rebuild_index.py": "",
    },
    "tests": {
        "test_chat.py": "",
        "test_memory.py": "",
        "test_upload.py": "",
    },
    "requirements.txt": "",
    ".env": "",
    "Dockerfile": "",
    "README.md": "",
}


def create_structure(base_path, tree):
    for name, content in tree.items():
        path = os.path.join(base_path, name)

        # If it's a folder (dict), recurse
        if isinstance(content, dict):
            os.makedirs(path, exist_ok=True)
            create_structure(path, content)
        else:
            # It's a file
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)


if __name__ == "__main__":
    os.makedirs(ROOT, exist_ok=True)
    create_structure(ROOT, structure)
    print(f"✅ MemoryTwin backend structure created in: {ROOT}")