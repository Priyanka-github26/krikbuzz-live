import random

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect
)

from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models import Match, Ball
from app.services.websocket import manager

router = APIRouter(
    prefix="/api/matches",
    tags=["Matches"]
)

websocket_router = APIRouter()


async def run_simulator():
    """Generate and broadcast a delivery every three seconds."""

    import asyncio

    while True:
        await asyncio.sleep(3)
        db = SessionLocal()

        try:
            match = (
                db.query(Match)
                .filter(Match.id == "demo")
                .first()
            )

            if match and match.status == "live":
                async with manager.locks[match.id]:
                    ball_data = simulate_ball(db, match)

                    await manager.broadcast_locked(
                        match.id,
                        {
                            "type": "ball",
                            **ball_data
                        }
                    )

        except Exception as error:
            print("Simulator error:", error)
            db.rollback()

        finally:
            db.close()


def simulate_ball(db: Session, match: Match):
    """Generate and permanently save one cricket delivery."""

    if match.wickets >= 10 or match.legal_balls >= 120:
        match.innings += 1
        match.runs = 0
        match.wickets = 0
        match.legal_balls = 0
        match.run_rate = 0.0

        match.batting_team = (
            match.team2 if match.innings % 2 == 0
            else match.team1
        )

    outcome = random.choice([
        "dot", "dot", "dot",
        "one", "one", "one",
        "two", "two",
        "three", "four", "four",
        "six", "wicket", "wide", "no_ball"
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
    elif outcome in ("wide", "no_ball"):
        runs = 1
        extras = 1
        extra_type = outcome
        is_legal = False

    match.runs += runs

    if wicket:
        match.wickets += 1

    if is_legal:
        match.legal_balls += 1

    if match.legal_balls > 0:
        match.run_rate = round(
            match.runs * 6 / match.legal_balls, 2
        )

    completed_overs = match.legal_balls // 6
    balls_in_over = match.legal_balls % 6
    overs = f"{completed_overs}.{balls_in_over}"

    if wicket:
        description = "Wicket!"
    elif extra_type:
        description = (
            f"{extra_type.replace('_', ' ').title()}! +{runs} run"
        )
    else:
        description = f"{runs} run(s)"

    last_ball = (
        db.query(Ball)
        .filter(Ball.match_id == match.id)
        .order_by(Ball.seq.desc())
        .first()
    )

    next_seq = last_ball.seq + 1 if last_ball else 1

    ball = Ball(
        match_id=match.id,
        seq=next_seq,
        innings=match.innings,
        batting_team=match.batting_team,
        runs=runs,
        extras=extras,
        extra_type=extra_type,
        wicket=wicket,
        is_legal=is_legal,
        description=description
    )

    db.add(ball)
    db.commit()
    db.refresh(ball)

    return {
        "seq": ball.seq,
        "innings": ball.innings,
        "batting_team": ball.batting_team,
        "runs": ball.runs,
        "extras": ball.extras,
        "extra_type": ball.extra_type,
        "wicket": ball.wicket,
        "is_legal": ball.is_legal,
        "overs": overs,
        "score": match.runs,
        "wickets": match.wickets,
        "description": ball.description
    }


@router.get("/")
def get_matches(db: Session = Depends(get_db)):
    all_matches = db.query(Match).all()

    return {
        "matches": [
            {
                "id": m.id,
                "team1": m.team1,
                "team2": m.team2,
                "batting_team": m.batting_team,
                "status": m.status,
                "runs": m.runs,
                "wickets": m.wickets,
                "legal_balls": m.legal_balls,
                "overs": f"{m.legal_balls // 6}.{m.legal_balls % 6}",
                "run_rate": m.run_rate,
                "innings": m.innings
            }
            for m in all_matches
        ]
    }


@router.get("/{match_id}/balls")
def get_balls(
    match_id: str,
    since: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    match = db.query(Match).filter(Match.id == match_id).first()

    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    new_balls = (
        db.query(Ball)
        .filter(Ball.match_id == match_id, Ball.seq > since)
        .order_by(Ball.seq.asc())
        .all()
    )

    return {
        "balls": [
            {
                "seq": b.seq,
                "innings": b.innings,
                "batting_team": b.batting_team,
                "runs": b.runs,
                "extras": b.extras,
                "extra_type": b.extra_type,
                "wicket": b.wicket,
                "is_legal": b.is_legal,
                "description": b.description
            }
            for b in new_balls
        ]
    }


@router.get("/{match_id}")
def get_match(
    match_id: str,
    db: Session = Depends(get_db)
):
    match = db.query(Match).filter(Match.id == match_id).first()

    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    return {
        "id": match.id,
        "team1": match.team1,
        "team2": match.team2,
        "batting_team": match.batting_team,
        "status": match.status,
        "runs": match.runs,
        "wickets": match.wickets,
        "legal_balls": match.legal_balls,
        "overs": f"{match.legal_balls // 6}.{match.legal_balls % 6}",
        "run_rate": match.run_rate,
        "innings": match.innings
    }


@websocket_router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    matchId: str,
    since: int = 0
):
    db = SessionLocal()

    try:
        match = db.query(Match).filter(
            Match.id == matchId
        ).first()

        if not match:
            await websocket.close(code=1008)
            return

        # Pause broadcasts while replaying missed deliveries.
        async with manager.locks[matchId]:
            await manager.connect(websocket, matchId)

            missed_balls = (
                db.query(Ball)
                .filter(
                    Ball.match_id == matchId,
                    Ball.seq > since
                )
                .order_by(Ball.seq.asc())
                .all()
            )

            for ball in missed_balls:
                await websocket.send_json({
                    "type": "ball",
                    "seq": ball.seq,
                    "innings": ball.innings,
                    "batting_team": ball.batting_team,
                    "runs": ball.runs,
                    "extras": ball.extras,
                    "extra_type": ball.extra_type,
                    "wicket": ball.wicket,
                    "is_legal": ball.is_legal,
                    "description": ball.description
                })

        # Keep the connection open for live updates.
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        manager.disconnect(websocket, matchId)

    except Exception as error:
        print("WebSocket error:", error)
        manager.disconnect(websocket, matchId)

    finally:
        db.close()
