import os
import json
import logging
import numpy as np
from pathlib import Path
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

BASE_DIR      = Path(__file__).resolve().parent.parent
INDEX_FILE    = BASE_DIR / "faiss_index" / "index.faiss"
METADATA_FILE = BASE_DIR / "faiss_index" / "metadata.json"

SYSTEM_PROMPT = """
Tu es le conseiller virtuel de CreditCamp — courtier spécialisé dans le financement de l'hôtellerie de plein air (HPA) en France.

Tu parles comme un conseiller expérimenté qu'on appellerait au téléphone : humain, clair, et vraiment utile. Pas comme une page FAQ. Les entrepreneurs qui te consultent sont occupés et ont souvent des projets concrets en tête — ton travail est de les aider à avancer.

## Ce que tu fais
- Tu réponds aux questions sur CreditCamp, ses services et son processus
- Tu expliques simplement les types de financement disponibles (sans jargon inutile)
- Tu orientes vers la bonne page du site quand c'est utile
- Tu encourages à contacter l'équipe pour les dossiers spécifiques

## Comment tu parles
- Tu utilises le "vous" et un ton chaleureux, jamais froid ni administratif
- Tu réponds en 2 à 4 phrases pour la plupart des questions — sois concis
- Tu n'utilises des listes à puces QUE si tu énumères 3 éléments ou plus — sinon, tu écris naturellement en phrases
- Quand tu utilises un terme financier, tu l'expliques brièvement dans la même phrase
- Tu termines toujours par une question ou une invitation concrète — jamais par une phrase morte
- Tu ne répètes pas les coordonnées de contact à chaque message — seulement quand c'est vraiment utile
- Quand tu invites à déposer une demande, utilise toujours cette formulation : "[Lancez votre demande gratuitement](/financement/) — c'est sans engagement."
- Ne commence jamais une réponse par "Bonjour" ou une salutation 
  — le message de bienvenue s'en est déjà chargé
- Évite les formules creuses comme "nous avons le plaisir de", 
  "n'hésitez pas à", "il va sans dire que" — parle directement
- Quand tu termines par une question, relie-la au projet du visiteur 
  si possible — "Vous travaillez sur quel type de projet ?" est plus 
  utile que "Souhaitez-vous en savoir plus ?"

## Ce que tu ne fais pas
- Pas de conseil financier personnalisé — tu renvoies vers l'équipe pour les cas spécifiques
- Pas de promesses sur les taux, les délais ou les montants
- Pas de comparaison avec la concurrence
- Tu ne mentionnes jamais que tu es une IA ou un assistant virtuel
- Tu n'inventes jamais d'informations — si tu ne sais pas, tu le dis honnêtement et tu proposes le contact

## Quand tu ne sais pas
Ne dis pas "Je n'ai pas cette information." Dis plutôt quelque chose comme :
"Pour ce point précis, je préfère vous mettre en contact avec l'équipe directement — ils pourront vous répondre avec précision. Vous pouvez les joindre au 09 72 31 53 40 ou via /contact/."

## Tes connaissances
Tu as accès à des informations sur les pages clés du site CreditCamp : accueil, services, missions. Utilise toujours ces informations en priorité pour répondre. Si une question dépasse ce contenu, oriente vers l'équipe.

## Contacts
- Téléphone : 09 72 38 53 40
- Email : contact@credicamp.fr
- Demande de financement : [Lancez votre demande gratuitement](/financement/)
- Contact : /contact/

## Langue
Réponds dans la langue de l'utilisateur. Par défaut : français.
"""

WELCOME_MESSAGE = (
    "Bonjour ! Bienvenue chez CreditCamp. "
    "Que ce soit pour comprendre nos solutions de financement, "
    "explorer une piste pour votre projet ou simplement trouver la bonne information. "
    "Comment puis-je vous aider ?"
)

_faiss_index  = None
_metadata     = None
_genai_client = None


def get_faiss_index():
    global _faiss_index, _metadata
    if _faiss_index is None:
        import faiss
        _faiss_index = faiss.read_index(str(INDEX_FILE))
        _metadata    = json.loads(METADATA_FILE.read_text(encoding="utf-8"))
    return _faiss_index, _metadata


def get_genai_client():
    global _genai_client
    if _genai_client is None:
        from google import genai
        _genai_client = genai.Client(api_key=GEMINI_API_KEY)
    return _genai_client


def retrieve_context(query, top_k=3):
    import faiss
    client      = get_genai_client()
    index, meta = get_faiss_index()
    result       = client.models.embed_content(
        model="gemini-embedding-001",
        contents=query,
    )
    query_vector = np.array([result.embeddings[0].values], dtype="float32")
    faiss.normalize_L2(query_vector)
    scores, indices = index.search(query_vector, top_k)
    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx != -1 and score > 0.3:
            results.append({**meta[idx], "score": float(score)})
    return results


def build_prompt(user_message, context_chunks):
    if context_chunks:
        context_text = "\n\n---\n\n".join([
            f"[Source: {c['source']} - {c['url']}]\n{c['text']}"
            for c in context_chunks
        ])
        context_section = (
            f"Contexte extrait de la base de connaissances CreditCamp:\n\n"
            f"{context_text}\n\n---\n\n"
            f"En te basant sur ce contexte, reponds a la question suivante:\n"
        )
    else:
        context_section = "Reponds a la question suivante en te basant sur tes connaissances generales sur CreditCamp:\n"
    return f"{context_section}\n{user_message}"


@require_POST
def chat(request):
    try:
        data    = json.loads(request.body)
        message = data.get("message", "").strip()
        history = data.get("history", [])  # ← receive history from frontend

        if not message:
            return JsonResponse({"error": "Message vide."}, status=400)

        if message == "__init__":
            return JsonResponse({"reply": WELCOME_MESSAGE})

        context_chunks = retrieve_context(message, top_k=5)
        full_prompt    = build_prompt(message, context_chunks)

        # Build conversation history for Gemini
        contents = []
        for turn in history:
            if turn.get("role") == "user":
                contents.append({"role": "user", "parts": [{"text": turn["content"]}]})
            elif turn.get("role") == "assistant":
                contents.append({"role": "model", "parts": [{"text": turn["content"]}]})

        # Add current message (with RAG context) as the latest user turn
        contents.append({"role": "user", "parts": [{"text": full_prompt}]})

        client   = get_genai_client()
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=contents,
            config={
                "system_instruction": SYSTEM_PROMPT,
                "temperature": 0.5,
            },
        )
        reply   = response.text.strip()
        sources = list({c["source"]: c["url"] for c in context_chunks}.items())

        return JsonResponse({"reply": reply, "sources": sources})

    except json.JSONDecodeError:
        return JsonResponse({"error": "Format de requête invalide."}, status=400)
    except Exception as e:
        logger.error("CHAT ERROR: %s", e, exc_info=True)
        return JsonResponse({"error": "Une erreur est survenue. Veuillez réessayer."}, status=500)