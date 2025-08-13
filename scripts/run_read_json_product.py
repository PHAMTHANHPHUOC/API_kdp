from kdp.tasks.product_publish import read_json_product


def run():
    read_json_product.delay()