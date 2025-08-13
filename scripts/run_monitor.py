from kdp.tasks.monitor import monitor_eoffice_heartbeat


def run():
    monitor_eoffice_heartbeat.delay()