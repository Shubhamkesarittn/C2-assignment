from dataclasses import dataclass

from ska.auth.teams import Team, allowed_teams_for
from ska.config import Settings, get_settings


@dataclass(frozen=True)
class AuthContext:
    team: Team
    key_fingerprint: str

    @property
    def allowed_teams(self) -> list[str]:
        return allowed_teams_for(self.team)


class AuthenticationError(Exception):
    pass


def resolve_api_key(raw_key: str | None, settings: Settings | None = None) -> AuthContext:
    from ska.util import key_fingerprint

    settings = settings or get_settings()
    if not raw_key or not raw_key.strip():
        raise AuthenticationError("Missing API key")

    key = raw_key.strip()
    if key in settings.revoked_set:
        raise AuthenticationError("Revoked API key")

    fp = key_fingerprint(key)
    if key == settings.hr_api_key:
        return AuthContext(team=Team.HR, key_fingerprint=fp)
    if key == settings.finance_api_key:
        return AuthContext(team=Team.FINANCE, key_fingerprint=fp)
    if key == settings.general_api_key:
        return AuthContext(team=Team.GENERAL, key_fingerprint=fp)

    raise AuthenticationError("Invalid API key")


def parse_bearer_or_header(
    x_api_key: str | None, authorization: str | None
) -> str | None:
    if x_api_key and x_api_key.strip():
        return x_api_key.strip()
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None