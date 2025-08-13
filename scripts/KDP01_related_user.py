from kdp.models import KDPProduct
import gspread
from django.conf import settings
from oauth2client.service_account import ServiceAccountCredentials


def run():
    handle_related_users('1SZJ0i7b_1ZPGlAPrfD2NIaJxHuLD8x7dozldM5c2tkA', 'Coloring')
    handle_related_users('1SZJ0i7b_1ZPGlAPrfD2NIaJxHuLD8x7dozldM5c2tkA', 'Calendar')


def handle_related_users(spreadsheet_id, sheet_name):
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    wks = gc.open_by_key(spreadsheet_id)
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()
    for item in records:
        isbn = item.get('ISBN', None)
        asin = item.get('ASIN', None)
        creator = item.get('Creator', None)
        designer = item.get('Designer', None)
        indexer = item.get('Indexer', None)
        publisher = item.get('Publisher', None)
        try:
            if asin:
                obj_product = KDPProduct.objects.filter(asin=asin).first()
            else:
                obj_product = KDPProduct.objects.filter(isbn=isbn).first()
            if obj_product:
                if creator:
                    obj_product.related_users.add(creator)
                if designer:
                    obj_product.related_users.add(designer)
                if indexer:
                    obj_product.related_users.add(indexer)
                if publisher:
                    obj_product.related_users.add(publisher)
        except Exception as e:
            print(f"Error: {isbn} - {asin} - {e}")
            continue
    print(f'{sheet_name} - COMPLETE!!!')
