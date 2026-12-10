
import sqlite3
import json


DB_PATH = "chat_history.db"


# Initialize database and tables
def init_db():

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT DEFAULT 'New chat',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER,
            role TEXT,
            content TEXT,
            sources TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


# Create a new conversation
def create_conversation():

    conn = sqlite3.connect(DB_PATH)

    cursor = conn.execute(
        "INSERT INTO conversations (title) VALUES (?)",
        ("New chat",)
    )

    conversation_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return conversation_id


# Save a message
def save_message(conversation_id, role, content, sources=None):

    conn = sqlite3.connect(DB_PATH)

    sources_json = json.dumps(
        sources or [],
        ensure_ascii=False
    )

    conn.execute("""
        INSERT INTO messages
        (conversation_id, role, content, sources)
        VALUES (?, ?, ?, ?)
    """, (
        conversation_id,
        role,
        content,
        sources_json
    ))

    # Update conversation title using the first question
    if role == "user":

        conn.execute("""
            UPDATE conversations
            SET title = CASE
                WHEN title = 'New chat' THEN ?
                ELSE title
            END,
            updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (content[:45], conversation_id))

    else:

        conn.execute("""
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (conversation_id,))

    conn.commit()
    conn.close()


# Retrieve all conversations
def get_conversations():

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT * FROM conversations
        ORDER BY updated_at DESC
    """).fetchall()

    conversations = [
        dict(row) for row in rows
    ]

    conn.close()

    return conversations


# Retrieve messages from a conversation
def get_messages(conversation_id):

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT * FROM messages
        WHERE conversation_id = ?
        ORDER BY id ASC
    """, (conversation_id,)).fetchall()

    messages = []

    for row in rows:

        message = dict(row)

        message["sources"] = json.loads(
            message["sources"] or "[]"
        )

        messages.append(message)

    conn.close()

    return messages
# Delete a conversation and all its messages
def delete_conversation(conversation_id):

    conn = sqlite3.connect(DB_PATH)

    conn.execute(
        "DELETE FROM messages WHERE conversation_id = ?",
        (conversation_id,)
    )

    conn.execute(
        "DELETE FROM conversations WHERE id = ?",
        (conversation_id,)
    )

    conn.commit()
    conn.close()
