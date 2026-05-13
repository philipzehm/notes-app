from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sqlite3
from contextlib import asynccontextmanager, contextmanager

# 1. The helper function that manages the conection
@contextmanager
def get_db_cursor(commit=True):
    with sqlite3.connect("notes.db") as con:
        con.row_factory = sqlite3.Row
        yield con.cursor()
        if commit:
            con.commit()

# 2. The lifespan manager: Handles table creation at startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    with get_db_cursor() as cur:       
        cur.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, title TEXT, content TEXT)")
    yield

# 3. Create the app instance
app = FastAPI(lifespan=lifespan)

class Note(BaseModel):
    title: str
    content: str
    
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# 4. Serve Frontend
@app.get("/")
def serve_frontend():
    return FileResponse("index.html")

# 5. Routes: Each one handles its own conection safely
@app.post("/notes")
def add_note(note: Note):
    with get_db_cursor() as cur:
        cur.execute("INSERT INTO notes (title, content) VALUES (?, ?)", (note.title, note.content))
        
        return {"id": cur.lastrowid}


@app.get("/notes")
def get_notes():
    with get_db_cursor(commit=False) as cur:
        cur.execute("SELECT * FROM notes")
   
        return [dict(row) for row in cur.fetchall()]
    
    
@app.get("/notes/{note_id}")
def get_note(note_id: int):
    with get_db_cursor(commit=False) as cur:
        cur.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Note not found")
   
        return row


@app.put("/notes/{note_id}")
def update_notes(note_id: int, note: Note):
    with get_db_cursor() as cur:
        cur.execute("UPDATE notes SET title = ?, content = ? WHERE id = ?", (note.title, note.content, note_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Note not found")
    
    return {"message": "Note updated"}


@app.delete("/notes/{note_id}")
def delete_notes(note_id: int):
    with get_db_cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = ? ", (note_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Note not found")
    
    return {"message": "Note deleted successfully"}


@app.get("/health")
def health_check():
    
    return {"status": "online"}

