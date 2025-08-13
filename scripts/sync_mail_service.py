from kdp.models import KDPAccount
from pymongo import MongoClient
from resources.models import MailService


def run():
    MONGO_URI = "mongodb://dev:Newmoon%402024@192.168.249.124:27017/?authMechanism=SCRAM-SHA-1"
    client = MongoClient(MONGO_URI)
    db = client['newmoon_inbox']
    email_col = db['email']
    
    # Fetch all documents from the 'emails' collection
    all_emails = email_col.find({})
    count = 1
    
    # Iterate through all documents and print the username
    for email in all_emails:
        username = email['username']
        print(f"{count}. {username}")
        mail_service = MailService.objects.filter(username=username)
        if mail_service.exists():
            mail_service = mail_service.first()
            
            kdp_account = KDPAccount.objects.filter(username=username)
            if kdp_account.exists():
                mail_service.kdp_account = kdp_account.first()
                print(mail_service.kdp_account)
                
            mail_service.username = email['username']
            mail_service.password = email['password']
            mail_service.mail_2fa = email['two_factor_authentication']
            mail_service.type = email['type']
            mail_service.recovery = email['recovery_email']
            mail_service.status = email['status'].lower()
            
            mail_service.save()
        else:
            kdp_account = KDPAccount.objects.all().filter(username=username)
                
            MailService.objects.create(
                username=email['username'],
                password=email['password'],
                mail_2fa=email['two_factor_authentication'],
                type=email['type'],
                recovery=email['recovery_email'],
                status=email['status'],
                kdp_account=kdp_account.first() if kdp_account.exists() else None
            )
        
        count += 1
    
    # Close the connection
    client.close()
    