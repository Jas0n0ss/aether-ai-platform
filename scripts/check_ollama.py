"""Check the authenticated mock and local model routes from the API container."""

import os

import httpx


def main() -> None:
    with httpx.Client(
        base_url=os.environ["AETHER_GATEWAY_URL"],
        headers={"Authorization": f"Bearer {os.environ['AETHER_GATEWAY_KEY']}"},
        timeout=125,
        trust_env=False,
    ) as gateway:
        for model in ("aether-mock", "aether-ollama"):
            response = gateway.post(
                "/v1/chat/completions",
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": "Reply with only the word AETHER."}],
                    "max_tokens": 16,
                    "temperature": 0,
                    "stream": False,
                },
            )
            if response.status_code != 200:
                raise SystemExit(f"{model} failed with HTTP {response.status_code}")
            reply = response.json()["choices"][0]["message"]["content"]
            if not isinstance(reply, str) or not reply.strip():
                raise SystemExit(f"{model} returned no text")
            if model == "aether-mock" and reply != "Aether mock is ready.":
                raise SystemExit("Unexpected baseline mock response")
            print(f"PASS: {model} returned text through LiteLLM")


if __name__ == "__main__":
    main()
