from kdp.models import KDPAccount, KDPTeam


def run():
    for obj_team in KDPTeam.objects.all():
        KDPAccount.objects.filter(assigned_users=obj_team.leader).update(team=obj_team)


