from flask import Flask, request, render_template_string, send_from_directory
from datetime import datetime
import csv
import os

app = Flask(__name__)

def get_client_ip():
    # Si estás detrás de un proxy (p.ej. en la nube), toma la primera IP de X-Forwarded-For
    xff = request.headers.get("X-Forwarded-For")
    if xff:
        return xff.split(",")[0].strip()
    return request.remote_addr or "Desconocida"

HTML_INDEX = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Tu IP</title>
  <style>
    :root { --bg:#0f172a; --card:#111827; --text:#e5e7eb; --muted:#9ca3af; }
    *{box-sizing:border-box} body{
      margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;
      background: radial-gradient(1200px 600px at 20% 10%, #1f2937 10%, var(--bg)),
                  radial-gradient(1000px 500px at 100% -10%, #111827 10%, var(--bg));
      color:var(--text); min-height:100vh; display:grid; place-items:center; padding:24px;
    }
    .card{
      width:min(720px, 95%); background:linear-gradient(180deg, #111827, #0b1020);
      border:1px solid #1f2937; border-radius:20px; padding:28px; box-shadow:0 20px 60px rgba(0,0,0,.35);
    }
    h1{margin:0 0 8px 0; font-size:28px}
    .ip{font-size:40px; letter-spacing:.5px; margin:4px 0 16px 0; word-break:break-all}
    .row{display:flex; gap:12px; flex-wrap:wrap}
    .pill{background:#0b1224; border:1px solid #1f2937; padding:10px 14px; border-radius:999px; color:#d1d5db}
    .muted{color:var(--muted); font-size:14px}
    button{
      padding:10px 14px; border-radius:10px; border:1px solid #334155; background:#0ea5e9;
      color:white; cursor:pointer; font-weight:600
    }
    button:active{transform:translateY(1px)}
    a.link{color:#93c5fd; text-decoration:none}
    .footer{margin-top:18px; font-size:13px; color:#94a3b8}
    .table{width:100%; margin-top:14px; border-collapse:collapse; font-size:14px}
    .table th,.table td{border-bottom:1px solid #1f2937; padding:10px 8px; text-align:left}
    .actions{display:flex; gap:10px; margin-top:12px}
  </style>
</head>
<body>
  <main class="card">
    <h1>Tu dirección IP</h1>
    <div class="ip" id="ip">{{ ip }}</div>

    <div class="row" style="margin-bottom:12px">
      <div class="pill">Fecha/Hora: {{ timestamp }}</div>
      <div class="pill">User-Agent: {{ ua }}</div>
    </div>

    <div class="actions">
      <button onclick="copyIP()">Copiar IP</button>
      <a class="link" href="/visitas">Ver historial de visitas →</a>
    </div>

    <p class="footer">
      Este es un servidor de prueba (desarrollo). Para uso público, despliega en un hosting y
      usa un servidor WSGI de producción.
    </p>
  </main>

<script>
  function copyIP(){
    const text = document.getElementById('ip').textContent.trim();
    navigator.clipboard.writeText(text).then(()=>{
      alert("IP copiada: " + text);
    }).catch(()=>alert("No se pudo copiar"));
  }
</script>
</body>
</html>
"""

HTML_VISITAS = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Historial de visitas</title>
  <style>
    body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial; background:#0f172a; color:#e5e7eb; margin:0; padding:24px}
    a{color:#93c5fd; text-decoration:none}
    .wrap{max-width:960px; margin:auto}
    h1{margin:0 0 14px 0}
    table{width:100%; border-collapse:collapse; background:#0b1020; border:1px solid #1f2937; border-radius:14px; overflow:hidden}
    th,td{padding:12px 10px; border-bottom:1px solid #1f2937; font-size:14px; text-align:left}
    tr:last-child td{border-bottom:none}
    .muted{color:#94a3b8}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Historial de visitas</h1>
    <p class="muted"><a href="/">← Volver</a></p>
    <table>
      <thead><tr><th>Fecha/Hora</th><th>IP</th><th>User-Agent</th><th>Ruta</th></tr></thead>
      <tbody>
      {% for v in visitas %}
        <tr>
          <td>{{ v["timestamp"] }}</td>
          <td>{{ v["ip"] }}</td>
          <td>{{ v["ua"] }}</td>
          <td>{{ v["path"] }}</td>
        </tr>
      {% endfor %}
      </tbody>
    </table>
    {% if not visitas %}
      <p class="muted">Aún no hay registros.</p>
    {% endif %}
  </div>
</body>
</html>
"""

LOGFILE = "visitas.csv"

def log_visit(ip, ua, path):
    file_exists = os.path.isfile(LOGFILE)
    with open(LOGFILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if not file_exists:
            w.writerow(["timestamp", "ip", "ua", "path"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), ip, ua, path])

@app.route("/")
def index():
    ip = get_client_ip()
    ua = request.headers.get("User-Agent", "Desconocido")
    log_visit(ip, ua, request.path)
    return render_template_string(
        HTML_INDEX,
        ip=ip,
        ua=ua,
        timestamp=datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
    )

@app.route("/visitas")
def visitas():
    rows = []
    if os.path.isfile(LOGFILE):
        with open(LOGFILE, newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            rows = list(r)[-200:]  # muestra las últimas 200 para no saturar
    return render_template_string(HTML_VISITAS, visitas=rows)

# opcional: servir robots.txt o favicon para evitar ruidos en el log
@app.route("/favicon.ico")
def favicon():
    return ("", 204)

if __name__ == "__main__":
    # host 0.0.0.0 para que te vean desde la misma red
    app.run(host="0.0.0.0", port=5000)

