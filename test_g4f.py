import asyncio
import g4f

async def main():
    try:
        from g4f.client import Client
        client = Client()
        response = client.chat.completions.create(
            model=g4f.models.default,
            messages=[{"role": "user", "content": "Name a trending car music track."}],
            provider=g4f.Provider.Blackbox
        )
        print("Success:", response.choices[0].message.content)
    except Exception as e:
        print("Error:", repr(e))

asyncio.run(main())
