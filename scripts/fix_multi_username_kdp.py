import traceback
from kdp.models import KDPAccount


def run():
    for obj_kdp in KDPAccount.objects.all().order_by('id'):
        if obj_kdp.status is not "suspended":
            id_primary = 0
            list_obj_exist_kdp = KDPAccount.objects.filter(username=obj_kdp.username, status__in=["active", "terminated"]).order_by('id')
            if len(list_obj_exist_kdp) > 1:
                print(f"{obj_kdp.id} - {obj_kdp.username}")
                is_first = True
                for obj_kdp in list_obj_exist_kdp:
                    if is_first:
                        id_primary = obj_kdp.id
                        is_first = False

                    for obj_tag in obj_kdp.tags.all():
                        if "changed password" in obj_tag.name:
                            id_primary = obj_kdp.id
                            break

                for obj_kdp in list_obj_exist_kdp:
                    if obj_kdp.id is not id_primary:
                        obj_kdp.status = "suspended"
                        obj_kdp.save()


