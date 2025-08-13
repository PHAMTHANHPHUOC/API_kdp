import json
import glob
import traceback
from pathlib import Path
from browser.models import FingerBrowser
from kdp.models import KDPAccount
from django.contrib.auth import get_user_model
import csv


User = get_user_model()


def run():
    path_json = "scripts/kdp_account"

    for f in glob.glob(path_json + "/*.csv"):
        print(f)
        file_path = Path(f)

        # Find user Django
        email = file_path.name.replace(".csv", "")
        try:
            obj_user = User.objects.filter(email=email).first()
        except:
            print(traceback.format_exc())
            continue

        with open(f, 'r') as csv_file:
            csv_reader = csv.DictReader(csv_file)
            for row in csv_reader:
                profile_name = row['Profile Name']
                kdp_account_name = row['KDP Account']
                kdp_password = row['KDP Password']
                kdp_2fa = row['KDP 2FA']
                kdp_bank = row['Bank Number']
                print(profile_name, kdp_2fa, kdp_account_name, kdp_password)

                obj_dana_browser = FingerBrowser.objects.filter(profile_name=profile_name).first()

                try:
                    if obj_dana_browser and kdp_account_name and kdp_password:
                        obj_kdp = KDPAccount.objects.create(
                                    user=obj_user,
                                    browser=obj_dana_browser,
                                    username=kdp_account_name,
                                    password=kdp_password,
                                    google_2fa=kdp_2fa,
                                    note="",
                                    bank_number=kdp_bank
                                )
                except Exception as error:
                    print(error)

