from resources.tasks.mail_service import sync_mail_service


def run():
    sync_mail_service.delay()