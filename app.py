from flask import Flask, render_template, request, redirect, url_for, jsonify
from models import db, Todo
from config import Config
from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

with app.app_context():
    db.create_all()


@app.route("/")
def home():
    todos = Todo.query.all()
    pending = Todo.query.filter_by(completed=False).all()
    completed = Todo.query.filter_by(completed=True).all()
    return render_template(
        "index.html",
        todos=todos,
        pending=pending,
        completed=completed
    )


@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title")
    description = request.form.get("description")
    if title:
        new_task = Todo(title=title, description=description)
        db.session.add(new_task)
        db.session.commit()
    return redirect(url_for("home"))


@app.route("/generate-description", methods=["POST"])
def generate_description():
    data = request.get_json()
    title = data.get("title", "")
    if not title:
        return jsonify({"error": "Title required"}), 400
    prompt = f"Write a short 2-3 sentence description for this task: {title}"
    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )
    return jsonify({"description": response.choices[0].message.content})


@app.route("/complete/<int:id>")
def complete(id):
    task = Todo.query.get_or_404(id)
    task.completed = True
    db.session.commit()
    return redirect(url_for("home"))


@app.route("/delete/<int:id>")
def delete(id):
    task = Todo.query.get_or_404(id)
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)