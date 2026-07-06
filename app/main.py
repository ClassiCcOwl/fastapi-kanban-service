from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import (
    activities,
    auth,
    boards,
    cards,
    columns,
    comments,
    health,
    invitations,
    notifications,
    organizations,
    projects,
    stats,
)
from app.websockets.handlers import router as ws_router


app = FastAPI(
    title="Team Task Board API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

main_router_prefix = "/api/v1"

# Include routers
app.include_router(auth.router, prefix=main_router_prefix, tags=["Authentication"])
app.include_router(
    organizations.router, prefix=main_router_prefix, tags=["Organizations"]
)
app.include_router(invitations.router, prefix=main_router_prefix, tags=["Invitations"])
app.include_router(projects.router, prefix=main_router_prefix, tags=["Projects"])
app.include_router(boards.router, prefix=main_router_prefix, tags=["Boards"])
app.include_router(columns.router, prefix=main_router_prefix, tags=["Columns"])
app.include_router(cards.router, prefix=main_router_prefix, tags=["Cards"])
app.include_router(comments.router, prefix=main_router_prefix, tags=["Comments"])
app.include_router(activities.router, prefix=main_router_prefix, tags=["Activities"])
app.include_router(stats.router, prefix=main_router_prefix, tags=["Stats"])
app.include_router(
    notifications.router, prefix=main_router_prefix, tags=["Notifications"]
)
app.include_router(health.router, prefix=main_router_prefix, tags=["Health"])
app.include_router(ws_router)


@app.get("/")
async def root():
    return {"message": "Team Task Board API"}
