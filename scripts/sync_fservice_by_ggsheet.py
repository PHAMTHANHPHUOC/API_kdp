from django.conf import settings
from finance.tasks.ggsheet import sync_finance_service_on_ggsheet


def run():
    sync_finance_service_on_ggsheet()
