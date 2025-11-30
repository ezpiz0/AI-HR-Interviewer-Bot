import logging

logger = logging.getLogger(__name__)

current_interview_session = {}


def is_initiator_message(message_text: str, session_data: dict or None) -> bool:
    return message_text.lower().startswith("/start") and \
        (not session_data or
         session_data.get('status') == 'awaiting_candidate' or
         session_data.get('status') == 'interview_finished' or
         not session_data.get('candidate_bot_id'))


def initiate_session(initiator_id: int):
    global current_interview_session
    logger.info(f"Инициатор {initiator_id} отправил /start. Очищаем/создаем сессию и ждем кандидата.")
    current_interview_session = {
        'status': 'awaiting_candidate', 'initiator_id': initiator_id,
        'candidate_bot_id': None, 'hr_message_count': 0,
        'candidate_message_count': 0, 'history_for_llm': []
    }


def get_current_session():
    global current_interview_session
    return current_interview_session


def update_session(updates: dict):
    global current_interview_session
    current_interview_session.update(updates)