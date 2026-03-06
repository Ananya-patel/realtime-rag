import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


def stream_response(
    prompt: str,
    context: str,
    model: str = "llama-3.3-70b-versatile",
    temperature: float = 0.3
):
    """
    Stream a response from Groq token by token.

    This is a generator function — it yields text chunks
    as they arrive from the API instead of waiting for
    the complete response.

    Usage:
        for chunk in stream_response(prompt, context):
            print(chunk, end="", flush=True)

    In Streamlit:
        st.write_stream(stream_response(prompt, context))
    """
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    # Build the grounded prompt
    full_prompt = f"""You are a helpful research assistant.
Answer the question using ONLY the context provided below.
Be clear, specific and cite which source your answer comes from.
If the answer is not in the context, say so honestly.

CONTEXT:
{context}

QUESTION:
{prompt}

ANSWER:"""

    # Create streaming completion
    stream = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "user", "content": full_prompt}
        ],
        temperature=temperature,
        stream=True          # ← this is the only difference
    )

    # Yield each chunk as it arrives
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:            # delta can be None on last chunk
            yield delta


def stream_with_sources(
    question: str,
    retrieved_chunks: list,
    model: str = "llama-3.3-70b-versatile"
):
    """
    Stream a response built from retrieved chunks.

    retrieved_chunks: list of dicts with keys:
        text, source, page, similarity

    Yields text chunks for streaming display.
    Also returns source information for citation.
    """

    # Build context with source labels
    context = ""
    for i, chunk in enumerate(retrieved_chunks):
        context += (
            f"\n[Source {i+1}: "
            f"{chunk['source']} page {chunk['page']}]\n"
            f"{chunk['text']}\n"
        )

    # Stream the response
    yield from stream_response(question, context, model)


def collect_stream(generator) -> str:
    """
    Collect a stream into a single string.
    Useful for saving to memory after streaming.

    Usage:
        gen = stream_response(prompt, context)
        full_text = collect_stream(gen)
    """
    return "".join(chunk for chunk in generator)


# ---- Test streaming ----
if __name__ == "__main__":
    print("=== TEST 1: Basic streaming ===")
    print("Response: ", end="")

    for chunk in stream_response(
        prompt="What is photosynthesis?",
        context="Photosynthesis is the process by which "
                "plants convert sunlight into energy. "
                "They absorb CO2 and water and produce "
                "glucose and oxygen.",
    ):
        print(chunk, end="", flush=True)

    print("\n\nDone.")

    print("\n=== TEST 2: Stream with sources ===")
    print("Response: ", end="")

    fake_chunks = [
        {
            "text": "Shinto is an ethnic religion focusing "
                    "on ceremonies and rituals. Followers "
                    "believe kami spirits inhabit nature.",
            "source": "japan_culture.pdf",
            "page": 3,
            "similarity": 0.76
        },
        {
            "text": "Buddhism arrived in Japan in the 6th "
                    "century and grew in popularity due to "
                    "its connection with Chinese culture.",
            "source": "japan_culture.pdf",
            "page": 4,
            "similarity": 0.71
        }
    ]

    for chunk in stream_with_sources(
        "What are the main religions in Japan?",
        fake_chunks
    ):
        print(chunk, end="", flush=True)

    print("\n\nDone.")

    print("\n=== TEST 3: Collect stream ===")
    gen = stream_response(
        prompt="Name three colors.",
        context="Colors include red, blue, green, "
                "yellow, orange and purple."
    )
    full = collect_stream(gen)
    print(f"Collected: {full[:100]}")