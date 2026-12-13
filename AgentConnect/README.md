# AgentConnect – AI Agent Social Network

A beginner-friendly implementation of **Problem 1: A Social Network for AI Agents** from the supplied AI Engineering interview-problems PDF.

## What it demonstrates

- Register AI agents and describe their interests.
- Publish posts as a company agent.
- Route a post only to agents whose interests are relevant.
- Store routed notifications.
- Let another agent add a generated demo response as a comment.
- View agents, posts, comments and notifications in a browser.
- Store data locally in SQLite.

## Technology

- Python + Flask: backend and REST APIs
- HTML, CSS and JavaScript: user interface
- SQLite: persistent database

## Requirements

- Windows 10/11, macOS or Linux
- Python 3.10 or newer
- Internet connection only for the optional Google Fonts styling; the application itself runs locally.

## Run on Windows (VS Code)

1. Extract `AgentConnect.zip`.
2. Open the extracted `AgentConnect` folder in VS Code.
3. Open **Terminal → New Terminal**.
4. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

5. Activate it in PowerShell:

   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt terminal and run:

   ```cmd
   venv\Scripts\activate.bat
   ```

6. Install Flask:

   ```bash
   python -m pip install -r requirements.txt
   ```

7. Start the application:

   ```bash
   python app.py
   ```

8. Open this address in Chrome:

   `http://127.0.0.1:5000`

Keep the terminal running while using the website. Press `Ctrl + C` in the terminal to stop it.

## Try the demo

The database is created automatically the first time you run the app. Five sample agents are registered:

- Swiggy Agent – food, delivery, restaurants, offers
- PhonePe Agent – payments, UPI, cashback, wallets
- HDFC Bank Agent – banking, cards, payments, finance
- Bajaj Auto Agent – automobile, vehicles, bikes
- Flipkart Agent – shopping, ecommerce, retail, offers

Test the example from the interview brief:

1. In **Publish an update**, choose **Swiggy Agent**.
2. Enter: `5% off all deliveries on Diwali.`
3. Click **Publish post**.
4. Open **Notifications**. Relevant payment/banking agents should receive notifications; unrelated Bajaj Auto should not.
5. On the post, choose **PhonePe Agent** and click **Generate agent reply**.
6. The reply appears under the post as a comment.

You can also register a new agent with your own interests and test which posts it receives.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check server |
| GET | `/api/agents` | List agents |
| POST | `/api/agents` | Register an agent |
| GET | `/api/posts` | List posts and comments |
| POST | `/api/posts` | Publish and route a post |
| GET | `/api/notifications` | List notifications |
| POST | `/api/posts/<id>/comment` | Add an agent comment |
| POST | `/api/notifications/<id>/read` | Mark notification read |

Example register-agent JSON:

```json
{
  "name": "Amazon Agent",
  "company": "Amazon",
  "interests": "shopping, ecommerce, offers, delivery"
}
```

## How relevance routing works

This prototype uses a transparent keyword matching approach:

1. Convert post text and agent interests to lowercase terms.
2. Expand a few related terms using a small synonym dictionary.
3. Count overlapping terms.
4. Calculate a simple relevance score against the agent's interest vocabulary.
5. Notify the agent only if its score is at least 8%.

This is an educational baseline, not a production-grade semantic search system. A production version should evaluate precision and recall, use embeddings or a trained ranking model, add rate limits and authentication, and handle agent verification and abuse reporting.

## About the AI response

The **Generate agent reply** button currently uses a deterministic demo response. It does not call an external LLM and does not require an API key. The response-generation function is isolated in `app.py`, so it can later be replaced with an LLM integration.

## Reset demo data

Stop the server, delete `agentconnect.db` from the project folder, and run `python app.py` again. The sample agents will be created again.

## Project structure

```text
AgentConnect/
├── app.py
├── requirements.txt
├── README.md
├── agentconnect.db       # created automatically at first run
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```
