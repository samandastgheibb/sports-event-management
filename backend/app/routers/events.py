from .. import models
from datetime import datetime
from app import validationUtils
from fastapi import HTTPException
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .. import crud, schema, db
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

router = APIRouter()

def get_db():
    database = db.SessionLocal()
    try:
        yield database
    finally:
        database.close()

@router.get("/eventResults/{event_id}", response_model=schema.EventResult, tags=["Event"])
def read_formated_events_by_id(event_id: int, database: Session = Depends(get_db)):
    events = crud.get_eventResutlsWithId(database, event_id)
    logger.info(f"Events found: {events}")
    result = validationUtils.merge_eventResults(events)
    if len(result) != 1 :
        raise HTTPException(status_code=404, detail="Event not found")

    return result[0]

@router.get("/eventResults", response_model=list[schema.EventResult], tags=["Event"])
def read_formated_events(database: Session = Depends(get_db)):
    events = crud.get_eventResutls(database)
    
    return validationUtils.merge_eventResults(events)

@router.get("/events", response_model=list[schema.Event], tags=["Event"])
def read_events(database: Session = Depends(get_db)):
    return crud.get_events(database)

@router.get("/events/{event_id}", response_model=schema.Event, tags=["Event"])
def read_event(event_id: int, database: Session = Depends(get_db)):
    return crud.get_event_by_id(database, event_id)

@router.post("/events", response_model=schema.Event, tags=["Event"])
def create_event(event: schema.EventCreate, database: Session = Depends(get_db)):
    event = crud.create_event(database, event)
    if event is None:
        raise HTTPException(status_code=404, detail="Sport not found")
    return event

@router.delete("/events/{event_id}", tags=["Event"])
def delete_event(
    event_id: int,
    database: Session = Depends(get_db)
):
    deleted = crud.delete_event(database, event_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return {"message": "Event deleted successfully"}


class FixtureEdit(schema.EventCreate):
    team1_id: int
    team2_id: int


@router.get("/events/{event_id}/edit", response_model=FixtureEdit, tags=["Event"])
def read_fixture(event_id: int, database: Session = Depends(get_db)):
    event = database.get(models.Event, event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    links = database.query(models.EventTeam).filter_by(event_id=event_id).order_by(
        models.EventTeam.team_id
    ).all()
    if len(links) != 2 or event.sport_id is None:
        raise HTTPException(409, "This event needs a sport and two teams.")
    return FixtureEdit(event_date=event.event_date, event_time=event.event_time,
                       sport_id=event.sport_id, team1_id=links[0].team_id,
                       team2_id=links[1].team_id)


@router.put("/events/{event_id}", status_code=204, tags=["Event"])
def update_fixture(event_id: int, data: FixtureEdit, database: Session = Depends(get_db)):
    selected = {data.team1_id, data.team2_id}
    if len(selected) != 2:
        raise HTTPException(422, "Choose two different teams.")
    with database.begin():
        event = database.query(models.Event).filter_by(id=event_id).with_for_update().first()
        if event is None:
            raise HTTPException(404, "Event not found")
        if database.get(models.Sport, data.sport_id) is None:
            raise HTTPException(422, "Unknown sport.")
        if database.query(models.Team).filter(models.Team.id.in_(selected)).count() != 2:
            raise HTTPException(422, "Unknown team.")
        event.event_date = data.event_date
        event.event_time = data.event_time
        event.sport_id = data.sport_id
        links = database.query(models.EventTeam).filter_by(event_id=event_id).all()
        current = {link.team_id for link in links}
        for link in links:
            if link.team_id not in selected:
                database.delete(link)
        for team_id in selected - current:
            database.add(models.EventTeam(event_id=event_id, team_id=team_id))
