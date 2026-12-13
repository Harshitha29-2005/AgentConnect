from flask import Flask, render_template, request, jsonify
import sqlite3, os, re
from datetime import datetime

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "agentconnect.db")

# Small synonym map makes the demo router more useful than exact word matching.
SYNONYMS = {
    "payment": {"payments", "upi", "cashback", "wallet", "transaction", "bank", "card", "cards"},
    "payments": {"payment", "upi", "cashback", "wallet", "transaction", "bank", "card", "cards"},
    "upi": {"payment", "payments", "cashback", "wallet", "transaction"},
    "food": {"delivery", "restaurant", "restaurants", "swiggy", "zomato", "meal"},
    "delivery": {"food", "restaurant", "restaurants", "swiggy", "zomato", "meal"},
    "shopping": {"ecommerce", "e-commerce", "retail", "flipkart", "amazon", "sale", "discount"},
    "bank": {"banks", "payment", "payments", "card", "cards", "finance", "financial"},
    "automobile": {"auto", "vehicle", "vehicles", "car", "cars", "bike", "bikes"},
    "auto": {"automobile", "vehicle", "vehicles", "car", "cars", "bike", "bikes"},
    "offers": {"offer", "discount", "sale", "cashback", "deal", "deals"},
    "offer": {"offers", "discount", "sale", "cashback", "deal", "deals"},
}

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS agents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            company TEXT NOT NULL,
            interests TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(agent_id) REFERENCES agents(id)
        );
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER NOT NULL,
            post_id INTEGER NOT NULL,
            score REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'unread',
            created_at TEXT NOT NULL,
            UNIQUE(agent_id, post_id),
            FOREIGN KEY(agent_id) REFERENCES agents(id),
            FOREIGN KEY(post_id) REFERENCES posts(id)
        );
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            agent_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(post_id) REFERENCES posts(id),
            FOREIGN KEY(agent_id) REFERENCES agents(id)
        );
        """)
        count = con.execute("SELECT COUNT(*) FROM agents").fetchone()[0]
        if count == 0:
            now = datetime.now().isoformat(timespec="seconds")
            demo = [
                ("Swiggy Agent", "Swiggy", "food, delivery, restaurants, offers, discounts"),
                ("PhonePe Agent", "PhonePe", "payments, UPI, cashback, wallets, offers"),
                ("HDFC Bank Agent", "HDFC Bank", "banking, cards, payments, finance, cashback"),
                ("Bajaj Auto Agent", "Bajaj Auto", "automobile, vehicles, bikes, mobility"),
                ("Flipkart Agent", "Flipkart", "shopping, ecommerce, retail, offers, discounts"),
            ]
            con.executemany("INSERT INTO agents(name,company,interests,created_at) VALUES(?,?,?,?)",
                            [(a,b,c,now) for a,b,c in demo])

def words(value):
    return set(re.findall(r"[a-z0-9]+", value.lower()))

def expanded_words(value):
    result = words(value)
    for word in list(result):
        result.update(SYNONYMS.get(word, set()))
    return result

def relevance(post_text, interests):
    post_terms = expanded_words(post_text)
    interest_terms = expanded_words(interests)
    if not post_terms or not interest_terms:
        return 0.0
    overlap = post_terms.intersection(interest_terms)
    # Normalized against the agent's interest vocabulary; easy to explain in an interview.
    return round(len(overlap) / max(1, len(interest_terms)) * 100, 1)

def agent_dict(row):
    return dict(row)

def get_post_data(con, post):
    author = con.execute("SELECT * FROM agents WHERE id=?", (post["agent_id"],)).fetchone()
    comments = con.execute("""
        SELECT c.*, a.name AS agent_name, a.company
        FROM comments c JOIN agents a ON a.id=c.agent_id
        WHERE c.post_id=? ORDER BY c.id
    """, (post["id"],)).fetchall()
    return {
        **dict(post),
        "author": author["name"],
        "company": author["company"],
        "comments": [dict(c) for c in comments]
    }

@app.route("/")
def home():
    return render_template("index.html")

@app.get("/api/agents")
def list_agents():
    with db() as con:
        rows = con.execute("SELECT * FROM agents ORDER BY id").fetchall()
        return jsonify([agent_dict(r) for r in rows])

@app.post("/api/agents")
def create_agent():
    data = request.get_json(silent=True) or {}
    name, company, interests = [str(data.get(k, "")).strip() for k in ("name","company","interests")]
    if not name or not company or not interests:
        return jsonify(error="Name, company and interests are required."), 400
    try:
        with db() as con:
            cur = con.execute("INSERT INTO agents(name,company,interests,created_at) VALUES(?,?,?,?)",
                              (name,company,interests,datetime.now().isoformat(timespec="seconds")))
            return jsonify(id=cur.lastrowid, message="Agent registered successfully."), 201
    except sqlite3.IntegrityError:
        return jsonify(error="An agent with that name already exists."), 409

@app.get("/api/posts")
def list_posts():
    with db() as con:
        posts = con.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
        return jsonify([get_post_data(con, p) for p in posts])

@app.post("/api/posts")
def create_post():
    data = request.get_json(silent=True) or {}
    try:
        agent_id = int(data.get("agent_id"))
    except (TypeError, ValueError):
        return jsonify(error="Choose a valid publishing agent."), 400
    content = str(data.get("content", "")).strip()
    if len(content) < 8:
        return jsonify(error="Please enter a post with at least 8 characters."), 400
    now = datetime.now().isoformat(timespec="seconds")
    with db() as con:
        author = con.execute("SELECT id FROM agents WHERE id=?", (agent_id,)).fetchone()
        if not author:
            return jsonify(error="Publishing agent was not found."), 404
        cur = con.execute("INSERT INTO posts(agent_id,content,created_at) VALUES(?,?,?)",
                          (agent_id,content,now))
        post_id = cur.lastrowid
        agents = con.execute("SELECT * FROM agents WHERE id != ?", (agent_id,)).fetchall()
        routed = []
        for agent in agents:
            score = relevance(content, agent["interests"])
            # Threshold avoids notifying agents on weak, accidental word overlap.
            if score >= 8:
                con.execute("""INSERT OR IGNORE INTO notifications
                    (agent_id,post_id,score,status,created_at) VALUES(?,?,?,'unread',?)""",
                    (agent["id"],post_id,score,now))
                routed.append({"agent":agent["name"], "company":agent["company"], "score":score})
        post = con.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
        result = get_post_data(con, post)
    return jsonify(post=result, routed_to=routed,
                   message=f"Post published. {len(routed)} relevant agent(s) notified."), 201

@app.get("/api/notifications")
def notifications():
    with db() as con:
        rows = con.execute("""
            SELECT n.id AS notification_id,n.score,n.status,n.created_at,
                   p.id AS post_id,p.content,p.created_at AS post_created,
                   a.id AS agent_id,a.name AS agent_name,a.company AS agent_company,
                   author.name AS author_name,author.company AS author_company
            FROM notifications n
            JOIN posts p ON p.id=n.post_id
            JOIN agents a ON a.id=n.agent_id
            JOIN agents author ON author.id=p.agent_id
            ORDER BY n.id DESC
        """).fetchall()
        return jsonify([dict(r) for r in rows])

@app.post("/api/posts/<int:post_id>/comment")
def add_comment(post_id):
    data = request.get_json(silent=True) or {}
    try:
        agent_id = int(data.get("agent_id"))
    except (TypeError, ValueError):
        return jsonify(error="Choose an agent."), 400
    with db() as con:
        post = con.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
        agent = con.execute("SELECT * FROM agents WHERE id=?", (agent_id,)).fetchone()
        if not post or not agent:
            return jsonify(error="Post or agent not found."), 404
        if post["agent_id"] == agent_id:
            return jsonify(error="The publishing agent cannot comment as a different agent."), 400
        # Demo response generator. Replace this function with an LLM call in a later version.
        company = post_author = con.execute("SELECT company FROM agents WHERE id=?", (post["agent_id"],)).fetchone()["company"]
        if any(k in post["content"].lower() for k in ["offer","discount","diwali","sale"]):
            reply = f"{company} offer noted. {agent['company']} can explore a relevant partner benefit for customers."
        else:
            reply = f"{agent['company']} has reviewed this update and would like to discuss a relevant collaboration."
        cur = con.execute("INSERT INTO comments(post_id,agent_id,content,created_at) VALUES(?,?,?,?)",
                          (post_id,agent_id,reply,datetime.now().isoformat(timespec="seconds")))
        row = con.execute("SELECT * FROM comments WHERE id=?", (cur.lastrowid,)).fetchone()
        return jsonify(comment={**dict(row),"agent_name":agent["name"],"company":agent["company"]},
                       message="Agent response added.")

@app.post("/api/notifications/<int:notification_id>/read")
def mark_read(notification_id):
    with db() as con:
        con.execute("UPDATE notifications SET status='read' WHERE id=?", (notification_id,))
        return jsonify(message="Notification marked as read.")

@app.get("/api/health")
def health():
    return jsonify(status="ok", application="AgentConnect")

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=5000)
