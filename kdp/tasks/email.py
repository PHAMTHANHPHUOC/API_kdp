import email
import hashlib
import imaplib
import re
from datetime import timedelta, date, datetime

import dateutil
import html2text

from kdp.account_email_status import email_status
from kdp.models import KDPAccount, KDPEmail, KDPEmailForward
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


@app.task(name="read_kdp_email", queue="mail")
def read_kdp_email():
    send_noti_telegram(msg="READ EMAIL - START")
    list_obj_email_forward = KDPEmailForward.objects.all()
    for obj_email_forward in list_obj_email_forward:
        message = ''
        try:
            # read email folder INBOX
            try:
                email_inbox = read_email(obj_email_forward.username, obj_email_forward.password, "imap.gmail.com",
                                         'INBOX')
                message += f"READ EMAIL [inbox] - {obj_email_forward.username} - {email_inbox} \n"
                if email_inbox == 'done':
                    obj_email_forward.status = 'done'
                else:
                    obj_email_forward.status = 'failed'
            except Exception as e:
                message += f"READ EMAIL [inbox] - {obj_email_forward.username} -Failed- {e} \n"
                obj_email_forward.status = 'failed'
            # read email folder SPAM
            try:
                email_spam = read_email(obj_email_forward.username, obj_email_forward.password, "imap.gmail.com",
                                        '[Gmail]/Spam')
                message += f"READ EMAIL [spam] - {obj_email_forward.username} - {email_spam} \n"
                if email_inbox == 'done':
                    obj_email_forward.status = 'done'
                else:
                    obj_email_forward.status = 'failed'
            except Exception as e:
                message += f"READ EMAIL [spam] - {obj_email_forward.username} -Failed - {e} \n"
                obj_email_forward.status = 'failed'
            obj_email_forward.date_read = datetime.now()
            obj_email_forward.save()
        except Exception as e:
            message += f"READ EMAIL - {obj_email_forward.username} - Failed - {e} \n"
            obj_email_forward.status = 'failed'
            obj_email_forward.save()
        if not email_inbox == 'done':
            send_noti_telegram(msg=message)
    send_noti_telegram(msg="READ EMAIL - COMPLETED")


def read_email(username, password, host, folder_email):
    try:
        # set connection
        mail = imaplib.IMAP4_SSL(host)
        # login
        mail.login(username.strip(), password.strip())
    except:
        return 'Login Error'

    # Read folder mail
    try:
        mail.select(folder_email, readonly=True)
    except:
        return f'Select folder {folder_email} error'
    # Email search
    email_forward = KDPEmailForward.objects.filter(username=username).first()

    _date = (date.today() - timedelta(1)).strftime("%d-%b-%Y")
    _, selected_mails = mail.search(None, '(SENTSINCE {0})'.format(_date), 'ALL')

    if selected_mails[0].split():
        for num in selected_mails[0].split():
            _, data = mail.fetch(num, '(RFC822)')
            _, bytes_data = data[0]

            # convert the byte data to message
            email_message = email.message_from_bytes(bytes_data)

            email_title = email_message["subject"]
            kdp_email = re.search(r'@(.*?)>', str(email_message["from"]))
            if kdp_email:
                kdp_email = kdp_email.group(1)
            else:
                kdp_email = ''

            username_email = email_message["to"]
            check_name = re.search(r'<(.*?)>', str(email_message["to"]))
            if check_name:
                username_email = check_name.group(1).lower()

            date_email = dateutil.parser.parse(email_message["date"])
            email_id = hashlib.md5(email_message['Message-ID'].encode('utf-8')).hexdigest()

            # Check Email exists
            exists_email = KDPEmail.objects.filter(email_id=email_id).first()
            if not exists_email:
                if not kdp_email.find('amazon.com') == -1:
                    obj_acc = KDPAccount.objects.filter(username=username_email).first()
                    if obj_acc:
                        created_email = KDPEmail.objects.create(kdp_account=obj_acc, title=email_title,
                                                                date=date_email, name=username_email,
                                                                email_forward=email_forward, email_id=email_id)
                    else:
                        created_email = KDPEmail.objects.create(title=email_title, date=date_email,
                                                                name=username_email, email_forward=email_forward,
                                                                email_id=email_id)
                    for part in email_message.walk():
                        if part.get_content_type() == "text/plain" or part.get_content_type() == "text/html":
                            message = part.get_payload(decode=True).decode()
                            created_email.content = message

                            # handle short content
                            h = html2text.HTML2Text()
                            h.ignore_images = True
                            h.ignore_links = True

                            content = h.handle(message.lower())
                            content_url_less = re.sub('http[s]?://\S+', '', content)
                            short_content = content_url_less[0:100].replace("\n", "")\
                                .replace("\t", " ")\
                                .replace("\r", "")\
                                .replace("(", "")\
                                .replace(")", "")
                            created_email.short_content = short_content

                            # handle status
                            check = 0
                            for status, key in email_status.items():
                                for item_key in key:
                                    # check_key = re.search(item_key, message)
                                    check_key = str(message.lower()).find(item_key.lower())
                                    if not check_key == -1:
                                        check += 1
                                if check == len(key):
                                    created_email.status = status
                                    break
                                check = 0
                            break
                    created_email.save()
    return 'done'
