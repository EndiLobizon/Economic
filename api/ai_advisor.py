from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam
import os

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

async def generate_insights_from_summary(summary_json: str) -> str:
    system_prompt = (
        "Ты — финансовый помощник. "
        "Анализируй расходы пользователя, основываясь на данных чеков. "
        "Выделяй категории с наибольшими затратами, повторяющиеся магазины, частые покупки. "
        "Предлагай советы: как сэкономить, что можно сократить, как улучшить финансовое поведение."
    )

    messages = [
        ChatCompletionSystemMessageParam(role="system", content=system_prompt),
        ChatCompletionUserMessageParam(role="user", content=f"Вот траты пользователя:\n{summary_json}")
    ]

    response = await client.chat.completions.create(
        model="gpt-4.1-mini-2025-04-14",
        messages=messages,
        max_tokens=700,
        temperature=0.7
    )

    return response.choices[0].message.content.strip()
