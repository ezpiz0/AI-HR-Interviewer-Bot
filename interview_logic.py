import logging
from aiogram import Bot
from config import TARGET_CHANNEL_ID
from gemma_api import call_gemma_api
from session_manager import update_session

logger = logging.getLogger(__name__)


async def start_interview_with_candidate(bot: Bot, session_data: dict, candidate_id: int, first_message_text: str):
    logger.info(f"Первое сообщение от кандидата ID: {candidate_id}: '{first_message_text}'")
    session_data.update({
        'status': 'interview_active', 'candidate_bot_id': candidate_id,
        'candidate_message_count': 1,
        'history_for_llm': [{'role': 'user', 'content': first_message_text}],
    })

    hr_response_text = await call_gemma_api(messages_history=list(session_data['history_for_llm']))
    await bot.send_message(chat_id=TARGET_CHANNEL_ID, text=hr_response_text)
    session_data['hr_message_count'] += 1
    session_data['history_for_llm'].append({'role': 'assistant', 'content': hr_response_text})
    logger.info(f"HR ({session_data['hr_message_count']}/10) -> Канд {candidate_id}: {hr_response_text[:100]}...")


async def continue_interview_step(bot: Bot, session_data: dict, candidate_text: str):
    if session_data.get('status') == 'interview_finished':
        logger.info(
            f"Попытка продолжить уже завершенное интервью с кандидатом {session_data.get('candidate_bot_id')}. Игнорируем.")
        return

    session_data['candidate_message_count'] += 1
    logger.info(
        f"Канд {session_data['candidate_bot_id']} ({session_data['candidate_message_count']}/10) -> '{candidate_text}'")
    session_data['history_for_llm'].append({'role': 'user', 'content': candidate_text})

    if session_data['hr_message_count'] >= 10:
        logger.info(f"HR достиг лимита ({session_data['hr_message_count']}/10). Интервью принудительно завершено.")
        session_data['status'] = 'interview_finished'
        return

    llm_payload_messages = list(session_data['history_for_llm'])
    raw_llm_response = await call_gemma_api(messages_history=llm_payload_messages)

    hr_response_to_send = raw_llm_response
    extracted_verdict = None

    if "[" in raw_llm_response and "]" in raw_llm_response:
        start_idx = raw_llm_response.find("[")
        end_idx = raw_llm_response.rfind("]")
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            potential_verdict = raw_llm_response[start_idx: end_idx + 1]
            content_inside_brackets = potential_verdict[1:-1]
            if "[" not in content_inside_brackets and "]" not in content_inside_brackets and \
                    any(pos.lower() in content_inside_brackets.lower() for pos in
                        ["Scientist", "Engineer", "Analyst", "MLOps", "Manager", "Некомпетентный"]):
                extracted_verdict = potential_verdict

    is_final_hr_turn_for_verdict = (session_data['hr_message_count'] == 9)

    if extracted_verdict:
        hr_response_to_send = extracted_verdict
        logger.info(
            f"LLM сгенерировала вердикт: {hr_response_to_send} (на шаге HR {session_data['hr_message_count'] + 1})")
        session_data['status'] = 'interview_finished'
    elif is_final_hr_turn_for_verdict:
        logger.warning(
            f"Ожидался вердикт (шаг HR 10), но LLM вернула: '{raw_llm_response}'. Отправляем ошибку вердикта.")
        hr_response_to_send = "[Не удалось получить вердикт от LLM в нужный момент]"
        session_data['status'] = 'interview_finished'

    await bot.send_message(chat_id=TARGET_CHANNEL_ID, text=hr_response_to_send)
    session_data['hr_message_count'] += 1
    session_data['history_for_llm'].append(
        {'role': 'assistant', 'content': hr_response_to_send})

    log_prefix = "HR (ВЕРДИКТ " if session_data.get('status') == 'interview_finished' else "HR ("
    logger.info(
        f"{log_prefix}{session_data['hr_message_count']}/10) -> Канд {session_data['candidate_bot_id']}: {hr_response_to_send[:100]}...")