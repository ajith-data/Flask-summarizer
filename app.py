from flask import Flask, request, jsonify, render_template_string
from groq import Groq
from dotenv import load_dotenv
import os, json, csv

load_dotenv()

app = Flask(__name__)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

recent_summaries = []
HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>AI Smart Summarizer</title>

<style>
:root {
    --primary: #6366f1;
    --dark: #111827;
    --light: #f9fafb;
    --card: #ffffff;
    --muted: #6b7280;
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: "Segoe UI", sans-serif;
    background: var(--light);
    color: var(--dark);
}

.container {
    display: flex;
    height: 100vh;
}

/* SIDEBAR */
.sidebar {
    width: 280px;
    background: var(--dark);
    color: white;
    padding: 20px;
    overflow-y: auto;
}

.sidebar h2 {
    margin-top: 0;
    font-size: 20px;
    border-bottom: 1px solid #374151;
    padding-bottom: 10px;
}

.sidebar ul {
    list-style: none;
    padding: 0;
}

.sidebar li {
    background: #1f2933;
    margin-bottom: 12px;
    padding: 12px;
    border-radius: 8px;
    font-size: 13px;
    line-height: 1.4;
}

/* MAIN */
.main {
    flex: 1;
    padding: 30px;
    overflow-y: auto;
}

/* HEADER */
.header {
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    padding: 25px;
    border-radius: 14px;
    color: white;
    margin-bottom: 25px;
}

.header h1 {
    margin: 0;
    font-size: 28px;
}

.header p {
    margin-top: 8px;
    opacity: 0.9;
}

/* CARD */
.card {
    background: var(--card);
    border-radius: 14px;
    padding: 20px;
    margin-bottom: 20px;
    box-shadow: 0 10px 25px rgba(0,0,0,0.05);
}

textarea {
    width: 100%;
    height: 160px;
    border-radius: 10px;
    border: 1px solid #e5e7eb;
    padding: 12px;
    font-size: 14px;
    resize: none;
}

textarea:focus {
    outline: none;
    border-color: var(--primary);
}

/* FILE + BUTTON */
.actions {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 15px;
}

input[type=file] {
    font-size: 14px;
}

button {
    background: var(--primary);
    border: none;
    color: white;
    padding: 12px 26px;
    border-radius: 10px;
    font-size: 15px;
    cursor: pointer;
}

button:hover {
    opacity: 0.9;
}

/* OUTPUT */
.output h3 {
    margin-top: 0;
}

#result {
    line-height: 1.6;
    color: #374151;
}
</style>
</head>

<body>

<div class="container">

    <!-- SIDEBAR -->
    <div class="sidebar">
        <h2>Recent Summaries</h2>
        <ul id="recentList"></ul>
    </div>

    <!-- MAIN -->
    <div class="main">

        <div class="header">
            <h1>AI Content Summarizer</h1>
            <p>Summarize Text, CSV, or JSON instantly using Groq LLM</p>
        </div>

        <div class="card">
            <textarea id="textInput" placeholder="Paste your text here..."></textarea>

            <div class="actions">
                <input type="file" id="fileInput" accept=".txt,.csv,.json">
                <button onclick="summarize()">Summarize</button>
            </div>
        </div>

        <div class="card output">
            <h3>Summary Result</h3>
            <p id="result">Your summarized content will appear here...</p>
        </div>

    </div>
</div>

<script>
async function summarize() {
    const formData = new FormData();
    const text = document.getElementById("textInput").value;
    const file = document.getElementById("fileInput").files[0];

    if (file) {
        formData.append("file", file);
    } else {
        formData.append("text", text);
    }

    document.getElementById("result").innerText = "Summarizing...";

    const response = await fetch("/summarize", {
        method: "POST",
        body: formData
    });

    const data = await response.json();

    document.getElementById("result").innerText = data.summary;

    const recentList = document.getElementById("recentList");
    recentList.innerHTML = "";

    data.recent.forEach(item => {
        const li = document.createElement("li");
        li.innerText = item.substring(0, 120) + "...";
        recentList.appendChild(li);
    });
}
</script>

</body>
</html>
"""

def read_file(file):
    name = file.filename.lower()

    if name.endswith(".csv"):
        content = ""
        reader = csv.reader(file.stream.read().decode("utf-8").splitlines())
        for row in reader:
            content += " ".join(row) + "\n"
        return content

    if name.endswith(".json"):
        return json.dumps(json.load(file), indent=2)

    return file.read().decode("utf-8")

def summarize_text(text):
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": "give the 5 line summary."},
            {"role": "user", "content": text}
        ],
        temperature=0.3,
        max_tokens=300
    )
    return response.choices[0].message.content

@app.route("/")
def home():
    return render_template_string(HTML_PAGE)

@app.route("/summarize", methods=["POST"])
def summarize():
    text = request.form.get("text")
    file = request.files.get("file")

    if file:
        content = read_file(file)
    elif text:
        content = text
    else:
        return jsonify({"error": "No input provided"}), 400

    summary = summarize_text(content)

    recent_summaries.insert(0, summary)
    if len(recent_summaries) > 5:
        recent_summaries.pop()

    return jsonify({
        "summary": summary,
        "recent": recent_summaries
    })

if __name__ == "__main__":
    app.run(debug=True)
