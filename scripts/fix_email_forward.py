from kdp.models import KDPEmail


def run():
    try:
        obj_email = KDPEmail.objects.filter(email_forward__isnull=False).distinct()
        obj_email_null = KDPEmail.objects.filter(email_forward__isnull=True)
        for email in obj_email_null:
            check_email = obj_email.filter(name=email.name).first()
            if check_email:
                email.email_forward = check_email.email_forward
                email.save()
    except Exception as e:
        print(f"FAILED - {e}")
    print('FINISHED!!!')

