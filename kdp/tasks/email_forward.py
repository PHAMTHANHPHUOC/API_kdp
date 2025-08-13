from oauth2client.service_account import ServiceAccountCredentials
import gspread
from django.conf import settings

from kdp.models import KDPEmailForward, KDPTeam
from newmoon.celery import app


@app.task(bind=True, name="import_email_forward_ggsheet", queue="hard")
def import_email_forward_ggsheet(self, sheets_id, sheet_name):
    _count_success = 0
    _count_fail = 0
    _names_fail = ''
    scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
    creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
    gc = gspread.authorize(creds)
    spreadsheet_id = sheets_id
    wks = gc.open_by_key(spreadsheet_id)
    worksheet = wks.worksheet(sheet_name)
    records = worksheet.get_all_records()
    for item in records:
        team = item.get('Team', None)
        username = item.get('Username', None)
        password = item.get('Pass App', None)
        note = item.get('Note', None)
        try:
            if username:
                # check exists
                obj_exists = KDPEmailForward.objects.filter(username__icontains=username).first()
                if not obj_exists:
                    create = KDPEmailForward.objects.create(
                        username=username,
                        password=password,
                        note=note
                    )
                    obj_team = KDPTeam.objects.filter(name__icontains=team).first()
                    if obj_team:
                        create.team = obj_team
                        create.save()

                    _count_success += 1
                else:
                    _count_fail += 1
                    _names_fail += username + '- Email Forward already exist' + ','
        except Exception as e:
            _names_fail += f"{username} - {e} ,"
            _count_fail += 1
    return f"{_count_success},{_count_fail},{_names_fail}"
