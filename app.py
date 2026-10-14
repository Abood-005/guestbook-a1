from datetime import datetime, timezone
from flask import Flask, redirect, render_template, request, url_for
import s3

app = Flask(__name__)

# Identifies a hardcoded limit on the length of the name and message fields to prevent excessively long inputs. Each message object stored in S3 small.
MAX_NAME = 50
MAX_MESSAGE = 500

# Main page. on every request it reads the messages from s3 and get the current server time, which is what makes the page dynamic. It also checks for an error message.
@app.route("/")
def index():
    entries = s3.list_entries()
    server_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    error = request.args.get("error")
    return render_template("index.html", entries=entries, server_time=server_time, error=error)

# The sign route handles the form submission for signing the guestbook. It retrieves the name and message from the form, validates them, and saves them to S3 if valid. 
@app.route("/sign", methods=["POST"])
def sign():
    name = request.form.get("name", "").strip()
    message = request.form.get("message", "").strip()
    if not name or not message:
        return redirect(url_for("index", error="Name and message are both required."))
    if len(name) > MAX_NAME or len(message) > MAX_MESSAGE:
        return redirect(url_for("index", error="Name or message is too long"))
    s3.save_entry(name, message)
    return redirect(url_for("index"))