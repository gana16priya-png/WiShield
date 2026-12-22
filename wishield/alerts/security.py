"""Signed, event-bound commands. Role assignments stay local."""
from dataclasses import dataclass
import hashlib
import hmac
import json
import os
import re


def alias(value: str) -> str:
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",value):
        raise ValueError("invalid alias")
    return value


@dataclass(frozen=True)
class Command:
    event: str
    actor: str
    action: str
    issued: int
    nonce: str

    def sign(self, secret: bytes) -> str:
        if len(secret) < 32:
            raise ValueError("short key")
        payload = json.dumps(vars(self),sort_keys=True,separators=(",",":")).encode()
        return hmac.new(secret,payload,hashlib.sha256).hexdigest()


class Access:
    def __init__(self, roles: dict, keys: dict):
        self.roles, self.keys = roles.copy(), keys.copy()

    @classmethod
    def environment(cls, roles: dict):
        return cls(roles, {a: os.environ["WISHIELD_KEY_"+alias(a)].encode() for a in roles})

    def check(self, cmd: Command, signature: str, now: int) -> bool:
        for value in (cmd.event,cmd.actor,cmd.nonce):
            alias(value)
        roles = {"caregiver": ("ack",), "operator": ("ack","cancel","false_alarm","resolve")}
        return (cmd.action in roles.get(self.roles.get(cmd.actor), ())
                and type(cmd.issued) is int and abs(now-cmd.issued) <= 60
                and len(cmd.nonce) >= 16 and cmd.actor in self.keys
                and isinstance(signature,str) and signature.isascii()
                and hmac.compare_digest(cmd.sign(self.keys[cmd.actor]), signature))
