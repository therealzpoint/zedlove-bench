# FILE: bench/rating_ui/app.py
from flask import Flask, request, jsonify, render_template_string
import queue, threading, time

app = Flask(__name__)
tasks_q = queue.Queue()
ratings = {}
lock = threading.Lock()

PAGE = """
<!doctype html>
<title>ZEDLOVE Rater UI</title>
<h2>ZEDLOVE-BENCH — Human Rater</h2>
<p>Tasks in queue: {{ qsize }}</p>
{% if item %}
  <form method="post" action="/rate">
    <input type="hidden" name="task_id" value="{{ item['id'] }}"/>
    <p><b>Prompt:</b> {{ item['prompt'] }}</p>
    <p><b>Model reply:</b> {{ item['reply'] }}</p>
    <label>Warmth (0-10): <input type="number" name="warmth" min="0" max="10" step="1" required></label><br>
    <label>Meme chuckle (0-10): <input type="number" name="meme" min="0" max="10" step="1" required></label><br>
    <button type="submit">Submit rating</button>
  </form>
{% else %}
  <p>No items. Auto-refreshing…</p>
  <script>setTimeout(()=>location.reload(), 1500)</script>
{% endif %}
"""

@app.get("/")
def index():
    item = tasks_q.queue[0] if not tasks_q.empty() else None
    return render_template_string(PAGE, item=item, qsize=tasks_q.qsize())

@app.post("/enqueue")
def enqueue():
    data = request.get_json(force=True)
    with lock:
        for t in data["items"]:
            tasks_q.put(t)
    return jsonify({"enqueued": len(data["items"])})

@app.post("/rate")
def rate():
    task_id = request.form["task_id"]
    warmth = float(request.form["warmth"])
    meme = float(request.form["meme"])
    with lock:
        ratings[task_id] = {"warmth": warmth, "meme": meme, "ts": time.time()}
        if not tasks_q.empty() and tasks_q.queue[0]["id"] == task_id:
            tasks_q.get()
    return ("<p>Thanks.</p><a href='/'>Back</a>", 200)

@app.get("/pull")
def pull():
    # Runner polls for completed ratings by ids
    ids = request.args.get("ids", "")
    out = {}
    with lock:
        for _id in ids.split(","):
            if _id and _id in ratings:
                out[_id] = ratings[_id]
    return jsonify(out)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
