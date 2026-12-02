# ChatGPT-like App with Document Q&A (Django + Ollama + ChromaDB)

A local chat application. Users sign up and log in, chat with an LLM, keep a history of chat threads and continue any of them later. Each chat can also have documents attached (PDF, DOCX, TXT, MD); once a chat has documents, answers come from those documents (RAG) and show their sources.

## Features

- Signup, login and logout (Django authentication); every user sees only their own chats
- Multiple chat threads with saved history, continue any chat
- The last messages of a chat are sent to the model, so follow-up questions work
- Per-chat document upload with RAG: chunking (1000 characters, 200 overlap), embeddings, top 5 retrieval, answers with sources
- Safety: hardened prompts, question length limit, injection phrase scan (questions and uploaded chunks), llama-guard check on questions and answers

## Tech Stack

Python, Django, SQLite (users, chats, messages), Ollama (`llama3.1`, `nomic-embed-text`, `llama-guard3:1b`), ChromaDB, pypdf, python-docx, HTML/CSS/JavaScript.

## How RAG works here

1. Text is extracted from the uploaded file and split into overlapping chunks.
2. Each chunk is embedded with `nomic-embed-text` and stored in ChromaDB with the chat id, file name and page.
3. For a question, the closest 5 chunks of that chat are retrieved (the previous question is added to the search so follow-ups work).
4. The chunks and the question go to `llama3.1`, which answers using only that context.

## Run locally

```bash
ollama pull llama3.1
ollama pull nomic-embed-text
ollama pull llama-guard3:1b

pip install -r requirements.txt
python manage.py makemigrations chat
python manage.py migrate
python manage.py runserver
```

Open http://localhost:8000, create an account and start chatting. Settings (models, chunk size, `GUARD_ENABLED`) are at the top of `chat/views.py`, `chat/rag.py` and `chat/safety.py`.

## Limitations

- Answers are not streamed
- Scanned PDFs need OCR (not added)
- Before public use, set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, use HTTPS and add rate limiting
