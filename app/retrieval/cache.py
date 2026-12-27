"""Per-instance TTL cache for query vectors only. No answer or ACL result is cached."""
from collections import OrderedDict
from hashlib import sha256
from threading import Lock
import time


class QueryCache:
    def __init__(self, seconds: float, capacity=512):
        self.seconds = seconds
        self.capacity = capacity
        self.values = OrderedDict()
        self.lock = Lock()

    def key(self, principal, profile, query):
        return (principal.tenant, principal.key_id, profile, sha256(query.encode()).digest())

    def get(self, key):
        if not self.seconds:
            return None
        with self.lock:
            match = self.values.get(key)
            if match and match[0] > time.monotonic():
                self.values.move_to_end(key)
                return list(match[1])
            self.values.pop(key, None)
            return None

    def set(self, key, value):
        if self.seconds:
            with self.lock:
                self.values[key] = (time.monotonic()+self.seconds, tuple(value))
                self.values.move_to_end(key)
                while len(self.values) > self.capacity:
                    self.values.popitem(last=False)

    def forget(self, principal):
        with self.lock:
            for key in list(self.values):
                if key[:2] == (principal.tenant, principal.key_id):
                    del self.values[key]
