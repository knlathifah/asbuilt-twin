"""Credentials come from the environment only. Nothing here is ever written to logs or output."""

from __future__ import annotations

import os
from dataclasses import dataclass


class MissingSetting(RuntimeError):
    pass


class Secret(str):
    def __repr__(self) -> str:
        return "Secret('****')"

    __str__ = __repr__

    def __format__(self, spec: str) -> str:
        return repr(self)

    def reveal(self) -> str:
        return str.__str__(self)


def require(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise MissingSetting(f"environment variable {name} is not set (see .env.example)")
    return value


def secret(name: str) -> Secret:
    return Secret(require(name))


@dataclass(frozen=True)
class EnterpriseSettings:
    portal_url: str
    username: str
    password: Secret

    @classmethod
    def from_env(cls) -> EnterpriseSettings:
        url = require("ARCGIS_PORTAL_URL")
        if not url.startswith("https://"):
            raise MissingSetting("ARCGIS_PORTAL_URL must use https")
        return cls(url, require("ARCGIS_USERNAME"), secret("ARCGIS_PASSWORD"))


@dataclass(frozen=True)
class OracleSettings:
    dsn: str
    user: str
    password: Secret

    @classmethod
    def from_env(cls) -> OracleSettings:
        return cls(require("ORACLE_DSN"), require("ORACLE_USER"), secret("ORACLE_PASSWORD"))
