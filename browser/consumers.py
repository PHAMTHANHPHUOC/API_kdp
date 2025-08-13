from asgiref.sync import async_to_sync
from channels.generic.websocket import WebsocketConsumer
import json
from time import sleep
from random import randint


class WSConsumer(WebsocketConsumer):
    def connect(self):
        self.room_name = "test_consumer"
        self.room_group_name = "test_consumer_group"
        async_to_sync(self.channel_layer.group_add)(
            self.room_name, self.room_group_name
        )
        self.accept()
        print("Websocket Connected...")

    def receive(self, text_data=None, bytes_data=None ):
        text_data_json = json.loads(text_data)
        message = text_data_json['message']

        self.send(text_data=json.dumps({
            'message': message
        }))
        print("Message Received from Client...", text_data)

    def disconnect(self, close_code):
        print('Websocket Disconnected...', close_code)

