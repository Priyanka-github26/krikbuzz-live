
from fastapi import APIRouter

router = APIRouter(
    prefix="/api/matches",
    tags=["Matches"]
)

# Temporary demo match data.
# We will connect this to PostgreSQL later.

matches = [
    {
        "id": "demo",
        "team1": "India",
        "team2": "Australia",
        "status": "live",
        "runs": 0,
        "wickets": 0,
        "overs": "0.0"
    }
]


@router.get("/")
def get_matches():
    return {"matches": matches}


@router.get("/{match_id}")
def get_match(match_id: str):
    for match in matches:
        if match["id"] == match_id:
            return match

    return {"error": "Match not found"}
