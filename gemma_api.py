import asyncio
import json
import ssl
import logging
import aiohttp
from config import GEMMA_API_URL, GEMMA_MODEL_NAME, GEMMA_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


async def call_gemma_api(messages_history: list) -> str:
    payload = {
        "model": GEMMA_MODEL_NAME,
        "messages": [{"role": "system", "content": GEMMA_SYSTEM_PROMPT}] + messages_history,
        "stream": False,
        "temperature": 0.1
    }
    logger.debug(f"Отправка в Gemma. Сообщений в истории: {len(messages_history)}")

    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    try:
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=ssl_context)) as session_http:
            async with session_http.post(GEMMA_API_URL, json=payload,
                                         timeout=aiohttp.ClientTimeout(total=120)) as response:
                response_text = await response.text()
                logger.debug(f"Ответ Gemma: Status={response.status}, Text='{response_text[:200]}...'")

                if response.status != 200:
                    logger.error(f"Gemma API ошибка: статус {response.status}, ответ: {response_text}")
                    return "[Ошибка API: не удалось получить ответ]"

                response_data = json.loads(response_text)
                content = response_data["choices"][0]["message"]["content"]
                return content.strip()

    except asyncio.TimeoutError:
        logger.error("Таймаут при обращении к Gemma API")
        return "[Ошибка: таймаут API]"
    except aiohttp.ClientError as e:
        logger.error(f"Ошибка соединения с Gemma API: {e}")
        return "[Ошибка: проблема с соединением]"
    except json.JSONDecodeError as e:
        logger.error(f"Ошибка парсинга JSON от Gemma API: {e}")
        return "[Ошибка: неверный формат ответа API]"
    except Exception as e:
        logger.error(f"Неожиданная ошибка при вызове Gemma API: {e}")
        return "[Ошибка: неизвестная проблема API]"