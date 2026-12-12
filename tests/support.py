import threading
from waitress import create_server


class LocalServer:
    def __init__(self,web):
        self.server=create_server(web,host='127.0.0.1',port=0,threads=4,max_request_body_size=8_000_000)
        self.port=int(self.server.effective_port)
        self.stop_event=threading.Event()
        self.thread=threading.Thread(target=self.run,daemon=True)
    def run(self):
        try:
            while not self.stop_event.is_set():
                self.server.asyncore.loop(timeout=.05,count=1,map=self.server._map)
        finally:
            self.server.task_dispatcher.shutdown()
            self.server.close()
    def start(self): self.thread.start(); return self
    def close(self): self.stop_event.set(); self.thread.join(timeout=15)
