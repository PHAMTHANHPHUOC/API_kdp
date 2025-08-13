import gspread
from django.conf import settings
from oauth2client.service_account import ServiceAccountCredentials
from slugify import slugify

from kdp.models import KDPProduct, KDPProductTag


def run():
    try:
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
        gc = gspread.authorize(creds)
        spreadsheet_id = '1Evc8EAagdCwowaJFSbq8TIV-qlzK_NlJcx7QIpqF6rY'
        sheet_name = 'scan_product_tag'
        wks = gc.open_by_key(spreadsheet_id)
        worksheet = wks.worksheet(sheet_name)
        records = worksheet.get_all_records()

        products = KDPProduct.objects.all()
        # products.update(type=None)
        # return
        for product in products:
            main_title = product.title.split(':')[0]
            for item in records:
                _type = item.get('product_type', None)
                _tag = item.get('product_tag', None)
                _compare = item.get('compare_product', None)
                if _compare:
                    list_compare = str(_compare).split("|")
                    for item_compare in list_compare:
                        if item_compare.lower() in main_title.lower() and item_compare:
                            product.type = _type
                            product.save()
                            break
                else:
                    if _type and not _tag:
                        if str(_type).lower() in main_title.lower():
                            product.type = _type
                            product.save()
                            break
    except Exception as e:
        print(f"Error - {e}")
    print("FINISHED !!!!!")
