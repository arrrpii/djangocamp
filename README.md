# CreditCamp — AI-Powered Website with RAG Chatbot

A demo website built for a client company ("CreditCamp"), featuring a custom AI chatbot that answers visitor questions using Retrieval-Augmented Generation (RAG) grounded in the site's own content.

## What It Does

CreditCamp is a full Django website with institutional pages, legal/GDPR-compliant pages, and an embedded chatbot widget. Instead of relying on a generic LLM response, the chatbot retrieves relevant chunks from the site's own knowledge base and cites its sources — so answers stay accurate and traceable back to the original page.

## Key Features

- 🤖 **RAG-based chatbot** — retrieves the most relevant content before generating an answer, instead of relying purely on the LLM's general knowledge
- 🔍 **Semantic search with FAISS** — vector similarity search over an embedded knowledge base
- 📄 **Source citations** — every chatbot answer includes tags linking back to the page/URL it was drawn from
- 💬 **Multi-turn conversation memory** — the bot maintains context across a conversation, not just single Q&A
- 🌐 **Responsive chat widget** — async JavaScript frontend, no page reloads
- ✅ **GDPR-compliant pages** — mentions légales and privacy policy included
- 🔐 **Secure API key management** via environment variables

## Tech Stack

**Backend:** Django 4.2 (Python), Model-View-Template architecture, split into two apps: `main` (institutional pages) and `creditcamp_bot` (chatbot module)

**Frontend:** HTML, CSS, JavaScript (async fetch-based chat widget)

**AI / RAG pipeline:**
- [Google Gemini API](https://ai.google.dev/) — embeddings + conversational answer generation
- [FAISS](https://github.com/facebookresearch/faiss) — vector database for semantic similarity search
- NumPy — vector math for the embedding/search pipeline
- `google-genai` — Python client for Gemini
- `python-dotenv` — environment variable / API key management

## How the Chatbot Works

1. **User sends a message** through the chat widget
2. **Gemini embeds** the message into a vector
3. **FAISS searches** the knowledge base and retrieves the 5 most relevant text chunks
4. **Django assembles a prompt** combining those chunks, the conversation history, and the user's question
5. **Gemini generates a French-language answer** grounded in the retrieved content
6. **The response is displayed** in the chat widget, with 📄 source tags linking to the original page

The knowledge base itself (`metadata.json`) stores text chunks alongside their source page and URL, which is what makes the citation feature possible.

## Project Structure

```
├── main/               # Institutional pages (Django app)
├── creditcamp_bot/     # Chatbot logic (Django app)
├── faiss_index/        # FAISS vector index files
├── knowledge_base/     # Source content + metadata.json (chunks, pages, URLs)
├── scripts/            # Utility / data-processing scripts
├── static/             # CSS, JS, images
├── templates/          # HTML templates
├── manage.py
├── requirements.txt
├── render.yaml         # Render.com deployment config
└── runtime.txt
```

## Setup & Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/DjangoCamp.git
cd DjangoCamp

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
# Create a .env file in the root directory with:
# GEMINI_API_KEY=your_api_key_here

# Run migrations
python manage.py migrate

# Start the development server
python manage.py runserver
```

Then visit `http://127.0.0.1:8000/` in your browser.

## Live Demo

https://djangocamp.onrender.com

## Author

Arpine Amiryan — built as a academic project applying RAG architecture to a real-world web application.
