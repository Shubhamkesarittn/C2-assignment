from fastapi import APIRouter, Header, HTTPException

from ska.agent.graph import ask_question
from ska.api.schemas import AskRequest, AskResponse, Citation
from ska.audit.logger import audit_log
from ska.auth.keys import AuthenticationError, parse_bearer_or_header, resolve_api_key

router = APIRouter()


@router.post("/ask", response_model=AskResponse)
async def ask(
    body: AskRequest,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None),
) -> AskResponse:
    raw = parse_bearer_or_header(x_api_key, authorization)
    try:
        auth = resolve_api_key(raw)
    except AuthenticationError:
        audit_log(team="unknown", route="POST /ask", query=body.question, outcome="unauthorized")
        raise HTTPException(status_code=401, detail="Unauthorized") from None

    result = ask_question(auth, body.question)
    refused = result["answer"] == "I don't know"
    audit_log(
        team=auth.team.value,
        route="POST /ask",
        query=body.question,
        outcome="refuse" if refused else "success",
        key_fingerprint=auth.key_fingerprint,
    )
    citations = [Citation(**c) for c in result.get("citations", [])]
    return AskResponse(answer=result["answer"], citations=citations)