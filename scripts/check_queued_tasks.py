import os
import redis
import json

def run():
    CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL")
    r = redis.StrictRedis.from_url(CELERY_BROKER_URL)
    
    tasks = r.lrange('celery', 0, -1)
    count = 1
    print("TASKS IN 'celery' QUEUE:")
    for task in tasks:
        task_data = json.loads(task.decode())
        print(f"{count}. Task ID: {task_data['properties']['correlation_id']}")
        print("   Task Content:")
        for key, value in task_data.items():
            print(f"   {key}: {value}")
        count += 1
        
    print("################################################################################")
    
    tasks = r.lrange('hard', 0, -1)
    count = 1
    print("TASKS IN 'hard' QUEUE:")
    for task in tasks:
        task_data = json.loads(task.decode())
        print(f"{count}. Task ID: {task_data['properties']['correlation_id']}")
        print("   Task Content:")
        for key, value in task_data.items():
            print(f"   {key}: {value}")
        count += 1    
    