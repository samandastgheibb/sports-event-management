# SportRadar · Sports Event Management

**Saman Dastgheib** · [Frontend](frontend/src/App.jsx) · [API](backend/app/routers/events.py) · [Database diagram](backend/Diagrams/SportRadar_ERD.pdf)

I built a full-stack app for scheduling matches across multiple sports. Organizers can filter the schedule, reschedule a match, change either team or remove an event while keeping both teams available for future matches.

![React, Bootstrap, Python, FastAPI, MySQL and Docker](docs/sport-radar/stack.svg)

![Four matches across football, basketball and tennis with Edit and Delete actions for each event](docs/sport-radar/events.png)

## What I built

**One form for creating and editing matches.** I reused the React form for both tasks. Choose **Edit** on the Chicago Bulls vs Boston Celtics row and the form loads the teams, sport, date and time. The form checks that the two teams are different before submitting.

| Add a match | Edit an existing match |
| --- | --- |
| [![Empty event form](docs/sport-radar/add.png)](docs/sport-radar/add.png) | [![Basketball match on June 6, 2025 at 2:30 PM](docs/sport-radar/edit.png)](docs/sport-radar/edit.png) |

**Filtering without another request.** React builds the sport menu from the loaded events. In this example, choosing football reduces four matches to two. Choosing basketball leaves just one.

| Football | Basketball |
| --- | --- |
| ![Real Madrid vs Barcelona and Bayern Munich vs Borussia Dortmund](docs/sport-radar/football.png) | ![Chicago Bulls vs Boston Celtics](docs/sport-radar/basketball.png) |

[View the welcome screen](docs/sport-radar/home.png)

## How the schedule works

I used a MySQL join table to link each event to its teams. A [query](backend/app/crud.py) returns one row per team. The [Python helper](backend/app/validationUtils.py) pairs adjacent rows with the same event ID so React can display one row per match.

![Example data flow from two MySQL rows through FastAPI to one React schedule entry](docs/sport-radar/fixture-flow.png)

When a user saves an edit, the [FastAPI handler](backend/app/routers/events.py) checks that the sport and both teams exist. It updates the match and its team assignments in one SQLAlchemy transaction. If a write fails, the transaction rolls back.

| Action | API request |
| --- | --- |
| Load the schedule | `GET /eventResults` |
| Create a match and assign teams | `POST /events` followed by `POST /eventTeam` |
| Fill the edit form | `GET /events/{event_id}/edit` |
| Save changes | `PUT /events/{event_id}` |
| Remove a match and its team links | `DELETE /events/{event_id}` |

**Next improvement** — I’d also combine the two creation requests into one transaction. Currently, if team assignment fails, the database can retain a match without teams.

## Run locally

You'll need Docker Compose, Node.js 22.12+ and npm.

### 1. Start MySQL and FastAPI

```bash
git clone https://github.com/samandastgheibb/sports-event-management.git
cd sports-event-management/backend
cp -n .env.example .env
```

Set different local passwords for `MYSQL_PASSWORD` and `MYSQL_ROOT_PASSWORD` in `backend/.env`. Use URL-safe characters because the app builds a database URL from these values. Then run the following command from `backend/`.

```bash
docker compose up --build
```

### 2. Add sample data

Once MySQL is ready, open [FastAPI’s interactive docs](http://localhost:8000/docs). On a fresh database, the setup script adds one team, `linz`. Use **Try it out** and **Execute** for these two requests.

| Endpoint | JSON body |
| --- | --- |
| `POST /sport` | `{"name":"Football"}` |
| `POST /teams` | `{"name":"Vienna FC"}` |

### 3. Start the frontend

In a second terminal, run these commands from the repository root.

```bash
cd frontend
npm ci
npm run dev
```

Open the URL Vite prints. Select **Add Event**, choose Football and both teams, then enter a date and time. Submit the form and open **Events** to find the match.
