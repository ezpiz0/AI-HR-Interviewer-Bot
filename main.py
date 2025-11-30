import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F

from config import TELEGRAM_BOT_TOKEN, TARGET_CHANNEL_ID
from session_manager import (
    get_current_session,
    is_initiator_message,
    initiate_session
)
from interview_logic import start_interview_with_candidate, continue_interview_step

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()


@dp.channel_post(F.chat.id == TARGET_CHANNEL_ID)
async def handle_channel_post(post: types.Message):
    current_interview_session = get_current_session()

    current_poster_id = post.from_user.id
    message_text = post.text if post.text else ""

    if current_poster_id == bot.id:
        return

    if is_initiator_message(message_text, current_interview_session):
        initiate_session(current_poster_id)
        return

    if not current_interview_session or current_interview_session.get('status') == 'interview_finished':
        logger.info(f"Сообщение от {current_poster_id} при отсутствии/завершении активной сессии. Игнор.")
        return

    session_status = current_interview_session.get('status')

    if session_status == 'awaiting_candidate':
        if current_poster_id != current_interview_session.get('initiator_id'):
            await start_interview_with_candidate(bot, current_interview_session, current_poster_id, message_text)
        else:
            logger.info(f"Инициатор {current_poster_id} написал '{message_text}', пока ожидаем кандидата. Игнор.")
        return

    if session_status == 'interview_active':
        if current_poster_id == current_interview_session.get('candidate_bot_id'):
            await continue_interview_step(bot, current_interview_session, message_text)
        elif current_poster_id == current_interview_session.get('initiator_id'):
            logger.info(f"Инициатор {current_poster_id} написал '{message_text}' во время активного интервью. Игнор.")
        else:
            logger.warning(f"Пост от НЕОЖИДАННОГО {current_poster_id} во время активного интервью. игнор.")
        return

    logger.warning(f"Необработанное состояние сессии для сообщения от {current_poster_id}. Статус: {session_status}")


async def main():
    logger.info(f"Запуск HR-бота")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())