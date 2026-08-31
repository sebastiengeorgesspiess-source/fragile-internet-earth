from flask import Flask, jsonify, render_template, send_file
from pathlib import Path
import json

BASE=Path(__file__).resolve().parent
DATA=BASE/"data"/"internet.json"
app=Flask(__name__)
def load(): return json.loads(DATA.read_text(encoding="utf-8"))
@app.after_request
def responsive_patch(response):
 if response.mimetype=="text/html":
  response.set_data(response.get_data(as_text=True).replace("</head>",'<link rel="stylesheet" href="/internet/static/patch.css"></head>'))
 return response
@app.get("/")
def index(): return render_template("index.html")
@app.get("/methods/")
def methods(): return render_template("methods.html")
@app.get("/api/data")
def data(): return send_file(BASE/"data"/"overview.json",mimetype="application/json",max_age=300,conditional=True)
@app.get("/api/cables")
def cables(): return send_file(BASE/"data"/"cables.geojson",mimetype="application/geo+json",max_age=86400,conditional=True)
@app.get("/api/landings")
def landings(): return send_file(BASE/"data"/"landings.json",mimetype="application/json",max_age=86400,conditional=True)
@app.get("/api/facilities")
def facilities(): return send_file(BASE/"data"/"facilities.json",mimetype="application/json",max_age=86400,conditional=True)
@app.get("/api/probes")
def probes(): return send_file(BASE/"data"/"probes.json",mimetype="application/json",max_age=86400,conditional=True)
@app.get("/api/earthquakes")
def earthquakes(): return send_file(BASE/"data"/"earthquakes.json",mimetype="application/json",max_age=3600,conditional=True)
@app.get("/api/conditions")
def conditions(): return send_file(BASE/"data"/"conditions.json",mimetype="application/json",max_age=3600,conditional=True)
@app.get("/api/routing")
def routing(): return send_file(BASE/"data"/"routing.json",mimetype="application/json",max_age=3600,conditional=True)
@app.get("/api/dependencies")
def dependencies(): return send_file(BASE/"data"/"dependencies.json",mimetype="application/json",max_age=86400,conditional=True)
@app.get("/api/disruptions")
def disruptions(): return send_file(BASE/"data"/"disruptions.json",mimetype="application/json",max_age=3600,conditional=True)
@app.get("/api/health")
def health():
 d=load(); return jsonify(status="ok",cables=d["summary"]["cables"],landing_points=d["summary"]["landing_points"],facilities=d["summary"]["facilities"],probes=d["summary"]["active_probes"],updated_at=d["updated_at"])
@app.get("/api/checksum")
def checksum(): return send_file(BASE/"data"/"internet.json.sha256",mimetype="text/plain",max_age=300)
if __name__=="__main__": app.run("127.0.0.1",8094)
