from enum import Enum


class Team(str, Enum):
    HR = "hr"
    FINANCE = "finance"
    GENERAL = "general"
    ALL = "all"


def allowed_teams_for(team: Team) -> list[str]:
    if team == Team.HR:
        return [Team.HR.value, Team.ALL.value]
    if team == Team.FINANCE:
        return [Team.FINANCE.value, Team.ALL.value]
    return [Team.ALL.value]