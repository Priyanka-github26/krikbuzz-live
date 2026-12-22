
import random

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(
    prefix="/api/matches",
    tags=["Matches"]
)

matches = [
    {
        "id": "demo",
        "team1": "India",
        "team2": "Australia",
        "batting_team": "India",
        "status": "live",
        "runs": 0,
        "wickets": 0,
        "legal_balls": 0,
        "overs": "0.0",
        "run_rate": 0.0,
        "innings": 1,
        "next_seq": 1
    }
]

# Temporary in-memory ball history
balls = []


def simulate_ball():
    """Generate and record one cricket delivery."""

    match = matches[0]

    # Start a fresh innings after 10 wickets or 20 overs.
    if match["wickets"] >= 10 or match["legal_balls"] >= 120:
        match["innings"] += 1
        match["runs"] = 0
        match["wickets"] = 0
        match["legal_balls"] = 0
        match["overs"] = "0.0"
        match["run_rate"] = 0.0

        # Alternate batting teams
        if match["innings"] % 2 == 0:
            match["batting_team"] = match["team2"]
        else:
            match["batting_team"] = match["team1"]

    outcome = random.choice([
        "dot", "dot", "dot",
        "one", "one", "one",
        "two", "two",
        "three",
        "four", "four",
        "six",
        "wicket",
        "wide",
        "no_ball"
    ])

    runs = 0
    extras = 0
    extra_type = None
    wicket = False
    is_legal = True

    if outcome == "one":
        runs = 1
    elif outcome == "two":
        runs = 2
    elif outcome == "three":
        runs = 3
    elif outcome == "four":
        runs = 4
    elif outcome == "six":
        runs = 6
    elif outcome == "wicket":
        wicket = True
    elif outcome == "wide":
        runs = 1
        extras = 1
        extra_type = "wide"
        is_legal = False
    elif outcome == "no_ball":
        runs = 1
        extras = 1
        extra_type = "no_ball"
        is_legal = False

    match["runs"] += runs

    if wicket:
        match["wickets"] += 1

    if is_legal:
        match["legal_balls"] += 1

    completed_overs = match["legal_balls"] // 6
    balls_in_over = match["legal_balls"] % 6

    match["overs"] = f"{completed_overs}.{balls_in_over}"

    if match["legal_balls"] > 0:
        match["run_rate"] = round(
            match["runs"] * 6 / match["legal_balls"], 2
        )

    if wicket:
        description = "Wicket!"
    elif extra_type:
        description = f"{extra_type.replace('_', ' ').title()}! +{runs} run"
    else:
        description = f"{runs} run(s)"

    ball = {
        "seq": match["next_seq"],
        "innings": match["innings"],
        "batting_team": match.get("batting_team", match["team1"]),
        "runs": runs,
        "extras": extras,
        "extra_type": extra_type,
        "wicket": wicket,
        "is_legal": is_legal,
        "overs": match["overs"],
        "score": match["runs"],
        "wickets": match["wickets"],
        "description": description
    }

    balls.append(ball)
    match["next_seq"] += 1

    return ball


@router.get("/")
def get_matches():
    return {"matches": matches}


@router.get("/{match_id}/balls")
def get_balls(
    match_id: str,
    since: int = Query(default=0, ge=0)
):
    if not any(match["id"] == match_id for match in matches):
        raise HTTPException(status_code=404, detail="Match not found")

    new_balls = [
        ball for ball in balls
        if ball["seq"] > since
    ]

    return {"balls": new_balls}


@router.get("/{match_id}")
def get_match(match_id: str):
    for match in matches:
        if match["id"] == match_id:
            return match

    raise HTTPException(status_code=404, detail="Match not found")
    

async def run_simulator():
    """Generate a delivery every three seconds."""

    import asyncio

    while True:
        await asyncio.sleep(3)

        match = matches[0]

        if match["status"] == "live":
            simulate_ball()
