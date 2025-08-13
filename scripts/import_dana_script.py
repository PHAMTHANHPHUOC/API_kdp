import json
import glob
import traceback
from pathlib import Path
from browser.models import FingerBrowser
from django.contrib.auth import get_user_model


User = get_user_model()


def run():
    password = 'newmoon@123'

    path_json = "scripts/dana_browser"
    for f in glob.glob(path_json + "/*.json"):
        print(f)
        file_path = Path(f)
        email = file_path.name.replace(".json", "")
        user = email

        print('email', email)
        print('user', user)

        # Create user Django
        try:
            user = User.objects.create_user(user, email, password)
        except:
            user = User.objects.filter(email=email).first()

        if not user:
            print(f"---- Skip ----: {email}")
            continue

        with open(f, 'r') as json_file:
            data = json_file.read()

        # parse file
        obj = json.loads(data)
        # print(obj)

        #import data finger browser
        for firebase_id in obj:
            if not FingerBrowser.objects.filter(user=user, firebase_id=firebase_id).exists():
                if obj[firebase_id]['typeProxy']:
                    proxy_type = obj[firebase_id]['typeProxy'].strip()
                else:
                    proxy_type = "none"

                proxy_ip = obj[firebase_id]['ipProxy'].strip() if obj[firebase_id]['ipProxy'] else None
                proxy_port = obj[firebase_id]['portProxy'].strip() if obj[firebase_id]['portProxy'] else None
                proxy_user = obj[firebase_id]['userProxy'].strip() if obj[firebase_id]['userProxy'] else None
                proxy_pass = obj[firebase_id]['passProxy'].strip() if obj[firebase_id]['passProxy'] else None

                FingerBrowser.objects.create(user=user,
                                             firebase_id=firebase_id,
                                             proxy_type=proxy_type,
                                             proxy_ip=proxy_ip,
                                             proxy_port=proxy_port,
                                             proxy_user=proxy_user,
                                             proxy_pass=proxy_pass,
                                             profile_name=obj[firebase_id]['profileName'].strip(),
                                             browser_type=obj[firebase_id]['type'].strip(),
                                             finger_info=obj[firebase_id]['dataFake'],
                                             webgl=obj[firebase_id]['dataFake']['DanaFP.webgl.GPU'],
                                             )
