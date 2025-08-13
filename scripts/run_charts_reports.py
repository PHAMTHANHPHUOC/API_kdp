from kdp.tasks.kdp_download_sale import handle_charts_and_reports


def run():
    handle_charts_and_reports.delay()
