from django.conf import settings
from finance.tasks.ggsheet import sync_receive_bank_on_ggsheet


def run():
    sync_receive_bank_on_ggsheet()
