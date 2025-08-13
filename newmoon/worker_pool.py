from queue import Queue
import threading
import time


def spin_up_worker_pool(Model, task_callback, filters, max_num_workers=4):
    task_queue = Queue()
    workers = []
    max_num_consumers = max_num_workers - 1 # 1 producer, n-1 consumers
    
    def task_producer(Model, max_num_consumers, task_queue):
        objects = Model.objects.filter(**filters).order_by("id").values("id")
        
        for obj in objects:
            task_queue.put(["work", obj['id']])
            
        for _ in range(max_num_consumers):
            task_queue.put(["stop", 0])
            print("Stop all workers")
                
    def task_consumer(worker_id, task_queue, task_callback):
        while True:
            print(f"--- Worker {worker_id} checks queue ---")
            if task_queue.empty():
                print(f"--- Worker {worker_id} checked and queue is empty ---")
                time.sleep(5)
                continue
            item = task_queue.get()
            if item:
                signal = item[0]
                if signal == "stop":
                    print(f"--- Stop worker {worker_id}")
                    break
                elif signal == "work":
                    item_id = item[1]
                    task_callback(worker_id, item_id)
                    
    threaded_task_provider = threading.Thread(target=task_producer, args=(Model, max_num_consumers, task_queue), daemon=True)
    threaded_task_provider.start()
    workers.append(threaded_task_provider)
    
    for worker_id in range(max_num_consumers):
        threaded_task_consumer = threading.Thread(target=task_consumer, args=(worker_id, task_queue, task_callback), daemon=True)
        threaded_task_consumer.start()
        workers.append(threaded_task_consumer)
    
    for worker in workers:
        worker.join()    
