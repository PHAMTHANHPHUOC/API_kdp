from kdp.tasks.kdp_download_sale import read_json_sale


def run():
    read_json_sale.delay()