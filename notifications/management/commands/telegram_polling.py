from django.core.management.base import BaseCommand

from notifications.telegram import get_updates
from notifications.services import process_telegram_message

#change-later هذه معالجة أولية وليست النسخة النهائية للإنتاج؛ ما زلنا بحاجة إلى جعل حفظ offset ومعالجة TelegramUpdate مقاومين لإعادة معالجة التحديثات عند توقف البرنامج.
#change-later هذه نسخة أولية للتطوير المحلي. قبل استخدامها في الإنتاج سنضيف معالجة الأخطاء وإعادة الاتصال، وتخزين آخر update_id بصورة دائمة، وآلية تمنع معالجة التحديثات المتزامنة. كذلك يجب ألا نشغّل أكثر من عملية Polling للبوت نفسه.


class Command(BaseCommand):
    """Command to run Telegram bot polling.
    """
    

    help = 'Run Telegram bot polling.'

    def handle(self, *args, **options):

        self.stdout.write('Telegram polling started...')

        offset = None

        while True:

            updates = get_updates(
                offset=offset,
                timeout=30
            )

            for update in updates:

                process_telegram_message(update)

                offset = update['update_id'] + 1