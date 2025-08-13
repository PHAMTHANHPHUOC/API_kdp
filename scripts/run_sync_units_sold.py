from kdp.tasks.account import sync_units_sold


def run():
    sync_units_sold.delay()