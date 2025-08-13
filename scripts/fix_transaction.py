from finance.models import Transaction


def run():
    for obj_tran in Transaction.objects.all():
        if obj_tran.service.provider == "payoneer":
            obj_tran.status = "completed"
        elif obj_tran.service.provider == "pingpong":
            obj_tran.status = "success"

        obj_tran.save()
    print("FINISHED")

