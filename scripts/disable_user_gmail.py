from django.contrib.auth import get_user_model

User = get_user_model()


def run():
    list_user = User.objects.all()
    for obj_user in list_user:
        if not obj_user.username.find('gmail') == -1:
            obj_user.is_active = False
            obj_user.save()