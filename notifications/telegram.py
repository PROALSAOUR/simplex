import requests

from Project import settings


TELEGRAM_API_URL = 'https://api.telegram.org/bot'


def telegram_request(method, data=None):
    """Send a request to Telegram Bot API."""

    token = settings.TELEGRAM_BOT_TOKEN

    if not token:
        raise ValueError('Telegram bot token is not configured.')

    url = f'{TELEGRAM_API_URL}{token}/{method}'

    response = requests.post(
        url,
        json=data or {},
        timeout=(5, 45)
    )

    response.raise_for_status()

    result = response.json()

    if not result.get('ok'):
        raise Exception(result.get('description', 'Telegram API error'))

    return result['result']

def request_contact(chat_id):
    return telegram_request('sendMessage', {
        'chat_id': chat_id,
        'text': 'لإكمال التسجيل في Simplex، يرجى مشاركة رقم هاتفك باستخدام الزر التالي:',
        'reply_markup': {
            'keyboard': [
                [{
                    'text': 'مشاركة رقم هاتفي',
                    'request_contact': True
                }]
            ],
            'resize_keyboard': True,
            'one_time_keyboard': True
        }
    })

def send_message(chat_id, text):
    """Send a message to a Telegram user."""

    return telegram_request(
        'sendMessage',
        {
            'chat_id': chat_id,
            'text': text,
        }
    )

def get_updates(offset=None, timeout=30):
    """Get pending Telegram updates."""

    data = {
        'timeout': timeout,
    }

    if offset is not None:
        data['offset'] = offset

    return telegram_request(
        'getUpdates',
        data
    )